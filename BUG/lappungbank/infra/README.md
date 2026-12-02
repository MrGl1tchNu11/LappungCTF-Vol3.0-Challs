# LappungBank — infra per tim (Fase 3)

Satu proses app di balik nginx, satu stack per tim, isolasi lewat OpenVPN.
Nilai bukti unik per tim lewat `evidence.json`. Semua kerentanan lama tetap
(selftest 130/130, dites di salinan terisolasi).

## Komponen
| File | Guna |
|---|---|
| `../Dockerfile`, `../.dockerignore` | image app; **tanpa** kunci jawaban, jalan tanpa `--real-exec` |
| `gen_evidence.py` | hasilkan `teams/teamNN/evidence.json` + `evidence_master.csv` (deterministik) |
| `nginx/lappungbank.conf`, `proxy_common.conf` | 6 vhost, header trust diteruskan apa adanya, limit 20 rps, banner app bocor (M018) |
| `nginx/gen_certs.sh` | sertifikat self-signed SAN semua subdomain (jejak recon) |
| `docker-compose.yml` | stack per tim (nginx + app), app tanpa egress |
| `envs/teamNN.env` | port host per tim |
| `reset_team.sh` | reset ~detik; DB di-reseed dari evidence.json, log nginx tetap |
| `openvpn/README.md` | VPN + dnsmasq + iptables per tim |

## Jalankan (sekali)
```bash
docker build -t lappungbank:latest ..            # dari infra/
bash nginx/gen_certs.sh nginx/certs
python gen_evidence.py --teams 1-20 --key "$ORG_SECRET" --out teams
# -> teams/teamNN/evidence.json + teams/evidence_master.csv (RAHASIA panitia)
```

## Per tim
```bash
cp envs/team01.env.example envs/team01.env        # set port unik
docker compose --env-file envs/team01.env -p team01 up -d
# reset:
bash reset_team.sh 01
```

## Keamanan / catatan
- `evidence_master.csv` **hanya panitia** — jangan pernah masuk image/volume. (`.dockerignore` sudah menolak `teams/` dan csv.)
- App di network `internal: true` → RCE/SSRF pun tak bisa keluar atau ke tim lain.
- `reset_team.sh` tidak menyalin snapshot DB; ia menghapus DB lalu app **reseed dari evidence.json** (deterministik, hasil sama). Lebih sederhana dari salin-snapshot dan menjamin bukti identik. Data partner (tabel `oauth_*`) ikut ter-reset karena ada di `lappung.db`.
- Verifikasi tiap perubahan: jalankan `selftest.py` di **salinan** port 18080 (bukan server main), harus 130/130.

## Penyimpangan dari rencana awal (ORGANIZER §1/§5)
- `www`/`partner` bukan container terpisah; dilayani app yang sama (nginx map Host).
- Nilai bukti tidak di-hardcode per image: semua lewat `core/evidence.py` yang membaca `data/evidence.json` (default = placeholder, agar repo & selftest tak berubah). Jadi **satu image** untuk semua tim; yang beda hanya `evidence.json` yang di-mount.
- nginx/compose/VPN belum bisa diuji di sandbox Windows (tak ada docker/nginx); config standar, uji di host Linux acara (lihat checklist `openvpn/README.md` dan Fase 4).
