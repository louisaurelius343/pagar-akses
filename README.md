# pagar-akses

Penguji **broken access control** berbasis aturan, **tanpa AI saat uji**. Ia menjawab satu pertanyaan untuk setiap endpoint API: *"bolehkah orang X melakukan aksi Y pada data Z milik orang lain?"* — lalu **membuktikannya** dengan permintaan sungguhan, bukan menebak dari kode.

> Status: bukti kelayakan + generalisasi + pembanding AI **selesai**. Lihat [HASIL.md](HASIL.md) dan [PEMBANDING-AI.md](PEMBANDING-AI.md).

## Masalah
Broken Access Control adalah **#1 OWASP**: "A bisa membaca/mengubah data B". Bug ini jarang terlihat di kode status (sering 200 OK yang wajar), gampang lolos uji fungsional, dan muncul lagi tiap kali endpoint baru ditambah. Pendekatan umum "AI baca kode" bisa menemukannya, tapi berbiaya token tiap kali, tak deterministik, dan tak bisa memastikan temuannya nyata.

## Ide inti (first-principles)
1. **Aturan disusun manusia** (boleh dibantu AI sekali di awal) dalam TOML: apa jenis datanya, bagaimana membuatnya, endpoint mana di luar lingkup — satu-satunya bagian yang tahu aplikasi.
2. **Brute-force kombinasi** pemilik / pengguna-lain / anonim untuk tiap endpoint, dengan dua akun (A penyerang, B korban).
3. **Bukti, bukan tebakan** — tiap data korban memuat penanda acak:
   - **BOCOR** — penanda korban muncul di jawaban penyerang.
   - **BERUBAH** — potret data korban (dibaca pemiliknya) berubah setelah serangan.
   - **PERIKSA** — 2xx dengan data pribadi tapi tak terbukti bocor/berubah → diserahkan ke manusia, **bukan** temuan.
   - Pemilik **wajib** berhasil melakukan aksi itu; kalau tidak, endpoint dicap **tidak teruji**, bukan "aman".
4. **Nol AI, nol token saat uji.** Tiap lari deterministik dan gratis → cocok jalan tiap commit.

`pagar.py` tak mengenal aplikasi apa pun; semua yang khusus-aplikasi ada di `aturan/<app>.toml`.

## Pakai
```
python pagar.py --basis http://127.0.0.1:PORT --spec openapi.json --aturan aturan/app.toml --json hasil.json
```
Keluar **kode 1** bila ada TEMUAN **atau** ada endpoint di spec yang belum punya aturan (**TANPA ATURAN**) — inilah kait gerbang CI. Peluncur + contoh siap-pakai ada di `target*/` (Vikunja, memos, Gitea; semua lokal, data palsu).

## Bukti (ringkas — detail di HASIL.md)
Diuji di **tiga aplikasi nyata dengan tiga model sumber berbeda**, tiap kali dikonfirmasi lewat permintaan mentah independen (ground truth):

| App | Model sumber | Hasil |
|---|---|---|
| Vikunja 2.1.0 → 2.3.0 | id-datar | **menemukan 2 IDOR nyata** (BOCOR), diam di versi tambalan, 0 alarm palsu |
| memos 26.11.3 | nama-sumber (buta) | true negative, 0 alarm palsu |
| Gitea 1.18.0 | owner/repo (buta) | true negative dalam lingkup; lalu **CWE-639** terdeteksi: A menghapus & menyunting komentar privat B lewat id global (BERUBAH), cocok pola Gogs CVE-2026-25120 |

Dua **kelas** bug akses terbukti tertangkap di app nyata: tukar-pemilik (Vikunja) dan id-sub-global-di-induk-salah/CWE-639 (Gitea) — dengan logika yang sama, beda hanya pemodelan TOML.

## Pembanding dengan AI (detail di PEMBANDING-AI.md)
AI (gpt-6.1-terra) **unggul menemukan & menjelaskan** dari kode fokus, tapi **tak bisa memastikan**, **tidak deterministik** (pada kode tambalan: 5 temuan lalu 1), dan **buta** pada kontrol akses yang tersebar di berkas lain. pagar-akses **membuktikan** tiap temuan, 0 alarm palsu, **0 token/lari**. **Jawaban tesis "efisienkan + otomatiskan":** pakai AI *sekali* untuk bantu menyusun aturan, lalu jalankan konfirmer gratis-deterministik selamanya sebagai gerbang CI.

## Gerbang CI
`.github/workflows/pagar.yml` menjalankan uji regresi penguji di tiap push/PR, dan memuat templat langkah **gerbang app-nyata**: nyalakan app-mu, jalankan `pagar.py`; build gagal bila ada akses tembus **atau** endpoint baru tanpa aturan. Jadi setiap endpoint baru wajib punya keputusan akses yang tertulis sebelum bisa masuk.

## Batas jujur
- Hanya menemukan yang **dilingkupi/dimodelkan** — bukan pemindai ajaib.
- Butuh app yang bisa dijalankan + aturan; bukan analisis statis.
- Kelas yang didukung: aksi pada objek yang teridentifikasi id (di path/body), termasuk id-sub global di induk salah. Kontrol berbasis alur rumit (mis. PR/review berlapis) perlu pemodelan tambahan.

## Struktur
| Berkas | Isi |
|---|---|
| `pagar.py` | Penguji, tak mengenal aplikasi. |
| `aturan/*.toml` | Aturan per-aplikasi (satu-satunya yang khusus-app). |
| `uji/test_pagar.py` | Uji di aplikasi mini: tiap celah harus berbunyi, versi aman harus diam. |
| `target*/` | Peluncur + hasil untuk Vikunja / memos / Gitea (lokal, data palsu). |
| `HASIL.md`, `PEMBANDING-AI.md`, `SYARAT-LULUS.md` | Hasil, pembanding AI, kriteria lulus (ditulis sebelum uji). |
