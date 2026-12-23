# Uji inti tesis: AI menyusun aturan, lalu konfirmer jalan gratis

Tanggal: 23 Desember 2026. Model: **gpt-6.1-terra** (Holver). Target: **Vikunja 2.1.0** (punya 2 IDOR
nyata yang sudah kukonfirmasi; ada aturan manual sebagai pembanding + ground truth).

Tesis pagar-akses: *"pakai AI **sekali** untuk menyusun aturan, lalu jalankan konfirmer gratis-
deterministik selamanya."* Sampai kini aturan selalu kutulis manual — jadi **klaim intinya belum
pernah diuji**. Di sini AI yang menyusun aturan dari nol; aku ukur: token, apakah jalan, cakupan,
temuan vs ground truth, dan berapa koreksi manusia yang masih perlu.

## Desain (jujur soal apa yang diberi ke AI)
- AI **tidak** melihat aturan manualku. Ia hanya diberi:
  1. **Rujukan format** DSL aturan (`bukti/aturan-ai/format_aturan.md`) + satu contoh app-agnostik (app catatan mini).
  2. **Digest mekanis** dari OpenAPI (`vikunja_digest.txt`): tiap `METODE /path` + nama-field body.
     Dibuat otomatis (147 operasi, ~1.800 token) — **bukan** insight manusia. Spec mentah 371 KB (~100 rb
     token) dipangkas ~50×. **Satu cacat preprocessing: digest lupa menyertakan `basePath`** (`/api/v1`).
- Prompt netral: "modelkan tipe data, uji akses silang pemilik, kecualikan dengan alasan apa pun yang
  butuh entitas luar." Tak ada petunjuk endpoint mana yang rentan.
- Satu panggilan, suhu 0,1.

## Biaya drafting (sekali)
| | Nilai |
|---|---|
| Token | **5.223** (3.607 prompt + 1.616 keluaran) |
| Waktu | 36 dtk |
| Keluaran | TOML 5,2 KB, langsung valid (parse OK) |

Ini biaya **satu kali** menyusun aturan. Sesudahnya tiap lari uji = **0 token** selamanya. Rujukan
format dapat dipakai ulang lintas-app, jadi biaya per-app berikutnya ~hanya digest + keluaran.

## Apakah jalan? Butuh **1 koreksi** untuk hidup
Lari pertama gagal total: register & login balik **HTML 200** (SPA Vikunja), bukan API. Sebab: AI
mengosongkan `[aplikasi]` → tak ada `awalan = "/api/v1"`, jadi path jadi `/register` bukan
`/api/v1/register`. **Akar masalah sebagian milikku** (digest tak memuat `basePath`). Perbaikan: **satu
baris** `awalan = "/api/v1"`. Setelah itu jalan penuh. Tak ada koreksi lain yang kulakukan.

## Hasil vs aturan manual (ground truth sama)
| | Aturan manual (tangan) | Aturan AI (+1 baris) |
|---|---|---|
| Endpoint diuji | 26 / 147 (**18%**) | **39 / 147 (27%)** |
| Permintaan / waktu | ~2,5 rb / ~? dtk | 4.670 / 30 dtk |
| TEMUAN nyata (terverifikasi ground truth) | **2** | **3** |
| — komentar lintas-pengguna (`GET /tasks/{id}/comments/{id}`, BOCOR) | ✅ | ✅ |
| — baca label privat B (`GET /labels/{id}`, BOCOR) | ✅ | ❌ **terlewat** |
| — baca task privat B via bucket-tasks (BOCOR) | ❌ (di luar lingkup) | ✅ **baru** |
| — tulis bucket ke view privat B (BERUBAH) | ❌ (di luar lingkup) | ✅ **baru** |
| Tidak teruji (gagal setup) | 5 | 5 |
| PERIKSA (perlu triase manusia) | 1 | 10 |

**Dua temuan "baru" itu nyata — diverifikasi permintaan mentah** (`gt_ai.py`):
- `POST /projects/{pA}/views/{vA}/buckets/{bA}/tasks` dengan `task_id`=task privat B → 200, **tanda rahasia
  B bocor** di jawaban, padahal `GET /tasks/{id}` langsung = **403**. Endpoint ini **menembus** kontrol
  akses task normal. IDOR asli.
- `POST /projects/{pA}/views/{vB}/buckets/{bA}` (view milik B di path) → 200; **B melihat bucket-nya
  berubah judul jadi "DIUBAH_A", `created_by`=A**, di view privat B. Tulis lintas-pengguna asli.

