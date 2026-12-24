# pagar-akses

Penguji **broken access control** berbasis aturan, **tanpa AI saat uji**. Ia menjawab dua pertanyaan untuk tiap endpoint API: *"bolehkah orang X melakukan aksi Y pada data Z milik orang lain?"* (BOLA / OWASP API1) dan *"bolehkah pengguna biasa melakukan aksi yang mestinya hanya untuk admin?"* (BFLA / OWASP API5) — lalu **membuktikannya** dengan permintaan sungguhan, bukan menebak dari kode.

> Status: bukti kelayakan + generalisasi + pembanding AI **selesai**; dua kelas akses (BOLA/API1 + BFLA/API5) diuji di 7 app, satu **temuan buta positif** (File Browser); perburuan positif BFLA di app matang = true negative (gerbang peran benar). Lihat [HASIL.md](HASIL.md) dan [PEMBANDING-AI.md](PEMBANDING-AI.md).

## Masalah
Broken Access Control adalah **#1 OWASP**: "A bisa membaca/mengubah data B". Bug ini jarang terlihat di kode status (sering 200 OK yang wajar), gampang lolos uji fungsional, dan muncul lagi tiap kali endpoint baru ditambah. Pendekatan umum "AI baca kode" bisa menemukannya, tapi berbiaya token tiap kali, tak deterministik, dan tak bisa memastikan temuannya nyata.

## Ide inti (first-principles)
1. **Aturan disusun manusia** (boleh dibantu AI sekali di awal) dalam TOML: apa jenis datanya, bagaimana membuatnya, endpoint mana di luar lingkup — satu-satunya bagian yang tahu aplikasi.
2. **Brute-force kombinasi** pemilik / pengguna-lain / anonim untuk tiap endpoint, dengan dua akun (A penyerang, B korban), plus akun admin (P) untuk menguji eskalasi hak (BFLA): endpoint khusus-admin yang dicoba pengguna biasa/anon.
3. **Bukti, bukan tebakan** — tiap data korban memuat penanda acak:
   - **BOCOR** — penanda korban muncul di jawaban penyerang.
   - **BERUBAH** — potret data korban (dibaca pemiliknya) berubah setelah serangan.
   - **PERIKSA** — 2xx dengan data pribadi tapi tak terbukti bocor/berubah → diserahkan ke manusia, **bukan** temuan.
   - Pemilik **wajib** berhasil melakukan aksi itu; kalau tidak, endpoint dicap **tidak teruji**, bukan "aman".
4. **Nol AI, nol token saat uji.** Tiap lari deterministik dan gratis → cocok jalan tiap commit.

`pagar.py` tak mengenal aplikasi apa pun; semua yang khusus-aplikasi ada di `aturan/<app>.toml`.

## Pakai
```
# gerbang (keluar kode 1 bila ada masalah akses / lingkup menyusut)
python pagar.py --basis http://127.0.0.1:PORT --spec openapi.json \
    --aturan aturan/app.toml --kunci aturan/app.lock --ketat --json hasil.json

# saat sengaja menambah/mengubah endpoint: perbarui manifest
python pagar.py --basis http://127.0.0.1:1 --spec openapi.json \
    --aturan aturan/app.toml --kunci-keluar aturan/app.lock
```
Keluar **kode 1** bila ada salah satu: TEMUAN akses, endpoint tanpa aturan, endpoint **baru** yang belum ada di manifest (`aturan/app.lock`), atau (dengan `--ketat`) endpoint yang **gagal diuji**. Inilah kait gerbang CI: tiap endpoint wajib punya keputusan tertulis — diuji, atau dikecualikan dengan alasan. Peluncur + contoh siap-pakai ada di `target*/` (Vikunja, memos, Gitea; semua lokal, data palsu).

## Bukti (ringkas — detail di HASIL.md)
Diuji di **lima aplikasi nyata dengan model sumber & skema auth berbeda**, tiap kali dikonfirmasi lewat permintaan mentah independen (ground truth):

| App | Model sumber | Hasil |
|---|---|---|
| Vikunja 2.1.0 → 2.3.0 | id-datar | **menemukan 2 IDOR nyata** (BOCOR), diam di versi tambalan, 0 alarm palsu |
| memos 26.11.3 | nama-sumber (buta) | true negative, 0 alarm palsu |
| Gitea 1.18.0 | owner/repo (buta) | true negative dalam lingkup; lalu **CWE-639** terdeteksi: A menghapus & menyunting komentar privat B lewat id global (BERUBAH), cocok pola Gogs CVE-2026-25120 |
| Gotify 2.4.0 | ber-owner, auth Basic (buta) | true negative (semua lintas-akun 404 + eskalasi admin 403); bug in-range era (GHSA-3hcj) di luar model (kredensial akun-sendiri) |
| File Browser 2.23.0 | hash-share global, auth X-Auth (buta) | **deteksi buta POSITIF**: IDOR hapus-share lintas-pengguna (CWE-639) — A menghapus share milik B dengan hash-nya (BERUBAH). Terkonfirmasi sumber (v2.23.0 tanpa cek pemilik; versi kini menambahnya), **tak ada di DB advisory** |

