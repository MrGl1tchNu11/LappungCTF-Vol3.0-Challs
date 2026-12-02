<div align="center">

```
 ██╗      █████╗ ██████╗ ██████╗ ██╗   ██╗███╗   ██╗ ██████╗ ██████╗  █████╗ ███╗   ██╗██╗  ██╗
 ██║     ██╔══██╗██╔══██╗██╔══██╗██║   ██║████╗  ██║██╔════╝ ██╔══██╗██╔══██╗████╗  ██║██║ ██╔╝
 ██║     ███████║██████╔╝██████╔╝██║   ██║██╔██╗ ██║██║  ███╗██████╔╝███████║██╔██╗ ██║█████╔╝
 ██║     ██╔══██║██╔═══╝ ██╔═══╝ ██║   ██║██║╚██╗██║██║   ██║██╔══██╗██╔══██║██║╚██╗██║██╔═██╗
 ███████╗██║  ██║██║     ██║     ╚██████╔╝██║ ╚████║╚██████╔╝██████╔╝██║  ██║██║ ╚████║██║  ██╗
 ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝      ╚═════╝ ╚═╝  ╚═══╝ ╚═════╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝
```

### Internet Banking 2.0 · Private Bug Bounty Program

**LappungCTF Vol. 3.0 · Kategori Bug Bounty**

