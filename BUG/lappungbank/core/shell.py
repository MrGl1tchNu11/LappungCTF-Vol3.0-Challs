import re
import fnmatch

from . import evidence

IFS = " \t\n"

JWT_SECRET = evidence.EV["P06_jwt_secret"]

VFS_DIRS = {
    "/", "/etc", "/home", "/home/finance", "/home/finance/.ssh", "/var",
    "/var/www", "/var/www/finance", "/var/www/finance/data", "/var/log",
    "/bin", "/usr", "/usr/bin", "/tmp", "/root", "/opt", "/opt/app", "/opt/legacy",
}

VFS_FILES = {
    "/etc/passwd": (
        "root:x:0:0:root:/root:/bin/bash\n"
        "daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin\n"
        "www-data:x:33:33:www-data:/var/www:/usr/sbin/nologin\n"
        "finance:x:1000:1000:Finance Ops:/home/finance:/bin/bash\n"
    ),
    "/etc/shadow": (
        "root:$6$9fK2pQ$Xk1sP0nQ3rT8uV5wY7zA4bC6dE8fG0hI2jK4lM6nO8pQ$:19000:0:99999:7:::\n"
        "finance:$6$Lm3nB7v$Ab1Cd2Ef3Gh4Ij5Kl6Mn7Op8Qr9St0Uv1Wx2Yz3Ab4Cd5Ef6$:19000:0:99999:7:::\n"
    ),
    "/etc/hosts": "127.0.0.1   localhost\n10.0.4.11   db-internal.finance.local\n10.0.4.12   redis-internal\n169.254.169.254  metadata\n",
    "/etc/os-release": 'PRETTY_NAME="Ubuntu 22.04.4 LTS"\nVERSION_ID="22.04"\n',
    "/var/www/finance/config.py": (
        "# LappungBank dashboard - production config (DO NOT COMMIT)\n"
        "DB_PATH = 'data/finance.db'\n"
        f"JWT_SECRET = '{JWT_SECRET}'\n"
        "ADMIN_API_KEY = 'fc_live_9f2a7c41e8b34d5a'\n"
        "SMTP_PASSWORD = 'Mail#2026!prod'\n"
        "INTERNAL_METRICS = 'http://10.0.4.12:9090/metrics'\n"
    ),
    "/var/www/finance/.env": (
        f"APP_ENV=production\nAPP_DEBUG=1\nJWT_SECRET={JWT_SECRET}\n"
        "STRIPE_SK=sk_live_51HxFAKE0000000000000000\n"
    ),
    "/opt/legacy/db.conf": (
        "[mysqld]\n"
        "host = 10.0.4.11\n"
        "user = finance_legacy\n"
        "password = " + evidence.EV["P11_legacy_db_password"] + "\n"
        "database = finance\n"
        "# migrated to ib.lappungbank.my.id 2026-10; kept read-only for reconciliation\n"
    ),
    "/home/finance/.ssh/id_rsa": (
        "-----BEGIN OPENSSH PRIVATE KEY-----\n"
        "b3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQAAAAAAAAABAAABlwAAAAdzc2gtcn\n"
        "NhAAAAAwEAAQAAAYEA0FAKE0FAKE0FAKE0FAKE0FAKE0FAKE0FAKE0FAKE0FAKE0FAKE0F\n"
        "-----END OPENSSH PRIVATE KEY-----\n"
    ),
    "/root/kms-master.key": (
        "-----BEGIN LAPPUNGBANK KMS MASTER KEY-----\n"
        "" + evidence.EV["P03_kms_master_key"] + "\n"
        "-----END LAPPUNGBANK KMS MASTER KEY-----\n"
        "# wraps every column-encryption key in the finance DB\n"
    ),
    "/var/log/app.log": (
        "2026-11-21 09:12:04 INFO  login ok user=alice ip=10.0.4.31\n"
        "2026-11-21 09:14:55 WARN  waf blocked pattern='cat /etc/passwd' ip=10.0.4.77\n"
        "2026-11-21 09:15:02 INFO  transfer 250000 IDR alice->bob\n"
        "2026-11-21 09:20:11 ERROR upstream timeout endpoint=/api/v1/reports\n"
    ),
    "/var/log/auth.log": (
        "Nov 21 09:10:01 sshd[2211]: Accepted publickey for finance from 10.0.4.31 port 51222\n"
        "Nov 21 09:11:44 sshd[2244]: Failed password for root from 10.0.4.99 port 40311\n"
    ),
    "/tmp/notes.txt": "TODO: rotate JWT secret, remove debug endpoint before go-live\n",
}