Bug akses nyata tertangkap di app nyata, dengan logika yang sama dan beda hanya pemodelan TOML — termasuk **satu temuan BUTA** (File Browser: advisory tak dibaca sampai temuan dikunci, lalu dikonfirmasi kode sumber): IDOR hapus-share lintas-pengguna yang **tak terkatalog di DB advisory**. Lima app diuji dengan **empat skema auth** (Bearer, nama-sumber AIP, Basic+akun-prasedia, X-Auth token-mentah) dan **empat model id** (datar, nama-sumber, gabung owner/repo, hash global) — inti `pagar.py` tetap tak mengenal aplikasi apa pun.

**Cakupan (jujur):** tiap uji sengaja hanya melingkupi sebagian endpoint (18% Vikunja, 13% memos, 2% Gitea tukar-pemilik, 38% Gotify, 4% File Browser); sisanya dikecualikan dengan alasan tertulis — pada File Browser hanya 1 dari 23 endpoint yang sah diuji tukar-pemilik (sisanya beralamat relatif-scope, bukan id global), dan justru endpoint itulah yang rentan. Ini **penjaga regresi berlingkup**, bukan pemindai menyeluruh — dan manifest + `--ketat` menjaga lingkup tak menyusut diam-diam. Rincian di [HASIL.md](HASIL.md).

## Pembanding dengan AI (detail di PEMBANDING-AI.md)
AI (gpt-6.1-terra) **unggul menemukan & menjelaskan** dari kode fokus, tapi **tak bisa memastikan**, **tidak deterministik** (pada kode tambalan: 5 temuan lalu 1), dan **buta** pada kontrol akses yang tersebar di berkas lain. pagar-akses **membuktikan** tiap temuan, 0 alarm palsu, **0 token/lari**. **Jawaban tesis "efisienkan + otomatiskan":** pakai AI *sekali* untuk bantu menyusun aturan, lalu jalankan konfirmer gratis-deterministik selamanya sebagai gerbang CI.

**Uji inti tesis itu** (detail di [PEMBANDING-ATURAN-AI.md](PEMBANDING-ATURAN-AI.md)): AI menyusun draf aturan Vikunja dari digest spec — **5.223 token sekali**, lalu **1 baris** koreksi manusia. Hasilnya **jalan, cakupan 27% (vs 18% manual), dan menemukan 3 bug nyata vs 2** (dua di antaranya terlewat aturan manual, diverifikasi ground truth) — tapi melewatkan 1 bug yang perlu pengetahuan semantik, dan meninggalkan 10 PERIKSA + 5 tidak-teruji untuk ditinjau manusia. Setelah **pembenahan manusia terukur** (1 pemodelan + 5 baris `[kecuali]` + triase ground-truth), ia jadi ruleset gerbang-ketat **bersih**: 0 tidak-teruji, **4 temuan nyata (vs 2 manual), 0 alarm palsu**; triase membuktikan 10 PERIKSA semuanya 2xx no-op (desain PERIKSA mencegah false-positive). Kesimpulan: **bukan nol-manusia**, tapi kerja manusia bergeser dari *menulis semua aturan* ke *meninjau draf + mengisi celah* — lalu konfirmer jalan gratis selamanya.

## Gerbang CI
`.github/workflows/pagar.yml` menjalankan uji regresi penguji di tiap push/PR, dan memuat templat langkah **gerbang app-nyata** (`--kunci` + `--ketat`): nyalakan app-mu, jalankan `pagar.py`; build gagal bila ada akses tembus, endpoint tanpa aturan, endpoint baru di luar manifest, atau endpoint yang gagal diuji. Jadi setiap endpoint baru wajib punya keputusan akses yang tertulis sebelum bisa masuk — pola `[kecuali]` yang lebar tak bisa menelannya diam-diam.

## Batas jujur
- Hanya menemukan yang **dilingkupi/dimodelkan** — bukan pemindai ajaib.
- Butuh app yang bisa dijalankan + aturan; bukan analisis statis.
- Kelas yang didukung: aksi pada objek yang teridentifikasi id (di path/body), termasuk id-sub global di induk salah. Kontrol berbasis alur rumit (mis. PR/review berlapis) perlu pemodelan tambahan.

## Struktur
| Berkas | Isi |
|---|---|
| `pagar.py` | Penguji, tak mengenal aplikasi. |
| `aturan/*.toml` | Aturan per-aplikasi (satu-satunya yang khusus-app). |
| `aturan/*.lock` | Manifest endpoint yang disetujui; endpoint baru menggagalkan gerbang `--ketat`. |
| `uji/test_pagar.py` | Uji di aplikasi mini: tiap celah harus berbunyi, versi aman harus diam, gerbang harus gagal pada endpoint baru/tak-teruji. |
| `target*/` | Peluncur + hasil untuk Vikunja / memos / Gitea (lokal, data palsu). |
| `bukti/` | Probe ground truth + artefak mentah pembanding AI; `bukti/aturan-ai/` = eksperimen AI-susun-aturan. |
| `HASIL.md`, `PEMBANDING-AI.md`, `PEMBANDING-ATURAN-AI.md`, `SYARAT-LULUS.md` | Hasil, pembanding AI baca-kode, uji AI-susun-aturan, kriteria lulus (ditulis sebelum uji). |
