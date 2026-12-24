# Syarat lulus: pagar-akses jadi alat pakai (MVP / M1)

Ditulis **sebelum** kode MVP, mengikuti etika proyek (kriteria dulu — lihat [SYARAT-LULUS.md](SYARAT-LULUS.md),
[SYARAT-BFLA.md](SYARAT-BFLA.md)). Rancangan: [RANCANGAN-ALAT.md](RANCANGAN-ALAT.md). MVP lulus bila **semua**
kriteria berikut terpenuhi.

## Kriteria

1. **Onboarding lengkap — `PANDUAN-ATURAN.md`.** Mendokumentasikan **setiap** kunci TOML yang dibaca `pagar.py`
   (`[aplikasi]`, `[akun]` termasuk `auth/auth_header/masuk/saya/admin/pengguna/daftar/bootstrap`, `[segmen]`,
   `[jenis.X]` termasuk `buat/isi/id/id_op/id_akhir/lihat/hak/nilai/sesudah`, `[isi]`, `[hak_fungsi]`
   termasuk `isi/semai/potret`, `[kecuali]`, `[gabung]`, `[pecah]`, `[param]`, `[siapkan]`), masing-masing dengan
   ≥ 1 contoh. Memuat: **model bukti** (teruji / tidak teruji / BOCOR / BERUBAH / PERIKSA / TANPA ATURAN /
   dikecualikan), **pohon keputusan** singkat, dan **resep auth** untuk 4 skema nyata.

2. **Scaffold — `--init`.** `python pagar.py --init <berkas>` menulis kerangka `aturan.toml` **berkomentar** yang:
   (a) **parse** dengan `tomllib` tanpa galat; (b) menolak menimpa berkas yang sudah ada; (c) menunjuk ke
   `PANDUAN-ATURAN.md`. Kerangka yang sama tersimpan sebagai `contoh/aturan-kerangka.toml`.

3. **Action nyata — `contoh/gerbang.yml`.** Workflow GitHub siap-salin: nyalakan app dev (localhost, data palsu)
   → ambil spec → `pagar.py --kunci --ketat --json` → unggah `hasil.json`. YAML sah, berkomentar, dan dijelaskan
   di README.

4. **README jadi pintu masuk.** Memimpin dengan "apa ini" + **Quickstart ≤ 5 langkah** untuk app sendiri, lalu
   menautkan manual (`PANDUAN-ATURAN.md`) dan cerita riset (`HASIL.md`, `PEMBANDING-AI.md`, `SYARAT-*.md`) sebagai
   **latar & bukti** (tak dibuang).

5. **`--help` berguna.** Menampilkan contoh pemakaian dan arti **kode keluar** (0 lolos / 1 gerbang gagal).

6. **Tak merusak & tetap pada prinsip.** `python -m unittest discover -s uji` tetap **lulus semua**; tetap
   **nol dependensi** (pustaka standar, Python ≥ 3.11); penjaga **localhost-only** utuh; **tanpa AI saat uji**.

7. **Uji "dari docs saja".** Seorang pendatang baru, berbekal `PANDUAN-ATURAN.md` + `contoh/aturan-kerangka.toml`
   saja (tanpa membaca `pagar.py`), bisa menulis aturan untuk app sederhana (satu objek per-pengguna) dan
   menjalankan gerbang.
   ✅ **TERPENUHI (empiris, 24 Des 2026).** Agen berkonteks-segar, hanya dari docs, menulis aturan untuk Gotify
   (subset objek-per-pengguna): `--ketat` keluar kode 0, 11/11 endpoint diputuskan (4 teruji + 7 dikecualikan),
   0 TEMUAN/PERIKSA, cocok ground truth (0 FP). Bukti: [bukti/pendatang-baru/](bukti/pendatang-baru/). Umpan
   balik agen dipakai memperbaiki 5 titik di PANDUAN-ATURAN.md. Lanjutan (di luar #7): permukaan penuh + app benar-benar baru.

## Di luar lingkup MVP (→ M2)
Paket `pip`/`pipx`; `--init` membaca OpenAPI untuk pra-isi endpoint; pengambilan spec otomatis; pesan galat
yang lebih ramah; sub-perintah CLI. Tak menghalangi M1.