Keduanya **terlewat aturan manualku** karena aku mengecualikan views/buckets ("butuh tipe tampilan/
bucket"). Penalaran AI yang memodelkan view+bucket justru membuka dua kelas akses yang tak kuuji.

**Yang AI lewatkan:** celah label (`GET /labels/{id}`). Aturan manualku punya langkah `sesudah`
memasang label ke tugas — kebocoran baru muncul saat label terpasang. AI tak memodelkan langkah itu
(sulit disimpulkan dari spec saja). Ini miss yang jujur.

## Jawaban untuk tesis
**Didukung, dengan syarat.** Dengan ~5 rb token sekali dan **satu baris** koreksi, AI menghasilkan
ruleset yang **jalan, cakupannya lebih luas (27% vs 18%), dan menemukan lebih banyak bug nyata (3 vs 2)**
daripada yang kutulis tangan — lalu tiap lari berikutnya gratis & deterministik. Itu persis bentuk
"efisienkan + otomatiskan" yang dicari.

**Tapi bukan tanpa manusia:**
- AI **melewatkan 1 bug** yang perlu pengetahuan semantik (label harus dipasang dulu).
- **10 PERIKSA + 5 tidak-teruji** perlu ditinjau/diberesi sebelum ruleset layak jadi gerbang ketat
  (mis. `PUT /labels/{id}` dimodelkan padahal 405; relasi task ke diri sendiri 400).
- Cacat digest-ku (hilang `basePath`) menunjukkan: **kualitas draf AI dibatasi kualitas digest** yang diberi.

Jadi polanya: **AI menyusun draf (murah, luas, kadang lebih tajam) → manusia meninjau & menambal gap →
konfirmer jalan gratis selamanya.** Bukan nol-manusia; tapi kerja manusia bergeser dari *menulis semua
aturan* ke *meninjau draf + mengisi celah semantik* — jauh lebih sedikit.

## Pembenahan jadi ruleset gerbang-ketat
Draf AI + 1 baris masih punya **5 tidak-teruji** dan **10 PERIKSA**. Membereskannya jadi ruleset
yang lolos `--ketat` bersih (`bukti/aturan-ai/vikunja-ai-benah.toml`):

**Triase 10 PERIKSA (semua diverifikasi ground truth, `gt_periksa2.py`).** Yang paling mencurigakan
tampak destruktif: A `DELETE /projects/{pA}/views/{vB}` → **200 "Successfully deleted"**, dan
A `DELETE /projects/{pA}/shares/{shB}` → **200**. Tapi ground truth: **view & share korban tetap utuh**
— 200 itu no-op karena hapus di-scope ke proyek A, bukan menyentuh objek B; sisanya 403. **Nol di
antaranya bug nyata.** Ini justru membuktikan desain PERIKSA benar: pemindai naif (atau AI yang membaca
"200 Successfully deleted") akan **false-positive**; pagar-akses menahannya sebagai PERIKSA karena potret
pemilik korban tak berubah. PERIKSA destruktif **sengaja tetap diuji, bukan dikecualikan** — mengecualikan
endpoint berbahaya akan menyembunyikan regresi bila suatu patch membuatnya benar-benar menembus.

**5 tidak-teruji → dibereskan:**
- **+`sesudah` pasang label ke tugas** di `[jenis.label]` → **memulihkan bug `GET /labels/{id}` (BOCOR)**
  yang dilewatkan draf AI, dan sekaligus membuat `DELETE /tasks/{task}/labels/{label}` teruji.
- **4 dikecualikan dengan alasan jujur:** `PUT /labels/{id}` (spec cantumkan PUT, server 2.1.0 balas 405),
  shares (dibaca via hash, bukan id numerik), `labels/bulk` & `relations` (butuh entitas kedua / dua tugas).
- `PUT /tasks/{task}/labels` dikecualikan (operasi relasi, bukan akses objek; bentrok dgn langkah setup).

**Hasil akhir ruleset benah** (`hasil-ai-benah.json`): **0 tidak-teruji, 0 TANPA ATURAN**, cakupan 24%,
**4 TEMUAN nyata** (komentar + label + 2 views/buckets — semua terverifikasi ground truth, **0 FP**),
8 PERIKSA (semua benign no-op). `pagar.py --ketat --kunci vikunja-ai.lock` → **keluar kode 1** (benar:
Vikunja 2.1.0 memang rentan; di versi tambalan ia akan lolos). Jadi draf AI, setelah pembenahan manusia
yang terukur, menjadi gerbang CI yang bersih dan lebih tajam dari aturan manual (4 temuan vs 2).

**Biaya pembenahan manusia (nyata):** ~1 langkah pemodelan (label `sesudah`), 5 baris `[kecuali]`, dan
~3 probe ground-truth untuk triase — jauh lebih kecil dari menulis 44 keputusan endpoint dari nol.

## Batas uji ini
- Satu app (Vikunja 2.1.0), satu model, satu panggilan. App/model lain bisa beda.
- "Lebih banyak bug" sebagian karena aturan manualku sengaja berlingkup sempit untuk uji kelayakan;
  bukan berarti AI selalu unggul — di app lain penalaran spec bisa meleset lebih jauh.
- Biaya **meninjau** draf AI kini dilakukan & dicatat (lihat "Pembenahan"): ~1 pemodelan + 5 baris
  `[kecuali]` + ~3 probe triase — lebih kecil dari menulis 44 keputusan endpoint dari nol, tapi bukan nol.
- Artefak lengkap di `bukti/aturan-ai/`: draf mentah (`vikunja-ai-mentah.toml`), draf+1-baris
  (`vikunja-ai.toml`), ruleset benah gerbang-ketat (`vikunja-ai-benah.toml`) + lock, digest, format,
  harness drafting, probe ground-truth (`gt_ai.py`, `gt_periksa2.py`), hasil kedua lari, meta token.
