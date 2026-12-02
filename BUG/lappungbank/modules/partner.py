import os

from core import db, web
from core.web import esc, json_resp, site_page, html_resp, redirect
from modules import corp

SCOPES = {
    "accounts:read": "Melihat daftar rekening dan saldo Anda",
    "transfers:write": "Memulai transfer atas nama Anda",
    "profile:read": "Melihat profil dan kontak Anda",
}


def _rand(n=16):
    return os.urandom(n).hex()


def _client(cid):
    return db.q1("SELECT * FROM oauth_clients WHERE client_id=?", (cid,))


_PARTNER_NAV = ('<a href="/">Beranda</a><a href="/#produk-api">Produk API</a>'
                '<a href="/#mulai">Dokumentasi</a><a href="/developer/apps">Aplikasi Saya</a>')


def _page(title, body, req=None):
    if req and web.current_user(req):
        actions = '<a class="btn btn-a sm" href="/developer/apps">Aplikasi Saya</a>'
    else:
        actions = ('<a class="btn btn-g sm" href="https://ib.lappungbank.my.id/login">Masuk</a>'
                   '<a class="btn btn-a sm" href="/developer/apps">Mulai</a>')
    return html_resp(corp.light_page(title, body, nav=_PARTNER_NAV, actions=actions))


