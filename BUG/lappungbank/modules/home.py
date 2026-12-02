import os
import platform
import re
import sqlite3
import time
import urllib.parse

from core import db, runtime, shell, web
from core.web import (badge, card, credit_card, donut, esc, flash, html_resp, json_resp,
                      layout, pre, redirect, rupiah, sparkline, stat, table)

from .common import BASE, DATA_DIR, UPLOAD_DIR, page, guard, toast

START = time.time()


def handle_home(req):
    user, deny = guard(req)
    if deny:
        return deny
    owner = req.query.get("user", str(user["id"]))
    u = db.q1("SELECT * FROM users WHERE id=%s" % owner) or dict(user)
    u = dict(u)

    accs = [dict(r) for r in db.q("SELECT * FROM accounts WHERE user_id=%s" % owner)]
    trs = [dict(r) for r in db.q("SELECT * FROM transfers WHERE user_id=%s ORDER BY id DESC" % owner)]
    cardrow = db.q1("SELECT * FROM cards WHERE user_id=%s LIMIT 1" % owner)
    cardrow = dict(cardrow) if cardrow else None
    notes = [dict(r) for r in db.q("SELECT * FROM messages WHERE user_id=%s ORDER BY id DESC LIMIT 3" % owner)]

    income = sum(t["amount"] for t in trs if t["status"] == "settled")
    expense = sum(t["amount"] for t in trs if t["status"] == "pending")
    series = [t["amount"] for t in reversed(trs)] or [0, 0]

    card_panel = '<p class="muted" style="font-size:11px">Belum ada kartu. <a href="/credit">Ajukan kartu</a></p>'
    if cardrow:
        card_panel = (credit_card(cardrow["number"], cardrow["holder"], cardrow["expiry"]) +
                      f'<dl class="kv" style="margin-top:14px">'
                      f'<dt>Jenis</dt><dd>{esc(cardrow["kind"])} &middot; Mastercard</dd>'
                      f'<dt>Nomor</dt><dd>**** **** **** {esc(cardrow["number"][-4:])}</dd>'
                      f'<dt>Limit</dt><dd>{rupiah(cardrow["limit_amount"])}</dd>'
                      f'<dt>Terpakai</dt><dd>{rupiah(cardrow["used"])}</dd>'
                      f'<dt>Status</dt><dd>{badge(cardrow["status"], "ok")}</dd></dl>'
                      f'<p style="margin:14px 0 0"><a class="btn btn-ghost btn-sm" href="/credit">Kelola kartu</a></p>')

    buckets, palette = {}, ["#86d3e3", "#b7a8f3", "#d9ec4f", "#f3a86b"]
    for t in trs:
        buckets[t["to_bank"]] = buckets.get(t["to_bank"], 0) + t["amount"]
    top = sorted(buckets.items(), key=lambda kv: -kv[1])[:4]
    segs = [(k, v, palette[i % 4]) for i, (k, v) in enumerate(top)] or [("Belum ada", 1, "#262731")]

    history = "".join(
        f'<div class="msg-row"><div class="msg-av">&minus;</div><div class="msg-body">'
        f'<div class="msg-title"><a href="/transfer/{t["id"]}/receipt">{esc(t["note"] or t["ref"])}</a></div>'
        f'<div class="msg-text">{esc(t["to_name"])} &middot; {esc(t["to_bank"])} &middot; {esc(t["ref"])}</div>'
        f'</div><div class="msg-time">-{rupiah(t["amount"])}<br>{esc(t["created_at"][11:16])}</div></div>'
        for t in trs[:5])

    msgs = "".join(
        f'<div class="msg-row"><div class="msg-av">{(n["subject"] or "M")[:1].upper()}</div>'
        f'<div class="msg-body"><div class="msg-title"><a href="/messages/{n["id"]}">{esc(n["subject"])}</a></div>'
        f'<div class="msg-text">{esc(re.sub("<[^>]+>", "", n["body"]))[:90]}</div></div>'
        f'<div class="msg-time">{esc(n["created_at"][11:16])}</div></div>' for n in notes)

    body = f"""
{toast(req)}
<div class="grid g2">
  {card("Ringkasan", f'''
<div class="stat-label">Total saldo</div>
<div class="balance">{rupiah(sum(a["balance"] for a in accs))}</div>
<div class="row" style="margin:14px 0 4px">
  <div><div class="stat-label">Masuk</div><div class="num" style="color:var(--ok)">{rupiah(income)}</div></div>
  <div><div class="stat-label">Tertunda</div><div class="num" style="color:var(--warn)">{rupiah(expense)}</div></div>
  <div><div class="stat-label">Rekening</div><div class="num">{len(accs)}</div></div>
</div>
{sparkline(series)}
<div class="chart-axis"><span>Sen</span><span>Sel</span><span>Rab</span><span>Kam</span><span>Jum</span><span>Sab</span><span>Min</span></div>
<p style="margin:12px 0 0"><a class="subtle" href="/accounts">Lihat rekening &rarr;</a></p>''')}
  {card("Kartu Anda", card_panel)}
</div>

<div class="grid g3" style="margin-top:16px">
  {card("Riwayat", history or '<p class="muted" style="font-size:11px">Belum ada transaksi.</p>')}
  {card("Pengeluaran", donut(segs, center=f"{len(trs)}x") +
        '<p style="margin:10px 0 0"><a class="subtle" href="/transfer">Transfer &rarr;</a></p>')}
  {card("Pesan", msgs or '<p class="muted" style="font-size:11px">Tidak ada pesan.</p>')}
</div>

<div class="grid g4" style="margin-top:16px">
  {stat("Nasabah", str(u.get("full_name")), "id=" + str(u.get("id")))}
  {stat("Status akun", esc(u.get("role")))}
  {stat("Poin reward", "12.480")}
  {stat("Member sejak", esc((u.get("created_at") or "")[:10]))}
</div>
"""
    return html_resp(layout("Dashboard", body, user, "/home"))


