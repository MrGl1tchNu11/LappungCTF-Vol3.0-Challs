import ipaddress
import re
import socket

from . import evidence, shell

INTERNAL_SERVICES = {
    ("169.254.169.254", 80): ("AWS IMDSv1", """{
  "Code": "Success",
  "AccountId": "4182-9931-7742",
  "InstanceId": "i-0af31c22d9e1b7c44",
  "AvailabilityZone": "ap-southeast-1b",
  "RoleArn": "arn:aws:iam::418299317742:role/finance-prod-app",
  "AccessKeyId": "%s",
  "SecretAccessKey": "%s",
  "Token": "%s",
  "Expiration": "2026-11-21T15:41:00Z"
}""" % (evidence.EV["P05_imds_access_key_id"],
        evidence.EV["P05_imds_secret_access_key"],
        evidence.EV["P05_imds_token"])),
    ("127.0.0.1", 8080): ("Internal Admin (nginx)", """<html><head><title>LappungBank Internal</title></head>
<body><h1>Internal Admin Console</h1>
<p>Build 2026.11.3 &mdash; restricted network only</p>
<ul>
  <li><a href="/admin/users?all=1">User management</a></li>
  <li><a href="/debug">Debug console</a></li>
  <li><a href="/internal/keys">API keys</a></li>
</ul></body></html>"""),
    ("127.0.0.1", 22): ("SSH-2.0-OpenSSH_8.9p1", "SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.6\r\n"),
    ("10.0.4.11", 3306): ("MySQL 5.7.44", "J\x00\x00\x00\x0a5.7.44-log\x00\x0b\x00\x00\x00mysql_native_password"),
    ("10.0.4.12", 9090): ("Prometheus", """# HELP finance_transfers_total Total transfers
finance_transfers_total{status="ok"} 184223
finance_transfers_total{status="fail"} 91
# HELP finance_jwt_secret configured JWT secret
finance_jwt_secret "%s"
finance_db_dsn "mysql://finance:Pr0d%%40Pass@10.0.4.11:3306/finance"
""" % shell.JWT_SECRET),
    ("10.0.4.12", 6379): ("Redis 6.2.14", "-NOAUTH Authentication required.\r\n"),
    ("10.0.4.12", 9091): ("Node exporter", "finance_cpu_usage 0.42\nfinance_mem_usage 0.71\n"),
}


def normalize_host(host):
    h = (host or "").strip().lower().strip("[]")
    if not h:
        return h
    h = h.rsplit("@", 1)[-1]
    h = h.rstrip(".")
    m = re.match(r"^(?:\d{1,3}\.){3}\d{1,3}\.nip\.io$", h) or re.match(r"^ip-(.+)\.nip\.io$", h)
    if h.endswith(".nip.io"):
        left = h[: -len(".nip.io")]
        left = left.replace("ip-", "").replace("-", ".")
        if left:
            h = left
    if h in ("localhost", "localtest.me", "vcap.me", "127.0.0.1.nip.io"):
        return "127.0.0.1"
    if h.startswith("::ffff:") or h.startswith("::"):
        try:
            return str(ipaddress.IPv6Address(h).ipv4_mapped or ipaddress.IPv6Address(h))
        except Exception:
            return h
    if re.fullmatch(r"\d+", h):
        try:
            n = int(h)
            if n <= 0xFFFFFFFF:
                return str(ipaddress.IPv4Address(n))
        except Exception:
            return h
    if h.startswith("0x") or re.fullmatch(r"(0x[0-9a-f]+\.){3}0x[0-9a-f]+", h):
        try:
            parts = h.split(".")
            if len(parts) == 1:
                return str(ipaddress.IPv4Address(int(parts[0], 16)))
            octets = [int(p, 16) for p in parts]
            return ".".join(str(o) for o in octets)
        except Exception:
            return h
    if re.fullmatch(r"(0[0-7]*\.){3}0[0-7]*", h):
        try:
            return ".".join(str(int(p, 8)) for p in h.split("."))
        except Exception:
            return h
    m = re.fullmatch(r"(\d{1,3})\.(\d{1,3})", h)
    if m:
        return f"{m.group(1)}.0.0.{m.group(2)}"
    return h