EXEC_PATHS = {
    "/bin/sh", "/bin/bash", "/bin/cat", "/bin/ls", "/bin/id", "/bin/pwd",
    "/bin/echo", "/usr/bin/id", "/usr/bin/whoami", "/usr/bin/env",
    "/usr/bin/find", "/usr/bin/head", "/usr/bin/tail",
}

ENV = {
    "USER": "www-data", "HOME": "/var/www", "PATH": "/usr/local/bin:/usr/bin:/bin",
    "PWD": "/var/www/finance", "SHELL": "/bin/bash", "IFS": IFS,
    "APP_ENV": "production", "DB_PATH": "data/finance.db",
}


class ShellTimeout(Exception):
    pass


def _anc_unescape(s):
    out = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c == "\\" and i + 1 < n:
            nxt = s[i + 1]
            if nxt == "x":
                m = re.match(r"[0-9a-fA-F]{1,2}", s[i + 2:])
                if m:
                    out.append(chr(int(m.group(0), 16)))
                    i += 2 + len(m.group(0))
                    continue
                out.append("x")
                i += 2
                continue
            if nxt == "0":
                m = re.match(r"[0-7]{1,3}", s[i + 2:])
                if m:
                    out.append(chr(int(m.group(0), 8)))
                    i += 2 + len(m.group(0))
                    continue
            mapping = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\",
                       "'": "'", '"': '"', "e": "\x1b", "a": "\a", "b": "\b",
                       "f": "\f", "v": "\v"}
            if nxt in mapping:
                out.append(mapping[nxt])
            else:
                out.append("\\" + nxt)
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def _find_matching(s, start, open_ch, close_ch):
    depth = 0
    i = start
    while i < len(s):
        if s[i] == open_ch:
            depth += 1
        elif s[i] == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _expand_var(s, i):
    n = len(s)
    if i + 1 >= n:
        return None, i
    j = i + 1
    if s[j] == "{":
        k = s.find("}", j)
        if k < 0:
            return None, i
        name = s[j + 1:k]
        if name == "IFS":
            return IFS, k + 1
        return ENV.get(name, ""), k + 1
    if s[j] == "(":
        k = _find_matching(s, j, "(", ")")
        if k < 0:
            return None, i
        inner = s[j + 1:k]
        return run(inner)[0].rstrip("\n"), k + 1
    m = re.match(r"[A-Za-z_][A-Za-z0-9_]*", s[j:])
    if not m:
        return None, i
    name = m.group(0)
    if name == "IFS":
        return IFS, j + len(name)
    return ENV.get(name, ""), j + len(name)


def tokenize(s):
    toks = []
    cur = None
    i = 0
    n = len(s)

    def add(text, quoted):
        nonlocal cur
        if cur is None:
            cur = []
        cur.append((text, quoted))

    def flush():
        nonlocal cur
        if cur is not None:
            toks.append({"t": "word", "pieces": cur})
            cur = None

    while i < n:
        c = s[i]
        if c in " \t\n":
            flush()
            i += 1
            continue
        if c == "|":
            flush()
            toks.append({"t": "op", "v": "|"})
            i += 1
            continue
        if c == ";":
            flush()
            toks.append({"t": "op", "v": ";"})
            i += 1
            continue
        if c == "&":
            flush()
            if i + 1 < n and s[i + 1] == "&":
                toks.append({"t": "op", "v": "&&"})
                i += 2
            else:
                toks.append({"t": "op", "v": "&"})
                i += 1
            continue
        if c == "'":
            j = s.find("'", i + 1)
            if j < 0:
                j = n
            add(s[i + 1:j], True)
            i = j + 1
            continue
        if c == "$" and i + 1 < n and s[i + 1] == "'":
            j = s.find("'", i + 2)
            if j < 0:
                j = n
            add(_anc_unescape(s[i + 2:j]), True)
            i = j + 1
            continue
        if c == '"':
            j = i + 1
            buf = []
            while j < n and s[j] != '"':
                if s[j] == "\\" and j + 1 < n and s[j + 1] in '"\\$`':
                    buf.append(s[j + 1])
                    j += 2
                    continue
                if s[j] == "$":
                    val, j2 = _expand_var(s, j)
                    if val is not None:
                        buf.append(val)
                        j = j2
                        continue
                buf.append(s[j])
                j += 1
            add("".join(buf), True)
            i = j + 1
            continue
        if c == "\\":
            if i + 1 < n:
                add(s[i + 1], True)
                i += 2
            else:
                i += 1
            continue
        if c == "$":
            val, j2 = _expand_var(s, i)
            if val is not None:
                add(val, False)
                i = j2
                continue
            add("$", False)
            i += 1
            continue
        if c == "`":
            j = s.find("`", i + 1)
            if j < 0:
                j = n
            add(run(s[i + 1:j])[0].rstrip("\n"), True)
            i = j + 1
            continue
        add(c, False)
        i += 1
    flush()
    return toks


