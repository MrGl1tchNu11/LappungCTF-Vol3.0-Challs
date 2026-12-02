import hashlib
import urllib.parse

from core import db, web
from core.web import (card, esc, flash, html_resp, json_resp, layout, pre, redirect,
                      rupiah, table)

from .common import page


def login_page(req, error="", username=""):
    body = f"""
<div class="login-card">
  <div class="brand-glyph">L</div>
  <h1>Masuk ke LappungBank</h1>
  <p>Internet banking nasabah &amp; portal internal.</p>
  {flash(error)}
  <form method="POST" action="/login">
    <div class="field"><label>Username</label>
      <input name="username" value="{username}" autocomplete="off" placeholder="username"></div>
    <div class="field"><label>Password</label>
      <input name="password" type="password" placeholder="••••••••"></div>
    <label class="check"><input type="checkbox" name="remember" value="1"> Ingat perangkat ini</label>
    <button class="btn">Masuk</button>
  </form>
  <div class="auth-links">
    <a href="/forgot">Lupa password?</a>
    <a href="/register">Buka rekening baru</a>
  </div>
  <p class="auth-note">Akses 24/7 &middot; Layanan nasabah 1500-123 &middot;
    Transaksi Anda dilindungi enkripsi.</p>
</div>"""
    return html_resp(layout("Masuk", body, None, "",))


def home_for(role):
    return "/admin" if role == "admin" else "/home"


def handle_login(req):
    if req.method == "GET":
        return login_page(req)
    username = req.param("username", "")
    password = req.param("password", "")
    sql = ("SELECT * FROM users WHERE username='%s' AND password='%s'"
           % (username, db.md5(password)))
    try:
        row = db.q1(sql)
    except Exception as e:
        return login_page(req, f"SQL error: {e}", esc(username))
    if not row:
        db.log(username or "anon", "login-fail", f"ip={req.remote}")
        probe = db.q1("SELECT id FROM users WHERE username=?", (username,))
        msg = "Password salah untuk akun tersebut." if probe else "Username tidak ditemukan."
        return login_page(req, msg, esc(username))
    token = web.make_session(row["id"], row["username"], row["role"])
    db.log(row["username"], "login-ok", f"ip={req.remote} ua={req.headers.get('user-agent','')[:60]}")
    resp = redirect(req.query.get("next") or home_for(row["role"]))
    cookie = f"{web.COOKIE_NAME}={token}; Path=/" + web.COOKIE_SUFFIX
    if req.param("remember") == "1":
        cookie += "; remember=" + web.b64u(str(row["id"]))
    resp["headers"]["Set-Cookie"] = cookie
    return resp


def handle_register(req):
    if req.method == "GET":
        body = """
<div class="login-card">
  <div class="brand-glyph">L</div>
  <h1>Buka rekening</h1>
  <p>Cukup 5 menit, tanpa setoran awal.</p>
  <form method="POST" action="/register">
    <div class="field"><label>Nama lengkap</label><input name="full_name"></div>
    <div class="field"><label>Username</label><input name="username"></div>
    <div class="field"><label>Email</label><input name="email" type="email"></div>
    <div class="field"><label>Password</label><input name="password" type="password"></div>
    <div class="field"><label>Jenis akun</label>
      <select name="role" disabled><option>Nasabah (user)</option></select>
      <input type="hidden" name="role" value="user"></div>
    <button class="btn">Daftar</button>
  </form>
  <p class="auth-note">Dengan mendaftar Anda menyetujui syarat &amp; ketentuan.</p>
</div>"""
        return html_resp(layout("Daftar", body, None, ""))
    username = req.param("username", "")
    role = req.param("role", "user")
    try:
        db.q("INSERT INTO users(username,password,role,email,full_name,phone,ssn,dob,balance,"
             "api_key,avatar,bio,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
             (username, db.md5(req.param("password")), role, req.param("email"),
              req.param("full_name"), req.param("phone"), req.param("ssn"), req.param("dob"),
              0.0, "lb_live_" + hashlib.md5(username.encode()).hexdigest()[:16], "", "", db.now()))
    except Exception as e:
        return html_resp(layout("Daftar", f'<div class="login-card">{flash(str(e))}'
                                f'<a class="btn" href="/register">Kembali</a></div>', None, ""))
    uid = db.q1("SELECT id FROM users WHERE username=?", (username,))["id"]
    db.q("INSERT INTO accounts(user_id,type,number,iban,balance,currency,status,branch,opened_at)"
         " VALUES(?,?,?,?,?,?,?,?,?)",
         (uid, "checking", "8820-9000-%04d" % uid, "ID12LAPP88209%05d" % uid, 0.0, "IDR",
          "active", "Jakarta", db.now()))
    db.log(username, "register", f"role={role} uid={uid}")
    return redirect("/login?msg=" + urllib.parse.quote("Akun dibuat, silakan masuk"))


