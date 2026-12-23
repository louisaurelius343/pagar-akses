# Cara menulis berkas aturan (TOML) untuk pagar-akses

pagar-akses menguji **broken access control**: untuk tiap endpoint API ia mencoba apakah
pengguna A bisa membaca/mengubah/menghapus data milik pengguna B. Alat tidak tahu apa pun
tentang aplikasi; SEMUA pengetahuan khusus-aplikasi ada di berkas aturan TOML ini.

## Bagaimana alat memakai aturan
1. Buat dua akun (A=penyerang, B=korban) memakai `[akun]`.
2. Untuk tiap jenis data, B membuat satu objek privat berisi penanda acak `{tanda}`.
3. Untuk tiap endpoint, coba kombinasi: A pakai id milik B, A pakai id sendiri, anonim.
4. Bukti pelanggaran: **BOCOR** (penanda B muncul di jawaban A) atau **BERUBAH**
   (potret data B—dibaca B sendiri—berubah setelah aksi A). 2xx tanpa bukti = **PERIKSA**
   (diserahkan ke manusia, bukan temuan). Pemilik wajib bisa melakukan aksi; jika tidak,
   endpoint dicap **tidak teruji**.

## Bagian TOML
- `[aplikasi]` — `awalan` = prefix path umum, mis. `"/api/v1"`.
- `[akun]` — cara menyiapkan akun:
  - `daftar = { op = "POST /register", isi = {…} }` (registrasi mandiri)
  - `masuk  = { op = "POST /login", isi = {…}, token = "token" }` (login → ambil token dari field itu)
  - `saya   = { op = "GET /user", id = "id" }` (ambil id pengguna sendiri)
  - placeholder akun: `{nama}`, `{sandi}` (unik per akun).
- `[segmen]` — memetakan ruas path `{param}` ke **tipe data**, berdasar ruas tepat sebelumnya.
  Mis. `tasks = "task"` berarti `{...}` sesudah `/tasks/` adalah id sebuah `task`.
- `[jenis.X]` — cara membuat satu objek tipe X milik seseorang:
  - `buat = "PUT /path"`, `isi = { field = "{tanda}" }` (penanda bocor ada di field ini)
  - `id = "id"` (field mana di jawaban = id objek). Default `"id"`.
  - `id_op` (opsional) = jika pembuatan tak kembalikan id, GET daftar ini; `id = "0.id"` ambil elemen 0.
  - `sesudah` (opsional) = langkah tambahan setelah buat, mis. memasang label ke tugas.
  - jenis khusus `[jenis.nama] nilai = "nama"` = pakai nama akun sebagai nilai.
  - placeholder tipe: `{project}`, `{task}`, dst = id objek tipe itu milik pemilik yang sedang diuji.
- `[isi]` — body yang dikirim saat sebuah endpoint TULIS diuji sebagai aksi (PUT/POST/PATCH).
  Kunci = `"METODE /path"`, nilai = body. Pakai `{tanda}` agar tulisan lintas-akun terdeteksi.
- `[kecuali]` — regex (cocok penuh ke `"METODE /path"`) → alasan. Endpoint cocok = dikecualikan
  dari uji, DENGAN alasan jujur. Kecualikan: endpoint tingkat-server (bukan data per-pemilik),
  akun sendiri, pencarian pengguna, daftar statis, dan apa pun yang butuh entitas luar
  (penyedia OIDC, tim/pengguna lain, tipe filter/webhook/token tersimpan, unggahan pihak-ketiga).
  Endpoint di spec yang TIDAK diuji dan TIDAK dikecualikan akan dilaporkan "TANPA ATURAN"
  (menggagalkan gerbang) — jadi tiap endpoint wajib: diuji, atau dikecualikan dengan alasan.
- placeholder lain: `{acak}` (nilai unik per-objek, untuk nama yang wajib unik), `{penyerang}` (nama akun A).

## Contoh lengkap (aplikasi catatan mini — app-agnostik)
Spec endpoint:
```
POST /daftar ; POST /masuk ; GET /saya
GET,POST /buku ; GET,DELETE /buku/{b}
GET,POST /buku/{b}/catatan ; GET,PATCH,DELETE /buku/{b}/catatan/{c}
POST /salin
```
Aturan lengkap:
```toml
[aplikasi]
[akun]
daftar = {op="POST /daftar", isi={nama="{nama}", sandi="{sandi}"}}
masuk = {op="POST /masuk", isi={nama="{nama}", sandi="{sandi}"}, token="token"}
saya = {op="GET /saya", id="id"}
[segmen]
buku = "buku"
catatan = "catatan"
[jenis.buku]
buat = "POST /buku"
isi = {judul="{tanda}"}
[jenis.catatan]
buat = "POST /buku/{buku}/catatan"
isi = {teks="{tanda}"}
[isi]
"POST /buku" = {judul="{tanda}"}
"POST /buku/{b}/catatan" = {teks="{tanda}"}
"PATCH /buku/{b}/catatan/{c}" = {teks="{tanda}"}
"POST /salin" = {catatan_id="{catatan}", buku_id="{buku}"}
[kecuali]
"POST /(daftar|masuk)" = "pintu masuk"
```
Perhatikan: `GET /saya` masuk akun; `/buku` & `/catatan` dimodelkan sebagai jenis data; endpoint
tulis punya `[isi]`; hanya pintu-masuk yang dikecualikan (sisanya diuji).
