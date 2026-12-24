# Syarat lulus: dimensi hak/peran (BFLA)

Ditulis 24 Desember 2026, **sebelum** fitur dibangun atau dijalankan. Jangan diubah sesudah hasil keluar;
koreksi ditulis di `HASIL.md`. Ini pendalaman pagar-akses dari BOLA (OWASP API1, "A akses data B")
ke **BFLA** (OWASP API5, "pengguna biasa melakukan aksi yang mestinya hanya untuk admin").

## Pertanyaan
Bisakah "aksi khusus-admin yang dilakukan oleh non-admin" ditemukan dengan aturan tertulis + kode biasa,
tanpa AI saat uji — dengan oracle yang sama jujurnya (bukti, bukan dugaan) dan **tanpa alarm palsu**?

## Model
Tambah aktor ber-hak **P (admin)**. Dua bentuk endpoint ber-hak:
- **Objek** (`[jenis.X] hak="admin"`): objek dibuat/dimiliki admin; slot `{id}` (mis. `GET`/`PUT`/`DELETE /api/user/{id}`). Pemilik-dunia = admin; penyerang = pengguna biasa + anon.
- **Fungsi** (`[hak_fungsi]`): aksi tanpa id objek (mis. `POST /api/user`, `PUT /api/settings`). Dibandingkan lewat potret admin sebelum/sesudah.

## Oracle (sama seperti BOLA, poros ganti dari kepemilikan → hak)
- **Baseline wajib:** admin harus BERHASIL melakukan aksi itu. Bila tidak → **tidak teruji**, bukan temuan
  (tak menuduh tanpa memastikan aksi itu memang hak admin).
- **ESKALASI (temuan)** hanya bila aksi oleh non-admin/anon menghasilkan:
  - **BERUBAH** — potret admin (mis. `GET /api/user`, `GET /api/settings`) berubah akibat aksi itu; atau
  - **BOCOR** — tanda milik data ber-hak admin muncul di jawaban non-admin.
- **PERIKSA** — 2xx tanpa salah satu bukti di atas (tinjau manusia, bukan temuan).
- **Ditolak benar** — 401/403/404 → tidak ada temuan.

## Lulus bila semuanya terpenuhi
1. Alat bisa menguji endpoint ber-hak objek **dan** fungsi, dengan baseline admin-berhasil.
2. **FP-NOL di app yang benar:** Gotify v2.4.0 — di uji buta #4 semua endpoint admin oleh non-admin = 403
   (ground truth). Dengan dimensi hak dinyalakan, endpoint admin itu harus jadi **teruji (oleh admin)**
   dan menghasilkan **0 temuan ESKALASI**. Tidak boleh ada alarm palsu.
3. Deterministik, tanpa AI, tanpa token saat uji.
4. Inti `pagar.py` tetap tak mengenal aplikasi apa pun; semua yang khusus-app ada di berkas aturan.
5. Uji BOLA yang lama tetap lulus (8/8 uji unit) — dimensi hak bersifat tambahan, bukan menggeser.

## Catatan jujur
Ini bukan uji buta untuk Gotify (advisory Gotify sudah dibaca di uji #4; diketahui 403). Jadi Gotify dipakai
sebagai **patokan FP-nol** (true negative yang sudah dipastikan), bukan untuk klaim temuan baru. Perburuan
positif BFLA buta — bila dilakukan — ditulis terpisah di `HASIL.md`.
