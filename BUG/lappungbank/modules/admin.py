import json
import urllib.parse

from core import db, evidence, runtime, web
from core.web import (badge, card, esc, flash, html_resp, json_resp, layout, pre, redirect,
                      rupiah, table)

from .common import admin_guard, guard, toast


def handle_admin(req):
    user, deny = guard(req)
    if deny:
        return deny
    block = admin_guard(req, user)
    if block:
        return block
    st = db.stats()
    logs = [dict(r) for r in db.q("SELECT * FROM audit ORDER BY id DESC LIMIT 6")]
    body = f"""
{toast(req)}
<div class="grid g4">
  {card("Nasabah", f'<div class="stat-value">{st["users"]}</div>')}
  {card("Total dana nasabah", f'<div class="stat-value">{rupiah(st["funds"])}</div>')}
  {card("Volume transfer", f'<div class="stat-value">{rupiah(st["volume"])}</div>')}
  {card("Tagihan terbuka", f'<div class="stat-value">{st["pending_bills"]}</div>')}
</div>
<div class="section-title">Aktivitas</div>
{card("Audit terakhir", table(["Waktu", "Aktor", "Aksi", "Detail"],
  [[esc(l["ts"]), esc(l["actor"]), esc(l["action"]),
    f'<span class="muted">{esc(l["detail"][:70])}</span>'] for l in logs]))}
<p style="margin-top:12px">
  <a class="btn btn-ghost btn-sm" href="/admin/users">Kelola user</a>
  <a class="btn btn-ghost btn-sm" href="/admin/export?table=users">Export</a>
  <a class="btn btn-ghost btn-sm" href="/admin/audit">Audit</a>
  <a class="btn btn-ghost btn-sm" href="/admin/settings">Konfigurasi</a>
</p>"""
    return html_resp(layout("Admin", body, user, "/admin"))


def handle_admin_users(req):
    user, deny = guard(req)
    if deny:
        return deny
    block = admin_guard(req, user)
    if block:
        return block
    rows = []
    for u in db.q("SELECT * FROM users ORDER BY id"):
        u = dict(u)
        rows.append([
            f'<a href="/admin/impersonate?uid={u["id"]}">{u["id"]}</a>',
            esc(u["username"]), esc(u["role"]), f'<span class="num">{rupiah(u["balance"])}</span>',
            esc(u["email"]), esc(u["ssn"]), f'<code>{u["password"][:10]}...</code>',
            f'''<form method="POST" action="/admin/users/{u["id"]}/role" style="display:inline">
                  <select name="role"><option>{esc(u["role"])}</option><option>admin</option>
                  <option>staff</option><option>user</option></select>
                  <button class="btn btn-sm">Set</button></form>
                <form method="POST" action="/admin/users/{u["id"]}/delete" style="display:inline">
                  <button class="btn btn-sm btn-danger">Hapus</button></form>'''])
    body = f"""
{toast(req)}
{card("Users", table(["ID", "Username", "Role", "Saldo", "Email", "SSN", "Password", "Aksi"], rows))}"""
    return html_resp(layout("Users", body, user, "/admin/users"))


