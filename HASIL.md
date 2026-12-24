# Hasil uji kelayakan pagar-akses

Tanggal: 23 Desember 2026. Dinilai terhadap [SYARAT-LULUS.md](SYARAT-LULUS.md), yang ditulis sebelum penguji dibuat.

## Ringkas
Penguji aturan + coba-semua-kombinasi, **tanpa AI saat berjalan**, menemukan **kedua** celah "A mengakses data B" yang benar-benar bisa ditembus di Vikunja v2.1.0 **pada endpoint yang dilingkupinya**, diam di v2.3.0 yang sudah diperbaiki, dan tidak memunculkan satu alarm palsu pun. Satu kasus ambigu ditandai PERIKSA (bukan temuan) — tepat seperti maksud desain.

## Cakupan (jujur, penting)
Tiap uji hanya **melingkupi sebagian endpoint**, sisanya sengaja dikecualikan dengan alasan di berkas aturan:

| App | Endpoint diuji | Total di spec | Cakupan |
|---|---|---|---|
| Vikunja 2.1.0 | 26 | 147 | 18% |
| memos 26.11.3 | 12 | 95 | 13% |
| Gitea 1.18.0 (tukar-pemilik) | 6 | 309 | 2% |
| Gotify 2.4.0 | 17 | 32 | 53% |
| File Browser 2.23.0 | 1 | 23 | 4% |
| Grafana 8.5.0 (BFLA, subset admin) | 6 | 7 | 86% |
| Gogs 0.12.3 (BFLA, subset admin) | 2 | 2 | 100% |

Angka ini **disengaja, bukan kelemahan tersembunyi**: alat ini **penjaga regresi akses berlingkup**, bukan pemindai menyeluruh. Yang membuatnya jujur adalah gerbang: sejak 23 Des ada **manifest** (`aturan/*.lock`) + mode `--ketat`, sehingga endpoint **baru** (tak ada di manifest) atau **gagal diuji** menggagalkan build — lingkup tak bisa menyusut diam-diam, dan tiap endpoint wajib punya keputusan tertulis (diuji, atau dikecualikan dengan alasan). Tanpa itu, pola `[kecuali]` yang lebar bisa menelan endpoint baru tanpa suara.

