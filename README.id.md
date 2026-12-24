# pagar-akses

[Read this in English](README.md) · Coba cepat tanpa mengunduh apa pun: `python contoh/demo.py`

Penguji **broken access control** berbasis aturan, **tanpa AI saat uji**. Untuk tiap endpoint API ia menjawab
dua pertanyaan — *"bolehkah orang X membaca/mengubah data Z milik orang lain?"* (BOLA / OWASP API1) dan
*"bolehkah pengguna biasa melakukan aksi yang mestinya hanya admin?"* (BFLA / OWASP API5) — lalu
**membuktikannya** dengan permintaan sungguhan, bukan menebak dari kode. Nol dependensi (pustaka standar Python
≥ 3.11), keputusan tanpa unsur acak, tanpa token tiap lari → cocok jadi **gerbang regresi akses di CI**.

> Pakai di app-mu sendiri. Penguji **menulis & menghapus data**, jadi hanya menembak host lokal
> (`127.0.0.1`/`localhost`/`::1`) — uji app dev dengan **data palsu**, bukan produksi.

## Mulai cepat
1. **Salin `pagar.py`** ke repo app-mu (satu berkas, tanpa dependensi; butuh Python ≥ 3.11).
2. **Tulis aturan:** `python pagar.py --init aturan/app.toml`, lalu isi sesuai
   **[PANDUAN-ATURAN.md](PANDUAN-ATURAN.md)** (apa jenis datanya, cara membuatnya, apa yang di luar lingkup).
3. **Nyalakan app dev** di localhost (DB sementara, data palsu) dan sediakan spec OpenAPI (`openapi.json`).
4. **Jalankan:**
   ```
   python pagar.py --basis http://127.0.0.1:PORT --spec openapi.json --aturan aturan/app.toml --json hasil.json
   ```
5. **Pasang gerbang CI:** buat manifest sekali, lalu jalankan ketat — templat siap-salin di
   [`contoh/gerbang.yml`](contoh/gerbang.yml).
   ```
   python pagar.py --basis http://127.0.0.1:1 --spec openapi.json --aturan aturan/app.toml --kunci-keluar aturan/app.lock
   python pagar.py --basis http://127.0.0.1:PORT --spec openapi.json --aturan aturan/app.toml --kunci aturan/app.lock --ketat
   ```

## Cara kerja singkat
Tiga aktor: **A** (penyerang) & **B** (korban), dua pengguna biasa setara, plus **P** (admin, opsional, untuk
BFLA). Penguji membuat data milik B dengan **penanda acak**, lalu mencoba A/anonim/P membacanya atau mengubahnya.
Bukti, bukan tebakan:
- **BOCOR** — penanda korban muncul di jawaban penyerang.
- **BERUBAH** — potret data korban (dibaca pemiliknya) berubah setelah serangan.
- **PERIKSA** — 2xx dengan data pribadi tapi tak terbukti bocor/berubah → **tinjau manusia**, bukan temuan.
- Pemilik **wajib** berhasil melakukan aksi; kalau tidak → **tidak teruji**, bukan "aman".

`pagar.py` tak mengenal aplikasi apa pun; semua yang khusus-app ada di `aturan/<app>.toml`. Arti tiap hasil &
tiap kunci TOML: **[PANDUAN-ATURAN.md](PANDUAN-ATURAN.md)**.

## Dokumentasi
- **[PANDUAN-ATURAN.md](PANDUAN-ATURAN.md)** — manual menulis aturan (tiap kunci + contoh, resep auth, pohon keputusan).
- **[contoh/gerbang.yml](contoh/gerbang.yml)** — templat GitHub Action gerbang akses; **[contoh/aturan-kerangka.toml](contoh/aturan-kerangka.toml)** — kerangka berkomentar.
- `aturan/*.toml` — 7 contoh nyata (kelas model & auth berbeda).
- Rancangan & kriteria produktisasi: [RANCANGAN-ALAT.md](RANCANGAN-ALAT.md), [SYARAT-ALAT.md](SYARAT-ALAT.md).

## Batas jujur
- Hanya menemukan yang **dilingkupi/dimodelkan** — bukan pemindai ajaib; ini **penjaga regresi berlingkup**.
- Butuh app yang bisa dijalankan + aturan; bukan analisis statis.
- Hasil bergantung pada kestabilan app. Dalam 9 kali ulang per versi (24 Des 2026), temuannya selalu sama, tetapi jumlah
  endpoint yang teruji tidak: pada 5 dari 9 lari Vikunja 2.1.0 dan 1 dari 9 lari 2.3.0, satu endpoint tambahan tidak teruji
  karena basis data aplikasinya sendiri sesekali terkunci (data gagal tersimpan, atau `404` sesaat untuk data baru).
  Mode `--ketat` menggagalkan build pada keadaan itu. `404` sesaat saat serangan juga bisa menyembunyikan celah nyata.
