import os
import urllib.parse

from core import db, net, runtime, web
from core.web import (badge, card, esc, flash, html_resp, layout, pre, redirect,
                      rupiah, table)

from .common import BASE, UPLOAD_DIR, guard, toast


def handle_contacts(req):
    user, deny = guard(req)
    if deny:
        return deny
    owner = req.query.get("user", str(user["id"]))
    q = req.query.get("q", "")
    err = ""
    try:
        if q:
            rows = [dict(r) for r in db.q(
                "SELECT * FROM contacts WHERE user_id=%s AND (name LIKE '%%%s%%' OR note LIKE '%%%s%%')"
                % (owner, q, q))]
        else:
            rows = [dict(r) for r in db.q("SELECT * FROM contacts WHERE user_id=%s" % owner)]
    except Exception as e:
        rows, err = [], str(e)
    body = f"""
{toast(req)}
{flash(err) if err else ""}
<div class="grid g2">
{card("Kontak", table(["Nama", "Bank", "Rekening", "Email", "Telepon", ""],
  [[f'<img src="{esc(c["avatar_url"])}" width="18" height="18" '
    f'style="border-radius:50%;vertical-align:-3px;margin-right:6px">{c["name"]}',
    esc(c["bank"]), esc(c["account_no"]), esc(c["email"]), esc(c["phone"]),
    f'<a class="btn btn-sm btn-ghost" href="/contacts/{c["id"]}/delete">Hapus</a>'] for c in rows])
  if rows else '<p class="muted">Belum ada kontak.</p>')}
{card("Tambah kontak", f'''
<form method="POST" action="/contacts">
  <input type="hidden" name="user_id" value="{user['id']}">
  <div class="row">
    <div class="field"><label>Nama</label><input name="name"></div>
    <div class="field"><label>Bank</label><input name="bank" value="BCA"></div>
  </div>
  <div class="row">
    <div class="field"><label>Rekening</label><input name="account_no"></div>
    <div class="field"><label>Email</label><input name="email"></div>
  </div>
  <div class="row">
    <div class="field"><label>Telepon</label><input name="phone"></div>
    <div class="field"><label>Catatan</label><input name="note"></div>
  </div>
  <div class="field"><label>Avatar URL</label><input name="avatar_url"></div>
  <button class="btn">Simpan</button>
</form>
<p class="hint"><a href="/contacts/export">Export CSV</a> &middot;
<a href="/contacts/import">Impor kontak</a></p>''')}
</div>"""
    return html_resp(layout("Contacts", body, user, "/contacts"))


def handle_contact_new(req):
    user, deny = guard(req)
    if deny:
        return deny
    db.q("INSERT INTO contacts(user_id,name,bank,account_no,email,phone,avatar_url,note,created_at)"
         " VALUES(?,?,?,?,?,?,?,?,?)",
         (req.param("user_id", str(user["id"])), req.param("name"), req.param("bank", "BCA"),
          req.param("account_no"), req.param("email"), req.param("phone"),
          req.param("avatar_url", ""), req.param("note", ""), db.now()))
    return redirect("/contacts?msg=" + urllib.parse.quote("Kontak ditambahkan"))


