import base64
import builtins
import os
import pickle
import re
import subprocess
import sys

from . import evidence, shell

REAL_EXEC = False


def run_cmd(cmd):
    if REAL_EXEC:
        try:
            p = subprocess.run(cmd, shell=True, capture_output=True, timeout=20)
            out = (p.stdout or b"").decode("utf-8", "replace")
            err = (p.stderr or b"").decode("utf-8", "replace")
            return out + (("\n[stderr]\n" + err) if err.strip() else "")
        except Exception as e:
            return f"[exec error] {e}"
    return shell.run(cmd)[0]


def read_file(path):
    if REAL_EXEC:
        try:
            with open(path, "rb") as fh:
                return fh.read().decode("utf-8", "replace")
        except Exception as e:
            return f"[error] {e}"
    content = shell.VFS_FILES.get(path)
    if content is None:
        norm = "/" + path.lstrip("./")
        content = shell.VFS_FILES.get(norm)
    return content if content is not None else f"[no such file: {path}]"


class OsShim:

    environ = {"PATH": "/usr/local/bin:/usr/bin:/bin", "USER": "www-data",
               "APP_ENV": "production", "DB_HOST": "10.0.4.11"}

    def popen(self, cmd, *a, **kw):
        return _Out(run_cmd(cmd))

    def system(self, cmd):
        print(run_cmd(cmd))
        return 0

    def listdir(self, path="."):
        return [p.rsplit("/", 1)[-1] for p in shell.VFS_FILES if p.startswith("/" + path.strip("/"))]

    def getenv(self, k, d=None):
        return self.environ.get(k, d)


class _Out:
    def __init__(self, s):
        self._s = s

    def read(self):
        return self._s

    def close(self):
        return None


class Lazy:

    __globals__ = {"os": OsShim(), "subprocess": OsShim(), "open": read_file,
                   "config": {"SECRET_KEY": "s3cr3t-prod-key-do-not-share",
                              "INTERNAL_SIGNING_KEY": evidence.EV["P04_internal_signing_key"]}}


SAFE_BUILTINS = {n: getattr(builtins, n) for n in
                 ("len", "str", "int", "float", "bool", "list", "dict", "tuple", "set",
                  "repr", "print", "range", "abs", "min", "max", "sum", "sorted",
                  "round", "enumerate", "zip", "map", "filter", "getattr", "hasattr")
                 if hasattr(builtins, n)}


def render_template(tpl, extra=None):
    ctx = {"os": OsShim(), "subprocess": OsShim(), "lipsum": Lazy(), "eval": eval,
           "user": {"name": "Sari Dewi", "email": "sari@lappungbank.my.id"},
           "app": {"name": "LappungBank", "env": "production"},
           "config": Lazy.__globals__["config"],
           "__builtins__": SAFE_BUILTINS}
    ctx.update(extra or {})

    def sub(m):
        try:
            return str(eval(m.group(1), ctx))
        except Exception as e:
            return f"[template error: {e}]"

    return re.sub(r"\{\{(.+?)\}\}", sub, tpl)


ENTITY_RE = re.compile(r'<!ENTITY\s+(\w+)\s+SYSTEM\s+"([^"]+)"\s*>', re.I)


def parse_ofx(data):
    if isinstance(data, bytes):
        data = data.decode("utf-8", "replace")
    entities = dict(ENTITY_RE.findall(data))
    resolved = {}
    for name, path in entities.items():
        content = read_file(path)
        resolved[name] = content
        data = data.replace("&%s;" % name, content)
    stmts = re.findall(r"<STMTTRN>(.*?)</STMTTRN>", data, re.S | re.I)
    rows = []
    for s in stmts:
        def f(tag):
            m = re.search(r"<%s>([^<]*)</%s>" % (tag, tag), s, re.I)
            return m.group(1).strip() if m else ""
        rows.append({"date": f("DTPOSTED"), "amount": f("TRNAMT"),
                     "memo": f("MEMO"), "name": f("NAME")})
    return {"entities": resolved, "transactions": rows, "raw": data[:2000]}


class _Fake:
    def __init__(self, *a, **kw):
        self.args = a

    def __call__(self, *a, **kw):
        return self

    def read(self):
        return b""

    def __str__(self):
        return "gadget"


class SimulatedUnpickler(pickle.Unpickler):
    SAFE = {("builtins", n) for n in ("str", "int", "float", "bool", "dict", "list",
                                      "tuple", "set", "bytes", "object")}

    def find_class(self, module, name):
        if (module, name) in self.SAFE:
            return super().find_class(module, name)
        if module in ("os", "subprocess", "posix", "nt", "sys", "builtins", "__builtin__",
                      "commands", "pty"):
            return _Fake
        raise pickle.UnpicklingError(f"blocked global {module}.{name}")


def load_pickle(b64_payload):
    raw = base64.b64decode(b64_payload)
    if REAL_EXEC:
        return pickle.loads(raw)
    return SimulatedUnpickler(__import__("io").BytesIO(raw)).load()