(Gotify naik dari **38%** saat uji buta #4 menjadi **53%** setelah pendalaman **BFLA** 24 Des — 5 endpoint admin yang dulu dikecualikan kini diuji; lihat bagian "Pendalaman: dimensi hak/peran".)

## Koreksi atas premis
SYARAT-LULUS menduga 5 celah hidup di v2.1.0, dari membaca rentang versi di advisory. **Pembuktian langsung (permintaan mentah, `target/buktikan.py`) menunjukkan hanya 2 yang benar-benar bisa ditembus di v2.1.0:**

| Kode | Celah | Advisory | Ground truth v2.1.0 | Ground truth v2.3.0 |
|---|---|---|---|---|
| K1 | Baca komentar orang lain | patched 2.2.0 | **BOCOR** (200, isi bocor) | 404, aman |
| K5 | Baca label orang lain | patched 2.3.0 | **BOCOR** (200, isi bocor) | 403, aman |
| K2 | Baca lampiran orang lain | patched 2.2.1 | 404 — jalur sudah difilter task_id | 404, aman |
| K3 | Hapus lampiran orang lain | patched 2.2.1 | 404 — tidak terhapus | 404, aman |
| K4 | Hapus share orang lain | patched 2.2.1 (sel. 0.24.6) | 200 "deleted" tapi **tidak ada yang terhapus** | sama |

Pelajaran pertama: **rentang versi advisory bukan pengganti pembuktian.** K2/K3/K4 tidak bisa ditembus di 2.1.0 lewat jalur yang dicoba, walau rentang versinya seolah mencakupnya. Untuk menguji K2/K3 yang hidup perlu versi lain (mis. v2.2.0), di luar dua berkas yang disetujui.

## Hasil penguji

| | v2.1.0 (rentan) | v2.3.0 (perbaikan) |
|---|---|---|
| Permintaan / waktu | 931 / 6,4 dtk | 926 / 3,0 dtk |
| AI dipakai | tidak ada | tidak ada |
| **TEMUAN (pasti)** | **K1, K5** | **0** |
| PERIKSA (perlu cek manusia) | K4 share | K4 share (identik) |
| Teruji | 26 | 26 |
| Belum terjamin | 5 | 5 |
| Dikecualikan (beralasan) | 116 | 129 |

Rincian mesin: [hasil-2.1.0.json](hasil-2.1.0.json), [hasil-2.3.0.json](hasil-2.3.0.json).

**Output penguji cocok dengan ground truth di kedua versi, kedua arah:** menemukan tepat yang hidup, diam pada yang sudah ditutup.

## Nilai terhadap syarat
1. "≥4 dari 5 tertangkap di v2.1.0" — **tidak terpenuhi secara harfiah**, karena premis 5 celah salah. Dari 2 celah yang benar-benar hidup, **2 tertangkap**.
2. "Yang tertangkap diam di v2.3.0" — **terpenuhi**. K1, K5 hilang.
3. "Alarm palsu di hasil akhir = 0" — **terpenuhi**. Tak ada TEMUAN palsu. Status "200" pada share tidak dinaikkan jadi temuan; ia masuk PERIKSA karena tak ada perubahan data yang bisa disaksikan.
4. "Uji kontrol + hitung yang tidak teruji" — **terpenuhi**. Pemilik berhasil mengakses datanya; 5 endpoint jujur dilaporkan "belum terjamin", bukan "aman".

## Apa artinya
Pertanyaan inti ("bisakah celah akses ditemukan dengan aturan tertulis + coba-semua, tanpa AI saat berjalan, tanpa alarm palsu?") **terjawab ya** untuk celah yang hidup. Dua celah yang ditemukan ada di daftar CVE resmi (CVE-2026-33313 komentar, CVE-2026-35596 label); penguji menemukannya ulang tanpa membaca kode dan tanpa AI. PERIKSA share menunjukkan desain bekerja: kasus yang tak bisa dibuktikan tidak dikarang jadi temuan, juga tidak disembunyikan — dan karena identik di versi rentan maupun perbaikan, manusia cepat melihatnya tak berbahaya.

## Batas yang jujur
- **Cakupan sempit.** Baru 6 jenis data (proyek, tugas, komentar, lampiran, share, label). 116+ endpoint dikecualikan dengan alasan tertulis (butuh tim/pengguna lain, tampilan/bucket, OIDC, dll). Belum menyeluruh.
- **Uji kelayakan, bukan uji buta.** Advisory dibaca sebelum aturan dibuat. Karena itu `pagar.py` sengaja tidak menyebut endpoint apa pun; semua yang khusus Vikunja ada di `aturan/vikunja.toml`. Uji buta (aplikasi lain, tanpa baca celahnya dulu) belum dilakukan.
- **Kelas yang belum teruji:** relasi tugas lintas-proyek (GHSA-8cmm) dikecualikan karena butuh dua proyek dibagikan sebagian; sudah diduga akan terlewat sejak awal. K2/K3 (lampiran) tak bisa diuji hidup tanpa versi tambahan.
- **PERIKSA butuh manusia.** Untuk endpoint yang jawabannya tak bisa disaksikan (share tak terbaca), tool tak bisa memastikan sendiri.
- **Pembanding AI belum dijalankan.** Belum ada perbandingan dengan "AI membaca kode langsung" (temuan, alarm palsu, biaya). Itu yang akan memakai token Holver.

## Uji buta #2: memos (23 Des 2026)
Aplikasi kedua, bodi sangat berbeda (OpenAPI 3.0, id berupa nama-sumber `memos/<uid>`, token Bearer di body signin, pengguna pertama = ADMIN). **Aturan ditulis hanya dari spesifikasi API; advisory/celah memos tidak dibaca sampai temuan dikunci.**

Dua fitur umum yang dipaksa muncul app ini (bukan trik khusus, dipakai ulang lintas app):
- **bootstrap akun admin buangan** — agar penyerang A & korban B sama-sama USER biasa, bukan admin pertama (kalau tidak, "A baca data B" jadi akses admin yang sah → false positive).
- **ambil id dari nama-sumber** (`memos/abc` → `abc`) untuk path.

**Hasil (terkunci sebelum ground truth):** memos 26.11.3 — 262 permintaan, 0,6 dtk, tanpa AI. **0 TEMUAN, 0 PERIKSA, 12 teruji, 1 belum terjamin** (POST reaksi butuh body — jujur).

**Ground truth (`target-memos/`, permintaan mentah):** A (USER) → baca/ubah/hapus memo PRIVATE V = **403**; reaksi/relasi/lampiran/share V = 403; anonim = 401; daftar A tak membocorkan memo privat V; kontrol V baca sendiri = 200. Advisory akses/IDOR memos: **tidak ada**.

**Arti:** di aplikasi berbeda, dengan aturan dari spec saja, tool menyiapkan 3 pengguna + memo privat, menjalankan matriks akses silang (12 teruji), dan melaporkan **nol pelanggaran — cocok dengan ground truth, nol alarm palsu.** 

**Yang ini BELUM buktikan:** deteksi-buta atas bug yang tak kuketahui — karena memos 26.11.3 (versi terbaru) memang aman dan tak punya advisori akses untuk dikejar. Uji Vikunja membuktikan *deteksi* (tapi advisory-nya kubaca dulu); uji memos membuktikan *generalisasi + nol-alarm-palsu* (buta). Langkah yang masih kurang: deteksi-buta di app ketiga yang punya CVE akses terdokumentasi, aturan ditulis dari spec tanpa membaca rincian celahnya.

## Uji buta #3: Gitea 1.18.0 (23 Des 2026) — deteksi buta
App ketiga sengaja dipilih sebagai target IDOR klasik (git forge: repo & isu privat per pengguna), versi lama (Des 2022, dipilih berdasar **umur**, bukan baca perbaikannya). **Advisory Gitea tidak dibaca sampai temuan dikunci.** Model aksesnya beda lagi: **sumber ber-owner** `/{owner}/{repo}/...`, auth **Basic**, akun **tak bisa daftar via API** (dibuat via CLI).

Tiga fitur umum yang dipaksa muncul (dipakai ulang, bukan tambalan khusus Gitea):
- **skema auth** bisa diatur (`auth = "Basic {basic}"`), bukan hanya Bearer.
- **akun pra-sedia** — kredensial A & B dibuat di luar (CLI) lalu dipakai langsung; A & B dibuat **non-admin** agar "A baca data B" bukan akses admin.
- **penggabungan path** `{owner}/{repo}` → satu slot `{repo}="owner/nama"`; id komposit ber-garis-miring masuk ke path apa adanya. Menguji generalisasi tool ke bentuk API paling umum di dunia nyata.

**Hasil (terkunci sebelum ground truth):** 15 permintaan, 0,6 dtk, tanpa AI. **0 TEMUAN, 3 teruji, 1 PERIKSA.** PERIKSA = kombinasi `repo=penyerang, isu=korban` → `/repos/pauser/lab/issues/1`; karena nomor isu **per-repo**, pasangan repo-A + nomor-isu-B justru menunjuk isu milik A sendiri (benign). Bukan temuan palsu — ini ember "periksa manusia", dan manusia langsung lihat itu data A. (Batas yang jujur: untuk sumber ber-owner, tool belum tahu slot mana "pemilik", jadi kombinasi tak-bermakna begini ikut teruji; penyempurnaan ke depan.)

**Ground truth (`gitea_gt.py`, permintaan mentah):** A (non-admin) menembak **12 endpoint** repo privat milik B (repo, list isu, isu, komentar, contents, kolaborator, branches, feeds, subscription, languages, times) → **semua 404**; anon 404; `search?private=true` 200 tapi **tak bocor**; kontrol B baca sendiri 200 + tanda. Jadi Gitea 1.18.0 **aman luas** untuk IDOR repo privat → 0-TEMUAN = **true negative terkonfirmasi, 0 alarm palsu.**

**Apakah ADA bug yang seharusnya terdeteksi di 1.18.0?** Advisory (dibuka setelah kunci) menunjukkan era itu memang punya bug akses — tapi **di luar model tukar-pemilik/anon** yang diuji: kebocoran diff code-review via *review-id asing* (CWE-639, ≥1.14), traversal hapus lampiran rilis (CWE-22/639), push-mirror cek izin di pemilik bukan pemanggil (≥1.18), token Actions, kebocoran keanggotaan org/feed. Semuanya endpoint yang **kukecualikan** (rilis, pull/review, actions, org, mirror) atau butuh **referensi id-sub lintas-induk**, bukan sekadar GET repo/isu orang lain.

**Kesimpulan jujur tujuh app:**
| Uji | Model sumber | Buta? | Hasil |
|---|---|---|---|
| Vikunja 2.1.0/2.3.0 | id-datar | tidak (advisory dibaca) | **deteksi** 2 IDOR nyata (BOCOR), 0 di versi tambalan, 0 FP |
| memos 26.11.3 | nama-sumber | ya | true negative, 0 FP (tak ada bug utk ditemukan) |
| Gitea 1.18.0 | ber-owner | ya | true negative **dalam lingkup** (dikonfirmasi 12 endpoint), 0 FP; bug era itu ada tapi di luar model/lingkup |
| Gotify 2.4.0 | ber-owner (Basic, akun admin) | ya | true negative (semua lintas-akun 404), 0 FP; bug in-range era (GHSA-3hcj) di luar model (CWE-620 akun-sendiri) |
| File Browser 2.23.0 | hash-share global (X-Auth) | ya | **DETEKSI BUTA POSITIF**: IDOR hapus-share lintas-pengguna (CWE-639), terkonfirmasi sumber; sudah tercatat sebagai CVE-2025-64523 (koreksi 24 Des) |
| Grafana 8.5.0 | ber-hak **BFLA** (Basic, server-admin) | ya | **true negative buta**: Viewer/anon 403 di 6 fungsi server-admin, 0 FP; app ke-6, server-admin terkunci rapat |
| Gogs 0.12.3 | ber-hak **BFLA** (Basic, site-admin) | ya | **true negative buta**: pengguna biasa/anon 403 di buat/hapus akun, 0 FP; app ke-7, site-admin terkunci |

**Amplop deteksi tool (yang paling berguna untuk portofolio):** sebagai **penjaga regresi/CI tukar-pemilik** ia andal dan **nol alarm palsu** di tiga model sumber yang sangat berbeda, dari TOML saja. Untuk menangkap bug akses modern yang lebih halus perlu (a) memperluas endpoint yang dipindai, dan (b) model serangan "id-sub global di bawah induk yang salah" (CWE-639) — logika kombinasi tool sudah mendukung ini **bila** sub-objek ber-id global (di Gitea nomor isu per-repo, jadi tak kena). Deteksi-buta atas bug tukar-pemilik belum pernah menyala karena **dua target buta memang tak punya** bug kelas itu — temuan yang jujur tentang kondisi app arus-utama hari ini.

## Deteksi kelas CWE-639 di app nyata (Gitea, 23 Des 2026)
Tindak lanjut uji buta #3: menguji apakah tool menangkap bug akses yang lebih halus — "**id-sub global diterima di bawah induk yang salah**" (CWE-639), bukan sekadar tukar-pemilik.

**Tak perlu kode deteksi baru.** Kelas ini sudah dimodelkan & diuji sejak awal: celah `induk-GET/PATCH/DELETE` di uji mini (`/buku/{b}/catatan/{c}`, id catatan global) → tool berbunyi BOCOR/BERUBAH, bagian dari 4/4 yang lulus. Satu-satunya helper umum baru: placeholder `{acak}` (nilai unik per-dunia untuk nama yang wajib unik seperti nama repo Gitea; penanda bocor tetap hanya di deskripsi, bukan di URL).

**Sasaran:** `GET/PATCH/DELETE /repos/{owner}/{repo}/issues/comments/{id}` — komentar diambil lewat **id global** tanpa indeks isu. Pertanyaan: apakah induk `{repo}` dicek? Dimodelkan `[jenis.comment]` (id global) + lingkup aturan diperluas.

**Hasil tool (Gitea 1.18.0):** 196 permintaan, 7 dtk, tanpa AI. **2 TEMUAN (BERUBAH):**
- `DELETE /repos/{repo}/issues/comments/{id}` | repo=penyerang, comment=korban → 204; potret korban 200→404: **A menghapus komentar privat B** lewat repo milik A sendiri + id komentar global B.
- `PATCH /repos/{repo}/issues/comments/{id}` | repo=penyerang, comment=korban → 200; komentar B berubah isinya (tanda A masuk): **A menyunting komentar privat B**.
- `GET` komentar via id global → **aman** (Gitea cek repo pada baca) → tak ada temuan di situ. Tool membedakannya otomatis: baca 404 (diam), tulis berhasil (BERUBAH).

**Ground truth (`gitea_cmt.py`):** A (non-admin, tanpa akses repo B) `DELETE` → 204, kontrol pemilik memastikan komentar B **lenyap** (404); `PATCH` → 200. Kegagalan otorisasi lintas-pengguna yang nyata, bukan bawaan desain.

**Atribusi (jujur):** cocok CWE-639; **persis pola Gogs CVE-2026-25120** ("Cross-repository comment deletion": `issues/comments/{id}` tak cek komentar milik repo di URL) — Gitea bercabang dari Gogs; sekeluarga dengan **Gitea CVE-2026-58438** (IDOR lintas-repo via id global, memengaruhi 1.18). Tak dipetakan ke satu CVE Gitea persis (API advisory hanya memuat 2026). Belum ditunjukkan versi tambalannya (perlu unduh Gitea baru) — kontras rentan→tambal opsional.

**Arti untuk portofolio:** melengkapi amplop deteksi. Tool kini terbukti menangkap **dua kelas** di app nyata: tukar-pemilik (Vikunja) **dan** id-sub-global-di-induk-salah/CWE-639 (Gitea), deterministik, 0 token AI, 0 alarm palsu — dengan logika kombinasi yang sama, hanya beda pemodelan di TOML.

## Uji buta #4: Gotify v2.4.0 (23 Des 2026) — deteksi buta, app ke-4
App ke-4 dipilih berdasar **umur** (rilis Sep 2023, ~2¼ thn), bukan baca perbaikannya.
**Advisory/CHANGELOG tidak dibaca sampai temuan dikunci.** Model baru lagi: server notifikasi push;
objek per-pengguna **application** & **client**; auth **Basic**; akun dibuat admin (non-admin) via API;
tanpa awalan (basePath root). Aturan ditulis buta hanya dari `spec.json` (20 path).

**Hasil (TERKUNCI sebelum ground truth & advisory):** 82 permintaan, <1 dtk, tanpa AI.
**0 TEMUAN, 0 PERIKSA, 12 teruji (38%), 0 tidak-teruji.** Lingkup: application + client
(PUT/DELETE `/{id}`, baca pesan app, daftar). Endpoint di luar basic-auth (POST /message butuh token
aplikasi, unggah gambar, `/user*` admin, plugin, websocket) dikecualikan dengan alasan.

**Ground truth (`bukti/gotify_gt.py`):** A (non-admin) menembak objek B → **semua 404** (Gotify
mencakup lookup objek ke pemanggil, objek B tak terlihat): `PUT`/`DELETE /application/{idB}`,
`GET`/`DELETE /application/{idB}/message`, `PUT`/`DELETE /client/{idB}`, `DELETE /message/{idB}`;
`GET /message` A **tak membocorkan** pesan B. Eskalasi hak A→admin (`GET`/`POST`/`DELETE /user*`) →
**semua 403**. B utuh. → **true negative terkonfirmasi, 0 FP.**

**Apakah ada bug di 2.4.0?** Advisory (dibuka setelah kunci): era itu memang punya bug, tapi **di luar
model tukar-pemilik** dan sebagian **versi lain**:
- GHSA-phfm (buat user tanpa sesi ter-elevasi, CWE-288), GHSA-3222 (kebocoran token via update API,
  CWE-201), GHSA-fm4q (race, CWE-367): **v3.x saja — 2.4.0 tak kena**; lagipula bukan tukar-pemilik
  (elevasi-sesi admin / over-disclosure ke pengguna yang **sama** / TOCTOU).
- GHSA-3hcj (ganti sandi tanpa sandi lama, CWE-620): **2.4.0 KENA**, dan **kuverifikasi nyata**
  (`POST /current/user/password` tanpa sandi lama → 200, sandi baru dipakai login). Tapi ini bug
  **akun-sendiri** (kredensial), bukan "A akses data B lewat id"; endpointnya **kukecualikan** ("akun sendiri").

**Arti:** amplop deteksi lagi-lagi tepat. Permukaan tukar-pemilik/IDOR yang diuji pagar-akses **memang
aman** di 2.4.0 (semua lintas-akun 404), dan satu bug in-range era itu (GHSA-3hcj) **di luar kelas yang
diuji** (CWE-620 kredensial akun-sendiri, bukan BOLA). Tool tak melaporkan temuan = **benar, bukan buta**.

## Uji buta #5: File Browser v2.23.0 (23 Des 2026) — DETEKSI BUTA POSITIF ✅
Target ke-5: app & domain baru (manajer berkas, rilis 2022), dipilih buta. **Advisory TAK dibaca
sampai temuan dikunci.** Memakai **skema auth ke-4**: header **X-Auth** membawa JWT mentah
(bukan Authorization/Bearer/Basic) — ditambahkan ke pagar sebagai opsi `auth_header` + login
token-mentah, tetap app-agnostik (§Generalitas). Aturan ditulis buta **hanya dari klien API frontend**
(metode+path, bukan logika otorisasi server).

**Model & cakupan jujur:** File Browser mengalamatkan berkas dengan **path relatif-scope** (path
di-resolve di scope pemanggil). Jadi `/api/resources`, `/api/raw`, dll **bukan id global** dan tak bisa
diuji tukar-pemilik — menyerang "path B" justru menyentuh berkas A sendiri (positif-palsu) → **dikecualikan
dengan alasan**. Satu-satunya pengenal **global lintas-pengguna** adalah **hash share**. Maka hanya
**1 dari 23 endpoint** yang sah diuji tukar-pemilik: `DELETE /api/share/{hash}` (cakupan 4% — dan justru
endpoint itulah yang rentan).

**TEMUAN (TERKUNCI sebelum ground truth & advisory):** `DELETE /api/share/{hash}` oleh **pengguna lain**
→ **BERUBAH**. Pengguna A (non-admin, scope sendiri) menghapus share milik B hanya dengan hash B; daftar
share B (`GET /api/shares`) berubah dari berisi → kosong. **IDOR/BOLA, CWE-639.** 18 permintaan, <1 dtk, tanpa AI.

**Ground truth (`bukti/filebrowser_gt.py`):** token A≠B (dua non-admin berbeda); B buat share `s8Q93ar_`
(userID B); **A DELETE hash B → `200 OK`**; daftar share B jadi `[]`; hash ngawur → 200 juga (handler
hapus-by-hash **tanpa cek pemilik/keberadaan**); B hapus miliknya = sah (baseline). → **terkonfirmasi, 0 FP.**

**Advisory & sumber (dibuka SETELAH kunci):**
- **Koreksi 24 Des 2026:** versi awal catatan ini menulis "tak ada GHSA" dan "tak terkatalog". **Itu salah.** Celah ini
  sudah terbit 11 Nov 2025 sebagai **GHSA-6cqf-cfhv-659g / CVE-2025-64523** ("IDOR in Share Deletion Function",
  kena ≤ 2.45.0, diperbaiki 2.45.1). Pencarian awal melewatkannya; ketahuan saat daftar advisory lengkap dibaca ulang.
- **Sumber memastikan akar + perbaikan:** di v2.23.0 `shareDeleteHandler` = `d.store.Share.Delete(hash)`
  **tanpa cek pemilik**; commit `291223b3` (rilis 2.45.1) menambah persis cek yang hilang:
  `if link.UserID != d.user.ID && !d.user.Perm.Admin { return ditolak }`. Bug nyata di 2.23.0.

**Arti (setelah koreksi):** pagar-akses menemukan ulang **IDOR tukar-pemilik yang nyata** di app/domain/skema-auth baru, tanpa
advisory dibuka lebih dulu dan tanpa token saat uji. Ini **penemuan ulang**, bukan celah baru. Asisten AI ikut menyusun
aturan, jadi tak bisa dikesampingkan bahwa ia pernah melihat advisory itu di data latihnya. Studi kasus:
[docs/case-study-file-browser.md](docs/case-study-file-browser.md).

## Generalitas penguji (tetap tanpa AI, tetap app-agnostik)
Lima app teruji dengan **empat skema auth** lewat TOML saja, inti `pagar.py` tak tahu aplikasi apa pun:
Bearer-token (Vikunja), nama-sumber AIP (memos), **Basic + akun pra-sedia** (Gitea, Gotify), dan
**X-Auth + token mentah** (File Browser — tambahan `auth_header` di [akun], app-agnostik). Juga empat model
pengenal: id-datar, nama-sumber, gabung owner/repo, dan **hash global**. Satu logika serangan yang sama.

## Pendalaman: dimensi hak/peran — BFLA (OWASP API5), 24 Des 2026
Kriteria ditetapkan dulu di [SYARAT-BFLA.md](SYARAT-BFLA.md) (sebelum kode). pagar-akses kini menguji
**kelas akses kedua**: bukan hanya "A akses data B" (BOLA/API1) tapi **"pengguna biasa melakukan aksi
khusus-admin"** (BFLA/API5) — mengubah endpoint admin yang dulu dikecualikan menjadi **teruji**.

**Model (poros ganti: kepemilikan → hak).** Aktor ber-hak **P (admin)**. Objek ber-hak `[jenis.X] hak="admin"`
(pemilik = admin) untuk slot `{id}`; aksi ber-hak tanpa id `[hak_fungsi]` (mis. `POST /user`) dengan potret admin.
Oracle sama jujurnya: admin **wajib** berhasil (bila tidak → *tidak teruji*, bukan tuduhan); **ESKALASI** hanya
bila aksi non-admin/anon memicu **BERUBAH** (potret admin berubah) atau **BOCOR** (data ber-hak bocor); 2xx polos
= PERIKSA. Inti `pagar.py` tetap app-agnostik (tambahan: `[akun].admin`, `hak="admin"`, `[hak_fungsi]`).

**Bukti FP-NOL (Gotify v2.4.0).** Endpoint admin yang dulu dikecualikan (`GET`/`POST /user`,
`GET`/`POST`/`DELETE /user/{id}`) kini **teruji oleh admin**, dengan **0 temuan eskalasi** oleh pengguna
biasa/anon (ground truth `bukti/gotify_gt.py`: semua → 403). Cakupan Gotify 38% → **53%** (12 → 17 endpoint
teruji). Ini **patokan FP-nol** (true negative yang sudah dipastikan), bukan klaim buta baru.

**Bukti mekanisme (uji unit, bukan vakum).** Dua uji baru di app-mini: app aman → endpoint ber-hak *teruji*,
**0 temuan**; app dengan celah "lupa cek peran" → **ESKALASI terdeteksi di 5/5 endpoint**, dan **hanya** oleh
"pengguna biasa" (anon tetap 401). Total **10/10 uji unit lulus** (8 BOLA lama + 2 BFLA) — dimensi hak bersifat
**tambahan**, tak menggeser BOLA. Perburuan positif BFLA *buta* di app baru → lihat **uji buta #6** di bawah.

## Uji buta #6: Grafana OSS 8.5.0 (24 Des 2026) — perburuan positif BFLA, app ke-6
Tindak lanjut pendalaman BFLA: mencari **positif BFLA buta** (bukan sekadar patokan FP-nol Gotify) di aplikasi
**yang belum pernah diuji**. Target: Grafana OSS 8.5.0 (dipilih **by umur**, rilis 2022; binary Windows, SQLite,
peran tegas server-admin vs Viewer). Aturan `aturan/grafana.toml` ditulis **buta** dari daftar rute API publik
(`target-grafana/spec.json`); lingkup = manajemen-pengguna tingkat-server. Admin bawaan = server-admin; A/B =
Viewer di org 1 (peluncur `target-grafana/grafana.py`). Advisory/sumber **tidak** dibaca sampai hasil dikunci.

**Hasil pagar (TERKUNCI):** 6/7 endpoint **teruji** (admin wajib-berhasil terpenuhi), **0 TEMUAN, 0 PERIKSA**
(87 permintaan). Catatan jujur: `GET /api/users` membawa `lastSeenAt`, jadi potret daftar berisik-waktu dan
sinyal andalan di sini adalah **BOCOR** (penanda pengguna ber-hak yang disemai admin); mesin menjatuhkan potret
berisik dari pembanding, aman dari positif-palsu.

**Ground truth (`bukti/grafana_gt.py`, permintaan mentah):** admin buat + daftar pengguna → 200 (penanda tampak);
**Viewer → 403 "Permission denied" di keenam fungsi** (GET /api/users, GET /api/users/{id}, GET /api/admin/settings,
POST /api/admin/users, PUT .../permissions, DELETE .../{id}) tanpa kebocoran; anon → 401. Jadi Grafana 8.5.0
**menegakkan server-admin dengan benar** di permukaan ini → **true negative buta terkonfirmasi, 0 alarm palsu.**

**Jujur soal makna:** perburuan positif ini **negatif** — manajemen-pengguna tingkat-server Grafana terkunci rapat.
Itu bukan kegagalan alat, melainkan jawaban jujur tentang app matang (bandingkan temuan **POSITIF** File Browser,
yang tertembus justru karena surface-nya lemah). Isu akses Grafana yang tercatat di sejarah umumnya ada di surface
lain (peran org, izin folder/dashboard, proxy data-source), bukan fungsi server-admin ini — konsisten dengan TN.
Positif BFLA *buta* tetap target terbuka (perlu surface/aplikasi dengan penegakan peran yang lebih longgar).

## Uji buta #7: Gogs 0.12.3 (24 Des 2026) — perburuan positif BFLA, app ke-7
Satu target lagi yang mungkin **lebih longgar** dari Grafana: Gogs 0.12.3 (pendahulu Gitea, lebih tua/kecil;
Go single-binary, SQLite, Windows). Aturan `aturan/gogs.toml` ditulis **buta** dari daftar rute; lingkup = API
admin manajemen-pengguna tingkat-situs. Auth Basic; admin + 2 pengguna biasa disemai peluncur via CLI
`gogs admin create-user` (`target-gogs/gogs.py`; catatan: CLI 0.12.3 tak membuat tabel sendiri → web dulu untuk
migrasi). Gogs me-lowercase ruas, jadi sinyal andalan = **PERIKSA** (pengguna biasa dapat 2xx pada aksi
khusus-admin), bukan BOCOR.

**Hasil pagar (TERKUNCI):** 2/2 teruji (admin wajib-berhasil), **0 TEMUAN, 0 PERIKSA** (9 permintaan).
**Ground truth (`bukti/gogs_gt.py`):** admin POST buat akun 201 & DELETE 204; **pengguna biasa → 403** di POST
& DELETE `/api/v1/admin/users`; anon → 403. → **true negative buta terkonfirmasi, 0 alarm palsu.**

### Simpulan perburuan positif BFLA (#6 Grafana + #7 Gogs)
Dua perburuan buta → **dua true negative**: API manajemen-pengguna tingkat-server/situs di app arus-utama
**digerbang dengan benar** (server-admin / site-admin), jadi pengguna biasa tak bisa eskalasi. Itu jawaban jujur,
bukan kegagalan alat — justru memperkuat klaim **nol positif-palsu** (kini di **7 app**). Satu-satunya temuan buta
positif tetap **File Browser** (BOLA/objek), yang tertembus karena model objeknya (hash-share global) memang lemah.
**Pelajaran:** positif cenderung ada di **otorisasi tingkat-objek yang lemah** (BOLA, CWE-639), bukan di gerbang
peran tingkat-fungsi app matang (BFLA sering sudah benar). Perburuan positif BFLA buta tetap terbuka untuk
app/surface dengan penegakan peran lebih longgar.

## Pembanding AI (23 Des 2026) — ringkas
Detail di [PEMBANDING-AI.md](PEMBANDING-AI.md). AI = gpt-6.1-terra (Holver). Diuji adil: kode handler fokus Gitea `issue_comment.go` (memuat bug rentan + saudara amannya), prompt netral, 2 lari, plus versi tambalan sebagai uji presisi.

- **File rentan (1.18.0):** AI **unggul** — 2 lari deterministik, temukan edit/delete (+ varian deprecated yang tak kulingkupi), tak tuduh GET aman, root-cause tepat. ~5,3k token/~9 dtk per lari.
- **File tambalan (1.22.0):** AI **tidak stabil** (5 lalu 1 temuan), bergeser ke klaim spekulatif; klaim `timeline` **tak bisa dipastikan dari handler** (kontrolnya di middleware berkas lain) → butuh triase.
- **Inti:** AI kuat untuk **menemukan & menjelaskan** (berbiaya token tiap review, perlu verifikasi, tak deterministik, buta kontrol lintas-berkas). pagar-akses **membuktikan** tiap temuan (0 FP, deterministik, 0 token/lari) → gerbang regresi CI. **Jawaban tesis:** pakai AI sekali untuk bantu susun aturan, lalu jalankan konfirmer gratis-deterministik selamanya.

## Uji pendatang-baru (onboarding alat, 24 Des 2026)
Setelah produktisasi M1 (lihat [RANCANGAN-ALAT.md](RANCANGAN-ALAT.md) / [SYARAT-ALAT.md](SYARAT-ALAT.md)),
satu kriteria perlu **bukti**, bukan klaim: bisakah pendatang baru menulis aturan **hanya dari dokumentasi**?
Uji terkendali: **agen berkonteks-segar** diberi folder berisi hanya `PANDUAN-ATURAN.md`, kerangka, `spec.json`,
dan brief netral — tak ada `pagar.py`, tak ada aturan lain. Sasaran Gotify (dipakai ulang, tapi agen tak diberi
tahu nama/versi), permukaan subset objek-per-pengguna (application+client) + endpoint server/akun-sendiri.

**Hasil:** aturan buatan agen → `pagar.py --ketat` **keluar kode 0**; 11/11 endpoint diputuskan (4 teruji +
7 dikecualikan), **0 TEMUAN, 0 PERIKSA**; ground truth independen (A `PUT`/`DELETE` objek B → 404, anon → 401,
tak bocor, tak terhapus) **cocok** → true negative, **0 alarm palsu**. Kriteria #7 terpenuhi empiris. Agen juga
menandai 5 titik tak-jelas (endpoint daftar, `lihat` tanpa baca-per-id, interaksi `[kecuali]`×mekanisme, DELETE
tanpa body, peran `{tanda}`/`{acak}`) → **semua benar & diterapkan** ke PANDUAN-ATURAN.md. Lanjutan (di luar #7):
permukaan penuh + app benar-benar baru. Bukti mentah: [bukti/pendatang-baru/](bukti/pendatang-baru/).

## Generalisasi onboarding: model TERSULIT (Gitea penuh, 24 Des 2026)
Uji pendatang-baru Gotify memakai model **standar**. Pertanyaan generalisasi: cukupkah dokumen pada model
pagar yang **paling sulit** — sumber ber-pemilik `owner/repo` (butuh `[[gabung]]`), objek bertingkat
(repo→isu→komentar), id komentar **global** (permukaan CWE-639)? Agen konteks-segar diberi hanya dokumen +
`spec.json` + brief netral ("layanan hosting Git", tak disebut Gitea), lalu aturannya dijalankan pada Gitea
1.18.0 nyata vs ground truth independen.

**Temuan bernuansa & jujur — model pendatang-baru BENAR, konvensi penulisan path yang menjegal.** Dua putaran
berhenti karena galat (`KeyError: 'owner'`, lalu `'index'`): placeholder di path yang **dieksekusi**
(`buat`/`lihat`) harus **nama jenis** tunggal (`{repo}`, `{isu}`), bukan bentuk spec `{owner}/{repo}` / nama
parameter `{index}`. Pemodelan objek, gabung, id, dan pengecualian agen semuanya **benar**. Ini menyingkap
**4 celah panduan nyata** (aturan `[gabung]`, placeholder=nama-jenis di path dieksekusi, `lihat` dikirim
apa-adanya/hanya untuk daftar, bentuk kunci `[isi]`/`[kecuali]` setelah gabung) — **semua sudah diperbaiki** di
PANDUAN-ATURAN.md.

Setelah konvensi placeholder dibetulkan (sesuai panduan baru), **model aturan pendatang-baru itu mereproduksi
positif BUTA**: `--ketat` keluar-kode 1 dengan **3 TEMUAN** = IDOR komentar via id-global (DELETE→BERUBAH,
PATCH→BERUBAH, PATCH→BOCOR; penyerang pakai repo sendiri + id komentar korban), **cocok** ground truth
(A PATCH→200, DELETE→204, komentar korban lenyap). **0 positif-palsu**: satu 2xx ambigu (GET isu, ternyata isu
milik penyerang sendiri) ditandai **PERIKSA**, bukan temuan. Jadi pada model
tersulit (app yang sama dengan uji #3, permukaan lebih luas), **positif-benar buta tereproduksi oleh pendatang-baru, 0 alarm palsu** — dengan catatan jujur bahwa
model lanjutan ini **menuntut** perbaikan konvensi (tak seperti Gotify yang nol-sentuhan). Bukti:
[bukti/pendatang-baru-gitea/](bukti/pendatang-baru-gitea/).

## Simpulan menyeluruh pagar-akses
**Tesis terbukti.** "Sesuatu yang bekerja (penguji BAC berbasis-AI/manual) bukan satu-satunya cara" — penguji
**berbasis-aturan, tanpa AI/token saat jalan**, app-agnostik, memang bisa dibangun dan **terbukti**:

1. **Deteksi nyata, bukan mainan.** Pada 7 app sungguhan (Vikunja, memos, Gitea, Gotify, File Browser, Grafana,
   Gogs), penguji menemukan satu **positif buta**: BOLA hash-share File Browser (CVE-2025-64523). IDOR komentar id-global
   Gitea (CWE-639) **tidak dihitung buta**: lingkupnya sengaja diperluas ke kelas itu, lalu direproduksi oleh
   pendatang-baru setelah konvensi placeholder dibetulkan.
2. **Jujur saat tak ada celah.** App yang menjaga peran dengan benar (Grafana, Gogs: dua perburuan positif BFLA →
   dua true-negative) tak dipaksa berbunyi. **0 positif-palsu di seluruh seri**; 2xx yang tak terbukti bocor/berubah
   selalu jadi **PERIKSA** (katup-pengaman), bukan temuan.
3. **Dua kelas authz.** BOLA/objek (API1) **dan** BFLA/fungsi (API5) tercakup; positif buta hidup di level objek,
   peran mainstream umumnya digerbang benar.
4. **Bisa dipakai orang lain.** Produktisasi M1 (`--init`, `--help`, PANDUAN, gerbang CI) + **bukti empiris
   onboarding**: pendatang-baru menulis aturan hanya dari dokumen → lulus pada model standar (Gotify, nol-sentuhan)
   dan, pada model tersulit (Gitea), **model**-nya benar sementara uji ini mendorong 4 perbaikan dokumen nyata.
5. **Efisiensi.** Saat jalan: nol token, keputusan tanpa unsur acak, cukup cepat untuk gerbang CI (`--ketat` + `.lock`).

**Kestabilan lintas-lari (diukur 24 Des 2026, 9 lari per versi):** temuan identik di semua lari (Vikunja 2.1.0, 2.3.0, File
Browser). Jumlah endpoint teruji **tidak** selalu sama: 5 dari 9 lari Vikunja 2.1.0 dan 1 dari 9 lari 2.3.0 punya satu
endpoint tambahan yang tidak teruji. Penyebabnya di 2.1.0: basis data SQLite Vikunja sesekali terkunci, sehingga unggahan dijawab
200 berisi "database is locked" tanpa tersimpan, atau tulisan ke data baru dijawab 404 selama beberapa milidetik. `404`
sesaat itu juga bisa menyembunyikan celah bila mengenai serangan; ini belum ditangani. File Browser 9/9 sama. Akibatnya `--ketat`
bisa gagal sesekali tanpa perubahan kode; penyiapan data belum punya coba-ulang.

**Batas jujur yang tersisa:** cakupan = fungsi dari aturan buatan-manusia (bukan auto-temu); hanya menguji yang
dimodelkan. Dokumentasi model **lanjutan** (join bertingkat) baru diperbaiki — validasi-ulang oleh pendatang-baru
segar adalah tindak lanjut terbuka. Alur authz berbasis-sesi/UI-token (mis. Readeck) di luar model `masuk`/header
saat ini.

## Berkas
| Berkas | Isi |
|---|---|
| `pagar.py` | Penguji. Tak mengenal aplikasi apa pun. `--init` menulis kerangka aturan; `--help` memuat contoh. |
| `PANDUAN-ATURAN.md` | Manual menulis aturan (tiap kunci + contoh, resep auth, pohon keputusan). |
| `RANCANGAN-ALAT.md`, `SYARAT-ALAT.md` | Rancangan & kriteria produktisasi M1 (sebelum kode). |
| `contoh/` | `gerbang.yml` (templat GitHub Action) + `aturan-kerangka.toml` (kerangka `--init`). |
| `bukti/pendatang-baru/` | Artefak uji onboarding Gotify (aturan buatan agen-segar, spec, brief, hasil); lihat `catatan.md`. |
| `bukti/pendatang-baru-gitea/` | Generalisasi onboarding ke model tersulit (Gitea join): aturan agen + versi diperbaiki, spec, brief, hasil; lihat `catatan.md`. |
| `aturan/vikunja.toml` | Satu-satunya tempat endpoint Vikunja disebut. |
| `uji/test_pagar.py` | 10 uji di aplikasi mini: 7 celah kepemilikan dan 1 celah peran berbunyi, versi aman diam, gerbang CI diperiksa. |
| `target/vikunja.py` | Menyalakan satu versi di 127.0.0.1, data palsu, lalu dibersihkan. |
| `target/jalankan.py` | Menyalakan + menguji + menyimpan hasil. |
| `target/buktikan.py` | Verifikasi independen Vikunja dengan permintaan mentah (ground truth). |
| `aturan/memos.toml` | Aturan memos, ditulis buta dari spec. |
| `target-memos/` | Peluncur memos, hasil; probe ground truth di `bukti/memos_gt.py`. |
| `aturan/gitea.toml` | Aturan Gitea (auth Basic, akun pra-sedia, gabung owner/repo, komentar id-global), dari spec. |
| `target-gitea/` | Peluncur Gitea (CLI app.ini + 3 akun), hasil, swagger; probe ground truth di `bukti/gitea_gt.py`/`gitea_cmt.py`. |
| `target-gotify/` | Peluncur Gotify (SQLite, 2 user non-admin via admin API), spec; probe ground truth di `bukti/gotify_gt.py`. |
| `aturan/gotify.toml` | Aturan Gotify, ditulis buta dari spec (auth Basic, akun pra-sedia). |
| `target-filebrowser/` | Peluncur File Browser (2 user non-admin, scope + berkas disemai), spec dari klien API frontend; probe ground truth di `bukti/filebrowser_gt.py`. |
| `aturan/filebrowser.toml` | Aturan File Browser, ditulis buta (auth X-Auth token-mentah, model hash-share global). |
| `target-grafana/` | Peluncur Grafana 8.5.0 (SQLite, admin server + 2 Viewer), spec subset admin; probe ground truth di `bukti/grafana_gt.py`. |
| `aturan/grafana.toml` | Aturan Grafana, ditulis buta dari spec (BFLA: Basic, server-admin vs Viewer). |
| `target-gogs/` | Peluncur Gogs 0.12.3 (SQLite, admin + 2 pengguna biasa via CLI), spec subset admin; ground truth di `bukti/gogs_gt.py`. |
| `aturan/gogs.toml` | Aturan Gogs, ditulis buta dari spec (BFLA: Basic, site-admin vs pengguna biasa). |
| `bukti/` | Probe ground truth + artefak mentah pembanding AI (lihat `bukti/README.md`). |
| `aturan/*.lock` | Manifest endpoint yang disetujui; endpoint baru menggagalkan gerbang `--ketat`. |
| `SYARAT-BFLA.md` | Kriteria lulus pendalaman hak/peran (BFLA), ditulis sebelum fitur dibangun. |
| `PEMBANDING-AI.md` | Perbandingan AI-baca-kode (gpt-6.1-terra) vs pagar-akses, dengan ground truth. |
