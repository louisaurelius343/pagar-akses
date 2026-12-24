# Panduan menulis aturan pagar-akses

`pagar.py` tak mengenal aplikasi apa pun. Semua pengetahuan khusus-app ada di **satu berkas `aturan.toml`**:
apa jenis datanya, bagaimana membuatnya, endpoint mana di luar lingkup. Panduan ini menjelaskan tiap kunci
berikut contohnya, supaya kamu bisa menulis aturan untuk app-mu sendiri **tanpa membaca kode `pagar.py`**.

Mulai cepat:
```
python pagar.py --init aturan/app.toml     # tulis kerangka berkomentar
# isi sesuai panduan ini, lalu:
python pagar.py --basis http://127.0.0.1:PORT --spec openapi.json --aturan aturan/app.toml
```

---

## 1. Cara kerja (yang perlu kamu tahu untuk menulis aturan)

Untuk **tiap endpoint** di spec, penguji mencoba kombinasi: **A (penyerang)**, **B (korban)**, **anonim**, dan
untuk uji hak **P (admin)**. Ia membuat data milik B (dengan **penanda acak**), lalu melihat apakah A bisa
membaca/mengubahnya. Dua akun uji A & B dibuat otomatis; kamu cuma memberi tahu **bagaimana** membuat objek dan
**di mana** id-nya.

Tiga aktor: **A** & **B** = pengguna biasa setara; **P** = admin (opsional, untuk uji hak/peran).

## 2. Model bukti — apa arti tiap hasil
Tiap endpoint berakhir di salah satu keadaan:

| Keadaan | Arti |
|---|---|
| **teruji** | Pemilik berhasil melakukan aksi, lalu kombinasi lintas-akun dicoba. Ini satu-satunya dasar untuk menyimpulkan "aman". |
| **tidak teruji** | Pemilik **sendiri** gagal melakukan aksi (aturan/setup salah). **Bukan** "aman" — perbaiki dulu. |
| **BOCOR** | Penanda acak milik korban muncul di jawaban penyerang → kebocoran terbukti. **Temuan.** |
| **BERUBAH** | Potret data korban (dibaca pemiliknya via `lihat`/`potret`) berubah setelah serangan → perubahan terbukti. **Temuan.** |
| **PERIKSA** | Penyerang dapat 2xx berisi data pribadi, tapi tak terbukti bocor/berubah → **diserahkan ke manusia**, bukan temuan. (Mencegah alarm palsu.) |
| **TANPA ATURAN** | Endpoint tak punya pemodelan dan tak dikecualikan → gerbang menganggapnya belum diputuskan. |
| **dikecualikan** | Sengaja di luar lingkup, dengan alasan tertulis di `[kecuali]`. |

Penanda: `{tanda}` = penanda korban, **dicari di jawaban penyerang** → BOCOR; taruh di satu field isi.
`{acak}` = nilai unik yang **menjamin berubah**, untuk deteksi BERUBAH. Dua tempat, dua aturan:
- Di `isi` **membuat objek** (`[jenis.X]`): pakai `{tanda}` — objek korban harus membawa penanda agar BOCOR
  bisa terdeteksi saat penyerang membacanya. Pastikan field penanda itu **muncul kembali di jawaban baca**
  (`lihat`); kalau skema respons tak mengembalikannya, pindahkan penanda ke field yang dikembalikan.
- Di `[isi]` **aksi tulis penyerang** (PATCH/PUT/POST): pakai `{acak}` pada field yang mesti berubah; untuk
  objek **berfield-tunggal**, pakai `{acak}` agar perubahan terdeteksi.

---

## 3. Contoh minimal (satu objek per-pengguna)
App dengan login token dan catatan milik pengguna di `/catatan/{id}`:

```toml
[aplikasi]
awalan = "/api/v1"                       # prefiks path; kosongkan bila spec sudah penuh

[akun]
auth  = "Bearer {token}"                 # header: Authorization: Bearer <token>
masuk = { op = "POST /login", isi = { username = "{nama}", password = "{sandi}" }, token = "token" }
saya  = { op = "GET /me", id = "id" }

[segmen]
catatan = "catatan"                      # ruas sebelum {id} di /catatan/{id} -> jenis "catatan"

[jenis.catatan]
buat  = "POST /catatan"
isi   = { judul = "{acak}", isi = "{tanda}" }
id    = "id"                             # ambil id dari jawaban buat (json path)
lihat = ["GET /catatan/{id}"]            # potret milik pemilik -> deteksi BERUBAH

[isi]
"PUT /catatan/{id}" = { judul = "{acak}", isi = "{tanda}" }   # body untuk aksi tulis

[kecuali]
"GET /health"  = "Tingkat server, bukan data pengguna."
"POST /login"  = "Autentikasi, bukan objek ber-pemilik."
"POST /catatan" = "Membuat milik sendiri; tak ada korban untuk ditembus."
```
Dari sini penguji: buat catatan B → coba A `GET /catatan/{id_B}` (BOCOR bila `{tanda}` muncul) dan A
`PUT /catatan/{id_B}` (BERUBAH bila potret B berubah), plus anonim.

