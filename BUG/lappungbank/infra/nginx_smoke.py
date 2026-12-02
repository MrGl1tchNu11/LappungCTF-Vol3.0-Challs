#!/usr/bin/env python3
import base64
import http.client
import os
import sys

HOST = os.environ.get("LAPP_NGINX_HOST", "127.0.0.1")
PORT = int(os.environ.get("LAPP_NGINX_PORT", "80"))
ADMIN = "lbsid=" + base64.b64encode(b"1:admin:admin:0").decode()
R = []


def req(method, path, host_hdr, extra=None):
    c = http.client.HTTPConnection(HOST, PORT, timeout=10)
    h = {"Host": host_hdr}
    h.update(extra or {})
    c.request(method, path, headers=h)
    r = c.getresponse()
    return r.status, r.read().decode("utf-8", "replace"), (r.getheader("Server") or "")


def ck(name, ok, detail=""):
    R.append(("PASS" if ok else "FAIL", name, detail))


for h in ("www", "ib", "api", "partner", "staff"):
    s, _, _ = req("GET", "/", f"{h}.lappungbank.my.id")
    ck(f"vhost {h} reachable", s < 500, f"{s}")

for p in ("/admin", "/debug", "/api/v1/me"):
    s, _, _ = req("GET", p, "ib.lappungbank.my.id")
    ck(f"ib 404 untuk {p}", s == 404, f"{s}")

s, _, _ = req("GET", "/admin", "staff.lappungbank.my.id", {"Cookie": ADMIN})
ck("staff serve /admin", s != 404, f"{s}")

s, b, _ = req("GET", "/home", "ib.lappungbank.my.id",
              {"Cookie": ADMIN, "X-Original-URL": "/admin"})
ck("C069 X-Original-URL lolos nginx", "admin" in b.lower() or s in (200, 302), f"{s}")

s, _, srv = req("GET", "/", "www.lappungbank.my.id")
ck("M018 banner app bocor", "LappungBank" in srv, srv)

fails = [r for r in R if r[0] == "FAIL"]
for st, n, d in R:
    print(f"[{st}] {n}  {d}")
print(f"\n{len(R) - len(fails)}/{len(R)} passed")
sys.exit(1 if fails else 0)