def parse(url):
    m = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*)://([^/?#]*)(.*)$", url or "")
    if not m:
        return None
    scheme = m.group(1).lower()
    authority = m.group(2)
    rest = m.group(3) or "/"
    port = 80
    host = authority
    if "@" in authority:
        host = authority.rsplit("@", 1)[-1]
    if host.startswith("["):
        idx = host.find("]")
        hostname = host[1:idx]
        portpart = host[idx + 1:]
        host = hostname
        if portpart.startswith(":"):
            port = int(portpart[1:] or 80)
    elif ":" in host:
        host, p = host.rsplit(":", 1)
        try:
            port = int(p or 80)
        except ValueError:
            port = 80
    if scheme == "https":
        port = 443
    return {"scheme": scheme, "host": host, "port": port, "path": rest or "/",
            "authority": authority, "url": url}


def fetch(url):
    p = parse(url)
    if not p:
        return {"status": 400, "body": "invalid URL", "resolved": None,
                "note": "URL must be absolute (scheme://host/path)"}
    scheme = p["scheme"]
    host = normalize_host(p["host"])

    if scheme == "file":
        path = p["path"]
        if p["host"] and p["host"] not in ("localhost", ""):
            path = "/" + p["host"] + path
        try:
            target = url[len("file://"):].lstrip("/")
            target = "/" + target
            body = shell.read_file(target)
            return {"status": 200, "body": body, "resolved": target,
                    "note": "local file read via file://"}
        except FileNotFoundError:
            return {"status": 404, "body": f"file not found: {path}", "resolved": host, "note": ""}
        except Exception as e:
            return {"status": 500, "body": str(e), "resolved": host, "note": ""}

    if scheme == "gopher":
        raw = url.split("gopher://", 1)[1]
        cmd = raw.split("_", 1)[-1].replace("%0d%0a", "\n").replace("%0D%0A", "\n")
        return {"status": 200, "body": f"+OK simulating redis command: {cmd[:200]}\n"
                                        "(gopher allows crafting arbitrary TCP payloads)",
                "resolved": host, "note": "gopher:// speaks raw TCP"}

    key = (host, p["port"])
    if key in INTERNAL_SERVICES:
        name, body = INTERNAL_SERVICES[key]
        return {"status": 200, "body": body, "resolved": f"{host}:{p['port']}",
                "note": f"reached internal service: {name}"}

    try:
        ip = ipaddress.ip_address(host)
        if ip.is_loopback:
            if p["port"] == 8080:
                return {"status": 200, "body": INTERNAL_SERVICES[("127.0.0.1", 8080)][1],
                        "resolved": f"{host}:{p['port']}", "note": "loopback admin console"}
            return {"status": 200, "body": f"<html><body>LappungBank service on :{p['port']}<br>"
                                           "Server: LappungBank/1.0<br>Debug: on</body></html>",
                    "resolved": f"{host}:{p['port']}", "note": "loopback (alternate encoding)"}
        if ip.is_link_local:
            return {"status": 200, "body": INTERNAL_SERVICES[("169.254.169.254", 80)][1],
                    "resolved": host, "note": "cloud metadata service"}
        if ip.is_private:
            return {"status": 200, "body": f"internal host {host} responded 200 (no auth required)",
                    "resolved": host, "note": "private range"}
    except Exception:
        pass

    return {"status": 200, "body": f"<html><head><title>{host}</title></head><body>"
                                   f"<h2>Simulated response from {host}</h2>"
                                   f"<p>Requested path: {p['path']}</p>"
                                   "<p>No real network egress in this lab.</p></body></html>",
            "resolved": host, "note": "external (simulated)"}


def internal_hint():
    return sorted(f"{h}:{pt}" for h, pt in INTERNAL_SERVICES)