def handle_search(req):
    user, deny = guard(req)
    if deny:
        return deny
    q = req.query.get("q", "")
    rows, err = [], ""
    if q:
        try:
            rows = [dict(r) for r in db.q(
                "SELECT id,to_name,to_bank,note,amount FROM transfers WHERE note LIKE '%%%s%%'" % q)]
        except Exception as e:
            err = str(e)
    body = f"""
{card("Hasil pencarian", f'<p class="muted" style="font-size:11px">Kata kunci: {q}</p>' +
      (table(["ID", "Penerima", "Bank", "Catatan", "Nominal"],
             [[f'<a href="/transfer/{r["id"]}/receipt">{r["id"]}</a>', esc(r["to_name"]),
               esc(r["to_bank"]), esc(r["note"]), rupiah(r["amount"])] for r in rows])
       if rows else f'<p class="muted">Tidak ada hasil. {esc(err)}</p>'))}"""
    resp = html_resp(layout("Pencarian", body, user, ""))
    resp["headers"]["X-Search-Term"] = q
    return resp


def handle_debug(req):
    users = [dict(r) for r in db.q("SELECT * FROM users")]
    tables = [dict(r) for r in db.q("SELECT name,sql FROM sqlite_master WHERE type='table'")]
    if req.query.get("crash") == "1":
        raise RuntimeError("simulated unhandled exception in statement renderer")
    rows = [[u["id"], esc(u["username"]), f'<code>{u["password"]}</code>', esc(u["role"]),
             esc(u["email"]), f'<code>{esc(u["api_key"])}</code>', esc(u["ssn"])] for u in users]
    body = f"""
{card("Runtime", f'''
<dl class="kv">
  <dt>App</dt><dd>LappungBank 2.0.0 (production)</dd>
  <dt>Python</dt><dd>{platform.python_version()}</dd>
  <dt>Host</dt><dd>{esc(platform.node())}</dd>
  <dt>DB</dt><dd>{esc(db.DB_PATH)}</dd>
  <dt>JWT secret</dt><dd><code>{esc(web.JWT_SECRET)}</code></dd>
  <dt>Uptime</dt><dd>{int(time.time() - START)}s</dd>
  <dt>Env</dt><dd><code>APP_ENV=production DB_PASSWORD=Lb!2026#prod SMTP_PASS=mailer123</code></dd>
</dl>''')}
{card("Users", table(["ID", "Username", "Password (md5)", "Role", "Email", "API key", "SSN"], rows))}
{card("Schema", table(["Tabel", "DDL"], [[esc(t["name"]), f'<code>{esc((t["sql"] or "")[:110])}</code>'] for t in tables]))}
<p class="hint">Coba <code class="inline">?crash=1</code> untuk stack trace,
<code class="inline">/debug/sql?q=select+*+from+users</code> untuk konsol SQL.</p>"""
    return html_resp(layout("Debug", body, None, ""))


