# Rancangan: pagar-akses jadi alat pakai

Tanggal: 24 Desember 2026. Dokumen **rancangan** (sebelum kode), mengikuti etika proyek: kriteria & desain
dulu. `SYARAT-ALAT.md` (kriteria terima penuh) ditulis **setelah** rancangan ini disetujui.

Premis: `pagar.py` sudah terbukti sebagai *mesin* (7 app, 2 kelas akses, 0 positif-palsu, 1 temuan buta positif).
Langkah ini **bukan** menambah deteksi, melainkan membuat orang lain bisa **memakainya** di app mereka sendiri —
sebagai gerbang regresi akses di lokal & CI, tetap **tanpa AI saat uji** dan **tanpa dependensi**.

---

## 1. Tujuan & bukan-tujuan

**Tujuan.** Seorang dev yang punya API dengan akun & data per-pengguna bisa, **hanya dari dokumentasi**:
menyalin satu berkas, menulis satu `aturan.toml`, lalu menjalankan gerbang "tak ada akses yang bocor / naik-hak"
di lokal dan di CI.

**Bukan-tujuan.** Pemindai pentest umum; pengganti review manusia; menguji produksi; apa pun yang pakai AI saat
uji atau menebak dari kode; GUI. Alat ini tetap **penjaga regresi berlingkup**, bukan pemindai menyeluruh.

**Pengguna sasaran.** Dev/tim dengan API ber-autentikasi yang ingin memastikan "A tak bisa baca/ubah data B"
(BOLA) dan "pengguna biasa tak bisa aksi admin" (BFLA) tetap benar tiap kali endpoint berubah.

---

## 2. Kondisi sekarang → celah jadi "alat pakai"

| Komponen | Status | Celah |
|---|---|---|
| Inti `pagar.py` | **Kuat**: single-file, pustaka standar, CLI (`--basis/--spec/--aturan/--json/--kunci/--ketat/--kunci-keluar`), gerbang+manifest, penjaga localhost | Pesan bantu minim; tak ada scaffold |
| Menulis `aturan.toml` | Skematik lengkap & teruji di 7 app | **Tak terdokumentasi** — hanya bisa dipelajari dari kode/contoh. Ini **penghalang utama** |
| Memulai app baru | — | Tak ada kerangka awal; mulai dari nol |
| GitHub Action | Template **komentar** di `.github/workflows/pagar.yml` | Belum berkas siap-pakai + panduan |
| Dokumentasi | `README.md` = cerita riset; `HASIL/PEMBANDING/SYARAT-*` = bukti | Tak ada "cara pakai untuk app-ku" |

Kesimpulan: mesinnya siap; yang kurang adalah **onboarding** (dokumen aturan + kerangka + quickstart) dan
**Action nyata**. Inti `pagar.py` nyaris tak perlu diubah.

---

## 3. Rancangan komponen (lingkup MVP)

### 3.1 Posisi & distribusi
Pertahankan kekuatan utama: **nol dependensi, satu berkas** (`pagar.py`, pustaka standar, Python ≥ 3.11 untuk
`tomllib`). Cara pakai inti: **salin `pagar.py` + tulis satu `aturan.toml`**. Paket `pip`/`pipx` ditunda ke M2
(opsional, bukan syarat). *(Keputusan 1)*

### 3.2 CLI
Pertahankan semua flag yang ada (tak merusak). Tambahan MVP:
- `--help` yang jelas dengan contoh pemakaian & arti kode keluar (**0** lolos / **1** gerbang gagal).
- `--init <nama>`: tulis `aturan/<nama>.toml` **kerangka berkomentar** (blok `[akun]/[segmen]/[jenis]/[hak_fungsi]/[kecuali]`
  kosong + petunjuk). Membaca OpenAPI otomatis untuk mendaftar endpoint awal → **M2**. *(Keputusan 2, 3)*

