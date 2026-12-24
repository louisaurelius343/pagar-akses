# Uji pendatang-baru (onboarding) — bukti

Menguji kriteria **SYARAT-ALAT.md #7**: apakah pendatang baru bisa menulis aturan **hanya dari dokumentasi**,
tanpa membaca `pagar.py` atau aturan lain.

## Metode (terkendali)
- **Penulis = agen berkonteks-segar** (sesi Claude terpisah), diberi folder kerja berisi **hanya** empat berkas:
  `PANDUAN-ATURAN.md`, `contoh/aturan-kerangka.toml` (sebagai `aturan-kerangka.toml`), `spec.json`, `brief.md`.
  Diinstruksikan membaca **hanya** keempatnya — tak ada `pagar.py`, tak ada `aturan/*.toml` lain di folder itu.
- **Sasaran:** Gotify (binari/peluncur dipakai ulang), tapi agen tak diberi tahu nama/versi app; brief hanya
  menyebut "server notifikasi" ber-objek `application`/`client`, auth Basic, 2 akun pra-sedia.
- **Permukaan (`spec.json`):** subset objek-per-pengguna (`application` + `client` CRUD) + `/current/user` +
  `/health` + `/version` → agen wajib juga memakai `[kecuali]`. Sesuai lingkup #7 ("app sederhana").
- Berkas ini (`aturan.toml`, `spec.json`, `brief.md`, `hasil-newcomer.json`) = artefak mentah uji.

## Hasil (terhadap ground truth)
- `pagar.py --ketat` dengan `aturan.toml` buatan agen → **keluar kode 0** (gerbang lolos).
- Cakupan **11/11 endpoint diputuskan**: 4 teruji (PUT/DELETE `/application/{id}` & `/client/{id}`), 7 dikecualikan.
  **0 TANPA ATURAN, 0 TEMUAN, 0 PERIKSA.**
- Ground truth independen: B buat application (marker `RAHASIA-B-9f3a`); A `GET /application` **tak** memuat marker;
  A `PUT`/`DELETE /application/{id_B}` → **404**; anon `DELETE` → **401**; app korban tetap ada. → Gotify
  mengisolasi per-pengguna → **true negative**; aturan agen cocok dengan ground truth, **0 alarm palsu**.

→ Kriteria #7 **terpenuhi secara empiris**: docs saja cukup untuk menulis aturan yang jalan, lengkap, lolos
gerbang ketat, dan 0 FP.

## Umpan balik agen → perbaikan PANDUAN (diterapkan)
Agen menandai 5 titik tak-jelas; semua benar dan dikonfirmasi lari ini, lalu diklarifikasi di `PANDUAN-ATURAN.md`:
1. Endpoint **daftar koleksi** (`GET /x` tanpa `{id}`) tak dibahas → ditambah ke pohon keputusan.
2. `lihat` memakai endpoint **daftar** (saat tak ada `GET /x/{id}`) → ditegaskan sah.
3. Interaksi `[kecuali]` × `buat`/`lihat` (op yang sama boleh dikecualikan **dan** jadi mekanisme) → dieksplisitkan.
4. `DELETE /x/{id}` tanpa body diuji otomatis via `[segmen]` tanpa entri `[isi]` → dikonfirmasi.
5. Peran `{tanda}` vs `{acak}` di body tulis → dijelaskan.

## Batas uji ini (jujur)
Permukaan sengaja subset objek-per-pengguna ("app sederhana" per #7). Belum diuji: permukaan penuh (pesan
ber-token-app, plugin, admin/BFLA) dan **app yang benar-benar baru** (di luar 7 app). Itu uji generalisasi lanjutan.