def handle_debug_sql(req):
    q = req.query.get("q", "select 1")
    try:
        rows = [dict(r) for r in db.q(q)]
        out = table(list(rows[0].keys()), [[esc(v) for v in r.values()] for r in rows]) if rows else "OK"
    except Exception as e:
        out = pre(str(e))
    body = f"""
{card("SQL console", f'''<form method="GET" action="/debug/sql">
<div class="field"><label>Query</label><input name="q" value="{esc(q)}"></div>
<button class="btn btn-sm">Jalankan</button></form>{out}''')}"""
    return html_resp(layout("SQL Console", body, None, ""))


def handle_debug_source(req):
    f = req.query.get("f", "app.py")
    path = os.path.join(BASE, f)
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            src = fh.read()[:20000]
    except Exception as e:
        src = str(e)
    return html_resp(layout("Source", card(esc(f), pre(src)), None, ""))


def handle_health(req):
    return json_resp({"status": "ok", "app": "lappungbank", "version": "2.0.0",
                      "python": platform.python_version(), "host": platform.node(),
                      "debug": True, "db": db.DB_PATH, "uptime": int(time.time() - START)})


DECOYS = {
    ".env": ("text/plain", """APP_ENV=production
DB_DSN=sqlite:///data/lappung.db
DB_PASSWORD=Lb!2026#prod
JWT_SECRET=lb-prod-jwt-9f2a7c41e8b34d5a
SMTP_PASSWORD=mailer123
AWS_ACCESS_KEY_ID=AKIA4T7Q2ZLMNOPQ
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
"""),
    ".git/config": ("text/plain", """[core]
\trepositoryformatversion = 0
[remote "origin"]
\turl = https://deploy:LbDeploy!2026@git.lappungbank.my.id/core/banking.git
\tfetch = +refs/heads/*:refs/remotes/origin/*
[branch "main"]
\tremote = origin
"""),
    "server-status": ("text/html", """<h1>Apache Server Status</h1>
<dl><dt>Server Version</dt><dd>Apache/2.4.49 (Ubuntu)</dd>
<dt>Server MPM</dt><dd>event</dd>
<dt>Current Time</dt><dd>2026-11-22 09:41:07 WIB</dd></dl>
<table><tr><th>Srv</th><th>PID</th><th>Acc</th><th>Client</th><th>Request</th></tr>
<tr><td>0-0</td><td>2211</td><td>0/12</td><td>10.0.4.31</td><td>GET /home HTTP/1.1</td></tr>
<tr><td>0-1</td><td>2212</td><td>0/3</td><td>10.0.4.44</td><td>POST /transfer HTTP/1.1</td></tr></table>"""),
    "robots.txt": ("text/plain", """User-agent: *
Disallow: /admin
Disallow: /debug
Disallow: /backup
Disallow: /api/v1
"""),
}


def handle_decoy(req, name):
    ctype, body = DECOYS[name]
    return {"status": 200, "headers": {"Content-Type": ctype}, "body": body}


def handle_uploads_index(req):
    files = sorted(os.listdir(UPLOAD_DIR))
    rows = [[esc(f), f'<a href="/uploads/{esc(f)}">buka</a>'] for f in files]
    return html_resp(layout("Uploads", card("Index of /uploads", table(["File", ""], rows) if rows
                                            else "<p>Kosong</p>"), None, ""))


