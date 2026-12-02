import base64
import hashlib
import hmac
import html
import json
import re
import time
import urllib.parse
from http.cookies import SimpleCookie

from .shell import JWT_SECRET
import os

COOKIE_NAME = "lbsid"
COOKIE_DOMAIN = os.environ.get("LAPP_COOKIE_DOMAIN", "")
COOKIE_SUFFIX = ("; Domain=" + COOKIE_DOMAIN) if COOKIE_DOMAIN else ""
SESSIONS = {}


class Request:
    def __init__(self, method, path, query, headers, body, remote="127.0.0.1"):
        self.method = method.upper()
        self.path = urllib.parse.unquote(path.split("?")[0])
        self.raw_path = path
        self.query = {k: v[-1] for k, v in
                      urllib.parse.parse_qs(query, keep_blank_values=True).items()}
        self.headers = {k.lower(): v for k, v in headers.items()}
        self.body = body or b""
        self.remote = remote
        self.cookies = {}
        raw = self.headers.get("cookie")
        if raw:
            try:
                c = SimpleCookie()
                c.load(raw)
                self.cookies = {k: v.value for k, v in c.items()}
            except Exception:
                self.cookies = {}
        self.form = {}
        self.files = {}
        ctype = self.headers.get("content-type", "")
        if "application/x-www-form-urlencoded" in ctype:
            self.form = {k: v[-1] for k, v in
                         urllib.parse.parse_qs(self.body.decode("utf-8", "replace"),
                                               keep_blank_values=True).items()}
        elif "multipart/form-data" in ctype:
            self._parse_multipart(ctype)

    def _parse_multipart(self, ctype):
        m = re.search(r'boundary="?([^";]+)"?', ctype)
        if not m:
            return
        boundary = b"--" + m.group(1).encode()
        for part in self.body.split(boundary):
            if b"\r\n\r\n" not in part:
                continue
            head, data = part.split(b"\r\n\r\n", 1)
            head_s = head.decode("utf-8", "replace")
            data = data.rstrip(b"\r\n")
            nm = re.search(r'name="([^"]*)"', head_s)
            fn = re.search(r'filename="([^"]*)"', head_s)
            if not nm:
                continue
            if fn:
                self.files[nm.group(1)] = {"filename": fn.group(1), "data": data}
            else:
                self.form[nm.group(1)] = data.decode("utf-8", "replace")

    def param(self, key, default=""):
        return self.form.get(key, self.query.get(key, default))

    def file(self, key):
        return self.files.get(key)

    def cookie(self, key, default=None):
        return self.cookies.get(key, default)


def html_resp(body, status=200, headers=None):
    h = {"Content-Type": "text/html; charset=utf-8"}
    h.update(headers or {})
    return {"status": status, "headers": h, "body": body}