def handle_contact(req, cid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    c = db.q1("SELECT c.*, u.full_name FROM contacts c LEFT JOIN users u ON u.id=c.user_id "
              "WHERE c.id=%s" % cid)
    if not c:
        return html_resp(layout("Contacts", flash("Kontak tidak ditemukan"), user, "/contacts"))
    c = dict(c)
    body = f"""{card(esc(c['name']), f'''
<dl class="kv">
  <dt>Pemilik</dt><dd>{esc(c['full_name'])} (user_id {c['user_id']})</dd>
  <dt>Bank</dt><dd>{esc(c['bank'])}</dd>
  <dt>Rekening</dt><dd>{esc(c['account_no'])}</dd>
  <dt>Email</dt><dd>{esc(c['email'])}</dd>
  <dt>Telepon</dt><dd>{esc(c['phone'])}</dd>
  <dt>Catatan</dt><dd>{esc(c['note'])}</dd>
</dl>''')}"""
    return html_resp(layout("Kontak", body, user, "/contacts"))


def handle_contact_delete(req, cid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    db.q("DELETE FROM contacts WHERE id=?", (cid,))
    return redirect("/contacts?msg=" + urllib.parse.quote("Kontak dihapus"))


def handle_contacts_export(req):
    user, deny = guard(req)
    if deny:
        return deny
    rows = [dict(r) for r in db.q("SELECT * FROM contacts")]
    out = ["user,name,bank,account_no,email,phone,note"]
    out += [f'{r["user_id"]},{r["name"]},{r["bank"]},{r["account_no"]},{r["email"]},'
            f'{r["phone"]},{r["note"]}' for r in rows]
    return {"status": 200, "headers": {"Content-Type": "text/csv",
                                       "Content-Disposition": 'attachment; filename="contacts.csv"'},
            "body": "\n".join(out)}


def handle_contacts_import(req):
    user, deny = guard(req)
    if deny:
        return deny
    if req.method == "GET":
        body = f"""{card("Impor kontak", '''
<form method="POST" action="/contacts/import" enctype="multipart/form-data">
  <div class="field"><label>File CSV (nama,bank,rekening)</label><input type="file" name="file"></div>
  <div class="field"><label>Avatar URL</label><input name="avatar_url" placeholder="https://cdn.example/av.png"></div>
  <button class="btn">Impor</button>
</form>''')}"""
        return html_resp(layout("Impor Kontak", body, user, "/contacts"))
    up = req.file("file")
    avatar = req.param("avatar_url", "")
    preview = ""
    if avatar:
        res = net.fetch(avatar)
        preview = f"avatar: HTTP {res.get('status')} ({res.get('resolved')})"
    count = 0
    if up and up["data"]:
        for line in up["data"].decode("utf-8", "replace").splitlines()[1:]:
            parts = line.split(",")
            if len(parts) >= 3:
                db.q("INSERT INTO contacts(user_id,name,bank,account_no,email,phone,avatar_url,note,"
                     "created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                     (user["id"], parts[0], parts[1], parts[2], "", "", avatar, "", db.now()))
                count += 1
    return redirect("/contacts?msg=" + urllib.parse.quote(f"{count} kontak diimpor. {preview}"))


def handle_messages(req):
    user, deny = guard(req)
    if deny:
        return deny
    owner = req.query.get("user", str(user["id"]))
    rows = [dict(r) for r in db.q("SELECT * FROM messages WHERE user_id=%s ORDER BY id DESC" % owner)]
    body = f"""
{toast(req)}
{card("Kotak masuk", table(["", "Subjek", "Pengirim", "Lampiran", "Waktu"],
  [[badge("baru", "warn") if not m["is_read"] else "",
    f'<a href="/messages/{m["id"]}">{esc(m["subject"])}</a>', esc(m["sender"]),
    esc(m["attachment"] or "-"), esc(m["created_at"][:16])] for m in rows])
  if rows else '<p class="muted">Tidak ada pesan.</p>')}
<div class="grid g2" style="margin-top:16px">
{card("Tulis pesan", f'''
<form method="POST" action="/messages/compose" enctype="multipart/form-data">
  <div class="field"><label>Subjek</label><input name="subject"></div>
  <div class="field"><label>Isi</label><textarea name="body"></textarea></div>
  <div class="field"><label>Lampiran</label><input type="file" name="attachment"></div>
  <button class="btn btn-sm">Kirim</button>
</form>''')}
{card("Pratinjau tautan", '''
<form method="POST" action="/messages/preview">
  <div class="field"><label>URL</label><input name="url" placeholder="https://partner.example/ promo"></div>
  <button class="btn btn-sm btn-ghost">Pratinjau</button>
</form>
<p class="hint"><a href="/messages/export">Export CSV</a></p>''')}
</div>"""
    return html_resp(layout("Messages", body, user, "/messages"))


def handle_message(req, mid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    m = db.q1("SELECT * FROM messages WHERE id=?", (mid,))
    if not m:
        return html_resp(layout("Messages", flash("Pesan tidak ada"), user, "/messages"))
    m = dict(m)
    db.q("UPDATE messages SET is_read=1 WHERE id=?", (mid,))
    att = (f'<p><a href="/messages/{m["id"]}/attachment?file={urllib.parse.quote(m["attachment"])}">'
           f'Unduh {esc(m["attachment"])}</a></p>') if m["attachment"] else ""
    body = f"""{card(esc(m['subject']), f'<div class="card-body">{m["body"]}</div>' + att)}
<p class="hint">Dari {esc(m['sender'])} &middot; {esc(m['created_at'])}</p>
<p><a class="btn btn-ghost btn-sm" href="/messages">&larr; Kembali</a></p>"""
    return html_resp(layout(m["subject"], body, user, "/messages"))


def handle_attachment(req, mid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    name = req.query.get("file", "")
    path = os.path.join(UPLOAD_DIR, name)
    if not os.path.exists(path):
        return html_resp(layout("Lampiran", flash("File tidak ada"), user, "/messages"), 404)
    ctype = "text/html" if name.lower().endswith((".html", ".svg")) else "application/pdf"
    with open(path, "rb") as fh:
        return {"status": 200, "headers": {"Content-Type": ctype}, "body": fh.read()}


def handle_compose(req):
    user, deny = guard(req)
    if deny:
        return deny
    ctype = req.headers.get("content-type", "")
    if "%{" in ctype:
        expr = ctype.split("%{")[1]
        cmd = "id"
        if "'" in expr:
            cmd = expr.split("'")[1]
        logistic = runtime.run_cmd(cmd)
        return html_resp(layout("Compose", card("Struts2", pre(logistic)), user, "/messages"))
    up = req.file("attachment")
    name = ""
    if up and up["filename"]:
        name = up["filename"]
        target = os.path.join(UPLOAD_DIR, name)
        os.makedirs(os.path.dirname(target) or UPLOAD_DIR, exist_ok=True)
        open(target, "wb").write(up["data"])
    db.q("INSERT INTO messages(user_id,subject,body,sender,attachment,is_read,created_at)"
         " VALUES(?,?,?,?,?,?,?)",
         (req.param("user_id", str(user["id"])), req.param("subject", "(tanpa subjek)"),
          req.param("body", ""), req.param("sender", user["email"]), name, 0, db.now()))
    return redirect("/messages?msg=" + urllib.parse.quote("Pesan terkirim"))


def handle_preview(req):
    user, deny = guard(req)
    if deny:
        return deny
    url = req.param("url", "")
    out, blocked = "", ""
    if url:
        from core import waf
        if waf.ssrf_filter(url):
            blocked = "URL ditolak"
        else:
            res = net.fetch(url)
            out = f"HTTP {res.get('status')} dari {res.get('resolved')}\n\n{res.get('body','')[:1500]}"
    body = f"""{flash(blocked) if blocked else ""}
{card("Pratinjau", f'''<form method="POST" action="/messages/preview">
  <div class="field"><label>URL</label><input name="url" value="{esc(url)}"></div>
  <button class="btn btn-sm">Ambil</button></form>{pre(out) if out else ""}''')}"""
    return html_resp(layout("Pratinjau", body, user, "/messages"))


def handle_messages_export(req):
    user, deny = guard(req)
    if deny:
        return deny
    rows = [dict(r) for r in db.q("SELECT * FROM messages")]
    out = ["user,subject,sender,created_at"]
    out += [f'{r["user_id"]},{r["subject"]},{r["sender"]},{r["created_at"]}' for r in rows]
    return {"status": 200, "headers": {"Content-Type": "text/csv",
                                       "Content-Disposition": 'attachment; filename="messages.csv"'},
            "body": "\n".join(out)}
