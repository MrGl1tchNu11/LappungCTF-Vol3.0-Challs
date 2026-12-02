import os
import urllib.parse

from core import db, net, runtime, web
from core.web import (badge, card, credit_card, esc, flash, html_resp, layout, pre,
                      redirect, rupiah, table)

from .common import BASE, UPLOAD_DIR, guard, toast


def handle_credit(req):
    user, deny = guard(req)
    if deny:
        return deny
    owner = req.query.get("user", str(user["id"]))
    rows = [dict(r) for r in db.q("SELECT * FROM cards WHERE user_id=%s" % owner)]
    tiles = ""
    for c in rows:
        tiles += card(f'{esc(c["holder"])} &middot; {esc(c["kind"])}', f'''
{credit_card(c["number"], c["holder"], c["expiry"])}
<dl class="kv" style="margin-top:14px">
  <dt>Nomor</dt><dd>{esc(c["number"])}</dd>
  <dt>CVV</dt><dd><strong>{esc(c["cvv"])}</strong></dd>
  <dt>Masa berlaku</dt><dd>{esc(c["expiry"])}</dd>
  <dt>Limit</dt><dd>{rupiah(c["limit_amount"])}</dd>
  <dt>Terpakai</dt><dd>{rupiah(c["used"])}</dd>
  <dt>Status</dt><dd>{badge(c["status"], "ok" if c["status"] == "active" else "bad")}</dd>
  {f'<dt>Catatan</dt><dd>{esc(c["notes"])}</dd>' if c.get("notes") else ""}
</dl>
<p style="margin:14px 0 0">
  <a class="btn btn-sm btn-ghost" href="/credit/{c["id"]}/txns">Transaksi</a>
  <a class="btn btn-sm btn-ghost" href="/credit/{c["id"]}/freeze">Bekukan</a>
  <a class="btn btn-sm btn-ghost" href="/credit/{c["id"]}/statement?file=statement-{c["id"]}.pdf">Statement</a>
</p>''')
    body = f"""
{toast(req)}
{('<div class="grid g2">' + tiles + "</div>") if rows else '<p class="muted">Belum ada kartu.</p>'}
<div class="card" style="margin-top:16px"><div class="card-head"><h3>Kelola kartu</h3></div>
<div class="card-body">
  <form method="POST" action="/credit/1/limit" class="row">
    <div class="field"><label>ID kartu</label><input name="card_id" value="1"></div>
    <div class="field"><label>Limit baru</label><input name="limit" placeholder="50000000"></div>
    <div class="field"><label>Nickname</label><input name="nickname" placeholder="Kartu utama"></div>
    <div style="flex:0 0 130px;display:flex;align-items:flex-end"><button class="btn btn-sm">Simpan</button></div>
  </form>
  <form method="POST" action="/credit/1/pin" class="row" style="margin-top:8px">
    <div class="field"><label>ID kartu</label><input name="card_id" value="1"></div>
    <div class="field"><label>PIN baru</label><input name="pin" placeholder="6 digit"></div>
    <div style="flex:0 0 130px;display:flex;align-items:flex-end"><button class="btn btn-sm btn-ghost">Ubah PIN</button></div>
  </form>
</div></div>"""
    return html_resp(layout("Cards", body, user, "/credit"))