def handle_home(req):
    I = web.icon
    curl = (
        '<div class="codeblk"><span class="c"># 1) tukar code jadi access token</span><br>'
        '<span class="k">curl</span> -X POST <span class="s">https://api.lappungbank.my.id/v1/oauth/token</span> \\<br>'
        '&nbsp;&nbsp;-d <span class="s">"grant_type=authorization_code"</span> \\<br>'
        '&nbsp;&nbsp;-d <span class="s">"client_id=app-1a2b3c"</span> \\<br>'
        '&nbsp;&nbsp;-d <span class="s">"client_secret=••••"</span> \\<br>'
        '&nbsp;&nbsp;-d <span class="s">"code=AUTH_CODE"</span><br><br>'
        '<span class="c"># 2) panggil data nasabah</span><br>'
        '<span class="k">curl</span> <span class="s">https://api.lappungbank.my.id/v1/oauth/userinfo</span> \\<br>'
        '&nbsp;&nbsp;-H <span class="s">"Authorization: Bearer ACCESS_TOKEN"</span></div>')
    apis = [
        ("i-aqua", "bank", "Accounts API", "Daftar rekening, saldo, dan mutasi nasabah.",
         "GET /oauth/userinfo"),
        ("i-lime", "send", "Payments API", "Inisiasi transfer BI-FAST atas izin nasabah.",
         "scope transfers:write"),
        ("i-soft", "user", "Profile API", "Nama, email, dan kontak nasabah.",
         "scope profile:read"),
        ("i-aqua", "lock", "OAuth 2.0", "Authorization code flow dengan consent nasabah.",
         "/oauth/authorize"),
        ("i-lime", "api", "Sandbox", "Uji integrasi dengan data tiruan sebelum go-live.",
         "client: fintech-demo"),
        ("i-soft", "bell", "Webhooks", "Notifikasi status pembayaran real-time.",
         "segera hadir"),
    ]
    acards = "".join(
        f'<div class="prod"><div class="ic {c}">{I(ic)}</div><h3>{t}</h3><p>{d}</p>'
        f'<span class="endpoint">{ep}</span></div>' for c, ic, t, d, ep in apis)
    steps = [
        ("1", "Daftar aplikasi",
         "Buat aplikasi untuk mendapat <code>client_id</code> &amp; <code>client_secret</code>."),
        ("2", "Minta izin nasabah",
         "Arahkan nasabah ke <code>/oauth/authorize</code> untuk menyetujui scope."),
        ("3", "Panggil API",
         "Tukar <code>code</code> di <code>/oauth/token</code>, lalu akses <code>/oauth/userinfo</code>."),
    ]
    scards = "".join(
        f'<div class="step"><div class="no">{n}</div><h3>{t}</h3><p>{d}</p></div>'
        for n, t, d in steps)
    body = (
        '<div class="hero"><div class="wrap">'
        '<div class="hero-l"><div class="kick">Open Banking API</div>'
        '<h1 class="title">Bangun layanan keuangan di atas <span class="hl">LappungBank</span>.</h1>'
        '<p class="lead">Akses rekening, inisiasi pembayaran, dan profil nasabah lewat API kami '
        '— aman, atas izin nasabah, dengan OAuth 2.0.</p>'
        '<div class="hero-cta">'
        f'<a class="btn btn-a" href="/developer/apps">Daftar Aplikasi {I("arrow")}</a>'
        '<a class="btn btn-g" href="#mulai">Baca Dokumentasi</a></div>'
        '<div class="trust">'
        f'<span>{I("lock")} OAuth 2.0</span>'
        f'<span>{I("send")} BI-FAST</span>'
        f'<span>{I("shield")} TLS 1.3</span></div></div>'
        + curl +
        '</div></div>'
        '<div class="strip"><div class="wrap">'
        f'<span class="it">{I("api")} REST &amp; JSON</span><span class="bar"></span>'
        f'<span class="it">{I("clock")} Sandbox 24/7</span><span class="bar"></span>'
        f'<span class="it">{I("users")} 120+ mitra</span><span class="bar"></span>'
        f'<span class="it">{I("shield")} Diawasi OJK</span>'
        '</div></div>'
        '<section class="sec" id="produk-api"><div class="wrap">'
        '<div class="sec-head"><div class="kick">Produk API</div>'
        '<h2>API yang siap dipakai</h2>'
        '<p>Satu set endpoint Open Banking untuk kebutuhan integrasi Anda.</p></div>'
        f'<div class="grid g3">{acards}</div></div></section>'
        '<section class="sec alt" id="mulai"><div class="wrap">'
        '<div class="sec-head"><div class="kick">Dokumentasi</div>'
        '<h2>Mulai dalam 3 langkah</h2>'
        '<p>Dari daftar aplikasi sampai panggilan API pertama Anda.</p></div>'
        f'<div class="grid g3">{scards}</div>'
        '<div class="lcard" style="margin-top:22px"><h3 style="margin-bottom:10px">Alur OAuth 2.0</h3>'
        '<ol class="clean">'
        '<li>1. Arahkan nasabah ke <code>/oauth/authorize</code> dengan client_id, redirect_uri, scope.</li>'
        '<li>2. Nasabah menyetujui scope yang diminta.</li>'
        '<li>3. Tukar <code>code</code> di <code>/oauth/token</code> untuk access token.</li>'
        '<li>4. Panggil <code>/oauth/userinfo</code> dengan Bearer token.</li>'
        '</ol></div></div></section>'
        '<section class="cta"><div class="wrap"><div class="box">'
        '<h2>Punya ide? Mulai integrasi hari ini.</h2>'
        '<p>Daftar aplikasi, dapatkan kredensial sandbox, dan panggil API pertama Anda '
        'dalam hitungan menit.</p>'
        '<div class="btns"><a class="btn btn-p" href="/developer/apps">Daftar Aplikasi</a>'
        '<a class="btn btn-g" href="/disclosure">Responsible Disclosure</a></div>'
        '</div></div></section>')
    return _page("Portal Mitra", body, req)


def handle_disclosure(req):
    inner = (
        '<section class="subpage"><div class="wrap">'
        '<div class="kick">Keamanan</div><h1>Responsible Disclosure</h1>'
        '<p class="intro">Bantu kami menjaga nasabah tetap aman. Temuan Anda kami hargai.</p>'
        '<div class="lcard">'
        '<p>Laporkan kerentanan ke '
        '<a href="mailto:security@lappungbank.my.id">security@lappungbank.my.id</a>.</p>'
        '<p>Dalam lingkungan lomba, gunakan menu <b>Submit Report</b> di dashboard CTF.</p>'
        '</div></div></section>')
    return html_resp(corp.light_page("Disclosure", inner))