def expand_pieces(pieces):
    fields = []
    cur = ""
    started = False
    for text, quoted in pieces:
        if quoted:
            cur += text
            started = True
        else:
            for ch in text:
                if ch in IFS:
                    if started:
                        fields.append(cur)
                        cur = ""
                        started = False
                else:
                    cur += ch
                    started = True
    if started:
        fields.append(cur)
    return fields


def _glob(pattern):
    if "*" not in pattern and "?" not in pattern:
        return [pattern]
    cands = list(VFS_FILES.keys()) + list(VFS_DIRS) + sorted(EXEC_PATHS)
    rx = ""
    for ch in pattern:
        if ch == "*":
            rx += "[^/]*"
        elif ch == "?":
            rx += "[^/]"
        else:
            rx += re.escape(ch)
    try:
        cre = re.compile("^" + rx + "$")
    except re.error:
        return [pattern]
    hits = sorted(p for p in cands if cre.match(p))
    return hits or [pattern]


def _echo(args, stdin):
    newline = True
    interpret = False
    while args and args[0] in ("-e", "-n", "-en", "-ne", "-E"):
        if "e" in args[0]:
            interpret = True
        if "n" in args[0]:
            newline = False
        args = args[1:]
    text = " ".join(args)
    if interpret:
        text = _anc_unescape(text)
    return text + ("\n" if newline else "")


def _cat(files, stdin):
    if not files:
        return stdin
    out = []
    for f in files:
        f = _resolve(f)
        if f in VFS_FILES:
            out.append(VFS_FILES[f])
        else:
            return f"cat: {f}: No such file or directory\n"
    return "".join(out)


def _resolve(path):
    if not path.startswith("/"):
        base = ENV["PWD"].rstrip("/")
        path = base + "/" + path
    parts = []
    for seg in path.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if parts:
                parts.pop()
        else:
            parts.append(seg)
    return "/" + "/".join(parts)


def _ls(args):
    dirs = [a for a in args if not a.startswith("-")]
    target = _resolve(dirs[0]) if dirs else ENV["PWD"]
    if target in VFS_DIRS:
        entries = sorted({p[len(target.rstrip('/')) + 1:].split("/")[0]
                          for p in list(VFS_FILES) + list(VFS_DIRS)
                          if p != target and p.startswith(target.rstrip("/") + "/")})
        return "  ".join(entries) + "\n" if entries else ""
    if target in VFS_FILES:
        return target + "\n"
    return f"ls: cannot access '{target}': No such file or directory\n"


def _find(args):
    root = _resolve(args[0]) if args and not args[0].startswith("-") else "/"
    name = None
    if "-name" in args:
        i = args.index("-name")
        if i + 1 < len(args):
            name = args[i + 1]
    hits = []
    for p in list(VFS_FILES) + list(VFS_DIRS):
        if not p.startswith(root.rstrip("/") + "/") and p != root:
            continue
        if name and not fnmatch.fnmatch(p.rsplit("/", 1)[-1], name):
            continue
        hits.append(p)
    return "\n".join(sorted(hits)) + ("\n" if hits else "")


def _grep(args):
    pat = args[0] if args else ""
    files = [a for a in args[1:] if not a.startswith("-")]
    try:
        rx = re.compile(pat)
    except re.error:
        rx = re.compile(re.escape(pat))
    text = _cat(files, _STDIN[0]) if files else _STDIN[0]
    return "".join(l + "\n" for l in text.splitlines() if rx.search(l))


_STDIN = [""]