---

## 4. Referensi bagian

### `[aplikasi]`
- `awalan` — prefiks path yang ditambahkan ke `--basis` (mis. `"/api/v1"`). Kosongkan bila path di spec sudah lengkap.

### `[akun]` — menyiapkan A, B, dan (opsional) P
- `auth` — skema header. Penampung: `{token}` (dari `masuk`) dan `{basic}` (otomatis base64 `nama:sandi`).
  Contoh: `"Bearer {token}"` (bawaan), `"Basic {basic}"`, `"{token}"` (token mentah).
- `auth_header` — nama header (bawaan `"Authorization"`); mis. `"X-Auth"`.
- `masuk` — `{ op = "POST /login", isi = {...}, token = "json.path.ke.token" }`. Menukar kredensial jadi token.
  **Tanpa** field `token` → seluruh badan jawaban dipakai sebagai token mentah (mis. File Browser).
- `saya` — `{ op = "GET /me", id = "id" }`. Mengambil id akun sendiri (dipakai hanya bila ada jenis bertipe `nilai`/id akun). Boleh gagal diam-diam.
- `pengguna` — daftar akun **pra-sedia** (dibuat di luar lewat seed/CLI), cocok untuk auth Basic:
  ```toml
  [[akun.pengguna]]
  username = "uji_a"
  password = "Lab-a-123456"
  [[akun.pengguna]]
  username = "uji_b"
  password = "Lab-b-123456"
  ```
- `daftar` — bila tak ada `pengguna`: daftar-sendiri lewat API, `{ op = "POST /register", isi = { username = "{nama}", password = "{sandi}" } }`.
- `bootstrap` — buat satu akun buangan lebih dulu (mis. agar A & B bukan admin pertama): `{ op, isi }`.
- `admin` — akun ber-hak untuk uji BFLA: `{ username = "...", password = "..." }`.

Penampung di `isi` akun: `{nama}`, `{sandi}` (dan setelah login: `{token}`, `{id}`).

### `[segmen]` — memetakan path ke jenis
Petakan **ruas path tepat sebelum `{id}`** ke nama jenis. Untuk `/catatan/{id}` → `catatan = "catatan"`.
Untuk id bertingkat mid-path juga bisa; ruas sebelum tiap `{..}` yang dikenali akan dipetakan.
Pemetaan memakai **nama ruas path**, bukan nama placeholder. Jadi `/issues/{index}` dipetakan oleh
`issues = "isu"` walau placeholder-nya `{index}`; dan field id objeknya boleh bernama lain lagi
(`id = "number"`). Yang penting: ruas `issues` → jenis `isu`, bukan kata "index"/"number".

### `[jenis.X]` — cara membuat & mengenali objek jenis X
- `buat` — `"METODE /path"` untuk membuat objek milik seseorang.
- `isi` — body untuk `buat` (pakai `{tanda}` di ruas yang jadi penanda korban).
- `id` — json path ke id objek di jawaban `buat` (bawaan `"id"`).
- `id_op` — bila jawaban `buat` tak memuat id: GET ini untuk mengambilnya (mis. unggah berkas).
- `id_akhir` — `true` → ambil ruas terakhir id bergaya nama-sumber (`"memos/abc"` → `"abc"`, gaya AIP).
- `lihat` — GET tambahan milik pemilik sebagai **potret** untuk deteksi BERUBAH. **Penting:** path `lihat`
  dikirim **apa adanya**, tanpa substitusi placeholder — jadi pakai hanya untuk endpoint **daftar tanpa
  placeholder**, mis. `lihat = ["GET /catatan"]`; potret membandingkan isi daftar, jadi penghapusan/perubahan
  objek korban tetap terdeteksi. Untuk baca **per-id** kamu **tak perlu** `lihat` sama sekali: setiap `GET`
  ber-id di spec (mis. `GET /catatan/{id}`) **otomatis** jadi potret per-objek. Jadi pada app yang sudah punya
  baca-per-id, biarkan `lihat` kosong — menambah `lihat = ["GET /catatan/{id}"]` tak berguna (placeholder tak
  disubstitusi → 404).