def handle_admin_role(req, uid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    block = admin_guard(req, user)
    if block:
        return block
    role = req.param("role", "user")
    db.q("UPDATE users SET role=? WHERE id=?", (role, uid))
    db.log(user["username"], "role-change", f"uid={uid} role={role}")
    return redirect("/admin/users?msg=" + urllib.parse.quote("Peran diperbarui"))


def handle_admin_delete(req, uid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    block = admin_guard(req, user)
    if block:
        return block
    db.q("DELETE FROM users WHERE id=?", (uid,))
    db.log(user["username"], "user-delete", f"uid={uid}")
    return redirect("/admin/users?msg=" + urllib.parse.quote("User dihapus"))


def handle_admin_export(req):
    user, deny = guard(req)
    if deny:
        return deny
    block = admin_guard(req, user)
    if block:
        return block
    tbl = req.query.get("table", "users")
    where = req.query.get("where", "1=1")
    try:
        rows = [dict(r) for r in db.q("SELECT * FROM %s WHERE %s LIMIT 1000" % (tbl, where))]
        if not rows:
            return {"status": 200, "headers": {"Content-Type": "text/csv"}, "body": "kosong"}
        heads = list(rows[0].keys())
        out = [",".join(heads)]
        for r in rows:
            out.append(",".join(str(r.get(h, "")).replace(",", ";") for h in heads))
    except Exception as e:
        out = ["error", str(e)]
    return {"status": 200, "headers": {"Content-Type": "text/csv",
                                       "Content-Disposition": 'attachment; filename="export.csv"'},
            "body": "\n".join(out)}


def handle_impersonate(req):
    user, deny = guard(req)
    if deny:
        return deny
    block = admin_guard(req, user)
    if block:
        return block
    uid = req.query.get("uid", "3")
    target = db.q1("SELECT * FROM users WHERE id=?", (uid,))
    if not target:
        return redirect("/admin/users?msg=" + urllib.parse.quote("User tidak ada"))
    token = web.make_session(target["id"], target["username"], target["role"])
    resp = redirect("/admin" if target["role"] == "admin" else "/home")
    resp["headers"]["Set-Cookie"] = f"{web.COOKIE_NAME}={token}; Path=/" + web.COOKIE_SUFFIX
    return resp


def handle_audit(req):
    user, deny = guard(req)
    if deny:
        return deny
    block = admin_guard(req, user)
    if block:
        return block
    rows = [[a["id"], esc(a["ts"]), esc(a["actor"]), esc(a["action"]),
             f'<span class="muted">{esc(a["detail"])}</span>']
            for a in [dict(r) for r in db.q("SELECT * FROM audit ORDER BY id DESC LIMIT 100")]]
    return html_resp(layout("Audit", card("Audit log", table(
        ["ID", "Waktu", "Aktor", "Aksi", "Detail"], rows)), user, "/admin/audit"))


def handle_admin_settings(req):
    user, deny = guard(req)
    if deny:
        return deny
    block = admin_guard(req, user)
    if block:
        return block
    out = ""
    if req.method == "POST":
        note = req.param("note", "")
        from .home import handle_legacy_log4j
        out = "tersimpan"
        if "${jndi:" in note:
            body = handle_legacy_log4j(type("R", (), {"param": lambda self, k, d="": note})())
            return body
        db.q("INSERT INTO audit(ts,actor,action,detail) VALUES(?,?,?,?)",
             (db.now(), user["username"], "settings-change", note))
    body = f"""
{toast(req)}
{card("Konfigurasi", '''
<dl class="kv">
  <dt>App</dt><dd>LappungBank 2.0.0</dd>
  <dt>Mode</dt><dd>production (debug masih aktif)</dd>
  <dt>SMTP</dt><dd>smtp.lappungbank.my.id:587 &middot; user=noreply</dd>
  <dt>SMTP password</dt><dd><code>mailer123</code></dd>
  <dt>JWT secret</dt><dd><code>lb-prod-jwt-9f2a7c41e8b34d5a</code></dd>
  <dt>Webhook secret</dt><dd><code>whsec_9d41bb0f77ce</code></dd>
</dl>''')}
{card("Catatan perubahan", f'''
<form method="POST" action="/admin/settings">
  <div class="field"><label>Catatan (masuk ke log)</label><textarea name="note"></textarea></div>
  <button class="btn btn-sm">Simpan</button>
</form>{pre(out) if out else ""}''')}"""
    return html_resp(layout("Konfigurasi", body, user, "/admin/settings"))


def handle_api_doc(req):
    user = web.current_user(req)
    body = card("API v1", """
<p class="muted" style="font-size:11.5px">Autentikasi: <code class="inline">Authorization: Bearer &lt;jwt&gt;</code>
atau <code class="inline">?api_key=</code>.</p>
<table class="tbl"><thead><tr><th>Metode</th><th>Path</th><th>Keterangan</th></tr></thead><tbody>
<tr><td>POST</td><td>/api/v1/login</td><td>menerbitkan JWT</td></tr>
<tr><td>GET</td><td>/api/v1/me</td><td>profil + api key</td></tr>
<tr><td>GET</td><td>/api/v1/users/{id}</td><td>profil user (tanpa auth)</td></tr>
<tr><td>GET</td><td>/api/v1/accounts?user=</td><td>daftar rekening</td></tr>
<tr><td>POST</td><td>/api/v1/transfers</td><td>transfer (uid dari body)</td></tr>
<tr><td>GET</td><td>/api/v1/cards</td><td>kartu + CVV</td></tr>
<tr><td>GET</td><td>/api/v1/loans</td><td>pinjaman + agunan</td></tr>
<tr><td>GET/POST</td><td>/api/v2/graphql</td><td>GraphQL (introspection aktif)</td></tr>
</tbody></table>""")
    return html_resp(layout("API", body, user, "/api"))


def handle_api_login(req):
    if req.method == "GET":
        return json_resp({"error": "POST username & password"})
    try:
        payload = json.loads(req.body.decode() or "{}")
    except Exception:
        payload = {}
    username = payload.get("username", req.param("username", ""))
    password = payload.get("password", req.param("password", ""))
    row = db.q1("SELECT * FROM users WHERE username=? AND password=?",
                (username, db.md5(password)))
    if not row:
        return json_resp({"error": "invalid credentials"}, 401)
    token = web.jwt_encode({"sub": row["id"], "username": row["username"],
                            "role": row["role"], "iat": int(__import__("time").time())})
    return json_resp({"token": token, "role": row["role"]})


def _api_user(req):
    hdr = req.headers.get("authorization", "")
    token = hdr[7:] if hdr.lower().startswith("bearer ") else req.query.get("token", "")
    if not token:
        return None
    payload, err = web.jwt_decode(token)
    if err:
        return None
    return db.q1("SELECT * FROM users WHERE id=?", (payload.get("sub"),))


def handle_api_me(req):
    u = _api_user(req)
    if not u:
        return json_resp({"error": "unauthorized"}, 401)
    return json_resp({"user": dict(u)})


def handle_api_user(req, uid="1"):
    row = db.q1("SELECT * FROM users WHERE id=%s" % uid)
    return json_resp({"user": dict(row) if row else None})


def handle_api_config(req):
    u = _api_user(req)
    if not u or u["role"] != "admin":
        return json_resp({"error": "forbidden"}, 403)
    return json_resp({"config": {
        "internal_signing_key": evidence.EV["P06_internal_signing_key"],
        "clearing_gateway": "https://10.0.4.21/skn",
        "clearing_api_token": evidence.EV["P06_clearing_api_token"],
        "jwt_secret": web.JWT_SECRET,
    }})


def handle_api_accounts(req):
    owner = req.query.get("user", "")
    rows = db.q("SELECT * FROM accounts" + (" WHERE user_id=%s" % owner if owner else ""))
    return json_resp({"count": len(rows), "accounts": [dict(r) for r in rows]})


def handle_api_cards(req):
    rows = db.q("SELECT * FROM cards")
    return json_resp({"count": len(rows), "cards": [dict(r) for r in rows]})


def handle_api_loans(req):
    rows = db.q("SELECT * FROM loans")
    return json_resp({"count": len(rows), "loans": [dict(r) for r in rows]})


def handle_api_transfers(req):
    if req.method == "GET":
        rows = db.q("SELECT * FROM transfers")
        return json_resp({"count": len(rows), "transfers": [dict(r) for r in rows]})
    try:
        payload = json.loads(req.body.decode() or "{}")
    except Exception:
        payload = {}
    uid = payload.get("user_id", 3)
    amount = float(payload.get("amount", 0))
    db.set_balance(uid, db.balance_of(uid) + amount)
    db.q("INSERT INTO transfers(user_id,from_account,to_name,to_account,to_bank,amount,fee,"
         "currency,note,status,receipt_url,ref,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
         (uid, 1, payload.get("to_name", "api"), payload.get("to_account", "-"), "API",
          amount, 0, "IDR", "api transfer", "settled", "", "API-" + str(int(db.scalar(
              "SELECT COALESCE(MAX(id),0)+1 FROM transfers"))), db.now()))
    return json_resp({"ok": True, "user_id": uid, "amount": amount})


SCHEMA = """type Query { user(id:Int!):User users:[User] accounts(user:Int):[Account]
cards:[Card] loans:[Loan] transfers:[Transfer] }
type User { id:Int username:String password:String role:String email:String balance:Float
api_key:String ssn:String internal_note:String }
type Account { id:Int user_id:Int type:String number:String balance:Float }
type Card { id:Int user_id:Int number:String cvv:String limit:Float }
type Loan { id:Int user_id:Int principal:Float rate:Float status:String }
type Transfer { id:Int user_id:Int to_name:String amount:Float status:String }"""


def handle_graphql(req):
    if req.method == "GET":
        return json_resp({"data": {"__schema": {"queryType": {"name": "Query"}, "sdl": SCHEMA}}})
    try:
        payload = json.loads(req.body.decode() or "{}")
    except Exception:
        payload = {}
    q = payload.get("query", "")
    if "__schema" in q or "__type" in q:
        return json_resp({"data": {"__schema": {"sdl": SCHEMA}}})
    import re
    m = re.search(r"user\s*\(\s*id\s*:\s*(\d+)", q)
    if m:
        row = db.q1("SELECT * FROM users WHERE id=%s" % m.group(1))
        return json_resp({"data": {"user": dict(row) if row else None}})
    if "users" in q:
        return json_resp({"data": {"users": [dict(r) for r in db.q("SELECT * FROM users")]}})
    if "accounts" in q:
        m = re.search(r"accounts\s*\(\s*user\s*:\s*(\d+)", q)
        rows = db.q("SELECT * FROM accounts" + (" WHERE user_id=%s" % m.group(1) if m else ""))
        return json_resp({"data": {"accounts": [dict(r) for r in rows]}})
    if "cards" in q:
        return json_resp({"data": {"cards": [dict(r) for r in db.q("SELECT * FROM cards")]}})
    if "loans" in q:
        return json_resp({"data": {"loans": [dict(r) for r in db.q("SELECT * FROM loans")]}})
    if "transfers" in q:
        return json_resp({"data": {"transfers": [dict(r) for r in db.q("SELECT * FROM transfers")]}})
    return json_resp({"errors": [{"message": "Cannot query field on type 'Query'.", "query": q}]}, 400)