def _run_command(argv, stdin):
    _STDIN[0] = stdin
    name = argv[0]
    args = argv[1:]
    base = name.rsplit("/", 1)[-1]

    if name.startswith("/") or "/" in name:
        if name not in EXEC_PATHS and name not in VFS_FILES:
            return f"bash: {name}: No such file or directory\n"
        base = name.rsplit("/", 1)[-1]

    if base in ("sh", "bash"):
        if "-c" in args:
            idx = args.index("-c")
            return run(" ".join(args[idx + 1:]))[0]
        return run(stdin)[0]
    if base == "echo":
        return _echo(args, stdin)
    if base == "cat":
        return _cat(args, stdin)
    if base == "ls":
        return _ls(args)
    if base == "id":
        return "uid=33(www-data) gid=33(www-data) groups=33(www-data)\n"
    if base == "whoami":
        return "www-data\n"
    if base == "pwd":
        return ENV["PWD"] + "\n"
    if base == "uname":
        return "Linux finance-web-01 5.15.0-91-generic #101-Ubuntu SMP x86_64 GNU/Linux\n"
    if base == "env":
        return "".join(f"{k}={v}\n" for k, v in ENV.items())
    if base == "hostname":
        return "finance-web-01\n"
    if base in ("head", "tail"):
        n = 10
        if "-n" in args:
            i = args.index("-n")
            if i + 1 < len(args):
                try:
                    n = int(args[i + 1])
                except ValueError:
                    pass
        files = [a for a in args if not a.startswith("-") and a != str(n)]
        text = _cat(files, stdin) if files else stdin
        lines = text.splitlines()
        sel = lines[:n] if base == "head" else lines[-n:]
        return "\n".join(sel) + ("\n" if sel else "")
    if base == "rev":
        return "\n".join(l[::-1] for l in stdin.splitlines()) + "\n"
    if base == "ps":
        return ("  PID TTY      TIME CMD\n    1 ?        00:00:02 systemd\n"
                "  742 ?        00:00:11 python3 app.py\n  751 ?        00:00:00 bash\n")
    if base in ("curl", "wget"):
        url = args[-1] if args else ""
        return f'{{"status":"ok","internal":"{url}","note":"simulated egress"}}\n'
    if base == "find":
        return _find(args)
    if base == "grep":
        return _grep(args)
    if base == "date":
        return "Sat Nov 21 09:41:07 UTC 2026\n"
    if base == "ping":
        host = args[-1] if args else ""
        if not host or host.startswith("-"):
            return "ping: usage error: Destination address required\n"
        return (f"PING {host} ({host}) 56(84) bytes of data.\n"
                f"64 bytes from {host}: icmp_seq=1 ttl=57 time=12.4 ms\n"
                f"64 bytes from {host}: icmp_seq=2 ttl=57 time=11.9 ms\n\n"
                f"--- {host} ping statistics ---\n2 packets transmitted, 2 received, 0% packet loss, "
                "time 1002ms\nrtt min/avg/max/mdev = 11.912/12.161/12.410/0.249 ms\n")
    if base == "sleep":
        return ""
    return f"{base}: command not found\n"


def run(line, _depth=0):
    if _depth > 8:
        return ("bash: maximum nesting depth exceeded\n", 1)
    toks = tokenize(line)
    out = []
    i = 0
    code = 0
    while i < len(toks):
        if toks[i]["t"] == "op":
            if toks[i]["v"] in (";", "&"):
                i += 1
                continue
        pipeline = []
        words = []
        while i < len(toks) and not (toks[i]["t"] == "op" and toks[i]["v"] in (";", "&&")):
            t = toks[i]
            if t["t"] == "op" and t["v"] == "|":
                pipeline.append(words)
                words = []
                i += 1
                continue
            if t["t"] == "op" and t["v"] in ("&",):
                i += 1
                continue
            if t["t"] == "word":
                fields = expand_pieces(t["pieces"])
                expanded = []
                for f in fields:
                    expanded.extend(_glob(f))
                words.extend(expanded)
            i += 1
        pipeline.append(words)

        stdin = ""
        for cmd in pipeline:
            if not cmd:
                continue
            stdin = _run_command(cmd, stdin)
            code = 0
        if stdin:
            out.append(stdin)
    return ("".join(out), code)


def read_file(path):
    p = _resolve(path)
    if p in VFS_FILES:
        return VFS_FILES[p]
    if p in VFS_DIRS:
        return "".join(sorted(_ls([p]).split()))
    raise FileNotFoundError(p)


def listing():
    return sorted(VFS_FILES)