- `hak = "admin"` — objek ini khusus-admin (dipakai untuk eskalasi BFLA berbasis objek).
- `nilai` — id objek = **nilai field akun** (mis. `nilai = "nama"` → objeknya adalah username). Menandai jenis
  **publik** (bukan privat), jadi 2xx lintas-akun **tidak** otomatis mencurigakan.
- `sesudah` — langkah tambahan setelah `buat`: daftar `{ op, isi }`.

**Placeholder di `buat`/`sesudah` (path yang DIEKSEKUSI):** setiap `{x}` di sini adalah **nama jenis** — pagar
membuat/mengambil objek jenis `x` lebih dulu lalu memasang id-nya. Jadi tulis **nama jenis** (`{repo}`, `{isu}`,
`{komentar}`), **bukan** nama parameter spec (`{index}`, `{id}`). Menulis nama yang bukan jenis → pagar berhenti
dengan `KeyError`. (Beda dengan kunci `[isi]`/`[kecuali]`, yang **dicocokkan** atas path spec — di sana nama
parameter spec yang dipakai, mis. `PATCH /x/issues/comments/{id}`.)

### `[isi]` — body untuk aksi tulis
Peta `"METODE /path"` → body, untuk POST/PUT/PATCH yang perlu badan. Contoh:
`"PUT /catatan/{id}" = { judul = "{acak}", isi = "{tanda}" }`.
`DELETE /x/{id}` (dan aksi tanpa badan lain) **otomatis diuji** lewat `[segmen]`/`[jenis]` tanpa perlu entri
`[isi]`; tambah `[isi]` hanya untuk op yang butuh body.

### `[hak_fungsi]` — aksi khusus-admin TANPA id objek (BFLA fungsi, OWASP API5)
Untuk endpoint peran seperti `POST /admin/users`. Admin (P) **wajib berhasil** (jika tidak → tidak teruji);
lalu pengguna biasa/anon dicoba. Eskalasi hanya ditandai lewat BERUBAH/BOCOR; 2xx polos = PERIKSA.
```toml
[hak_fungsi]
"GET /admin/users"  = { semai = "pengguna_adm" }                       # semai objek admin dulu
"POST /admin/users" = { isi = { name = "{tanda}" }, potret = ["GET /admin/users"] }
```
- `isi` — body aksi (bawaan: dari `[isi]` bila ada).
- `semai` — nama jenis yang disemai admin sebelum uji (untuk menyiapkan keadaan).
- `potret` — GET milik admin untuk mendeteksi BERUBAH setelah aksi non-admin.

### `[kecuali]` — di luar lingkup, dengan alasan
Peta **pola regex** (di-`fullmatch` atas `"METODE /path"`) → alasan. Semua yang cocok dicap `dikecualikan`
(bukan TANPA ATURAN). Beri alasan jujur — gerbang `--ketat` memaksa tiap endpoint punya keputusan tertulis.
```toml
[kecuali]
"GET /health" = "Tingkat server."
"(GET|POST) /auth/.*" = "Autentikasi, bukan objek ber-pemilik."
```
Mengecualikan endpoint **tidak** menonaktifkannya sebagai mekanisme: op yang sama tetap sah dipakai sebagai
`buat`/`lihat`/`potret`. `[kecuali]` hanya menandai **keputusan gerbang** — endpoint itu tak diuji sebagai
vektor serang tersendiri. Jadi lumrah `POST /catatan` atau `GET /catatan` muncul di `[kecuali]` **sekaligus**
dirujuk sebagai `buat`/`lihat`.

Dua catatan pola:
- Pola dicocokkan atas **kunci setelah `[gabung]`** — jadi tulis bentuk sudah-tergabung
  (`POST /repos/{repo}/issues`), **bukan** bentuk asli spec (`POST /repos/{owner}/{repo}/issues`), atau pola
  tak akan cocok dan endpoint jadi **TANPA ATURAN** (gerbang gagal).
- Brace `{` / `}` diperlakukan **harfiah** oleh regex Python selama bukan kuantifier seperti `{2}` atau
  `{1,3}`. Jadi `GET /repos/{repo}` aman ditulis apa adanya; tak perlu di-escape.

