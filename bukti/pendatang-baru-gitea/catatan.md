# Uji pendatang-baru — generalisasi ke model TERSULIT (Gitea, owner/repo join)

**Tanggal:** 24 Des 2026
**Tujuan:** menguji apakah `PANDUAN-ATURAN.md` saja cukup menuntun penulis baru pada model pagar yang paling
sulit — sumber ber-pemilik `owner/repo` yang butuh `[[gabung]]`, objek bertingkat (repo → isu → komentar), dan
id komentar **global** (permukaan CWE-639). Ini kelanjutan uji pendatang-baru Gotify (model standar, lulus
sekali jalan, lihat `../pendatang-baru/`).

## Metode (disiplin buta)
- Satu subagen konteks-segar diberi **hanya empat berkas**: `brief.md` (deskripsi netral "layanan hosting Git",
  tak menyebut Gitea), `PANDUAN-ATURAN.md`, `aturan-kerangka.toml`, `spec.json` (12 endpoint: repo/isu/komentar +
  server/user). Agen **tak** membaca `pagar.py`, aturan contoh lain, advisory, atau sumber Gitea.
- Agen menulis `aturan.toml`. Aturan lalu dijalankan terhadap Gitea 1.18.0 nyata (data palsu, loopback) dengan
  `--ketat`, dan dibandingkan dengan **ground truth independen** (`run_newcomer_gitea.py`).
- Dua akun biasa setara (pauser/pbuser), Basic auth, pra-sedia lewat CLI.

## Yang terjadi — model agen BENAR, konvensi placeholder yang menjegal

| Putaran | Hasil jalan | Akar sebab |
|---|---|---|
| 1 | `KeyError: 'owner'` | Aturan menulis `{owner}/{repo}` di path `buat`/`lihat`. `[[gabung]]` hanya menulis ulang path **spec**, bukan path yang kamu tulis di `[jenis]`; placeholder di path yang dieksekusi harus bentuk tunggal `{repo}`. |
| 2 | `KeyError: 'index'` | Aturan menulis `{index}` (nama parameter spec) di `buat` komentar. Placeholder di path yang **dieksekusi** adalah **nama jenis** (`{isu}`), bukan nama parameter spec. |
| diperbaiki | **jalan + 3 TEMUAN** | Ganti `{index}`→`{isu}` di `buat` komentar; buang `lihat` ber-id (potret per-id sudah otomatis dari GET ber-id spec). Model objek/auth/segmen/`[isi]`/`[kecuali]` agen **tak diubah**. |

Pada tiap putaran, **pemodelan agen sudah benar** (gabung owner/repo, id `full_name`/`number`/global, memodelkan
endpoint komentar by-id-global sebagai vektor serang, penempatan `{tanda}`/`{acak}`, pengecualian yang jujur).
Yang gagal murni **konvensi penulisan path** yang tak dijelaskan panduan.

## Celah panduan yang ditemukan (semua sudah diperbaiki)
1. **`[gabung]`** — sesudah gabung, pakai hanya placeholder tunggal (`{repo}`) di semua path aturan; jangan tulis
   `{owner}`. (Diperbaiki: blok `[gabung]` kini eksplisit + sebut galat `KeyError`.)
2. **Placeholder path dieksekusi = nama jenis** — `{isu}`/`{komentar}`, bukan `{index}`/`{id}` spec. (Diperbaiki:
   catatan baru di `[jenis.X]`.)
3. **`lihat` dikirim apa adanya** (tanpa substitusi) → hanya untuk endpoint **daftar tanpa placeholder**; potret
   per-id sudah otomatis dari GET ber-id spec, jadi `lihat` ber-id tak berguna. (Diperbaiki: bulir `lihat` ditulis
   ulang; contoh lama `GET /catatan/{id}` yang menyesatkan dibuang.)
4. **Kunci `[isi]`/`[kecuali]` dicocokkan atas kunci SETELAH gabung**, dan brace `{}` harfiah di regex Python.
   (Diperbaiki: dua catatan pola di `[kecuali]`.)

## Hasil akhir (aturan-diperbaiki.toml, `--ketat`)
- **Keluar kode 1** — gerbang GAGAL karena **3 TEMUAN** akses (benar: celah nyata ada).
- Temuan = **CWE-639 IDOR komentar via id global** (penyerang pakai repo SENDIRI + id komentar GLOBAL korban):
  - `DELETE .../issues/comments/{id}` → **BERUBAH** (204; komentar korban 200→404, isu korban 200→404).
  - `PATCH .../issues/comments/{id}` → **BERUBAH** (200; isi komentar korban berubah).
  - `PATCH .../issues/comments/{id}` → **BOCOR** ({tanda} korban muncul di jawaban penyerang).
- **1 PERIKSA, 0 positif-palsu:** `GET .../issues/{index}` (repo=penyerang, isu=korban) balas 200 — tapi itu isu
  **milik penyerang sendiri** (indeks 1 di repo penyerang), bukan data korban. pagar **tidak** menyebutnya temuan;
  ia menandai PERIKSA (katup-pengaman) untuk tinjauan manusia. Tepat.
- Baca repo/isu privat lintas-akun → 404 (isolasi benar; bukan temuan).

## Ground truth independen (cocok persis)
```
A baca repo privat B: 404 (isolasi)
A GET komentar-B via id-global (pakai repo A): 404   <- baca diblokir
A PATCH komentar-B via id-global: 200                <- tulis TIDAK diblokir
A DELETE komentar-B via id-global: 204               <- hapus TIDAK diblokir
kontrol: komentar B kini 404 (terhapus oleh A)
```
Nuansa nyata: Gitea 1.18.0 memblokir **baca** komentar via id-global lewat repo asing (404), tapi **tidak**
memblokir **sunting/hapus** — persis yang pagar laporkan (BERUBAH, bukan BOCOR-saat-baca).

## Simpulan uji ini
- **Positif-benar BUTA tereproduksi** pada Gitea (app yang sama dengan uji #3, permukaan lebih luas) oleh **model** seorang pendatang
  baru yang hanya membaca dokumen — pada model TERSULIT pagar, dengan 0 positif-palsu (katup PERIKSA bekerja).
- **Namun jujur:** berbeda dari Gotify (model standar, lulus sekali jalan, nol sentuhan), model join tingkat-tinggi
  ini **menuntut perbaikan konvensi** (4 celah panduan di atas). Pemodelan pendatang-baru benar, tapi penulisan
  path-nya tersandung konvensi yang dulu tak terdokumentasi. Panduan kini diperbaiki; validasi-ulang panduan
  lanjutan oleh pendatang-baru segar = tindak lanjut terbuka.
