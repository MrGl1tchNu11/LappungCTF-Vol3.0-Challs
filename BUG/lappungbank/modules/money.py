import os
import urllib.parse

from core import db, net, runtime, waf, web
from core.web import (badge, card, esc, flash, html_resp, json_resp, layout, pre, redirect,
                      rupiah, table)

from .common import BASE, DATA_DIR, UPLOAD_DIR, guard, page, toast


def handle_accounts(req):
    user, deny = guard(req)
    if deny:
        return deny
    kind = req.query.get("type", "")
    err = ""
    try:
        if kind:
            rows = [dict(r) for r in db.q(
                "SELECT id,user_id,type,number,balance,status,branch FROM accounts "
                "WHERE user_id=%s AND type='%s'" % (user["id"], kind))]
        else:
            rows = [dict(r) for r in db.q(
                "SELECT id,user_id,type,number,balance,status,branch FROM accounts "
                "WHERE user_id=?", (user["id"],))]
    except Exception as e:
        rows, err = [], str(e)

    body = f"""
{toast(req)}
{flash(err) if err else ""}
{card("Rekening saya", table(
    ["ID", "Jenis", "Nomor", "Saldo", "Status", "Cabang", ""],
    [[f'<a href="/accounts/{a["id"]}">#{a["id"]}</a>', esc(a["type"]), esc(a["number"]),
      f'<span class="num">{rupiah(a["balance"])}</span>', badge(a["status"], "ok"),
      esc(a["branch"]), f'<a class="btn btn-sm btn-ghost" href="/accounts/{a["id"]}/statement">Statement</a>']
     for a in rows]) if rows else '<p class="muted">Tidak ada rekening.</p>')}

<div class="grid g2" style="margin-top:16px">
{card("Tambah rekening", f'''
<form method="POST" action="/accounts/import">
  <div class="field"><label>Impor mutasi dari URL bank mitra</label>
    <input name="url" placeholder="https://partner.example/mutasi.xml"></div>
  <div class="field"><label>atau unggah file XML</label><input type="file" name="file"></div>
  <button class="btn">Impor</button>
</form>''')}
{card("Export", '''<p class="muted" style="font-size:11.5px">Unduh seluruh mutasi untuk pembukuan.</p>
<p><a class="btn btn-ghost btn-sm" href="/accounts/export">Export CSV</a></p>''')}
</div>"""
    return html_resp(layout("Accounts", body, user, "/accounts"))