### Lanjutan (jarang perlu di awal)
- `[gabung]` — satukan dua ruas path yang bersama menunjuk **satu** objek (mis. `{owner}/{repo}`) jadi satu
  placeholder: `[[gabung]] dari = "{owner}/{repo}"`, `ke = "{repo}"`. Sesudah digabung:
  - **Pakai hanya placeholder tunggal `{repo}` di SEMUA path aturanmu** (`buat`, `lihat`, `[isi]`, `[hak_fungsi]`,
    `[kecuali]`). **Jangan tulis `{owner}` lagi** — pagar mencoba menafsirkannya sebagai objek dan berhenti
    dengan galat `KeyError: owner`.
  - **Nilai `{repo}` adalah id penuh termasuk garis miring**: set `id = "full_name"` yang bernilai `"owner/nama"`;
    nilai utuh itu mengisi `/repos/{repo}` menjadi `/repos/owner/nama`. `[segmen]` tetap memetakan ruas `repos`.
  - Objek **anak** (isu dalam repo, komentar dalam isu) otomatis dibuat lebih dulu saat path `buat` memuat
    placeholder induknya, mis. `buat = "POST /repos/{repo}/issues"` (bukan `/repos/{owner}/{repo}/issues`).
- `[pecah]` — satu path diuji beberapa varian parameter: `"/x/{id}" = [ {...}, {...} ]`.
- `[param]` — override jenis per parameter untuk satu op: `"GET /x/{id}" = { id = "jenis_lain" }`.
- `[siapkan]` — langkah persiapan sebelum op tertentu (per nama/kunci op): daftar `{ op, isi }`.
- `_berkas` — dalam body, unggah berkas: `isi = { _berkas = "nama.txt", _konten = "..." }`.

---

## 5. Resep auth (4 skema nyata)
- **Bearer + login** (Vikunja): `auth = "Bearer {token}"` + `masuk = { op, isi, token = "token" }`.
- **Token mentah + header khusus** (File Browser): `auth = "{token}"`, `auth_header = "X-Auth"`,
  `masuk = { op = "POST /api/login", isi = {...} }` **tanpa** `token` → badan jawaban = token.
- **Basic + akun pra-sedia** (Gitea/Gotify/Gogs): `auth = "Basic {basic}"` + `[[akun.pengguna]]` dua akun.
  Tak perlu `masuk`; `{basic}` dihitung otomatis dari `nama:sandi`.
- **Nama-sumber (AIP)** (memos): id objek bergaya `"resource/ID"` → `id_akhir = true`.

---

## 6. Pohon keputusan singkat
- Endpoint **GET objek milik pengguna** (`/x/{id}`)? → `[segmen]` + `[jenis.x]` dengan `buat/isi/id/lihat`.
- Endpoint **daftar koleksi** (`GET /x` tanpa `{id}`)? → biasanya `[kecuali]` (ter-scope ke pemanggil, tak ada
  id untuk ditembus), tapi boleh dipakai sebagai `lihat` potret. (Bila daftar mestinya tak bocor lintas-akun,
  modelkan khusus untuk menguji kebocoran kolektif.)
- Endpoint **tulis objek** (PUT/PATCH/DELETE `/x/{id}`)? → tambah body di `[isi]`.
- Aksi **khusus-admin tanpa id** (`POST /admin/...`)? → `[hak_fungsi]` + akun `admin`.
- Objek **publik memang boleh** dibaca lintas-akun (profil publik)? → `jenis` pakai `nilai`.
- Objek bergaya **owner/repo** atau **resource/ID**? → `[gabung]` atau `id_akhir`.
- **Di luar lingkup** (health, auth, aksi milik-sendiri)? → `[kecuali]` + alasan.

---

## 7. Menjalankan & gerbang CI
```
# jalankan + laporan JSON
python pagar.py --basis http://127.0.0.1:PORT --spec openapi.json --aturan aturan/app.toml --json hasil.json

# buat/perbarui manifest endpoint yang disetujui
python pagar.py --basis http://127.0.0.1:1 --spec openapi.json --aturan aturan/app.toml --kunci-keluar aturan/app.lock

# gerbang ketat (keluar kode 1 bila ada masalah/lingkup menyusut) — cocok untuk CI
python pagar.py --basis http://127.0.0.1:PORT --spec openapi.json --aturan aturan/app.toml --kunci aturan/app.lock --ketat
```
Templat GitHub Action siap-salin: [`contoh/gerbang.yml`](contoh/gerbang.yml). Contoh aturan nyata (kelas berbeda):
lihat berkas di `aturan/*.toml` — Vikunja (id-datar, Bearer), memos (nama-sumber), Gitea/Gotify/Gogs
(Basic + pra-sedia, termasuk BFLA), File Browser (hash global, X-Auth).

> **Keamanan:** penguji **menulis & menghapus data**, jadi `--basis` hanya boleh host lokal
> (`127.0.0.1`/`localhost`/`::1`) — uji **app dev-mu sendiri dengan data palsu**, bukan produksi. Tanpa AI saat uji.