- Kelas yang didukung: aksi pada objek ber-id (di path/body), termasuk id-sub global di induk salah. Alur
  berlapis (mis. PR/review) perlu pemodelan tambahan.

---

## Latar & bukti (riset)
Kelayakan + generalisasi + pembanding AI **selesai**; dua kelas akses (BOLA/API1 + BFLA/API5) diuji di **7 app**
dengan 4 skema auth & beragam model id, tiap kali dikonfirmasi lewat permintaan mentah independen (ground truth). "Buta" berarti aturan ditulis
sebelum advisory dibuka; asisten AI ikut menyusun aturan, jadi pengetahuan bawaannya tak bisa dikesampingkan:

| App | Model / kelas | Hasil |
|---|---|---|
| Vikunja 2.1.0→2.3.0 | id-datar, Bearer | **2 IDOR nyata** (BOCOR), diam di versi tambalan, 0 alarm palsu |
| memos 26.11.3 | nama-sumber (buta) | true negative, 0 alarm palsu |
| Gitea 1.18.0 | owner/repo (buta) | **CWE-639**: A hapus & sunting komentar privat B lewat id global (BERUBAH) |
| Gotify 2.4.0 | ber-owner, Basic (buta) | true negative (lintas-akun 404 + eskalasi admin 403) |
| File Browser 2.23.0 | hash-share global, X-Auth (buta) | **deteksi buta POSITIF**: IDOR hapus-share lintas-pengguna (CWE-639), sama dengan CVE-2025-64523 yang sudah terbit ([studi kasus](docs/case-study-file-browser.md)) |
| Grafana 8.5.0 | BFLA, server-admin (buta) | true negative: Viewer/anon 403 di fungsi admin |
| Gogs 0.12.3 | BFLA, site-admin (buta) | true negative: pengguna biasa/anon 403 di buat/hapus akun |

Satu temuan **buta positif** (File Browser). Celah Gitea ditemukan setelah lingkup sengaja diperluas ke kelas itu, jadi
tidak dihitung buta. **0 positif-palsu** di 7 app.
Onboarding alat juga terbukti empiris: agen berkonteks-segar menulis aturan **hanya dari docs** → gerbang lolos,
0 FP, cocok ground truth ([bukti/pendatang-baru/](bukti/pendatang-baru/)). Detail: [HASIL.md](HASIL.md). Pembanding AI (AI unggul menemukan dari kode tapi jawabannya berubah-ubah & tak bisa
memastikan; pagar membuktikan, 0 token/lari): [PEMBANDING-AI.md](PEMBANDING-AI.md),
[PEMBANDING-ATURAN-AI.md](PEMBANDING-ATURAN-AI.md). Kriteria (ditulis sebelum kode):
[SYARAT-LULUS.md](SYARAT-LULUS.md), [SYARAT-BFLA.md](SYARAT-BFLA.md).

## Struktur
| Berkas | Isi |
|---|---|
| `pagar.py` | Penguji, tak mengenal aplikasi. `--init` menulis kerangka aturan; `--help` memuat contoh. |
| `PANDUAN-ATURAN.md` | Manual menulis aturan. |
| `aturan/*.toml` | Aturan per-aplikasi (satu-satunya yang khusus-app). |
| `aturan/*.lock` | Manifest endpoint yang disetujui; endpoint baru menggagalkan gerbang `--ketat`. |
| `contoh/` | `demo.py` (demo satu perintah), `gerbang.yml` (Action), `aturan-kerangka.toml` (kerangka). |
| `docs/` | Studi kasus (bahasa Inggris). |
| `uji/test_pagar.py` | Uji di app mini: tiap celah harus berbunyi, versi aman harus diam, gerbang gagal pada endpoint baru/tak-teruji. |
| `target*/` | Peluncur + hasil untuk app uji riset (lokal, data palsu). |
| `bukti/` | Probe ground truth + artefak pembanding AI. |
| `HASIL.md`, `PEMBANDING-*.md`, `SYARAT-*.md`, `RANCANGAN-ALAT.md` | Hasil, pembanding, kriteria, rancangan. |