def handle_developer_apps(req):
    user = web.current_user(req)
    if not user:
        return _page("Developer",
                     '<section class="subpage"><div class="wrap"><div class="kick">Developer</div>'
                     '<h1>Aplikasi Saya</h1>'
                     '<p class="intro">Kelola aplikasi Open Banking Anda beserta kredensialnya.</p>'
                     '<div class="lcard"><p>Silakan masuk sebagai nasabah di '
                     '<a href="https://ib.lappungbank.my.id/login">Internet Banking</a> '
                     'lalu buka halaman ini lagi.</p></div></div></section>', req)

    if req.method == "POST":
        name = req.param("name", "App tanpa nama")
        redirect_uri = req.param("redirect_uri", "")
        cid = "app-" + _rand(6)
        secret = _rand(24)
        db.q("INSERT INTO oauth_clients(client_id,client_secret,name,redirect_uri,owner_id,"
             "created_at) VALUES(?,?,?,?,?,?)",
             (cid, secret, name, redirect_uri, user["id"], db.now()))
        return redirect("/developer/apps?msg=App+dibuat")

    rows = [dict(r) for r in db.q(
        "SELECT * FROM oauth_clients WHERE owner_id=%s ORDER BY id DESC" % user["id"])]
    tiles = ""
    for c in rows:
        tiles += (f'<div class="lcard"><h3 style="margin-bottom:12px">{esc(c["name"])}</h3>'
                  '<dl class="lkv">'
                  f'<dt>client_id</dt><dd><code>{esc(c["client_id"])}</code></dd>'
                  f'<dt>client_secret</dt><dd><code>{esc(c["client_secret"])}</code></dd>'
                  f'<dt>redirect_uri</dt><dd>{esc(c["redirect_uri"] or "—")}</dd>'
                  '</dl></div>')
    empty = '<p class="muted">Belum ada aplikasi.</p>'
    body = (
        '<section class="subpage"><div class="wrap"><div class="kick">Developer</div>'
        f'<h1>Aplikasi Saya</h1><p class="intro">Halo, '
        f'{esc(user["full_name"] or user["username"])}.</p>'
        f'{web.flash(req.query.get("msg", ""), "ok")}'
        f'<div class="grid g2">{tiles or empty}</div>'
        '<div class="lcard" style="margin-top:20px">'
        '<h3 style="margin-bottom:14px">Daftarkan aplikasi</h3>'
        '<form method="POST" action="/developer/apps" class="lform">'
        '<div class="field"><label>Nama aplikasi</label>'
        '<input name="name" placeholder="App saya"></div>'
        '<div class="field"><label>redirect_uri</label>'
        '<input name="redirect_uri" placeholder="https://app.saya/callback"></div>'
        '<button class="btn btn-a sm">Buat</button></form></div></div></section>')
    return _page("Developer", body, req)