### 3.3 `PANDUAN-ATURAN.md` — manual aturan (inti onboarding)
Dokumen terpenting. Isi:
1. **Model bukti** satu paragraf tiap: `teruji`, `tidak teruji`, `BOCOR`, `BERUBAH`, `PERIKSA`, `TANPA ATURAN`, `dikecualikan`.
2. **Skema TOML** per bagian, dengan contoh minimal: `[aplikasi]` (awalan), `[akun]` (`auth`, `auth_header`,
   `masuk`, `saya`, `admin`, `pengguna`, `daftar`, `bootstrap`), `[segmen]`, `[jenis.X]` (`buat/isi/id/lihat/hak/nilai/id_op/id_akhir/sesudah`),
   `[isi]`, `[hak_fungsi]` (`isi/semai/potret`), `[kecuali]`, `[gabung]`, `[pecah]`, `[param]`, `[siapkan]`.
3. **Pohon keputusan** singkat: objek GET milik pengguna → `[segmen]`+`[jenis]`; aksi tulis → `[isi]`;
   aksi khusus-admin → `hak="admin"` / `[hak_fungsi]`; di luar lingkup → `[kecuali]` + **alasan tertulis**.
4. **Resep auth** merujuk 4 skema nyata: Bearer (Vikunja), nama-sumber (memos), Basic + akun pra-sedia
   (Gitea/Gotify/Gogs), X-header token-mentah (File Browser).

### 3.4 Template & contoh
- `contoh/aturan-kerangka.toml`: starter berkomentar (hasil `--init`).
- Tautkan **7 aturan nyata** (`aturan/*.toml`) sebagai contoh kelas berbeda (id-datar, nama-sumber, owner-join, hash global, BFLA).

### 3.5 GitHub Action nyata
Ubah template komentar jadi berkas siap-salin `contoh/gerbang.yml`: nyalakan app dev (localhost, DB sementara) →
ambil spec → `pagar.py --kunci --ketat --json` → unggah `hasil.json`. Plus bagian "Pakai di CI-mu" di README.

### 3.6 Keamanan tetap (tak berubah)
Penjaga **localhost-only** (`main()` menolak host non-lokal), **tanpa AI saat uji**, **data palsu**, dan catatan
tegas: **uji app dev sendiri**, jangan produksi.

---

## 4. Dokumentasi — pemisahan cerita vs cara-pakai
- `README.md` → **pintu masuk**: 1 paragraf "apa ini", **Quickstart 5 langkah**, lalu tautan.
- Cerita riset & bukti (`HASIL.md`, `PEMBANDING-AI.md`, `SYARAT-LULUS.md`, `SYARAT-BFLA.md`) tetap, ditautkan
  sebagai **"latar & bukti"** (tak dibuang — itu kekuatan portofolio).
- `PANDUAN-ATURAN.md` (baru) = manual. *(Keputusan 4: rombak README vs tambah `QUICKSTART.md`)*

---

## 5. Tahap & kriteria terima (sketsa; detail → `SYARAT-ALAT.md`)
- **M1 (MVP).** `PANDUAN-ATURAN.md` + `contoh/aturan-kerangka.toml` + `contoh/gerbang.yml` + README quickstart
  + `--init` kerangka + `--help` jelas.
  **Kriteria lulus:** seorang dev baru, **hanya dari docs**, bisa menulis aturan untuk app sederhana (mis. satu
  objek per-pengguna) dan menjalankan gerbang lokal + CI — tanpa membaca `pagar.py`.
- **M2.** `--init` baca OpenAPI; paket `pip`/`pipx`; pesan galat lebih ramah; mungkin ambil spec otomatis.

---

## 6. Keputusan terbuka (butuh keputusan Louis)
1. **Distribusi MVP:** cukup "salin `pagar.py`" (nol-dep) — *(rekomendasi)* — atau sekalian `pip`/`pipx`?
2. **`--init` scaffold:** masuk MVP *(rekomendasi)* atau M2? Kerangka statis *(rekomendasi)* atau baca OpenAPI (→ M2)?
3. **Bentuk CLI:** pertahankan flag datar + tambah `--init` saja *(rekomendasi, perubahan minim)* atau pindah ke
   sub-perintah (`pagar uji|kunci|init`)?
4. **Dokumentasi:** README jadi pintu-masuk singkat + cerita riset ditautkan *(rekomendasi)* atau tambah
   `QUICKSTART.md` terpisah dan biarkan README apa adanya?
5. **Nama** tetap `pagar-akses`? *(rekomendasi: ya)*

Setelah keputusan ini, saya tulis `SYARAT-ALAT.md` (kriteria terima M1), lalu baru kode MVP.
