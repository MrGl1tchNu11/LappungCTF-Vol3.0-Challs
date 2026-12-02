# Writeup Not Gacha Flag

### Main idea
Overwrite saved rip dengan `win` biar dapet flag, karena score gacha mustahil disamain

### How
#### Phase 1
Ada bug tipe: `nums` dideklarasi `int[8]` (32 byte) tapi inputnya pakai `scanf("%lf")` yang nulis 8 byte per slot. Jadi 8 input nulis 64 byte, dan slot 5, 6, 7 nimpa canary, saved rbp, sama saved rip.

Karena program nge-loop (`while (1) { banner(); play(); }`), satu koneksi bisa dipake berkali-kali. Ini penting karena leak baru keluar setelah semua write selesai.

#### Phase 2
Leak pie base. Loop skor cuma baca slot 1-4 terus dibagi 4. Slot 3 isinya pointer ke `.fini_array`, jadi tinggal zero slot 1, 2, 4 terus pakai `"."` di slot 3.

`"."` bikin `scanf("%lf")` gagal, jadi slot-nya ngga ketimpa sama sekali (stack-nya utuh).

```
score = (base + .fini_array) / 4
base  = score * 4 - 0x3d80
```

#### Phase 3
Round kedua, kirim 8 angka lagi tapi slot 5 sama 6 dibiarin pakai `"."` biar canary sama saved rbp aman, terus slot 7 diisi `win`.

```
. . . . . . . <win>
```

Saat `play()` return, canary check lolos dan rip langsung lompat ke `win()`.

### Additional Notes
- Input double harus presisi. Pakai `struct.unpack('d', p64(addr))[0]` terus kirim sebagai string, karena `%lf` baca desimal.
- Kalau binernya dijalanin dari folder `dist`, `flag.txt` ngga ada (cuma di `src`), jadi `win()` bakal bilang "flag.txt not found".