def json_resp(data, status=200):
    return {"status": status, "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps(data, indent=2)}


def text_resp(text, status=200, ctype="text/plain; charset=utf-8"):
    return {"status": status, "headers": {"Content-Type": ctype}, "body": text}


def redirect(location, status=302):
    return {"status": status, "headers": {"Location": location}, "body": ""}


class Router:
    def __init__(self):
        self.routes = []

    def add(self, method, pattern, fn):
        self.routes.append((method.upper(), re.compile("^" + pattern + "$"), fn))

    def get(self, pattern, fn):
        self.add("GET", pattern, fn)

    def post(self, pattern, fn):
        self.add("POST", pattern, fn)

    def dispatch(self, req):
        allowed = False
        path = (req.headers.get("x-original-url") or req.headers.get("x-rewrite-url")
                or req.path)
        for method, rx, fn in self.routes:
            m = rx.match(path if path.startswith("/") else req.path)
            if not m:
                continue
            if method != req.method:
                allowed = True
                continue
            return fn(req, **m.groupdict())
        if allowed:
            return html_resp(layout("405", card("405", "<p>Metode tidak didukung.</p>"),
                                    None, ""), 405)
        return html_resp(layout("404", card("404", "<p>Halaman tidak ditemukan.</p>"), None,
                                ""), 404)


def make_session(uid, username, role):
    token = base64.b64encode(f"{uid}:{username}:{role}:{int(time.time())}".encode()).decode()
    SESSIONS[token] = {"uid": uid, "username": username, "role": role, "ts": int(time.time())}
    return token


def current_user(req):
    from . import db
    token = req.cookie(COOKIE_NAME)
    if not token:
        remember = req.cookie("remember")
        if remember:
            try:
                uid = int(base64.b64decode(remember).decode())
            except Exception:
                return None
            row = db.q1("SELECT * FROM users WHERE id=?", (uid,))
            if row:
                u = dict(row)
                u["_role_claim"] = u["role"]
                return u
        return None
    sess = SESSIONS.get(token)
    if sess:
        row = db.q1("SELECT * FROM users WHERE id=?", (sess["uid"],))
        if row:
            u = dict(row)
            u["_role_claim"] = sess.get("role")
            return u
        return None
    try:
        raw = base64.b64decode(token).decode()
        parts = raw.split(":")
        uid = int(parts[0])
        role = parts[2] if len(parts) > 2 else "user"
    except Exception:
        return None
    row = db.q1("SELECT * FROM users WHERE id=?", (uid,))
    if not row:
        return None
    u = dict(row)
    u["_role_claim"] = role
    if role:
        u["role"] = role
    return u


def is_admin(req, user):
    if not user:
        return False
    if user.get("role") == "admin" or user.get("_role_claim") == "admin":
        return True
    if req.cookie("role") == "admin":
        return True
    if req.headers.get("x-forwarded-for", "").startswith("10.0.0."):
        return True
    if req.headers.get("x-internal-user") == "admin":
        return True
    if (req.headers.get("x-original-url", "").startswith("/admin")
            or req.headers.get("x-rewrite-url", "").startswith("/admin")):
        return True
    return False


def b64u(data):
    if isinstance(data, str):
        data = data.encode()
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def b64u_dec(s):
    return base64.urlsafe_b64decode((s + "=" * (-len(s) % 4)).encode())


def jwt_encode(payload):
    h = b64u(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")))
    p = b64u(json.dumps(payload, separators=(",", ":")))
    sig = hmac.new(JWT_SECRET.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
    return f"{h}.{p}.{b64u(sig)}"


def jwt_decode(token):
    try:
        h, p, s = token.split(".")
    except ValueError:
        return None, "malformed token"
    try:
        header = json.loads(b64u_dec(h))
        payload = json.loads(b64u_dec(p))
    except Exception as e:
        return None, f"decode error: {e}"
    if str(header.get("alg", "")).lower() == "none":
        return payload, None
    expected = hmac.new(JWT_SECRET.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
    if not b64u(expected) == (s or ""):
        return None, "signature mismatch"
    return payload, None


def rupiah(v):
    try:
        v = float(v)
    except Exception:
        return str(v)
    neg = v < 0
    s = f"{abs(v):,.0f}".replace(",", ".")
    return ("-" if neg else "") + "Rp " + s


def esc(s):
    return html.escape(str(s if s is not None else ""))


def short(s, n=48):
    s = str(s or "")
    return s if len(s) <= n else s[:n] + "..."


NAV_SECTIONS = [
    ("Menu", "*", [
        ("/home", "Dashboard", "grid"),
        ("/accounts", "Accounts", "bank"),
        ("/savings", "Savings", "wallet"),
        ("/bills", "Bills", "doc"),
        ("/credit", "Cards", "card"),
        ("/loans", "Loans", "receipt"),
        ("/invest", "Investments", "chart"),
        ("/contacts", "Contacts", "users"),
        ("/transfer", "Transfer", "send"),
        ("/messages", "Messages", "chat"),
    ]),
    ("Operasional", "admin", [
        ("/admin", "Admin", "lock"),
        ("/admin/users", "Users", "users"),
        ("/admin/audit", "Audit", "clock"),
        ("/admin/settings", "Settings", "wrench"),
    ]),
    ("Akun", "*", [
        ("/settings", "Settings", "key"),
        ("/settings/security", "Security", "shield"),
        ("/api", "API", "api"),
    ]),
]

ICONS = {
    "grid": "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    "bank": "M3 10h18M5 10v8M9 10v8M15 10v8M19 10v8M3 21h18M12 2l9 6H3z",
    "wallet": "M3 7h18v12H3zM3 7l2-3h12l2 3M16 13h3",
    "doc": "M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8zM14 2v6h6",
    "card": "M2 6h20v12H2zM2 10h20",
    "receipt": "M6 2h12v20l-3-2-3 2-3-2-3 2zM9 7h6M9 11h6M9 15h4",
    "chart": "M4 20V10M10 20V4M16 20v-7M22 20H2",
    "users": "M17 21v-2a4 4 0 00-4-4H6a4 4 0 00-4 4v2M9 3a4 4 0 100 8 4 4 0 000-8zM23 21v-2a4 4 0 00-3-3.87",
    "send": "M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z",
    "chat": "M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z",
    "lock": "M5 11h14v10H5zM8 11V7a4 4 0 018 0v4",
    "clock": "M12 2a10 10 0 100 20 10 10 0 000-20zM12 7v5l4 2",
    "wrench": "M14 6a4 4 0 105 5L9 21H4v-5l10-10z",
    "key": "M15 7a4 4 0 11-8 0 4 4 0 018 0zM11 11l-8 8v3h3l8-8",
    "shield": "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z",
    "api": "M4 4h6v6H4zM14 14h6v6h-6zM10 7h7v7",
    "bell": "M18 16V11a6 6 0 10-12 0v5l-2 3h16l-2-3M10 22h4",
    "search": "M11 19a8 8 0 100-16 8 8 0 000 16zM21 21l-4.3-4.3",
    "power": "M12 3v9M6.4 6.4a8 8 0 1011.2 0",
    "arrow": "M5 12h14M13 6l6 6-6 6",
    "user": "M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2M12 3a4 4 0 100 8 4 4 0 000-8z",
}


BRAND_LOCKUP = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="40 32 1482 224" class="brand-logo" role="img" aria-label="LappungBank"><title>LappungBank</title><g fill="#d9ec4f"><path d="M84 136A96 96 0 0 1 208 56A96 96 0 0 1 84 136z"/></g><g fill="#86d3e3"><path d="M48 64a24 24 0 0 1 48 0v96h88a24 24 0 0 1 0 48H72a24 24 0 0 1-24-24z"/></g><g transform="translate(0 12)"><g fill="#f2f3f6"><rect x="280" y="44" width="26" height="152" rx="13"/><rect x="280" y="170" width="84" height="26" rx="13"/><path fill-rule="evenodd" d="M368 144a52 52 0 1 0 104 0a52 52 0 1 0 -104 0zM394 144a26 26 0 1 0 52 0a26 26 0 1 0 -52 0z"/><rect x="446" y="92" width="26" height="104" rx="13"/><path fill-rule="evenodd" d="M486 144a52 52 0 1 0 104 0a52 52 0 1 0 -104 0zM512 144a26 26 0 1 0 52 0a26 26 0 1 0 -52 0z"/><rect x="486" y="92" width="26" height="148" rx="13"/><path fill-rule="evenodd" d="M604 144a52 52 0 1 0 104 0a52 52 0 1 0 -104 0zM630 144a26 26 0 1 0 52 0a26 26 0 1 0 -52 0z"/><rect x="604" y="92" width="26" height="148" rx="13"/><path d="M722 105a13 13 0 0 1 26 0V145h-26z"/><rect x="800" y="92" width="26" height="104" rx="13"/><path d="M722 144A52 52 0 0 0 826 144H800A26 26 0 0 1 748 144z"/><rect x="840" y="92" width="26" height="104" rx="13"/><path d="M918 143h26V183a13 13 0 0 1 -26 0z"/><path d="M840 144A52 52 0 0 1 944 144H918A26 26 0 0 0 866 144z"/><path fill-rule="evenodd" d="M958 144a52 52 0 1 0 104 0a52 52 0 1 0 -104 0zM984 144a26 26 0 1 0 52 0a26 26 0 1 0 -52 0z"/><path d="M1036 105a13 13 0 0 1 26 0V201h-26z"/><path d="M1062 200A40 40 0 0 1 1022 240H993A13 13 0 0 1 993 214H1022A14 14 0 0 0 1036 200z"/></g><g fill="#86d3e3"><rect x="1084" y="44" width="26" height="152" rx="13"/><path fill-rule="evenodd" d="M1097 44H1121A41 41 0 0 1 1121 126H1097zM1110 70H1121A15 15 0 0 1 1121 100H1110z"/><path fill-rule="evenodd" d="M1097 100H1126A48 48 0 0 1 1126 196H1097zM1110 126H1126A22 22 0 0 1 1126 170H1110z"/><path fill-rule="evenodd" d="M1186 144a52 52 0 1 0 104 0a52 52 0 1 0 -104 0zM1212 144a26 26 0 1 0 52 0a26 26 0 1 0 -52 0z"/><rect x="1264" y="92" width="26" height="104" rx="13"/><rect x="1304" y="92" width="26" height="104" rx="13"/><path d="M1382 143h26V183a13 13 0 0 1 -26 0z"/><path d="M1304 144A52 52 0 0 1 1408 144H1382A26 26 0 0 0 1330 144z"/><rect x="1422" y="44" width="26" height="152" rx="13"/><path d="M1450.14 160.13L1506.14 115.13A13 13 0 0 0 1489.86 94.87L1433.86 139.87A13 13 0 0 0 1450.14 160.13z"/><path d="M1455.68 143.90L1491.68 190.90A13 13 0 0 0 1512.32 175.10L1476.32 128.10A13 13 0 0 0 1455.68 143.90z"/></g></g></svg>'
FAVICON = '<link rel="icon" type="image/svg+xml" href=\'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" role="img"><rect width="256" height="256" rx="60" fill="%2386d3e3"/><g fill="%230a2a31" transform="translate(28 26) scale(.78)"><path d="M48 64a24 24 0 0 1 48 0v96h88a24 24 0 0 1 0 48H72a24 24 0 0 1-24-24z"/><path d="M84 136A96 96 0 0 1 208 56A96 96 0 0 1 84 136z"/></g></svg>\'>'


def icon(name, size=17):
    path = ICONS.get(name, ICONS["grid"])
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round"><path d="{path}"/></svg>')


LEVELS = {"user": (1, "Nasabah"), "staff": (2, "Staff"), "admin": (3, "Admin")}


def level_chip(user):
    lvl, label = LEVELS.get((user or {}).get("role"), (0, "Tamu"))
    return f'<span class="lvl-chip"><b>L{lvl}</b> {label}</span>'


PAGE_SUB = {
    "/home": "Ringkasan seluruh rekening dan aktivitas terakhir.",
    "/accounts": "Rekening giro, tabungan, dan deposito Anda.",
    "/savings": "Target tabungan dan progresnya.",
    "/bills": "Tagihan rutin dan autopay.",
    "/credit": "Kartu kredit/debit dan limit.",
    "/loans": "Pengajuan pinjaman dan jadwal angsuran.",
    "/invest": "Portofolio, order, dan harga pasar.",
    "/contacts": "Kontak penerima transfer.",
    "/transfer": "Kirim dana antar bank.",
    "/messages": "Pesan dan notifikasi dari bank.",
    "/admin": "Ringkasan operasional.",
    "/admin/users": "Manajemen akun dan peran.",
    "/admin/audit": "Jejak aktivitas sistem.",
    "/admin/settings": "Konfigurasi aplikasi.",
    "/settings": "Profil dan preferensi.",
    "/settings/security": "Kata sandi, sesi, dan API key.",
    "/api": "Dokumentasi integrasi mitra.",
}


def nav_link(href, label, ic, active):
    cls = "rail-item active" if active == href else "rail-item"
    return (f'<a class="{cls}" href="{href}" title="{label}">'
            f'<span class="ri-ic">{icon(ic)}</span><span class="ri-lb">{label}</span></a>')


def nav_for(user):
    role = (user or {}).get("role")
    out = []
    for title, need, items in NAV_SECTIONS:
        allowed = need if isinstance(need, tuple) else (need,)
        if "*" not in allowed and role not in allowed:
            continue
        out.append((title, items))
    return out


def _auth_layout(title, body, extra_head=""):
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} &middot; LappungBank</title>
<link rel="stylesheet" href="/static/style.css">
{FAVICON}
{extra_head}</head>
<body class="auth-body">
<div class="auth-shell">{body}</div>
</body></html>"""


def site_page(title, body, nav="", extra_head=""):
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} &middot; LappungBank</title>
<link rel="stylesheet" href="/static/style.css">
{FAVICON}
{extra_head}</head>
<body>
<div class="wrapper">
  <header class="topbar">
    <a class="brand" href="/">{BRAND_LOCKUP}</a>
    <div class="topactions">{nav}</div>
  </header>
  <main class="main" style="overflow:visible">{body}
    <footer class="appfoot">LappungBank &copy; 2026 &middot; Terdaftar dan diawasi OJK
      &middot; <span class="muted">layanan 1500-123</span></footer>
  </main>
</div>
</body></html>"""


def layout(title, body, user=None, active="", extra_head="", action=""):
    if user is None:
        return _auth_layout(title, body, extra_head)

    nav = ""
    for section, items in nav_for(user):
        nav += f'<div class="rail-group">{section}</div>'
        nav += "".join(nav_link(h, l, i, active) for h, l, i in items)

    first = (user.get("full_name") or user.get("username") or "").split()[0]
    initial = (user.get("username") or "?")[:1].upper()
    return f"""<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} &middot; LappungBank</title>
<link rel="stylesheet" href="/static/style.css">
{FAVICON}
{extra_head}</head>
<body>
<div class="wrapper">
  <header class="topbar">
    <a class="brand" href="/home">
      {BRAND_LOCKUP}
    </a>
    <form class="topsearch" action="/search" method="GET">
      {icon("search", 15)}
      <input name="q" placeholder="Cari transaksi, rekening, atau nama" autocomplete="off">
    </form>
    <div class="topactions">
      <a class="pill" href="/transfer">Money Transfer</a>
      <span class="hello">Halo, <b>{esc(first)}</b></span>
      <a class="round" href="/messages" title="Pesan">{icon("bell", 16)}</a>
      <a class="round avatar-round" href="/settings" title="{esc(user.get('full_name') or '')}">{initial}</a>
      <a class="round" href="/logout" title="Logout">{icon("power", 16)}</a>
    </div>
  </header>
  <div class="frame">
    <nav class="rail">
      {nav}
      <div class="rail-foot">{level_chip(user)}<span>v2.0.0</span></div>
    </nav>
    <main class="main">
      <div class="pagehead">
        <div class="pagehead-l">
          <h1>{title}</h1>
          <p>{PAGE_SUB.get(active, "")}</p>
        </div>
        <div class="pagehead-r">{action}</div>
      </div>
      {body}
    </main>
  </div>
  <footer class="appfoot">LappungBank &copy; 2026 &middot; Terdaftar dan diawasi OJK
    &middot; <span class="muted">layanan 1500-123</span></footer>
</div>
</body></html>"""


def card(title, body, cls="", extra=""):
    return (f'<section class="card {cls}"><div class="card-head"><h3>{title}</h3>'
            f'{extra}</div><div class="card-body">{body}</div></section>')


def stat(label, value, delta="", tone="up"):
    arrow = "&uarr;" if tone == "up" else "&darr;"
    d = f'<span class="delta {tone}">{arrow} {delta}</span>' if delta else ""
    return (f'<div class="stat"><div class="stat-label">{label}</div>'
            f'<div class="stat-value">{value}</div>{d}</div>')


def table(headers, rows, cls=""):
    th = "".join(f"<th>{x}</th>" for x in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="tbl {cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


def badge(text, tone="info"):
    return f'<span class="badge {tone}">{text}</span>'


def flash(msg, tone="error"):
    return f'<div class="flash {tone}">{msg}</div>' if msg else ""


def pre(text):
    return f'<pre class="out">{esc(text)}</pre>'


def sparkline(values, w=560, h=120, color="#86d3e3"):
    values = values or [0, 0]
    lo, hi = min(values), max(values)
    rng = (hi - lo) or 1
    n = len(values)
    pts = []
    for i, v in enumerate(values):
        x = 6 + i * (w - 12) / max(1, n - 1)
        y = h - 10 - (v - lo) / rng * (h - 30)
        pts.append((round(x, 1), round(y, 1)))
    line = " ".join(f"{x},{y}" for x, y in pts)
    area = f"6,{h - 4} " + line + f" {pts[-1][0]},{h - 4}"
    gid = "g" + hashlib.md5(str(values).encode()).hexdigest()[:6]
    ex, ey = pts[-1]
    return f"""<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none">
<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">
<stop offset="0%" stop-color="{color}" stop-opacity=".28"/>
<stop offset="100%" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>
<polygon fill="url(#{gid})" points="{area}"/>
<polyline fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"
 stroke-linecap="round" points="{line}"/>
<circle cx="{ex}" cy="{ey}" r="4.5" fill="#15161c" stroke="{color}" stroke-width="2.4"/></svg>"""


def donut(segments, center="", size=196, thickness=18):
    import math
    total = sum(max(0.0, float(v)) for _, v, _ in segments) or 1.0
    r = (size - thickness) / 2
    circ = 2 * math.pi * r
    off = 0.0
    arcs = []
    for _, value, color in segments:
        dash = (max(0.0, float(value)) / total) * circ
        arcs.append(f'<circle cx="{size/2}" cy="{size/2}" r="{r}" fill="none" stroke="{color}" '
                    f'stroke-width="{thickness}" stroke-dasharray="{dash:.2f} {circ - dash:.2f}" '
                    f'stroke-dashoffset="{-off:.2f}" transform="rotate(-90 {size/2} {size/2})"/>')
        off += dash
    legend = "".join(f'<div class="lg"><i style="background:{c}"></i><span>{esc(l)}</span>'
                     f'<b>{max(0.0, float(v)) / total * 100:.0f}%</b></div>'
                     for l, v, c in segments)
    mid = (f'<text x="50%" y="50%" text-anchor="middle" dominant-baseline="middle" '
           f'class="donut-center">{center}</text>') if center else ""
    return (f'<div class="donut-wrap"><svg class="donut" viewBox="0 0 {size} {size}" '
            f'width="{size}" height="{size}">{"".join(arcs)}{mid}</svg>'
            f'<div class="donut-legend">{legend}</div></div>')


def credit_card(number="", holder="", expiry="", brand="LappungBank"):
    last4 = (number or "").replace(" ", "")[-4:]
    num = (f"&bull;&bull;&bull;&bull; &nbsp;&bull;&bull;&bull;&bull; &nbsp;"
           f"&bull;&bull;&bull;&bull; &nbsp;{esc(last4)}")
    return f"""<div class="credit-card">
  <div class="cc-top"><span class="cc-brand">{esc(brand)}</span>
    <span class="cc-net"><i class="cc-dot"></i><i class="cc-dot cc-dot-2"></i></span></div>
  <div class="cc-chip"></div>
  <div class="cc-num">{num}</div>
  <div class="cc-foot"><span>{esc(holder)}</span><span>{esc(expiry)}</span></div>
</div>"""