def handle_logout(req):
    resp = redirect("/login")
    resp["headers"]["Set-Cookie"] = f"{web.COOKIE_NAME}=; Path=/; Max-Age=0" + web.COOKIE_SUFFIX
    return resp


def handle_forgot(req):
    msg = ""
    if req.method == "POST":
        email = req.param("email", "")
        row = db.q1("SELECT * FROM users WHERE email=?", (email,))
        if row:
            token = db.md5(email)[:16]
            db.q("INSERT INTO resets(user_id,token,used,created_at) VALUES(?,?,?,?)",
                 (row["id"], token, 0, db.now()))
            host = req.headers.get("host", "localhost")
            link = f"http://{host}/reset?token={token}"
            msg = flash(f"Tautan reset dikirim: <a href='{link}'>{link}</a>", "ok")
    body = f"""
<div class="login-card">
  <div class="brand-glyph">L</div>
  <h1>Lupa password</h1>
  <p>Masukkan email terdaftar.</p>
  {msg}
  <form method="POST" action="/forgot">
    <div class="field"><label>Email</label><input name="email" type="email"></div>
    <button class="btn">Kirim tautan</button>
  </form>
  <p class="auth-note"><a href="/login">Kembali ke login</a></p>
</div>"""
    return html_resp(layout("Lupa Password", body, None, ""))


def handle_reset(req):
    token = req.param("token", req.query.get("token", ""))
    msg = ""
    if req.method == "POST":
        newpw = req.param("password", "")
        row = db.q1("SELECT * FROM resets WHERE token=?", (token,))
        if row:
            db.q("UPDATE users SET password=? WHERE id=?", (db.md5(newpw), row["user_id"]))
            db.q("UPDATE resets SET used=1 WHERE id=?", (row["id"],))
            msg = flash("Password diperbarui. Silakan masuk.", "ok")
        else:
            msg = flash("Token tidak valid.")
    body = f"""
<div class="login-card">
  <div class="brand-glyph">L</div>
  <h1>Reset password</h1>
  {msg}
  <form method="POST" action="/reset">
    <input type="hidden" name="token" value="{esc(token)}">
    <div class="field"><label>Password baru</label><input name="password" type="password"></div>
    <button class="btn">Simpan</button>
  </form>
</div>"""
    return html_resp(layout("Reset", body, None, ""))


def handle_otp(req):
    msg = ""
    if req.method == "POST":
        uid = req.param("uid", "3")
        code = req.param("code", "")
        try:
            row = db.q1("SELECT * FROM users WHERE id=%s" % uid)
        except Exception as e:
            return html_resp(layout("OTP", card("Verifikasi", pre(str(e))), None, ""))
        if not row:
            msg = flash("User tidak ditemukan.")
        else:
            otp = db.q1("SELECT * FROM otp WHERE user_id=? AND code=?", (row["id"], code))
            msg = flash("Kode benar, sesi diverifikasi.", "ok") if otp else flash("Kode salah.")
    body = f"""
<div class="login-card">
  <div class="brand-glyph">L</div>
  <h1>Verifikasi OTP</h1>
  <p>Kode dikirim ke nomor terdaftar.</p>
  {msg}
  <form method="POST" action="/otp">
    <div class="field"><label>User ID</label><input name="uid" value="3"></div>
    <div class="field"><label>Kode</label><input name="code" maxlength="6"></div>
    <button class="btn">Verifikasi</button>
  </form>
</div>"""
    return html_resp(layout("OTP", body, None, ""))