![Python](https://img.shields.io/badge/python-3.9%2B-86d3e3?style=for-the-badge&logo=python&logoColor=white)
![Deps](https://img.shields.io/badge/dependencies-0-d9ec4f?style=for-the-badge)
![Findings](https://img.shields.io/badge/findings-208-ff5a5f?style=for-the-badge)
![Flags](https://img.shields.io/badge/flags-none-5b5ff2?style=for-the-badge)

*Tidak ada flag. Kamu cuma bisa dapat poin dari laporan yang lolos triase.*

</div>

---

> [!WARNING]
> **Aplikasi ini sengaja dibuat rentan.** Jalankan hanya di `127.0.0.1`, di VM terisolasi, atau di lab lomba.
> Jangan di-expose ke internet. Bank, nasabah, dan semua datanya fiktif.

## 🏦 Tentang

**LappungBank** adalah bank digital regional (fiktif) yang berpusat di Bandar Lampung, dengan sekitar 1,2 juta nasabah ritel dan UMKM.
Bulan ini mereka meluncurkan **Internet Banking 2.0**, dan sebelum dibuka ke publik, kamu diundang untuk membobolnya lebih dulu.

Yang paling mereka khawatirkan:

| | Aset | Contoh |
|---|---|---|
| 💸 | **Uang nasabah** | saldo, transfer, pinjaman, kartu |
| 🪪 | **Data pribadi** | NIK, nomor kartu, dokumen pinjaman |
| 🔐 | **Sistem internal** | portal staf, infrastruktur |

## 🎯 Scope

| Host | Isi | Prioritas |
|---|---|---|
| `www.lappungbank.my.id` | Situs profil perusahaan, karier, kontak | 🟢 Rendah |
| `ib.lappungbank.my.id` | Internet Banking 2.0: dashboard, rekening, tabungan, tagihan, kartu, pinjaman, investasi, transfer, pesan | 🔴 **Tinggi** |
| `api.lappungbank.my.id` | REST API v1 dan GraphQL v2 (dipakai aplikasi mobile) | 🔴 **Tinggi** |
| `partner.lappungbank.my.id` | Portal Open Banking (OAuth 2.0) untuk mitra fintech | 🔴 **Tinggi** |
| `staff.lappungbank.my.id` | Portal staf dan admin, khusus jaringan kantor | 🔴 **Tinggi** |
| `*.lappungbank.my.id` | Host atau port lain yang kamu temukan sendiri | ⚖️ Sesuai dampak |

**Di luar scope:** `status.lappungbank.my.id`, infrastruktur lomba (VPN, dashboard, scoreboard, DNS), lingkungan tim lain, DoS dalam bentuk apa pun, dan social engineering.

## 🧪 Akun uji

| Username | Password | Peran |
|---|---|---|
| `alice` | `alice123` | nasabah, punya rekening, kartu, dan pinjaman |
| `bob` | `bob123` | nasabah kedua, untuk membuktikan akses lintas akun |

Akun lain yang kamu temukan adalah nasabah atau staf fiktif di lingkunganmu sendiri.

## 💥 Apa yang menunggu

```
  CRITICAL  ████████████████████████████████████████████  88
  HIGH      ███████████████████████████████████████       78
  MEDIUM    ███████████                                   21
  LOW       ███████████                                   21
                                                    ─────────
                                                      208 bug
```

| Severity | Contoh dampak | Poin |
|---|---|---:|
| 🟥 **Critical** | Eksekusi perintah di server, ambil alih akun admin atau staf, manipulasi saldo, dump seluruh nasabah | **500** |
| 🟧 **High** | Akses data atau aksi di akun nasabah lain, stored XSS, SSRF ke jaringan internal, baca file server | **250** |
| 🟨 **Medium** | Kebocoran konfigurasi, CORS berbahaya, kelemahan sesi, logika bisnis berdampak kecil | **100** |
| 🟦 **Low** | Banner versi, header keamanan hilang, kebocoran info minor | **25** |

- ⛓️ **Chain bonus +50%**: rangkai beberapa celah menjadi satu dampak yang lebih besar.
- 🩸 **First blood +20%**: diberikan ke tim pertama yang melaporkan celah itu dengan valid.
- 🎯 **Data unik per tim**: nomor rekening, NIK, kartu, token, dan isi file berbeda di setiap lingkungan. Jadi laporan hasil salinan tim lain tidak akan lolos.

## 📜 Aturan main

1. Kirim header `X-Bug-Bounty: <nama-tim>` di **setiap** request.
2. Maksimal **20 request/detik** per tim.
3. Cukup buktikan dampaknya, lalu berhenti. Dump massal tidak menambah poin.
4. Untuk aksi yang mengubah data, pakai `alice`/`bob` atau akun buatanmu sendiri.
5. Dilarang memasang backdoor. Untuk membuktikan RCE, cukup `id`, `hostname`, atau isi satu file.
6. Satu laporan untuk satu akar masalah. Hasil scanner tanpa PoC manual tidak dinilai.

## 🚀 Jalankan lokal

Kamu cuma butuh Python 3.9+. Tidak ada `pip install` dan tidak perlu database eksternal.

```bash
python app.py                    # http://127.0.0.1:8080
python app.py --port 9000        # ganti port
./run.sh                         # Linux / macOS
run.bat                          # Windows
```

Untuk reset data: hentikan server, hapus `data/lappung.db`, lalu jalankan ulang. Database akan di-seed ulang otomatis.

## 🗂️ Struktur

```
lappungbank/
├── app.py            HTTP server + routing
├── core/             router, sesi, DB, sandbox runtime, WAF
├── modules/          auth · home · money · credit · social · settings · admin · corp · partner
├── static/           Night Ledger design system
├── data/             lappung.db + uploads (dibuat saat runtime)
├── infra/            nginx, docker-compose, evidence per tim, reset
└── Dockerfile
```

## 🛠️ Untuk panitia

```bash
docker build -t lappungbank:latest .
cd infra
bash nginx/gen_certs.sh nginx/certs
python gen_evidence.py --teams 1-20 --key "$ORG_SECRET" --out teams
cp envs/team01.env.example envs/team01.env
docker compose --env-file envs/team01.env -p team01 up -d
bash reset_team.sh 01            # reset ~detik, bukti tetap identik
```

- Ada satu stack per tim, app tanpa egress, dan nginx meneruskan header apa adanya. Detailnya di [`infra/README.md`](infra/README.md).
- Image **tidak** memuat `catalog.py`, `selftest.py`, atau `evidence_master.csv` (lihat `.dockerignore`).
- Setiap selesai mengubah kode, jalankan `selftest.py` ke **salinan** server. Hasilnya harus `130/130 passed`.

```bash
LAPP_TEST_PORT=18080 python selftest.py
```

## ⚖️ Safe harbor

Selama mengikuti aturan di atas, pengujianmu dianggap sah dan beritikad baik, **hanya di dalam lab lomba**.
Menyerang sistem nyata mana pun, termasuk bank sungguhan, tetap ilegal.

<div align="center">

**Happy hunting.** 🐛💰

<sub>Built for LappungCTF Vol. 3.0 · Semua nama, rekening, NIK, dan transaksi adalah data fiktif.</sub>

</div>