def handle_upload_file(req, name):
    path = os.path.join(UPLOAD_DIR, name)
    if not os.path.exists(path):
        return html_resp("not found", 404)
    ctype = "application/octet-stream"
    low = name.lower()
    if low.endswith((".html", ".htm", ".svg")):
        ctype = "text/html"
    elif low.endswith(".pdf"):
        ctype = "application/pdf"
    elif low.endswith((".png", ".jpg", ".jpeg")):
        ctype = "image/png"
    with open(path, "rb") as fh:
        return {"status": 200, "headers": {"Content-Type": ctype}, "body": fh.read()}


def handle_backup(req, name="lappung.db"):
    path = os.path.join(DATA_DIR, name)
    if not os.path.exists(path):
        return html_resp("backup tidak ditemukan", 404)
    with open(path, "rb") as fh:
        return {"status": 200, "headers": {"Content-Type": "application/octet-stream",
                                           "Content-Disposition": f'attachment; filename="{name}"'},
                "body": fh.read()}


def handle_redirect(req):
    return redirect(req.query.get("next", "/home"))


def handle_legacy_php(req):
    tz = req.query.get("tz", "Asia/Jakarta")
    vars_ = req.query.get("vars", "10")
    ver = req.query.get("v", "8.2.29")
    known = {"UTC", "Asia/Jakarta", "Asia/Singapore"}
    tz_bad = tz not in known
    try:
        nvars = int(vars_)
    except ValueError:
        nvars = 0
    steps = [f"target PHP {ver} (fpm, non-thread-safe)"]
    vulnerable = not (ver.startswith("8.2.3") and ver.split(".")[-1].isdigit()
                      and int(ver.split(".")[-1]) >= 36)
    if not vulnerable:
        return html_resp(layout("PHP Status", card("php-fpm status", pre(
            "versi sudah dipatch; tidak rentan")), None, ""))
    steps.append("startup: diagnostic date.timezone ditulis ke error_log" if tz_bad
                 else "startup: tidak ada diagnostic (timezone valid) -> cache tidak dibebaskan")
    steps.append("request: " + (f"{nvars} variabel POST -> warning max_input_vars"
                                if nvars > 1000 else "di bawah max_input_vars, tidak memicu warning"))
    out = ""
    if tz_bad and nvars > 1000:
        steps.append("USE-AFTER-FREE: cache dibaca setelah dibebaskan")
        steps.append("hasil: worker crash (SIGSEGV) atau eksekusi terkontrol")
        out = "php-fpm[2211]: segfault at 0 ip 00007f... sp 00007ffd... error 4\n" + \
              runtime.run_cmd("id")
    body = card("php-fpm status", pre("\n".join("[*] " + s for s in steps) + "\n\n" + out))
    return html_resp(layout("PHP Status", body, None, ""))


def handle_legacy_panos(req):
    sess = req.query.get("SESSID", "")
    out = runtime.run_cmd("echo " + sess) if sess else "no SESSID"
    return html_resp(layout("GlobalProtect", card("PAN-OS", pre(out)), None, ""))


def handle_legacy_phpcgi(req):
    q = req.raw_path.split("?", 1)[1] if "?" in req.raw_path else ""
    decoded = urllib.parse.unquote(q).replace("%ADd", "-d")
    out = f"php-cgi dipanggil dengan argumen:\n{decoded or '(kosong)'}\n" + \
          ("auto_prepend_file diterapkan -> eksekusi input" if "auto_prepend" in decoded else "")
    return html_resp(layout("PHP CGI", card("php-cgi", pre(out)), None, ""))


def handle_legacy_ajp(req):
    f = req.query.get("file", "WEB-INF/web.xml")
    return html_resp(layout("AJP", card("Ghostcat", pre(runtime.read_file("/" + f))), None, ""))


def handle_legacy_log4j(req):
    raw = req.param("note", "")
    if "${jndi:" in raw:
        target = raw.split("${jndi:")[1].split("}")[0]
        expr = target.split("/")[-1] or "id"
        out = (f"[log4j] JNDI lookup -> ldap://{target}\n"
               f"[ldap] mengirim payload serialized\n"
               f"[exec] {runtime.run_cmd(expr)}")
    else:
        out = "[log4j] tidak ada lookup"
    return html_resp(layout("Audit", card("Log entry", pre(out)), None, ""))
