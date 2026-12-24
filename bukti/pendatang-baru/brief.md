# Tugasmu: tulis `aturan.toml` untuk alat pagar-akses

Kamu baru pertama kali memakai alat uji keamanan **pagar-akses**. Alat itu memeriksa *broken access
control*: "bolehkah pengguna A membaca/mengubah data milik pengguna B?". Alat butuh satu berkas aturan
`aturan.toml` yang memodelkan API aplikasi sasaran. **Tugasmu hanya menulis berkas itu.**

## Yang BOLEH kamu baca (hanya ini)
- `PANDUAN-ATURAN.md` — manual resmi cara menulis aturan (baca ini dulu, menyeluruh).
- `aturan-kerangka.toml` — kerangka contoh berkomentar.
- `spec.json` — daftar endpoint API aplikasi sasaran (ini "permukaan" API-nya).

**Jangan** mencari atau membaca berkas lain di komputer (tidak ada kode alat, tidak ada contoh aturan lain).
Semua yang kamu butuhkan ada di tiga berkas di folder kerjamu ini. Modelkan **hanya** dari `spec.json` + panduan.

## Yang kamu tahu tentang aplikasi sasaran (seperti pengembang tahu app-nya sendiri)
- Ini server notifikasi. Tiap pengguna punya objek pribadi: **application** (`/application`, `/application/{id}`)
  dan **client** (`/client`, `/client/{id}`).
- **Auth: HTTP Basic.** Dua akun pengguna biasa sudah ada:
  - `pauser` / `Lab-pa-123456`
  - `pbuser` / `Lab-pb-123456`
- Ada `GET /current/user` yang mengembalikan user yang sedang login (punya field `id`).
- Basis URL saat diuji: `http://127.0.0.1:33450` (kamu tak perlu menjalankan apa pun).

## Apa yang harus dihasilkan
Tulis satu berkas **`aturan.toml`** di folder kerjamu. Syarat:
1. Siapkan dua akun uji (A & B) sesuai skema auth di atas.
2. Modelkan objek per-pengguna (application, client): cara membuatnya + body untuk aksi tulis, supaya alat bisa
   mencoba A mengakses objek milik B.
3. **Putuskan SETIAP endpoint di `spec.json`**: modelkan, atau masukkan ke `[kecuali]` dengan alasan tertulis.
   (Alat punya mode ketat: endpoint yang tak diputuskan akan menggagalkan gerbang.)
4. Ikuti panduan; jangan mengarang kunci yang tak ada di panduan.

Laporkan: isi akhir `aturan.toml`, lalu 2-3 kalimat alasan pemodelanmu + bagian panduan mana yang membantu
atau yang membingungkan (umpan balik untuk memperbaiki panduan).
