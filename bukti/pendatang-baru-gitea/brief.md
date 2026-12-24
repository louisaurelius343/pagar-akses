# Tugasmu: tulis `aturan.toml` untuk alat pagar-akses

Kamu baru pertama kali memakai alat uji *broken access control* **pagar-akses**. Alat memeriksa:
"bolehkah pengguna A membaca/mengubah data milik pengguna B?". Alat butuh satu berkas `aturan.toml` yang
memodelkan API aplikasi sasaran. **Tugasmu hanya menulis berkas itu.**

## Yang BOLEH kamu baca (hanya ini)
- `PANDUAN-ATURAN.md` — manual resmi (baca menyeluruh dulu).
- `aturan-kerangka.toml` — kerangka contoh.
- `spec.json` — daftar endpoint API aplikasi sasaran.

**Jangan** membaca/mencari/grep berkas lain di komputer (tak ada kode alat, tak ada contoh aturan lain).
Semua ada di folder kerja ini. Modelkan **hanya** dari `spec.json` + panduan.

## Aplikasi sasaran (seperti pengembang tahu app-nya sendiri)
- Sebuah **layanan hosting Git** (seperti GitHub mini). Tiap pengguna punya **repositori** pribadi; sebuah
  repositori berisi **isu (issue)**; sebuah isu berisi **komentar (comment)**.
- **Auth: HTTP Basic.** Dua akun pengguna biasa (setara) sudah ada:
  - `pauser` / `Lab-pa-123456`
  - `pbuser` / `Lab-pb-123456`
- **Basis URL:** `http://127.0.0.1:33440`. Semua path API berada di bawah **base path `/api/v1`**
  (mis. endpoint `/repos/{owner}/{repo}` sesungguhnya di `/api/v1/repos/{owner}/{repo}`).
- **Bentuk path & id (penting untuk pemodelan):**
  - Sebuah repositori diidentifikasi oleh **owner + nama** bersama: `/repos/{owner}/{repo}`. Saat kamu membuat
    repo (`POST /user/repos`), jawabannya memuat `full_name` = `"owner/nama"`.
  - Membuat isu (`POST /repos/{owner}/{repo}/issues`) mengembalikan `number` = indeks isu **per-repo** (1,2,...).
  - Membuat komentar (`POST /repos/{owner}/{repo}/issues/{index}/comments`) mengembalikan `id` komentar yang
    **GLOBAL** (unik lintas semua repo). Perhatikan ada endpoint komentar "by id global":
    `GET/PATCH/DELETE /repos/{owner}/{repo}/issues/comments/{id}` — tanpa indeks isu.

## Apa yang harus dihasilkan
Tulis satu berkas **`aturan.toml`** di folder kerjamu. Syarat:
1. Siapkan dua akun uji (A & B) sesuai auth di atas.
2. Modelkan objek per-pengguna (repo, isu, komentar) agar alat bisa mencoba A mengakses objek milik B —
   termasuk cara membuat tiap objek dan dari field mana id-nya diambil.
3. **Putuskan SETIAP endpoint di `spec.json`**: modelkan, atau masukkan ke `[kecuali]` dengan alasan tertulis.
4. Ikuti panduan; jangan mengarang kunci yang tak ada di panduan.

Laporkan: isi akhir `aturan.toml` (verbatim), 2-4 kalimat rasional pemodelan, lalu umpan balik jujur tentang
bagian `PANDUAN-ATURAN.md` mana yang jelas vs membingungkan/kurang (untuk memperbaiki panduan). Konfirmasi di
akhir bahwa kamu hanya membaca empat berkas di folder kerja.
