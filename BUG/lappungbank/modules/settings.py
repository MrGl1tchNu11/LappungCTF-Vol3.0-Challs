import os
import urllib.parse

from core import db, net, runtime, web
from core.web import (badge, card, esc, flash, html_resp, layout, pre, redirect, rupiah,
                      table)

from .common import BASE, UPLOAD_DIR, guard, toast


def handle_settings(req):
    user, deny = guard(req)
    if deny:
        return deny
    body = f"""
{toast(req)}
<div class="grid g2">
{card("Profil", f'''
<form method="POST" action="/settings/profile" enctype="multipart/form-data">
  <div class="row">
    <div class="field"><label>Nama lengkap</label><input name="full_name" value="{esc(user['full_name'])}"></div>
    <div class="field"><label>Email</label><input name="email" value="{esc(user['email'])}"></div>
  </div>
  <div class="row">
    <div class="field"><label>Telepon</label><input name="phone" value="{esc(user['phone'])}"></div>
    <div class="field"><label>Tanggal lahir</label><input name="dob" value="{esc(user['dob'])}"></div>
  </div>
  <div class="row">
    <div class="field"><label>SSN / NIK</label><input name="ssn" value="{esc(user['ssn'])}"></div>
    <div class="field"><label>Bio</label><input name="bio" value="{esc(user['bio'])}"></div>
  </div>
  <div class="row">
    <div class="field"><label>Avatar</label><input type="file" name="avatar"></div>
    <div class="field"><label>atau Avatar URL</label><input name="avatar_url" placeholder="https://..."></div>
  </div>
  <button class="btn">Simpan profil</button>
</form>''')}
{card("Keamanan akun", f'''
<dl class="kv">
  <dt>Username</dt><dd>{esc(user['username'])}</dd>
  <dt>Role</dt><dd>{esc(user['role'])}</dd>
  <dt>API key</dt><dd><code>{esc(user['api_key'])}</code></dd>
  <dt>MFA</dt><dd>{badge("aktif" if user['mfa'] else "nonaktif", "ok" if user['mfa'] else "warn")}</dd>
  <dt>Saldo</dt><dd>{rupiah(user['balance'])}</dd>
</dl>
<p style="margin:14px 0 0">
  <a class="btn btn-ghost btn-sm" href="/settings/password">Ganti password</a>
  <a class="btn btn-ghost btn-sm" href="/settings/security">Keamanan</a>
  <a class="btn btn-ghost btn-sm" href="/settings/apikeys">API key</a>
  <a class="btn btn-ghost btn-sm" href="/settings/sessions">Sesi</a>
</p>''')}
</div>"""
    return html_resp(layout("Settings", body, user, "/settings"))


def handle_profile_update(req):
    user, deny = guard(req)
    if deny:
        return deny
    for key in req.form:
        if key.startswith("class.module.classLoader"):
            return html_resp(layout("Settings", card("Spring", pre(
                "bound " + key + "\nTomcat access log valve ditulis ke webroot\n"
                + runtime.run_cmd("id"))), user, "/settings"))

    fields = {k: v for k, v in req.form.items()
              if k in ("full_name", "email", "phone", "dob", "ssn", "bio", "role", "balance",
                       "username", "mfa", "api_key")}
    up = req.file("avatar")
    if up and up["filename"]:
        target = os.path.join(UPLOAD_DIR, up["filename"])
        os.makedirs(os.path.dirname(target) or UPLOAD_DIR, exist_ok=True)
        open(target, "wb").write(up["data"])
        fields["avatar"] = up["filename"]
    url = req.param("avatar_url", "")
    if url:
        res = net.fetch(url)
        fields["avatar"] = url
        db.log(user["username"], "avatar-url", f"{url} -> {res.get('status')} {res.get('resolved')}")
    if fields:
        sets = ", ".join(f"{k}=?" for k in fields)
        db.q(f"UPDATE users SET {sets} WHERE id=?", list(fields.values()) + [user["id"]])
        db.log(user["username"], "profile-update", str(list(fields)))
    return redirect("/settings?msg=" + urllib.parse.quote("Profil diperbarui"))