def handle_authorize(req):
    cid = req.param("client_id", "")
    redirect_uri = req.param("redirect_uri", "")
    scope = req.param("scope", "accounts:read")
    state = req.param("state", "")
    client = _client(cid)
    if not client:
        return _page("OAuth", '<section class="subpage"><div class="wrap">'
                     '<div class="kick">OAuth 2.0</div><h1>Permintaan tidak valid</h1>'
                     '<div class="lcard"><p>client_id tidak dikenal.</p></div></div></section>', req)

    registered = client["redirect_uri"] or ""
    if registered and not redirect_uri.startswith(registered):
        return _page("OAuth", '<section class="subpage"><div class="wrap">'
                     '<div class="kick">OAuth 2.0</div><h1>Permintaan tidak valid</h1>'
                     '<div class="lcard"><p>redirect_uri tidak cocok.</p></div></div></section>', req)
    redirect_uri = redirect_uri or registered

    user = web.current_user(req)
    if not user:
        return _page("OAuth",
                     '<section class="subpage"><div class="wrap"><div class="kick">OAuth 2.0</div>'
                     '<h1>Perlu login</h1><div class="lcard"><p>Masuk sebagai nasabah di '
                     '<a href="https://ib.lappungbank.my.id/login">Internet Banking</a>, '
                     'lalu ulangi tautan otorisasi ini.</p></div></div></section>', req)

    if req.method == "POST" and req.param("approve", ""):
        code = _rand(16)
        db.q("INSERT INTO oauth_codes(code,client_id,user_id,scope,redirect_uri,used,created_at)"
             " VALUES(?,?,?,?,?,0,?)", (code, cid, user["id"], scope, redirect_uri, db.now()))
        sep = "&" if "?" in redirect_uri else "?"
        loc = f"{redirect_uri}{sep}code={code}"
        if state:
            loc += "&state=" + web.urllib.parse.quote(state)
        return redirect(loc)

    items = "".join(f"<li>{esc(SCOPES.get(s, s))}</li>" for s in scope.split())
    body = (
        '<section class="subpage"><div class="wrap"><div class="kick">OAuth 2.0</div>'
        '<h1>Izinkan akses</h1>'
        f'<p class="intro"><b>{esc(client["name"])}</b> meminta akses ke akun '
        f'<b>{esc(user["username"])}</b>.</p>'
        '<div class="lcard"><p class="muted">Aplikasi akan dapat:</p>'
        f'<ul class="clean">{items}</ul>'
        '<form method="POST" action="/oauth/authorize" '
        'style="margin-top:18px;display:flex;gap:10px;flex-wrap:wrap">'
        f'<input type="hidden" name="client_id" value="{esc(cid)}">'
        f'<input type="hidden" name="redirect_uri" value="{esc(redirect_uri)}">'
        f'<input type="hidden" name="scope" value="{esc(scope)}">'
        f'<input type="hidden" name="state" value="{esc(state)}">'
        '<button class="btn btn-a" name="approve" value="1">Izinkan</button>'
        '<a class="btn btn-g" href="https://ib.lappungbank.my.id/home">Tolak</a>'
        '</form></div></div></section>')
    return _page("Izinkan akses", body, req)


def handle_token(req):
    code = req.param("code", "")
    cid = req.param("client_id", "")
    secret = req.param("client_secret", "")
    row = db.q1("SELECT * FROM oauth_codes WHERE code=?", (code,))
    client = _client(cid)
    if not row or not client or client["client_secret"] != secret:
        return json_resp({"error": "invalid_grant"}, 400)
    if row["client_id"] != cid:
        return json_resp({"error": "invalid_grant"}, 400)
    db.q("UPDATE oauth_codes SET used=used+1 WHERE code=?", (code,))
    scope = req.param("scope", row["scope"])
    token = "lbat_" + _rand(24)
    db.q("INSERT INTO oauth_tokens(token,client_id,user_id,scope,created_at) VALUES(?,?,?,?,?)",
         (token, cid, row["user_id"], scope, db.now()))
    return json_resp({"access_token": token, "token_type": "Bearer", "scope": scope,
                      "expires_in": 0})


def handle_userinfo(req):
    hdr = req.headers.get("authorization", "")
    token = hdr[7:] if hdr.lower().startswith("bearer ") else req.query.get("access_token", "")
    row = db.q1("SELECT * FROM oauth_tokens WHERE token=?", (token,))
    if not row:
        return json_resp({"error": "invalid_token"}, 401)
    u = db.q1("SELECT * FROM users WHERE id=?", (row["user_id"],))
    if not u:
        return json_resp({"error": "no_user"}, 404)
    out = {"sub": u["id"], "username": u["username"], "name": u["full_name"],
           "email": u["email"], "scope": row["scope"], "client_id": row["client_id"]}
    accts = [dict(a) for a in db.q("SELECT number,balance,currency FROM accounts "
                                   "WHERE user_id=%s" % u["id"])]
    out["accounts"] = accts
    return json_resp(out)
