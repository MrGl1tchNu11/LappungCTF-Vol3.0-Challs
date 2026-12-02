from core import db, web
from core.web import esc, site_page, text_resp


def _secret():
    row = db.q1("SELECT client_secret FROM oauth_clients WHERE client_id='fintech-demo'")
    return row["client_secret"] if row else ""


_LOGO_LIGHT = web.BRAND_LOCKUP.replace('fill="#f2f3f6"', 'fill="#0e2230"')

_LANDING_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
:root{
  --ink:#0e2230;--ink2:#3c5465;--mut:#5f7686;--line:#e4edf0;
  --aqua:#86d3e3;--aqua-d:#2f93ab;--lime:#d9ec4f;--lime-d:#b9d12f;
  --bg:#ffffff;--soft:#f3fafb;--soft2:#eef7f9;
  --sh:0 18px 40px -22px rgba(14,34,48,.28);--r:18px;
  --font:"Inter","Segoe UI",system-ui,-apple-system,Roboto,sans-serif;
}
html{scroll-behavior:smooth}
body{font-family:var(--font);color:var(--ink);background:var(--bg);line-height:1.55;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
img,svg{display:block}
.wrap{max-width:1160px;margin:0 auto;padding:0 22px}
.btn{display:inline-flex;align-items:center;gap:8px;font-weight:650;font-size:15px;
  padding:12px 20px;border-radius:999px;border:1.5px solid transparent;cursor:pointer;
  transition:transform .12s ease,box-shadow .12s ease,background .12s ease}
.btn:hover{transform:translateY(-1px)}
.btn svg{width:18px;height:18px}
.btn-p{background:var(--ink);color:#fff}
.btn-p:hover{box-shadow:0 10px 22px -10px rgba(14,34,48,.6)}
.btn-a{background:var(--lime);color:var(--ink)}
.btn-a:hover{background:var(--lime-d)}
.btn-g{background:#fff;color:var(--ink);border-color:var(--line)}
.btn-g:hover{border-color:var(--aqua-d);color:var(--aqua-d)}
.sm{font-size:14px;padding:10px 16px}
.util{background:var(--ink);color:#cfe3ea;font-size:13px}
.util .wrap{display:flex;justify-content:space-between;align-items:center;height:38px}
.util a{color:#cfe3ea}.util a:hover{color:#fff}
.util .dot{color:var(--lime);margin:0 9px}
.hd{position:sticky;top:0;z-index:50;background:rgba(255,255,255,.92);
  backdrop-filter:saturate(1.3) blur(8px);border-bottom:1px solid var(--line)}
.hd .wrap{display:flex;align-items:center;gap:26px;height:70px;position:relative}
.logo{height:30px;width:auto}
.nav{display:flex;gap:26px;margin-left:8px;font-weight:550;font-size:15px;color:var(--ink2)}
.nav a:hover{color:var(--ink)}
.hd-cta{display:flex;gap:10px;align-items:center}
.menu{display:flex;align-items:center;gap:26px;margin-left:auto}
.nvchk{display:none}
.burger{display:none;flex-direction:column;gap:5px;align-items:center;justify-content:center;
  width:42px;height:42px;border:1px solid var(--line);border-radius:10px;background:#fff;cursor:pointer}
.burger span,.burger::before,.burger::after{content:"";display:block;width:20px;height:2px;background:var(--ink);border-radius:2px}
.hero{position:relative;overflow:hidden;
  background:
    radial-gradient(900px 500px at 88% -8%,rgba(134,211,227,.55),transparent 60%),
    radial-gradient(700px 480px at 2% 108%,rgba(217,236,79,.38),transparent 55%),
    linear-gradient(180deg,var(--soft) 0%,#fff 72%)}
.hero .wrap{display:grid;grid-template-columns:1.05fr .95fr;gap:40px;align-items:center;
  padding:76px 22px 86px}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-weight:650;font-size:13px;
  letter-spacing:.03em;text-transform:uppercase;color:var(--aqua-d);
  background:#fff;border:1px solid var(--line);padding:7px 13px;border-radius:999px;box-shadow:var(--sh)}
.eyebrow i{width:8px;height:8px;border-radius:50%;background:var(--lime);box-shadow:0 0 0 4px rgba(217,236,79,.35)}
h1.title{font-size:54px;line-height:1.05;letter-spacing:-.02em;margin:20px 0 0;font-weight:800}
h1.title .hl{position:relative;white-space:nowrap}
h1.title .hl::after{content:"";position:absolute;left:0;right:0;bottom:6px;height:14px;
  background:var(--lime);opacity:.65;z-index:-1;border-radius:4px}
.lead{font-size:18px;color:var(--ink2);margin:20px 0 0;max-width:30em}
.hero-cta{display:flex;gap:12px;margin:30px 0 0;flex-wrap:wrap}
.trust{display:flex;gap:22px;margin:30px 0 0;flex-wrap:wrap;color:var(--mut);font-size:13.5px;font-weight:550}
.trust span{display:inline-flex;align-items:center;gap:7px}
.trust svg{width:16px;height:16px;color:var(--aqua-d)}
.visual{position:relative;height:420px}
.card3d{position:absolute;inset:auto 0 0 0;top:40px;left:30px;right:10px;
  border-radius:24px;padding:26px;color:#eafcff;box-shadow:0 40px 70px -30px rgba(14,34,48,.6);
  background:linear-gradient(135deg,#13485a 0%,#0e2230 70%);transform:rotate(-5deg)}
.card3d .cc-row{display:flex;justify-content:space-between;align-items:center}
.card3d .cc-brand{font-weight:750;letter-spacing:.02em}
.card3d .cc-flag{width:34px;height:22px;border-radius:5px;background:var(--lime)}
.card3d .chip{width:46px;height:34px;border-radius:7px;margin:26px 0 20px;
  background:linear-gradient(135deg,#f6e27a,#cda32e)}
.card3d .num{font-size:21px;letter-spacing:.14em;font-variant-numeric:tabular-nums}
.card3d .foot{display:flex;justify-content:space-between;margin-top:18px;font-size:12.5px;color:#a9d7e2}
.chip-float{position:absolute;background:#fff;border:1px solid var(--line);border-radius:14px;
  box-shadow:var(--sh);padding:12px 15px;display:flex;align-items:center;gap:11px}
.chip-float .ic{width:38px;height:38px;border-radius:11px;display:grid;place-items:center;flex:0 0 38px}
.chip-float .ic svg{width:19px;height:19px;color:var(--ink)}
.chip-float b{font-size:14px}.chip-float small{display:block;color:var(--mut);font-size:12px}
.cf-1{top:8px;right:2px}.cf-1 .ic{background:var(--aqua)}
.cf-2{bottom:22px;left:-6px}.cf-2 .ic{background:var(--lime)}
.strip{border-top:1px solid var(--line);border-bottom:1px solid var(--line);background:#fff}
.strip .wrap{display:flex;flex-wrap:wrap;gap:14px 40px;align-items:center;justify-content:center;padding:20px 22px}
.strip .it{display:inline-flex;align-items:center;gap:10px;color:var(--ink2);font-weight:600;font-size:14.5px}
.strip .it svg{width:20px;height:20px;color:var(--aqua-d)}
.strip .bar{width:1px;height:20px;background:var(--line)}
section.sec{padding:84px 0;scroll-margin-top:84px}
.sec.alt{background:var(--soft)}
.sec-head{text-align:center;max-width:40em;margin:0 auto 46px}
.sec-head .kick{color:var(--aqua-d);font-weight:700;font-size:13.5px;letter-spacing:.06em;text-transform:uppercase}
.sec-head h2{font-size:38px;letter-spacing:-.02em;margin:10px 0 0;font-weight:800}
.sec-head p{color:var(--ink2);font-size:17px;margin:14px 0 0}
.grid{display:grid;gap:20px}
.g3{grid-template-columns:repeat(3,1fr)}
.g4{grid-template-columns:repeat(4,1fr)}
.prod{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:26px;
  transition:transform .15s ease,box-shadow .15s ease,border-color .15s ease}
.prod:hover{transform:translateY(-4px);box-shadow:var(--sh);border-color:transparent}
.prod .ic{width:50px;height:50px;border-radius:14px;display:grid;place-items:center;margin-bottom:16px}
.prod .ic svg{width:24px;height:24px;color:var(--ink)}
.prod h3{font-size:19px;margin-bottom:7px}
.prod p{color:var(--ink2);font-size:14.5px}
.prod .go{display:inline-flex;align-items:center;gap:6px;margin-top:14px;color:var(--aqua-d);font-weight:650;font-size:14px}
.prod .go svg{width:15px;height:15px}
.i-aqua{background:var(--aqua)}.i-lime{background:var(--lime)}.i-soft{background:var(--soft2)}
.feat{display:grid;grid-template-columns:1fr 1fr;gap:54px;align-items:center}
.feat ul{list-style:none;margin-top:26px;display:grid;gap:18px}
.feat li{display:flex;gap:14px}
.feat li .fi{width:42px;height:42px;border-radius:12px;background:var(--soft2);display:grid;place-items:center;flex:0 0 42px}
.feat li .fi svg{width:20px;height:20px;color:var(--aqua-d)}
.feat li b{font-size:16px}.feat li p{color:var(--ink2);font-size:14.5px;margin-top:2px}
.panel{border-radius:24px;padding:40px;color:#fff;box-shadow:var(--sh);background:#13485a}
.panel .big{font-size:52px;font-weight:800;letter-spacing:-.02em}
.panel .big .u{color:var(--lime)}
.panel .mut{color:#a9d7e2}
.panel .row{display:flex;gap:30px;margin-top:28px;flex-wrap:wrap}
.panel .row .n{font-size:28px;font-weight:750;color:var(--lime)}
.panel .row small{color:#a9d7e2;font-size:13px}
.cta{padding:30px 0 90px}
.cta .box{border-radius:28px;padding:56px;text-align:center;position:relative;overflow:hidden;
  background:radial-gradient(600px 300px at 15% 10%,rgba(217,236,79,.5),transparent 60%),
    linear-gradient(120deg,var(--aqua) 0%,#9fe0c9 100%)}
.cta h2{font-size:40px;letter-spacing:-.02em;font-weight:800;color:var(--ink)}
.cta p{color:#214452;font-size:17px;margin:14px auto 0;max-width:34em}
.cta .btns{display:flex;gap:12px;justify-content:center;margin-top:28px;flex-wrap:wrap}
.store{display:inline-flex;align-items:center;gap:11px;background:#fff;color:#0e2230;
  padding:9px 18px;border-radius:13px;font-weight:600;border:1px solid rgba(14,34,48,.12);
  box-shadow:0 8px 18px -10px rgba(14,34,48,.45);transition:transform .12s ease}
.store:hover{transform:translateY(-1px)}
.store .st-logo{width:26px;height:26px;flex:0 0 26px}
.store small{display:block;font-size:11px;color:#5f7686;font-weight:600;line-height:1.2}
.store b{font-size:17px;line-height:1.12;letter-spacing:-.01em}
footer.ft{background:var(--ink);color:#aec7d1;padding:64px 0 30px;font-size:14.5px}
.ft .cols{display:grid;grid-template-columns:1.6fr 1fr 1fr 1fr;gap:34px;padding-bottom:40px;
  border-bottom:1px solid rgba(255,255,255,.1)}
.ft .logo-w{height:26px;margin-bottom:16px}
.ft h4{color:#fff;font-size:14px;letter-spacing:.04em;text-transform:uppercase;margin-bottom:16px}
.ft a{display:block;color:#aec7d1;padding:5px 0}.ft a:hover{color:var(--lime)}
.ft .about{max-width:26em;color:#9db6c0}
.ft .soc{display:flex;gap:10px;margin-top:16px}
.ft .soc a{width:36px;height:36px;border-radius:10px;background:rgba(255,255,255,.08);display:grid;place-items:center}
.ft .soc a:hover{background:var(--aqua-d)}.ft .soc svg{width:18px;height:18px;color:#fff}
.ft .legal{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;
  padding-top:24px;color:#7f98a3;font-size:13px}
.badges{display:flex;gap:10px;margin-top:16px}
.badges span{font-size:11.5px;font-weight:600;color:#cfe3ea;border:1px solid rgba(255,255,255,.14);
  border-radius:8px;padding:5px 10px}
@media(max-width:900px){
  .hero .wrap,.feat{grid-template-columns:1fr}
  .visual{height:340px;margin-top:10px}
  h1.title{font-size:40px}.sec-head h2{font-size:30px}.cta h2{font-size:30px}
  .g3,.g4{grid-template-columns:1fr 1fr}
  .util{display:none}.ft .cols{grid-template-columns:1fr 1fr}
  .burger{display:flex;margin-left:auto}
  .menu{display:none;position:absolute;top:100%;left:0;right:0;flex-direction:column;
    align-items:stretch;gap:2px;background:#fff;border-bottom:1px solid var(--line);
    box-shadow:var(--sh);padding:12px 20px;margin:0}
  .nvchk:checked ~ .menu{display:flex}
  .menu .nav{flex-direction:column;gap:0}
  .menu .nav a{padding:12px 2px;border-bottom:1px solid var(--soft2);font-size:16px}
  .menu .hd-cta{margin-top:12px;gap:10px}
  .menu .hd-cta .btn{flex:1;justify-content:center}
}
@media(max-width:560px){.g3,.g4,.ft .cols{grid-template-columns:1fr}.cta .box{padding:36px 22px}}
.subpage{padding:70px 0}
.subpage .wrap{max-width:860px}
.subpage .kick{color:var(--aqua-d);font-weight:700;font-size:13.5px;letter-spacing:.06em;text-transform:uppercase}
.subpage h1{font-size:40px;letter-spacing:-.02em;margin:10px 0 0;font-weight:800}
.subpage .intro{color:var(--ink2);font-size:18px;margin:14px 0 26px;max-width:42em}
.lcard{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:30px;box-shadow:var(--sh)}
.lcard p{color:var(--ink2);font-size:15.5px;margin-bottom:12px}.lcard p:last-child{margin-bottom:0}
.lcard code{background:var(--soft2);color:var(--aqua-d);padding:2px 7px;border-radius:6px;font-size:14px}
.lcard a{color:var(--aqua-d);font-weight:600}
.kick{color:var(--aqua-d);font-weight:700;font-size:13.5px;letter-spacing:.06em;text-transform:uppercase}
.muted{color:var(--mut)}
.clean{list-style:none;display:grid;gap:10px}
.clean li{color:var(--ink2);font-size:15px}
.clean code,.step code{background:var(--soft2);color:var(--aqua-d);padding:1px 6px;border-radius:5px;font-size:13px}
.endpoint{display:inline-block;margin-top:14px;font:12.5px/1.4 ui-monospace,Menlo,Consolas,monospace;
  color:var(--aqua-d);background:var(--soft2);border:1px solid var(--line);border-radius:8px;padding:5px 10px}
.codeblk{background:#0e2230;color:#cfe3ea;border-radius:16px;padding:22px;overflow:auto;align-self:center;
  font:13px/1.8 ui-monospace,Menlo,Consolas,monospace;box-shadow:var(--sh)}
.codeblk .k{color:var(--lime)}.codeblk .s{color:var(--aqua)}.codeblk .c{color:#6f8a97}
.lkv{display:grid;grid-template-columns:130px 1fr;gap:9px 14px;font-size:14px;margin-top:4px}
.lkv dt{color:var(--mut);font-weight:600}
.lkv dd{color:var(--ink);word-break:break-all}
.lkv code{background:var(--soft2);color:var(--aqua-d);padding:2px 7px;border-radius:6px;font-size:13px}
.lform{display:flex;gap:14px;flex-wrap:wrap;align-items:flex-end}
.lform .field{flex:1;min-width:220px;display:flex;flex-direction:column;gap:6px}
.lform label{font-size:13px;font-weight:600;color:var(--ink2)}
.lform input{padding:11px 13px;border:1px solid var(--line);border-radius:10px;font-size:14px;
  font-family:inherit;background:#fff;color:var(--ink)}
.lform input:focus{outline:none;border-color:var(--aqua-d);box-shadow:0 0 0 3px rgba(47,147,171,.18)}
.flash{padding:12px 16px;border-radius:10px;margin-bottom:18px;font-size:14px;font-weight:500}
.flash.ok{background:#eafaf0;color:#1d7a46;border:1px solid #bfe6cf}
.step{background:#fff;border:1px solid var(--line);border-radius:var(--r);padding:24px}
.step .no{width:34px;height:34px;border-radius:10px;background:var(--lime);color:var(--ink);
  font-weight:800;display:grid;place-items:center;margin-bottom:14px}
.step h3{font-size:17px;margin-bottom:6px}.step p{color:var(--ink2);font-size:14.5px}
@media(max-width:560px){.subpage h1{font-size:30px}.lcard{padding:22px}.lkv{grid-template-columns:1fr}}
"""


def light_page(title, inner, nav=None, actions=None):
    I = web.icon
    if nav is None:
        nav = ('<a href="/#produk">Produk</a><a href="/#alasan">Keunggulan</a>'
               '<a href="/#aman">Keamanan</a>'
               '<a href="https://partner.lappungbank.my.id/">Developer</a>')
    if actions is None:
        actions = ('<a class="btn btn-g sm" href="https://ib.lappungbank.my.id/login">Masuk</a>'
                   '<a class="btn btn-a sm" href="https://ib.lappungbank.my.id/register">Buka Rekening</a>')
    logo_hd = _LOGO_LIGHT.replace("brand-logo", "logo")
    logo_ft = (_LOGO_LIGHT.replace("brand-logo", "logo-w")
               .replace('fill="#0e2230"', 'fill="#ffffff"'))
    return (
        "<!DOCTYPE html><html lang=\"id\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        f"<title>{title} &middot; LappungBank</title>"
        + web.FAVICON + "<style>" + _LANDING_CSS + "</style></head><body>"
        '<div class="util"><div class="wrap">'
        '<span>Diawasi &amp; berizin OJK <span class="dot">&bull;</span> Simpanan dijamin LPS</span>'
        '<span><a href="tel:1500123">Hubungi kami 1500-123</a>'
        '<span class="dot">&bull;</span><a href="https://partner.lappungbank.my.id/">Portal Mitra</a>'
        '<span class="dot">&bull;</span><a href="/karier/staf-it">Karier</a></span>'
        '</div></div>'
        '<header class="hd"><div class="wrap">'
        f'<a class="brand" href="/" aria-label="LappungBank">{logo_hd}</a>'
        '<input type="checkbox" id="nvchk" class="nvchk" aria-hidden="true">'
        '<label for="nvchk" class="burger" aria-label="Menu"><span></span></label>'
        '<div class="menu">'
        f'<nav class="nav">{nav}</nav>'
        f'<div class="hd-cta">{actions}</div>'
        '</div></div></header>'
        + inner +
        '<footer class="ft"><div class="wrap"><div class="cols">'
        f'<div><div class="logo-w">{logo_ft}</div>'
        '<p class="about">Bank digital LappungBank menghadirkan layanan perbankan yang ramah, '
        'aman, dan membumi untuk semua orang di Indonesia.</p>'
        f'<div class="soc"><a href="#">{I("chat")}</a><a href="#">{I("users")}</a><a href="#">{I("bell")}</a></div>'
        '<div class="badges"><span>Diawasi OJK</span><span>Anggota LPS</span></div></div>'
        '<div><h4>Produk</h4><a href="https://ib.lappungbank.my.id/">Tabungan</a>'
        '<a href="https://ib.lappungbank.my.id/">Transfer &amp; QRIS</a>'
        '<a href="https://ib.lappungbank.my.id/">Kartu</a>'
        '<a href="https://ib.lappungbank.my.id/">Pinjaman</a>'
        '<a href="https://ib.lappungbank.my.id/">Investasi</a></div>'
        '<div><h4>Perusahaan</h4><a href="/karier/staf-it">Karier</a>'
        '<a href="https://partner.lappungbank.my.id/">Portal Mitra</a>'
        '<a href="https://partner.lappungbank.my.id/disclosure">Responsible Disclosure</a>'
        '<a href="/.well-known/security.txt">Keamanan</a></div>'
        '<div><h4>Bantuan</h4><a href="tel:1500123">Hubungi 1500-123</a>'
        '<a href="mailto:halo@lappungbank.my.id">halo@lappungbank.my.id</a>'
        '<a href="https://ib.lappungbank.my.id/login">Masuk</a>'
        '<a href="https://ib.lappungbank.my.id/register">Buka Rekening</a></div>'
        '</div><div class="legal">'
        '<span>LappungBank &copy; 2026 &middot; Terdaftar dan diawasi Otoritas Jasa Keuangan (OJK) '
        '&middot; Simpanan dijamin Lembaga Penjamin Simpanan (LPS).</span>'
        '<span>Layanan 1500-123</span>'
        '</div></div></footer>'
        "</body></html>")


def handle_home(req):
    I = web.icon
    prods = [
        ("i-aqua", "wallet", "Tabungan &amp; Deposito",
         "Bunga hingga 6% p.a., tanpa saldo minimum, dan buka rekening cukup 5 menit dari HP."),
        ("i-lime", "send", "Transfer &amp; QRIS",
         "Gratis transfer ke semua bank lewat BI-FAST dan bayar apa saja dengan QRIS."),
        ("i-soft", "card", "Kartu Debit &amp; Kredit",
         "Kartu virtual instan, kontrol limit real-time, dan cashback tiap transaksi."),
        ("i-aqua", "receipt", "Pinjaman &amp; Paylater",
         "Dana cair cepat dengan bunga transparan dan cicilan yang bisa diatur sendiri."),
        ("i-lime", "chart", "Investasi &amp; Reksa Dana",
         "Mulai dari Rp10.000. Reksa dana, emas, dan obligasi ritel dalam satu aplikasi."),
        ("i-soft", "api", "Open Banking untuk Mitra",
         "Integrasikan rekening dan pembayaran lewat API kami dengan izin penuh nasabah."),
    ]
    pcards = "".join(
        f'<a class="prod" href="https://ib.lappungbank.my.id/"><div class="ic {c}">{I(ic)}</div>'
        f'<h3>{t}</h3><p>{d}</p><span class="go">Selengkapnya {I("arrow")}</span></a>'
        for c, ic, t, d in prods)

    feats = [
        ("shield", "Keamanan kelas bank", "Enkripsi menyeluruh, biometrik, dan notifikasi tiap transaksi."),
        ("clock", "Layanan 24/7", "Akses dan bantuan kapan saja, termasuk akhir pekan dan hari libur."),
        ("chart", "Bunga lebih tinggi", "Tanpa biaya admin bulanan, bunga tabungan di atas rata-rata."),
        ("wallet", "Gratis biaya", "Transfer, tarik tunai, dan top-up e-wallet tanpa potongan."),
    ]
    fitems = "".join(
        f'<li><span class="fi">{I(ic)}</span><div><b>{t}</b><p>{d}</p></div></li>'
        for ic, t, d in feats)

    inner = (
        '<div class="hero"><div class="wrap">'
        '<div class="hero-l">'
        '<h1 class="title">Perbankan yang <span class="hl">ramah</span><br>dan membumi.</h1>'
        '<p class="lead">Buka rekening, transfer gratis ke semua bank, investasi, dan kelola '
        'kartu dari satu aplikasi. Tanpa antre, tanpa ribet, tanpa biaya tersembunyi.</p>'
        '<div class="hero-cta">'
        f'<a class="btn btn-a" href="https://ib.lappungbank.my.id/register">Buka Rekening Gratis {I("arrow")}</a>'
        '<a class="btn btn-g" href="https://ib.lappungbank.my.id/login">Masuk Internet Banking</a>'
        '</div>'
        '<div class="trust">'
        f'<span>{I("shield")} Diawasi OJK</span>'
        f'<span>{I("lock")} Dijamin LPS hingga Rp2M</span>'
        f'<span>{I("clock")} Dukungan 24/7</span>'
        '</div></div>'
        '<div class="visual">'
        '<div class="card3d"><div class="cc-row"><span class="cc-brand">LappungBank</span>'
        '<span class="cc-flag"></span></div><div class="chip"></div>'
        '<div class="num">8820 1100 2233 0041</div>'
        '<div class="foot"><span>NASABAH LAPPUNG</span><span>09/29</span></div></div>'
        f'<div class="chip-float cf-1"><span class="ic">{I("chart")}</span>'
        '<div><b>+6,0% p.a.</b><small>Bunga tabungan</small></div></div>'
        f'<div class="chip-float cf-2"><span class="ic">{I("send")}</span>'
        '<div><b>Transfer terkirim</b><small>Gratis via BI-FAST</small></div></div>'
        '</div></div></div>'

        '<div class="strip"><div class="wrap">'
        f'<span class="it">{I("shield")} Berizin &amp; diawasi OJK</span><span class="bar"></span>'
        f'<span class="it">{I("lock")} Dijamin LPS</span><span class="bar"></span>'
        f'<span class="it">{I("key")} ISO 27001</span><span class="bar"></span>'
        f'<span class="it">{I("users")} 3,2 juta nasabah</span>'
        '</div></div>'

        '<section class="sec" id="produk"><div class="wrap">'
        '<div class="sec-head"><div class="kick">Produk</div>'
        '<h2>Semua kebutuhan perbankan, satu aplikasi</h2>'
        '<p>Dari menabung sampai berinvestasi, semuanya dirancang sederhana dan transparan.</p></div>'
        f'<div class="grid g3">{pcards}</div>'
        '</div></section>'

        '<section class="sec alt" id="alasan"><div class="wrap"><div class="feat">'
        '<div><div class="sec-head" style="text-align:left;margin:0;max-width:none">'
        '<div class="kick">Kenapa LappungBank</div>'
        '<h2>Dibuat untuk hidup Anda, bukan sebaliknya.</h2>'
        '<p>Kami memangkas biaya dan birokrasi agar uang Anda bekerja lebih keras.</p></div>'
        f'<ul>{fitems}</ul></div>'
        '<div class="panel"><div class="big">Rp0 <span class="u">biaya admin</span></div>'
        '<p class="mut" style="margin-top:10px">Selamanya. Tidak ada saldo minimum, tidak ada potongan diam-diam.</p>'
        '<div class="row">'
        '<div><div class="n">5 menit</div><small>Buka rekening</small></div>'
        '<div><div class="n">6,0%</div><small>Bunga p.a.</small></div>'
        '<div><div class="n">24/7</div><small>Layanan</small></div>'
        '</div></div>'
        '</div></div></section>'

        '<section class="sec" id="aman"><div class="wrap"><div class="sec-head">'
        '<div class="kick">Keamanan</div><h2>Uang Anda, dijaga berlapis</h2>'
        '<p>Standar keamanan kelas perbankan menjaga setiap rupiah dan setiap data Anda.</p></div>'
        '<div class="grid g4">'
        f'<div class="prod"><div class="ic i-soft">{I("lock")}</div><h3>Enkripsi menyeluruh</h3>'
        '<p>Data terenkripsi saat dikirim maupun disimpan.</p></div>'
        f'<div class="prod"><div class="ic i-soft">{I("shield")}</div><h3>Login biometrik</h3>'
        '<p>Sidik jari dan Face ID untuk setiap akses.</p></div>'
        f'<div class="prod"><div class="ic i-soft">{I("bell")}</div><h3>Notifikasi real-time</h3>'
        '<p>Tahu setiap transaksi begitu terjadi.</p></div>'
        f'<div class="prod"><div class="ic i-soft">{I("wrench")}</div><h3>Kontrol penuh</h3>'
        '<p>Kunci kartu dan atur limit kapan saja.</p></div>'
        '</div></div></section>'

        '<section class="cta"><div class="wrap"><div class="box">'
        '<h2>Siap pindah ke bank yang lebih membumi?</h2>'
        '<p>Buka rekening gratis hari ini dan rasakan perbankan tanpa drama.</p>'
        '<div class="btns">'
        '<a class="btn btn-p" href="https://ib.lappungbank.my.id/register">Buka Rekening Sekarang</a>'
        '<a class="store" href="https://ib.lappungbank.my.id/">'
        '<svg class="st-logo" viewBox="0 0 384 512" fill="#0e2230" aria-hidden="true">'
        '<path d="M318.7 268.7c-.2-36.7 16.4-64.4 50-84.8-18.8-26.9-47.2-41.7-84.7-44.6'
        '-35.5-2.8-74.3 20.7-88.5 20.7-15 0-49.4-19.7-76.4-19.7C63.3 141.2 4 184.8 4 273.5'
        'q0 39.3 14.4 81.2c12.8 36.7 59 126.7 107.2 125.2 25.2-.6 43-17.9 75.8-17.9 31.8 0 '
        '48.3 17.9 76.4 17.9 48.6-.7 90.4-82.5 102.6-119.3-65.2-30.7-61.7-90-61.7-91.9z'
        'm-56.6-164.2c27.3-32.4 24.8-61.9 24-72.5-24.1 1.4-52 16.4-67.9 34.9-17.5 19.8'
        '-27.8 44.3-25.6 71.9 26.1 2 49.9-11.4 69.5-34.3z"/></svg>'
        '<span><small>Download on the</small><b>App Store</b></span></a>'
        '<a class="store" href="https://ib.lappungbank.my.id/">'
        '<svg class="st-logo" viewBox="0 0 28 30" aria-hidden="true">'
        '<path fill="#00c3ff" d="M2 3 12 15 2 15Z"/>'
        '<path fill="#00e676" d="M2 15 12 15 2 27Z"/>'
        '<path fill="#ffce00" d="M2 3 26 15 12 15Z"/>'
        '<path fill="#ff424d" d="M12 15 26 15 2 27Z"/></svg>'
        '<span><small>GET IT ON</small><b>Google Play</b></span></a>'
        '</div></div></div></section>'
    )
    return web.html_resp(light_page("Bank digital untuk semua", inner))


def handle_careers(req):
    inner = (
        '<section class="subpage"><div class="wrap">'
        '<div class="kick">Karier</div><h1>Staf IT</h1>'
        '<p class="intro">Operasional sistem internal LappungBank.</p>'
        '<div class="lcard">'
        '<p>Kami mencari staf IT untuk mengelola portal operasional internal '
        '(<code>staff.lappungbank.my.id</code>) yang hanya dapat diakses dari '
        'jaringan kantor.</p>'
        '<p>Kirim lamaran ke <a href="mailto:karier@lappungbank.my.id">karier@lappungbank.my.id</a>.</p>'
        '</div></div></section>')
    return web.html_resp(light_page("Karier", inner))


def handle_security_txt(req):
    return text_resp(
        "Contact: mailto:security@lappungbank.my.id\n"
        "Policy: https://partner.lappungbank.my.id/disclosure\n"
        "Preferred-Languages: id, en\n"
        "Canonical: https://www.lappungbank.my.id/.well-known/security.txt\n"
        "Expires: 2027-01-01T00:00:00Z\n")


def handle_appjs(req):
    js = (
        "// LappungBank web bundle v2.0.0\n"
        'const API_BASE = "https://api.lappungbank.my.id/v1";\n'
        'const GRAPHQL = "https://api.lappungbank.my.id/v2/graphql";\n'
        "// TODO(ops): matikan endpoint legacy di https://legacy.lappungbank.my.id:8443 sebelum go-live\n"
        "const PARTNER = {\n"
        '  authorize: "https://partner.lappungbank.my.id/oauth/authorize",\n'
        '  token: "https://partner.lappungbank.my.id/oauth/token",\n'
        '  demo_client_id: "fintech-demo",\n'
        '  demo_client_secret: "%s", // FIXME: pindahkan ke server\n'
        "};\n" % _secret())
    return text_resp(js, ctype="application/javascript; charset=utf-8")


def handle_sitemap(req):
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url><loc>https://www.lappungbank.my.id/</loc></url>\n"
        "  <url><loc>https://www.lappungbank.my.id/karier/staf-it</loc></url>\n"
        "  <url><loc>https://ib.lappungbank.my.id/login</loc></url>\n"
        "  <url><loc>https://partner.lappungbank.my.id/</loc></url>\n"
        "  <url><loc>https://api.lappungbank.my.id/v1</loc></url>\n"
        "</urlset>\n")
    return text_resp(xml, ctype="application/xml; charset=utf-8")