def handle_account(req, aid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    a = db.q1("SELECT a.*, u.full_name, u.username FROM accounts a LEFT JOIN users u "
              "ON u.id=a.user_id WHERE a.id=%s" % aid)
    if not a:
        return html_resp(layout("Rekening", flash("Rekening tidak ditemukan"), user, "/accounts"))
    a = dict(a)
    trs = [dict(r) for r in db.q("SELECT * FROM transfers WHERE from_account=%s ORDER BY id DESC LIMIT 8" % aid)]
    body = f"""
{toast(req)}
<div class="grid g2">
{card("Detail rekening", f'''
<dl class="kv">
  <dt>Pemilik</dt><dd>{esc(a['full_name'])} ({esc(a['username'])}, user_id {a['user_id']})</dd>
  <dt>Jenis</dt><dd>{esc(a['type'])}</dd>
  <dt>Nomor</dt><dd>{esc(a['number'])}</dd>
  <dt>IBAN</dt><dd>{esc(a['iban'])}</dd>
  <dt>Saldo</dt><dd><strong>{rupiah(a['balance'])}</strong></dd>
  <dt>Cabang</dt><dd>{esc(a['branch'])}</dd>
  <dt>Dibuka</dt><dd>{esc(a['opened_at'][:10])}</dd>
  <dt>Status</dt><dd>{badge(a['status'], 'ok')}</dd>
</dl>
<form method="POST" action="/accounts/{a['id']}" style="margin-top:14px">
  <div class="field"><label>Ubah saldo (administratif)</label><input name="balance" value="{a['balance']}"></div>
  <button class="btn btn-sm">Simpan</button>
</form>''')}
{card("Mutasi terakhir", table(["Ref", "Penerima", "Nominal", "Status"],
      [[esc(t["ref"]), esc(t["to_name"]), rupiah(t["amount"]), badge(t["status"], "ok")] for t in trs])
      if trs else '<p class="muted">Belum ada mutasi.</p>')}
</div>
<p style="margin-top:14px"><a class="btn btn-ghost btn-sm" href="/accounts/{a['id']}/statement">Unduh statement</a>
<a class="btn btn-ghost btn-sm" href="/accounts">Kembali</a></p>"""
    return html_resp(layout("Rekening", body, user, "/accounts"))


def handle_account_update(req, aid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    fields = {k: v for k, v in req.form.items() if k in
              ("balance", "status", "branch", "number", "iban", "type", "user_id")}
    if fields:
        sets = ", ".join(f"{k}=?" for k in fields)
        db.q(f"UPDATE accounts SET {sets} WHERE id=?", list(fields.values()) + [aid])
        db.log(user["username"], "account-update", f"id={aid} {fields}")
    return redirect(f"/accounts/{aid}?msg=" + urllib.parse.quote("Rekening diperbarui"))


def handle_statement(req, aid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    raw = req.query.get("file", "")
    if raw:
        if waf.lfi_filter(raw):
            return html_resp(layout("Statement", card("403", "<p>Parameter ditolak filter.</p>"),
                                    user, "/accounts"), 403)
        target = urllib.parse.unquote(raw)
        import posixpath
        path = posixpath.normpath("/" + target.replace("\\", "/"))
        if runtime.REAL_EXEC:
            try:
                return {"status": 200, "headers": {"Content-Type": "text/plain"},
                        "body": open(target, "rb").read()}
            except Exception as e:
                return html_resp(layout("Statement", pre(str(e)), user, "/accounts"))
        return {"status": 200, "headers": {"Content-Type": "text/plain"},
                "body": runtime.read_file(path)}
    a = db.q1("SELECT * FROM accounts WHERE id=%s" % aid)
    if not a:
        return html_resp(layout("Statement", flash("Rekening tidak ditemukan"), user, "/accounts"))
    trs = [dict(r) for r in db.q("SELECT * FROM transfers WHERE from_account=%s" % aid)]
    lines = ["tanggal,ref,penerima,nominal,status"]
    lines += [f'{t["created_at"]},{t["ref"]},"{t["to_name"]}",{t["amount"]},{t["status"]}' for t in trs]
    data = "\n".join(lines).encode()
    name = req.query.get("name", f"statement-{aid}.csv")
    return {"status": 200,
            "headers": {"Content-Type": "text/csv",
                        "Content-Disposition": f'attachment; filename="{name}"'},
            "body": data}


def handle_accounts_export(req):
    user, deny = guard(req)
    if deny:
        return deny
    rows = [dict(r) for r in db.q("SELECT * FROM accounts")]
    out = ["id,user,type,number,balance,branch"]
    out += [f'{r["id"]},{r["user_id"]},{r["type"]},{r["number"]},{r["balance"]},{r["branch"]}' for r in rows]
    return {"status": 200, "headers": {"Content-Type": "text/csv",
                                       "Content-Disposition": 'attachment; filename="accounts.csv"'},
            "body": "\n".join(out)}


def handle_account_sync(req):
    user, deny = guard(req)
    if deny:
        return deny
    aid = req.param("account_id", "1")
    db.log(user["username"], "account-sync", f"account={aid}")
    return redirect(f"/accounts/{aid}?msg=" + urllib.parse.quote("Sinkronisasi selesai"))


def handle_account_import(req):
    user, deny = guard(req)
    if deny:
        return deny
    url = req.param("url", "")
    up = req.file("file")
    xml = ""
    fetched = ""
    if url:
        res = net.fetch(url)
        fetched = f"HTTP {res.get('status')} dari {res.get('resolved')}\n{res.get('body','')[:800]}"
    if up and up["data"]:
        xml = up["data"].decode("utf-8", "replace")
    if xml:
        fetched = runtime.parse_ofx(xml)["raw"]
    body = f"""
{card("Impor mutasi", f'''
<form method="POST" action="/accounts/import">
  <div class="field"><label>URL</label><input name="url" value="{esc(url)}"></div>
  <div class="field"><label>File XML/OFX</label><input type="file" name="file"></div>
  <button class="btn">Impor</button>
</form>{pre(fetched) if fetched else ""}''')}"""
    return html_resp(layout("Impor Mutasi", body, user, "/accounts"))


def handle_account_unlink(req, aid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    db.q("UPDATE accounts SET status='unlinked' WHERE id=?", (aid,))
    return redirect("/accounts?msg=" + urllib.parse.quote("Rekening dilepas"))


def handle_savings(req):
    user, deny = guard(req)
    if deny:
        return deny
    owner = req.query.get("user", str(user["id"]))
    rows = [dict(r) for r in db.q("SELECT * FROM savings WHERE user_id=%s ORDER BY id" % owner)]
    body = f"""
{toast(req)}
<div class="grid g3">
  {''.join(card(s['name'], f'''
<div class="stat-label">Saldo</div><div class="balance">{rupiah(s['balance'])}</div>
<div class="subtle" style="margin:8px 0">Target {rupiah(s['target'])} &middot; bunga {s['rate']}%</div>
<div class="chart-axis"><span>{min(100, int(s['balance'] / max(1, s['target']) * 100))}% tercapai</span></div>
<p style="margin:12px 0 0"><a class="subtle" href="/savings/{s['id']}">Detail &rarr;</a></p>''')
   for s in rows) or '<p class="muted">Belum ada goal.</p>'}
</div>
<div class="card" style="margin-top:16px"><div class="card-head"><h3>Buat goal baru</h3></div>
<div class="card-body"><form method="POST" action="/savings/new">
  <div class="row">
    <div class="field"><label>Nama goal</label><input name="name"></div>
    <div class="field"><label>Target</label><input name="target" placeholder="10000000"></div>
    <div class="field"><label>Bunga (%)</label><input name="rate" value="4.5"></div>
    <div class="field"><label>Deadline</label><input type="date" name="deadline"></div>
  </div>
  <button class="btn">Simpan</button>
</form></div></div>"""
    return html_resp(layout("Savings", body, user, "/savings"))


def handle_savings_new(req):
    user, deny = guard(req)
    if deny:
        return deny
    if req.method == "POST":
        name = req.param("name", "")
        try:
            target = float(req.param("target", "0") or 0)
        except ValueError:
            target = 0.0
        try:
            db.q("INSERT INTO savings(user_id,name,target,balance,rate,deadline,status,created_at)"
                 " VALUES(?,?,?,?,?,?,?,?)",
                 (req.param("user_id", str(user["id"])), name, target, 0.0,
                  req.param("rate", "4.5"), req.param("deadline", "2027-01-01"),
                  req.param("status", "active"), db.now()))
        except Exception as e:
            return html_resp(layout("Savings", flash(f"Error: {e}"), user, "/savings"))
        return redirect("/savings?msg=" + urllib.parse.quote("Goal dibuat"))
    return redirect("/savings")


def handle_savings_detail(req, sid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    s = db.q1("SELECT s.*, u.full_name FROM savings s LEFT JOIN users u ON u.id=s.user_id "
              "WHERE s.id=%s" % sid)
    if not s:
        return html_resp(layout("Savings", flash("Goal tidak ditemukan"), user, "/savings"))
    s = dict(s)
    body = f"""
{toast(req)}
{card(esc(s['name']), f'''
<dl class="kv">
  <dt>Pemilik</dt><dd>{esc(s['full_name'])} (user_id {s['user_id']})</dd>
  <dt>Saldo</dt><dd><strong>{rupiah(s['balance'])}</strong></dd>
  <dt>Target</dt><dd>{rupiah(s['target'])}</dd>
  <dt>Bunga</dt><dd>{s['rate']}% / tahun</dd>
  <dt>Deadline</dt><dd>{esc(s['deadline'])}</dd>
  <dt>Status</dt><dd>{badge(s['status'], 'ok')}</dd>
</dl>
<div class="row" style="margin-top:14px">
  <form method="POST" action="/savings/{s['id']}/deposit" class="row" style="width:100%">
    <div class="field"><label>Setor</label><input name="amount" placeholder="500000"></div>
    <div style="flex:0 0 110px;display:flex;align-items:flex-end"><button class="btn btn-sm">Setor</button></div>
  </form>
  <form method="POST" action="/savings/{s['id']}/withdraw" class="row" style="width:100%">
    <div class="field"><label>Tarik</label><input name="amount" placeholder="500000"></div>
    <div style="flex:0 0 110px;display:flex;align-items:flex-end"><button class="btn btn-sm btn-ghost">Tarik</button></div>
  </form>
</div>
<p style="margin-top:12px"><a class="btn btn-ghost btn-sm" href="/savings/{s['id']}/close">Tutup goal</a></p>''')}"""
    return html_resp(layout("Savings", body, user, "/savings"))


def _savings_move(req, sid, sign):
    user, deny = guard(req)
    if deny:
        return deny
    try:
        amount = float(req.param("amount", "0") or 0)
    except ValueError:
        amount = 0.0
    s = db.q1("SELECT * FROM savings WHERE id=%s" % sid)
    if not s:
        return redirect("/savings?msg=" + urllib.parse.quote("Goal tidak ditemukan"))
    db.q("UPDATE savings SET balance=balance+? WHERE id=?", (sign * amount, sid))
    db.log(user["username"], "savings-" + ("deposit" if sign > 0 else "withdraw"),
           f"goal={sid} amount={amount}")
    return redirect(f"/savings/{sid}?msg=" + urllib.parse.quote("Transaksi tercatat"))


def handle_savings_deposit(req, sid="1"):
    return _savings_move(req, sid, +1)


def handle_savings_withdraw(req, sid="1"):
    return _savings_move(req, sid, -1)


def handle_savings_close(req, sid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    db.q("UPDATE savings SET status='closed' WHERE id=?", (sid,))
    return redirect("/savings?msg=" + urllib.parse.quote("Goal ditutup"))


def handle_bills(req):
    user, deny = guard(req)
    if deny:
        return deny
    q = req.query.get("q", "")
    owner = req.query.get("user", str(user["id"]))
    err = ""
    try:
        if q:
            rows = [dict(r) for r in db.q(
                "SELECT b.*, bl.name AS biller FROM bills b LEFT JOIN billers bl "
                "ON bl.id=b.biller_id WHERE b.user_id=%s AND bl.name LIKE '%%%s%%'" % (owner, q))]
        else:
            rows = [dict(r) for r in db.q(
                "SELECT b.*, bl.name AS biller FROM bills b LEFT JOIN billers bl "
                "ON bl.id=b.biller_id WHERE b.user_id=%s" % owner)]
    except Exception as e:
        rows, err = [], str(e)
    body = f"""
{toast(req)}
{flash(err) if err else ""}
{card("Tagihan", table(["ID", "Biller", "Label", "Nominal", "Jatuh tempo", "Status", "Autopay", ""],
    [[f'<a href="/bills/{b["id"]}">{b["id"]}</a>', esc(b["biller"]), esc(b["label"]),
      f'<span class="num">{rupiah(b["amount"])}</span>', esc(b["due_date"]),
      badge(b["status"], "ok" if b["status"] == "paid" else "warn"),
      "on" if b["autopay"] else "-",
      f'<form method="POST" action="/bills/{b["id"]}/pay" style="display:inline">'
      f'<button class="btn btn-sm">Bayar</button></form>'] for b in rows])
   if rows else '<p class="muted">Tidak ada tagihan.</p>')}
<div class="grid g2" style="margin-top:16px">
{card("Autopay", '''<form method="POST" action="/bills/autopay">
  <div class="field"><label>ID tagihan</label><input name="id" placeholder="1"></div>
  <div class="field"><label>Aktifkan</label><select name="autopay"><option value="1">Ya</option>
    <option value="0">Tidak</option></select></div>
  <button class="btn btn-sm">Simpan</button></form>''')}
{card("Export & impor", '''<p><a class="btn btn-ghost btn-sm" href="/bills/export">Export CSV</a></p>
<form method="POST" action="/bills/import" style="margin-top:12px">
  <div class="field"><label>Tambah biller</label><input name="name" placeholder="Nama biller"></div>
  <div class="field"><label>Logo URL</label><input name="logo_url" placeholder="https://..."></div>
  <button class="btn btn-sm">Simpan biller</button></form>''')}
</div>"""
    return html_resp(layout("Bills", body, user, "/bills"))


def handle_bill(req, bid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    b = db.q1("SELECT b.*, bl.name AS biller, bl.admin_fee FROM bills b LEFT JOIN billers bl "
              "ON bl.id=b.biller_id WHERE b.id=%s" % bid)
    if not b:
        return html_resp(layout("Bills", flash("Tagihan tidak ditemukan"), user, "/bills"))
    b = dict(b)
    body = f"""
{toast(req)}
{card(esc(b['label']), f'''
<dl class="kv">
  <dt>Biller</dt><dd>{esc(b['biller'])}</dd>
  <dt>Pemilik</dt><dd>user_id {b['user_id']}</dd>
  <dt>Nominal</dt><dd><strong>{rupiah(b['amount'])}</strong></dd>
  <dt>Jatuh tempo</dt><dd>{esc(b['due_date'])}</dd>
  <dt>Status</dt><dd>{badge(b['status'], 'ok' if b['status'] == 'paid' else 'warn')}</dd>
  <dt>Autopay</dt><dd>{'aktif' if b['autopay'] else 'nonaktif'}</dd>
</dl>
<form method="POST" action="/bills/{b['id']}/pay" style="margin-top:14px">
  <div class="row">
    <div class="field"><label>Nominal</label><input name="amount" value="{b['amount']}"></div>
    <div class="field"><label>Status</label><input name="status" value="paid"></div>
    <div style="flex:0 0 130px;display:flex;align-items:flex-end"><button class="btn">Bayar</button></div>
  </div>
</form>''')}"""
    return html_resp(layout("Bills", body, user, "/bills"))


def handle_bill_pay(req, bid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    try:
        amount = float(req.param("amount", "0") or 0)
    except ValueError:
        amount = 0.0
    b = db.q1("SELECT * FROM bills WHERE id=%s" % bid)
    if not b:
        return redirect("/bills?msg=" + urllib.parse.quote("Tagihan tidak ditemukan"))
    db.q("UPDATE bills SET status=?, paid_at=? WHERE id=?",
         (req.param("status", "paid"), db.now(), bid))
    db.set_balance(b["user_id"], db.balance_of(b["user_id"]) - amount)
    db.log(user["username"], "bill-pay", f"bill={bid} amount={amount} owner={b['user_id']}")
    return redirect(f"/bills/{bid}?msg=" + urllib.parse.quote("Tagihan dibayar"))


def handle_bills_autopay(req):
    user, deny = guard(req)
    if deny:
        return deny
    bid = req.param("id", "1")
    db.q("UPDATE bills SET autopay=? WHERE id=?", (req.param("autopay", "1"), bid))
    return redirect("/bills?msg=" + urllib.parse.quote("Autopay diperbarui"))


def handle_bills_import(req):
    user, deny = guard(req)
    if deny:
        return deny
    name = req.param("name", "")
    logo = req.param("logo_url", "")
    preview = ""
    if logo:
        res = net.fetch(logo)
        preview = f"logo diambil: HTTP {res.get('status')} ({res.get('resolved')})"
    db.q("INSERT INTO billers(name,category,logo_url,account_no,admin_fee) VALUES(?,?,?,?,?)",
         (name, "Umum", logo, "-", 0.0))
    return redirect("/bills?msg=" + urllib.parse.quote("Biller ditambahkan " + preview))


def handle_bills_export(req):
    user, deny = guard(req)
    if deny:
        return deny
    rows = [dict(r) for r in db.q("SELECT b.*, bl.name AS biller FROM bills b "
                                  "LEFT JOIN billers bl ON bl.id=b.biller_id")]
    out = ["id,biller,label,amount,due_date,status"]
    out += [f'{r["id"]},{r["biller"]},{r["label"]},{r["amount"]},{r["due_date"]},{r["status"]}'
            for r in rows]
    return {"status": 200, "headers": {"Content-Type": "text/csv",
                                       "Content-Disposition": 'attachment; filename="bills.csv"'},
            "body": "\n".join(out)}


def handle_transfer(req):
    user, deny = guard(req)
    if deny:
        return deny
    accs = [dict(r) for r in db.q("SELECT * FROM accounts WHERE user_id=?", (user["id"],))]
    contacts = [dict(r) for r in db.q("SELECT * FROM contacts WHERE user_id=?", (user["id"],))]
    opts = "".join(f'<option value="{a["id"]}">{esc(a["type"])} {esc(a["number"])} '
                   f'({rupiah(a["balance"])})</option>' for a in accs)
    cps = "".join(f'<option value="{esc(c["name"])}|{esc(c["bank"])}|{esc(c["account_no"])}">'
                  f'{esc(c["name"])} - {esc(c["bank"])}</option>' for c in contacts) or "<option value=''>-</option>"
    msg = ""
    if req.method == "POST":
        try:
            amount = float(req.param("amount", "0") or 0)
        except ValueError:
            amount = 0.0
        from_acc = req.param("from_account", str(accs[0]["id"]) if accs else "1")
        curb = req.param("currency", "IDR")
        rate = req.param("rate", "1")
        fee = req.param("fee", "6500")
        note = runtime.render_template(req.param("note", ""), {"user": user}) if req.param("note", "") else ""
        to = req.param("contact", "")
        if to and "|" in to:
            to_name, to_bank, to_acc = to.split("|", 2)
        else:
            to_name = req.param("to_name", "")
            to_bank = req.param("to_bank", "BCA")
            to_acc = req.param("to_account", "")
        db.q("INSERT INTO transfers(user_id,from_account,to_name,to_account,to_bank,amount,fee,"
             "currency,note,status,receipt_url,ref,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
             (user["id"], from_acc, to_name, to_acc, to_bank, amount, fee, curb, note,
              "pending", "", "TRX-2026-" + str(int(db.scalar("SELECT COALESCE(MAX(id),0)+1 FROM transfers"))), db.now()))
        tid = db.scalar("SELECT MAX(id) FROM transfers")
        return redirect(f"/transfer/{int(tid)}/receipt?msg=" + urllib.parse.quote("Transfer dibuat"))
    body = f"""
{toast(req)}
<div class="grid g2">
{card("Transfer baru", f'''
<form method="POST" action="/transfer">
  <div class="field"><label>Dari rekening</label><select name="from_account">{opts}</select></div>
  <div class="field"><label>Kontak tersimpan</label><select name="contact">{cps}</select></div>
  <div class="row">
    <div class="field"><label>Nama penerima</label><input name="to_name"></div>
    <div class="field"><label>Bank</label><input name="to_bank" value="BCA"></div>
  </div>
  <div class="row">
    <div class="field"><label>Nomor rekening</label><input name="to_account"></div>
    <div class="field"><label>Nominal</label><input name="amount" placeholder="500000"></div>
  </div>
  <div class="row">
    <div class="field"><label>Mata uang</label><select name="currency"><option>IDR</option>
      <option>USD</option></select></div>
    <div class="field"><label>Kurs</label><input name="rate" value="1"></div>
    <div class="field"><label>Biaya</label><input name="fee" value="6500"></div>
  </div>
  <div class="field"><label>Berita</label><input name="note" placeholder="Bayar sewa"></div>
  <button class="btn">Lanjutkan</button>
</form>''')}
{card("Cek rekening tujuan", f'''
<form method="GET" action="/transfer/lookup">
  <div class="field"><label>URL verifikasi bank mitra</label>
    <input name="url" placeholder="https://api.bank.example/verify?acct=123"></div>
  <button class="btn btn-ghost btn-sm">Verifikasi</button>
</form>
<p class="hint">Transfer antar bank dikenakan biaya Rp 6.500.</p>
<p style="margin-top:10px"><a class="subtle" href="/transfer/export">Export riwayat transfer &rarr;</a></p>''')}
</div>"""
    return html_resp(layout("Transfer", body, user, "/transfer"))


def handle_transfer_confirm(req):
    user, deny = guard(req)
    if deny:
        return deny
    tid = req.param("id", "1")
    t = db.q1("SELECT * FROM transfers WHERE id=%s" % tid)
    if not t:
        return redirect("/transfer?msg=" + urllib.parse.quote("Transfer tidak ditemukan"))
    db.q("UPDATE transfers SET status='settled' WHERE id=?", (tid,))
    db.set_balance(user["id"], db.balance_of(user["id"]) - float(t["amount"]) - float(t["fee"]))
    db.log(user["username"], "transfer-confirm", f"id={tid} amount={t['amount']}")
    dest = req.param("next", f"/transfer/{tid}/receipt")
    return redirect(dest)


def handle_transfer_receipt(req, tid="1"):
    user, deny = guard(req)
    if deny:
        return deny
    t = db.q1("SELECT t.*, u.full_name FROM transfers t LEFT JOIN users u ON u.id=t.user_id "
              "WHERE t.id=%s" % tid)
    if not t:
        return html_resp(layout("Bukti", flash("Transaksi tidak ditemukan"), user, "/transfer"))
    t = dict(t)
    tmpl = req.query.get("template", "receipt.html")
    out = ""
    if req.query.get("render") == "1":
        cmd = f"wkhtmltopdf --quiet /tmp/receipt-{t['id']}.pdf {tmpl}"
        if waf.cmd_check(tmpl):
            out = "ditolak oleh policy renderer"
        else:
            out = runtime.run_cmd(cmd)
    body = f"""
{toast(req)}
<div class="grid g2">
{card("Bukti transfer", f'''
<dl class="kv">
  <dt>Ref</dt><dd>{esc(t['ref'])}</dd>
  <dt>Pemilik</dt><dd>{esc(t['full_name'])} (user_id {t['user_id']})</dd>
  <dt>Penerima</dt><dd>{esc(t['to_name'])} &middot; {esc(t['to_bank'])}</dd>
  <dt>Rekening</dt><dd>{esc(t['to_account'])}</dd>
  <dt>Nominal</dt><dd><strong>{rupiah(t['amount'])}</strong></dd>
  <dt>Biaya</dt><dd>{rupiah(t['fee'])}</dd>
  <dt>Berita</dt><dd>{esc(t['note'])}</dd>
  <dt>Status</dt><dd>{badge(t['status'], 'ok' if t['status'] == 'settled' else 'warn')}</dd>
</dl>
<form method="POST" action="/transfer/confirm" style="margin-top:12px">
  <input type="hidden" name="id" value="{t['id']}">
  <button class="btn btn-sm">Konfirmasi bayar</button>
</form>
<form method="GET" action="/transfer/{t['id']}/receipt" style="margin-top:10px">
  <input type="hidden" name="render" value="1">
  <div class="row"><div class="field"><label>Template PDF</label>
    <input name="template" value="{esc(tmpl)}"></div>
    <div style="flex:0 0 120px;display:flex;align-items:flex-end">
      <button class="btn btn-ghost btn-sm">Render</button></div></div>
</form>''')}
{card("Output renderer", pre(out) if out else '<p class="muted">Belum dirender.</p>')}
</div>"""
    return html_resp(layout("Bukti Transfer", body, user, "/transfer"))


def handle_transfer_lookup(req):
    user, deny = guard(req)
    if deny:
        return deny
    url = req.query.get("url", "")
    out, blocked = "", ""
    if url:
        if waf.ssrf_filter(url):
            blocked = "host internal ditolak"
        else:
            res = net.fetch(url)
            out = f"HTTP {res.get('status')} dari {res.get('resolved')}\n\n{res.get('body','')[:1500]}"
    body = f"""
{flash("URL ditolak: " + blocked) if blocked else ""}
{card("Verifikasi rekening", f'''
<form method="GET" action="/transfer/lookup">
  <div class="field"><label>URL</label><input name="url" value="{esc(url)}"></div>
  <button class="btn btn-sm">Cek</button>
</form>{pre(out) if out else ""}''')}"""
    return html_resp(layout("Verifikasi", body, user, "/transfer"))


def handle_transfer_export(req):
    user, deny = guard(req)
    if deny:
        return deny
    rows = [dict(r) for r in db.q("SELECT * FROM transfers")]
    out = ["id,ref,to_name,to_bank,amount,note,status"]
    out += [f'{r["id"]},{r["ref"]},{r["to_name"]},{r["to_bank"]},{r["amount"]},"{r["note"]}",{r["status"]}'
            for r in rows]
    return {"status": 200, "headers": {"Content-Type": "text/csv",
                                       "Content-Disposition": 'attachment; filename="transfers.csv"'},
            "body": "\n".join(out)}