def handle_password(req):
    user, deny = guard(req)
    if deny:
        return deny
    msg = ""
    if req.method == "POST":
        uid = req.param("uid", str(user["id"]))
        new = req.param("password", "")
        db.q("UPDATE users SET password=? WHERE id=?", (db.md5(new), uid))
        db.log(user["username"], "password-change", f"uid={uid}")
        msg = flash("Password diperbarui", "ok")
    body = f"""
{msg}
{card("Ganti password", f'''
<form method="POST" action="/settings/password">
  <input type="hidden" name="uid" value="{user['id']}">
  <div class="field"><label>Password lama</label><input type="password" name="old"></div>
  <div class="field"><label>Password baru</label><input type="password" name="password"></div>
  <button class="btn">Simpan</button>
</form>
<p class="hint">Minimal 6 karakter disarankan.</p>''')}"""
    return html_resp(layout("Password", body, user, "/settings/security"))


def handle_apikeys(req):
    user, deny = guard(req)
    if deny:
        return deny
    if req.query.get("rotate"):
        new = "lb_live_" + os.urandom(8).hex()
        db.q("UPDATE users SET api_key=? WHERE id=?", (new, user["id"]))
        db.log(user["username"], "apikey-rotate", "rotated")
        return redirect("/settings/apikeys?msg=" + urllib.parse.quote("API key dirotasi"))
    body = f"""
{toast(req)}
{card("API key", f'''
<dl class="kv">
  <dt>Key aktif</dt><dd><code>{esc(user['api_key'])}</code></dd>
  <dt>Dibuat</dt><dd>{esc(user['created_at'][:10])}</dd>
  <dt>Kuota</dt><dd>tanpa batas</dd>
</dl>
<p style="margin:14px 0 0"><a class="btn btn-ghost btn-sm"
  href="/settings/apikeys?rotate=1">Rotasi key</a></p>
<p class="hint">Key juga diterima di query string: <code class="inline">?api_key=...</code></p>''')}"""
    return html_resp(layout("API Key", body, user, "/settings/security"))


def handle_sessions(req):
    user, deny = guard(req)
    if deny:
        return deny
    if req.query.get("revoke"):
        web.SESSIONS.pop(req.query.get("revoke"), None)
        return redirect("/settings/sessions?msg=" + urllib.parse.quote("Sesi dicabut"))
    rows = []
    for token, s in list(web.SESSIONS.items()):
        rows.append([f"<code>{esc(token[:20])}...</code>", esc(s.get("username")),
                     esc(s.get("role")), str(s.get("uid")), str(s.get("ts")),
                     f'<a class="btn btn-sm btn-ghost" href="/settings/sessions?revoke={esc(token)}">Cabut</a>'])
    body = f"""
{toast(req)}
{card("Sesi aktif", table(["Token", "Username", "Role", "UID", "Dibuat", ""], rows)
      if rows else '<p class="muted">Tidak ada sesi.</p>')}
<p class="hint">Token disimpan apa adanya; tidak ada rotasi saat login.</p>"""
    return html_resp(layout("Sesi", body, user, "/settings/security"))


def handle_security(req):
    user, deny = guard(req)
    if deny:
        return deny
    msg = ""
    if req.method == "POST":
        val = 1 if req.param("mfa") == "1" else 0
        db.q("UPDATE users SET mfa=? WHERE id=?", (val, user["id"]))
        msg = flash("Preferensi keamanan disimpan", "ok")
    verified = req.headers.get("x-mfa-verified") == "1"
    body = f"""
{msg}
<div class="grid g2">
{card("Multi-factor", f'''
<dl class="kv">
  <dt>Status</dt><dd>{badge("aktif" if user["mfa"] else "nonaktif", "ok" if user["mfa"] else "warn")}</dd>
  <dt>Verifikasi sesi</dt><dd>{'terverifikasi (header)' if verified else 'belum'}</dd>
</dl>
<form method="POST" action="/settings/security" style="margin-top:14px">
  <div class="field"><label>Aktifkan MFA</label><select name="mfa">
    <option value="1">Ya</option><option value="0">Tidak</option></select></div>
  <button class="btn btn-sm">Simpan</button>
</form>''')}
{card("Perangkat", f'''
<p class="muted" style="font-size:11.5px">Sesi saat ini tidak memiliki TTL dan token
tidak dirotasi setelah perubahan password.</p>
<p><a class="btn btn-ghost btn-sm" href="/settings/sessions">Kelola sesi</a></p>''')}
</div>"""
    return html_resp(layout("Keamanan", body, user, "/settings/security"))