def handle_card(req, cid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    c = db.q1("SELECT c.*, u.full_name FROM cards c LEFT JOIN users u ON u.id=c.user_id "
              "WHERE c.id=%s" % cid)
    if not c:
        return html_resp(layout("Cards", flash("Kartu tidak ditemukan"), user, "/credit"))
    c = dict(c)
    body = f"""{card(esc(c['holder']), f'''
{credit_card(c["number"], c["holder"], c["expiry"])}
<dl class="kv" style="margin-top:14px">
  <dt>Pemilik</dt><dd>{esc(c['full_name'])} (user_id {c['user_id']})</dd>
  <dt>Nomor</dt><dd>{esc(c['number'])}</dd>
  <dt>CVV</dt><dd>{esc(c['cvv'])}</dd>
  <dt>PIN</dt><dd>{esc(c['pin'])}</dd>
  <dt>Limit</dt><dd>{rupiah(c['limit_amount'])}</dd>
  <dt>Status</dt><dd>{badge(c['status'], 'ok')}</dd>
</dl>''')}"""
    return html_resp(layout("Kartu", body, user, "/credit"))


def handle_card_freeze(req, cid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    db.q("UPDATE cards SET status='blocked' WHERE id=?", (cid,))
    db.log(user["username"], "card-freeze", f"card={cid}")
    return redirect("/credit?msg=" + urllib.parse.quote("Kartu dibekukan"))


def handle_card_pin(req, cid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    target = req.param("card_id", cid)
    db.q("UPDATE cards SET pin=? WHERE id=?", (req.param("pin", "000000"), target))
    db.log(user["username"], "card-pin", f"card={target}")
    return redirect("/credit?msg=" + urllib.parse.quote("PIN diperbarui"))


def handle_card_limit(req, cid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    target = req.param("card_id", cid)
    limit = req.param("limit", "0")
    nick = req.param("nickname", "")
    db.q("UPDATE cards SET limit_amount=?, kind=? WHERE id=?", (limit, nick or "credit", target))
    db.log(user["username"], "card-limit", f"card={target} limit={limit}")
    return redirect("/credit?msg=" + urllib.parse.quote("Limit diperbarui"))


def handle_card_txns(req, cid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    rows = [dict(r) for r in db.q("SELECT * FROM card_txns WHERE card_id=%s ORDER BY id DESC" % cid)]
    body = f"""
{card("Transaksi kartu", table(["Merchant", "Nominal", "Waktu", "Status", "MCC"],
    [[esc(t["merchant"]), f'<span class="num">{rupiah(t["amount"])}</span>',
      esc(t["ts"]), badge(t["status"], "ok"), esc(t["mcc"])] for t in rows])
  if rows else '<p class="muted">Tidak ada transaksi.</p>')}"""
    return html_resp(layout("Transaksi Kartu", body, user, "/credit"))


def handle_card_statement(req, cid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    name = req.query.get("file", "statement.pdf")
    path = os.path.join(UPLOAD_DIR, name)
    if os.path.exists(path):
        with open(path, "rb") as fh:
            return {"status": 200, "headers": {"Content-Type": "application/pdf"}, "body": fh.read()}
    return {"status": 200, "headers": {"Content-Type": "text/plain"},
            "body": runtime.read_file("/" + os.path.normpath(name))}


def handle_loans(req):
    user, deny = guard(req)
    if deny:
        return deny
    owner = req.query.get("user", str(user["id"]))
    rows = [dict(r) for r in db.q("SELECT l.*, u.full_name FROM loans l LEFT JOIN users u "
                                  "ON u.id=l.user_id WHERE l.user_id=%s" % owner)]
    body = f"""
{toast(req)}
<div class="grid g3">
  <div class="stat"><div class="stat-label">Plafon</div><div class="stat-value">{rupiah(75000000)}</div></div>
  <div class="stat"><div class="stat-label">Bunga mulai</div><div class="stat-value">9,8%</div></div>
  <div class="stat"><div class="stat-label">Tenor maks</div><div class="stat-value">24 bln</div></div>
</div>
<div class="section-title">Pengajuan</div>
{card("Riwayat", table(["ID", "Nasabah", "Pokok", "Bunga", "Tenor", "Status", ""],
  [[f'<a href="/loans/{l["id"]}">#{l["id"]}</a>', esc(l["full_name"]),
    f'<span class="num">{rupiah(l["principal"])}</span>', f'{l["rate"]}%', f'{l["tenor"]} bln',
    badge(l["status"], "ok" if l["status"] == "approved" else "warn"),
    f'<a class="btn btn-sm btn-ghost" href="/loans/{l["id"]}">Detail</a>'] for l in rows])
  if rows else '<p class="muted">Belum ada pengajuan.</p>')}
<div class="card-body"><a class="btn" href="/loans/apply">Ajukan pinjaman</a></div>"""
    return html_resp(layout("Loans", body, user, "/loans"))


def handle_loan_apply(req):
    user, deny = guard(req)
    if deny:
        return deny
    if req.method == "GET":
        body = f"""
{card("Pengajuan pinjaman", f'''
<form method="POST" action="/loans/apply">
  <input type="hidden" name="user_id" value="{user['id']}">
  <div class="row">
    <div class="field"><label>Pokok</label><input name="principal" placeholder="10000000"></div>
    <div class="field"><label>Tenor (bulan)</label><select name="tenor">
      <option>3</option><option>6</option><option>12</option><option>24</option></select></div>
    <div class="field"><label>Bunga (%)</label><input name="rate" value="10.5"></div>
  </div>
  <div class="row">
    <div class="field"><label>Tujuan</label><input name="purpose"></div>
    <div class="field"><label>Agunan</label><input name="collateral"></div>
  </div>
  <button class="btn">Kirim</button>
</form>''')}"""
        return html_resp(layout("Ajukan Pinjaman", body, user, "/loans"))
    try:
        principal = float(req.param("principal", "0") or 0)
    except ValueError:
        principal = 0.0
    db.q("INSERT INTO loans(user_id,principal,rate,tenor,purpose,collateral,status,created_at)"
         " VALUES(?,?,?,?,?,?,?,?)",
         (req.param("user_id", str(user["id"])), principal, req.param("rate", "10.5"),
          req.param("tenor", "6"), req.param("purpose", ""), req.param("collateral", ""),
          req.param("status", "submitted"), db.now()))
    lid = db.scalar("SELECT MAX(id) FROM loans")
    return redirect(f"/loans/{int(lid)}?msg=" + urllib.parse.quote("Pengajuan diterima"))


def handle_loan(req, lid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    err = ""
    try:
        l = db.q1("SELECT l.*, u.full_name FROM loans l LEFT JOIN users u ON u.id=l.user_id "
                  "WHERE l.id=%s" % lid)
    except Exception as e:
        l, err = None, str(e)
    if not l:
        return html_resp(layout("Loans", flash(err or "Tidak ditemukan"), user, "/loans"))
    l = dict(l)
    pays = [dict(r) for r in db.q("SELECT * FROM loan_payments WHERE loan_id=?", (l["id"],))]
    body = f"""
{toast(req)}
{flash(err) if err else ""}
<div class="grid g2">
{card(f"Pinjaman #{l['id']}", f'''
<dl class="kv">
  <dt>Nasabah</dt><dd>{esc(l['full_name'])} (user_id {l['user_id']})</dd>
  <dt>Pokok</dt><dd><strong>{rupiah(l['principal'])}</strong></dd>
  <dt>Bunga</dt><dd>{l['rate']}% / tahun</dd>
  <dt>Tenor</dt><dd>{l['tenor']} bulan</dd>
  <dt>Tujuan</dt><dd>{esc(l['purpose'])}</dd>
  <dt>Agunan</dt><dd>{esc(l['collateral'])}</dd>
  <dt>Status</dt><dd>{badge(l['status'], 'ok' if l['status'] == 'approved' else 'warn')}</dd>
</dl>
<div class="row" style="margin-top:14px">
  <form method="POST" action="/loans/{l['id']}/approve" style="display:inline">
    <button class="btn btn-sm" name="action" value="approve">Setujui</button>
    <button class="btn btn-sm btn-danger" name="action" value="reject">Tolak</button>
  </form>
</div>''')}
{card("Jadwal angsuran", table(["Jatuh tempo", "Nominal", "Pokok", "Bunga", "Status"],
  [[esc(p["due_date"]), rupiah(p["amount"]), rupiah(p["principal"]), rupiah(p["interest"]),
    badge(p["status"], "ok" if p["status"] == "paid" else "warn")] for p in pays])
  if pays else '<p class="muted">Belum ada jadwal.</p>')}
</div>
<div class="grid g2" style="margin-top:16px">
{card("Bayar angsuran", f'''
<form method="POST" action="/loans/{l['id']}/pay">
  <div class="field"><label>ID angsuran</label><input name="payment_id" value="1"></div>
  <div class="field"><label>Nominal</label><input name="amount" placeholder="4583333"></div>
  <button class="btn btn-sm">Bayar</button>
</form>''')}
{card("Dokumen", f'''
<form method="POST" action="/loans/{l['id']}/docs" enctype="multipart/form-data">
  <div class="field"><label>Unggah dokumen pendukung</label><input type="file" name="doc"></div>
  <button class="btn btn-sm btn-ghost">Unggah</button>
</form>
<p class="hint">Dokumen: <a href="/loans/docs?file=slip-gaji.pdf">slip-gaji.pdf</a></p>''')}
</div>"""
    return html_resp(layout("Pinjaman", body, user, "/loans"))


def handle_loan_approve(req, lid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    action = req.param("action", "approve")
    l = db.q1("SELECT * FROM loans WHERE id=?", (lid,))
    if not l:
        return redirect("/loans?msg=" + urllib.parse.quote("Tidak ditemukan"))
    status = "approved" if action == "approve" else "rejected"
    db.q("UPDATE loans SET status=?, approver_id=?, decided_at=? WHERE id=?",
         (status, user["id"], db.now(), lid))
    if action == "approve":
        db.set_balance(l["user_id"], db.balance_of(l["user_id"]) + float(l["principal"]))
        db.q("UPDATE loans SET disbursed_at=? WHERE id=?", (db.now(), lid))
    db.log(user["username"], "loan-" + action, f"loan={lid} amount={l['principal']}")
    return redirect(f"/loans/{lid}?msg=" + urllib.parse.quote("Status diperbarui"))


def handle_loan_pay(req, lid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    pid = req.param("payment_id", "1")
    try:
        amount = float(req.param("amount", "0") or 0)
    except ValueError:
        amount = 0.0
    p = db.q1("SELECT * FROM loan_payments WHERE id=?", (pid,))
    if p:
        db.q("UPDATE loan_payments SET status='paid', paid_at=?, amount=? WHERE id=?",
             (db.now(), amount, pid))
        db.set_balance(user["id"], db.balance_of(user["id"]) - amount)
    return redirect(f"/loans/{lid}?msg=" + urllib.parse.quote("Pembayaran dicatat"))


def handle_loan_docs(req, lid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    up = req.file("doc")
    name = ""
    if up and up["filename"]:
        name = up["filename"]
        target = os.path.join(UPLOAD_DIR, name)
        os.makedirs(os.path.dirname(target) or UPLOAD_DIR, exist_ok=True)
        open(target, "wb").write(up["data"])
        db.log(user["username"], "loan-doc", f"loan={lid} file={name}")
    return redirect(f"/loans/{lid}?msg=" + urllib.parse.quote("Dokumen diunggah"))


def handle_loan_doc_get(req):
    f = req.query.get("file", "")
    path = os.path.join(UPLOAD_DIR, f)
    if not os.path.exists(path):
        return html_resp(layout("Dokumen", flash("Dokumen tidak ada"), None, ""), 404)
    with open(path, "rb") as fh:
        return {"status": 200, "headers": {"Content-Type": "application/pdf"}, "body": fh.read()}


def handle_invest(req):
    user, deny = guard(req)
    if deny:
        return deny
    owner = req.query.get("user", str(user["id"]))
    holdings = [dict(r) for r in db.q("SELECT * FROM holdings WHERE user_id=%s" % owner)]
    orders = [dict(r) for r in db.q("SELECT * FROM orders WHERE user_id=%s ORDER BY id DESC" % owner)]
    total = sum(h["units"] * h["price"] for h in holdings)
    body = f"""
{toast(req)}
<div class="grid g3">
  <div class="stat"><div class="stat-label">Nilai portofolio</div><div class="stat-value">{rupiah(total)}</div></div>
  <div class="stat"><div class="stat-label">Posisi</div><div class="stat-value">{len(holdings)}</div></div>
  <div class="stat"><div class="stat-label">Order terbuka</div>
    <div class="stat-value">{len([o for o in orders if o["status"] == "pending"])}</div></div>
</div>
<div class="section-title">Portofolio</div>
{card("Holdings", table(["Simbol", "Nama", "Unit", "Avg", "Harga", "Nilai", "Status"],
  [[esc(h["symbol"]), esc(h["name"]), f'{h["units"]:.0f}', rupiah(h["avg_price"]),
    rupiah(h["price"]), rupiah(h["units"] * h["price"]), badge(h["status"], "ok")]
   for h in holdings]) if holdings else '<p class="muted">Belum ada posisi.</p>')}
<div class="grid g2" style="margin-top:16px">
{card("Beli / jual", '''
<form method="POST" action="/invest/buy" class="row">
  <div class="field"><label>Beli simbol</label><input name="symbol" value="BBCA"></div>
  <div class="field"><label>Unit</label><input name="units" value="1"></div>
  <div class="field"><label>Harga</label><input name="price" value="9850"></div>
  <div style="flex:0 0 100px;display:flex;align-items:flex-end"><button class="btn btn-sm">Beli</button></div>
</form>
<form method="POST" action="/invest/sell" class="row">
  <div class="field"><label>Jual simbol</label><input name="symbol" value="BBCA"></div>
  <div class="field"><label>Unit</label><input name="units" value="1"></div>
  <div class="field"><label>Harga</label><input name="price" value="9850"></div>
  <div style="flex:0 0 100px;display:flex;align-items:flex-end"><button class="btn btn-sm btn-ghost">Jual</button></div>
</form>''')}
{card("Order", table(["ID", "Simbol", "Side", "Unit", "Harga", "Status", ""],
  [[o["id"], esc(o["symbol"]), esc(o["side"]), f'{o["units"]:.0f}', rupiah(o["price"]),
    badge(o["status"], "ok" if o["status"] == "filled" else "warn"),
    f'<a class="btn btn-sm btn-ghost" href="/invest/orders/{o["id"]}">Detail</a>'] for o in orders])
  if orders else '<p class="muted">Belum ada order.</p>')}
</div>
<p style="margin-top:14px"><a class="btn btn-ghost btn-sm" href="/invest/export">Export portofolio</a>
<a class="btn btn-ghost btn-sm" href="/invest/quote?src=https://api.pasar.id/quote/BBCA">Cek harga</a></p>"""
    return html_resp(layout("Investments", body, user, "/invest"))


def _order(req, side):
    user, deny = guard(req)
    if deny:
        return deny
    symbol = req.param("symbol", "").upper()
    try:
        units = float(req.param("units", "0") or 0)
    except ValueError:
        units = 0.0
    try:
        price = float(req.param("price", "0") or 0)
    except ValueError:
        price = 0.0
    note = runtime.render_template(req.param("note", ""), {"user": user}) if req.param("note") else ""
    db.q("INSERT INTO orders(user_id,symbol,side,units,price,status,created_at)"
         " VALUES(?,?,?,?,?,?,?)",
         (req.param("user_id", str(user["id"])), symbol, side, units, price,
          req.param("status", "filled"), db.now()))
    if side == "buy":
        h = db.q1("SELECT * FROM holdings WHERE user_id=? AND symbol=?", (user["id"], symbol))
        if h:
            db.q("UPDATE holdings SET units=units+?, price=? WHERE id=?", (units, price, h["id"]))
        else:
            db.q("INSERT INTO holdings(user_id,symbol,name,units,avg_price,price,status)"
                 " VALUES(?,?,?,?,?,?,?)", (user["id"], symbol, symbol, units, price, price, "active"))
        db.set_balance(user["id"], db.balance_of(user["id"]) - units * price)
    else:
        db.q("UPDATE holdings SET units=units-? WHERE user_id=? AND symbol=?", (units, user["id"], symbol))
        db.set_balance(user["id"], db.balance_of(user["id"]) + units * price)
    return redirect("/invest?msg=" + urllib.parse.quote(f"Order {side} diterima"))


def handle_invest_buy(req):
    return _order(req, "buy")


def handle_invest_sell(req):
    return _order(req, "sell")


def handle_order(req, oid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    o = db.q1("SELECT o.*, u.full_name FROM orders o LEFT JOIN users u ON u.id=o.user_id "
              "WHERE o.id=%s" % oid)
    if not o:
        return html_resp(layout("Order", flash("Order tidak ditemukan"), user, "/invest"))
    o = dict(o)
    body = f"""{card(f"Order #{o['id']}", f'''
<dl class="kv">
  <dt>Nasabah</dt><dd>{esc(o['full_name'])} (user_id {o['user_id']})</dd>
  <dt>Simbol</dt><dd>{esc(o['symbol'])}</dd>
  <dt>Side</dt><dd>{esc(o['side'])}</dd>
  <dt>Unit</dt><dd>{o['units']:.0f}</dd>
  <dt>Harga</dt><dd>{rupiah(o['price'])}</dd>
  <dt>Status</dt><dd>{badge(o['status'], 'ok')}</dd>
  <dt>Waktu</dt><dd>{esc(o['created_at'])}</dd>
</dl>''')}"""
    return html_resp(layout("Order", body, user, "/invest"))


def handle_quote(req):
    user, deny = guard(req)
    if deny:
        return deny
    src = req.query.get("src", "")
    out, blocked = "", ""
    if src:
        if waf_blocked(src):
            blocked = "sumber tidak diizinkan"
        else:
            res = net.fetch(src)
            out = f"HTTP {res.get('status')} dari {res.get('resolved')}\n\n{res.get('body','')[:1200]}"
    body = f"""{flash(blocked) if blocked else ""}
{card("Harga pasar", f'''<form method="GET" action="/invest/quote">
  <div class="field"><label>Feed URL</label><input name="src" value="{escape(src)}"></div>
  <button class="btn btn-sm">Ambil</button></form>{pre(out) if out else ""}''')}"""
    return html_resp(layout("Quote", body, user, "/invest"))


def handle_invest_export(req):
    user, deny = guard(req)
    if deny:
        return deny
    rows = [dict(r) for r in db.q("SELECT * FROM holdings")]
    out = ["user,symbol,units,avg_price,price"]
    out += [f'{r["user_id"]},{r["symbol"]},{r["units"]},{r["avg_price"]},{r["price"]}' for r in rows]
    return {"status": 200, "headers": {"Content-Type": "text/csv",
                                       "Content-Disposition": 'attachment; filename="portfolio.csv"'},
            "body": "\n".join(out)}


def waf_blocked(url):
    from core import waf
    return waf.ssrf_filter(url)


def escape(s):
    return esc(s)
