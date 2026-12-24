# Pembanding: AI baca kode vs pagar-akses

Tanggal: 23 Desember 2026. Model AI: **gpt-6.1-terra** (penyedia Holver, lewat klien OpenAI-compatible langsung). Tesis yang diuji: *"sesuatu bekerja (AI) bukan berarti satu-satunya cara; bagaimana meng-efisiensikan & meng-otomatiskannya."* Tujuan **bukan** mengalahkan AI, tapi memetakan trade-off dengan jujur.

## Desain supaya adil (bukan strawman)
- **Target sama, ground truth sudah diketahui:** bug komentar Gitea 1.18.0 (CWE-639) yang sudah kukonfirmasi lewat permintaan mentah — `PATCH`/`DELETE /repos/{owner}/{repo}/issues/comments/{id}` menerima id komentar global tanpa cek repo-induk.
- **AI diberi peluang terbaiknya:** kode handler **fokus** (`routers/api/v1/repo/issue_comment.go`, 656 baris) — bukan ditenggelamkan seluruh repo. File itu memuat handler **rentan** (`editIssueComment`, `deleteIssueComment`) **dan** saudara **amannya** (`GetIssueComment`, yang punya cek `comment.Issue.RepoID != ctx.Repo.Repository.ID`). Jadi AI harus **membedakan**, bukan sekadar menemukan.
- **Prompt netral:** "temukan semua IDOR/broken access control; keluarkan JSON {func, endpoint, flaw, exploit}; jangan sebut handler yang sudah aman." Tak ada petunjuk endpoint mana.
- **Dua lari** tiap berkas (uji determinisme), suhu 0,1.
- **Uji presisi:** AI juga diberi versi **tambalan** (v1.22.0, cek repo sudah ada) — apakah ia tetap diam, atau mengarang?

## Hasil AI — file RENTAN (1.18.0)
Kuat. **Dua lari identik (deterministik):** keduanya menemukan `EditIssueComment` + `DeleteIssueComment` (bug nyata) **plus** varian `...Deprecated` (yang memang berbagi helper rentan — pagar-akses bahkan tak menguji rute deprecated itu). **Tidak** menuduh `GetIssueComment` yang aman. Root-cause dijelaskan tepat. ~5.291 token prompt + ~0,4k keluaran, ~9 dtk/lari.
→ Pada peluang terbaiknya, AI **unggul dalam cakupan & penjelasan**.

## Hasil AI — file TAMBALAN (1.22.0)
Di sinilah kelemahannya muncul. **Tidak stabil:** Run 1 = **5** temuan, Run 2 = **1** temuan (suhu sama). Untuk edit/delete yang sudah ditambal, AI tak lagi menyebut bug lintas-repo, tapi **bergeser ke klaim spekulatif baru** ("penulis kehilangan akses unit isu tapi masih punya akses repo"). Satu klaim bertahan di kedua lari: `ListIssueCommentsAndTimeline` "tak cek izin baca unit isu".

**Verifikasi klaim timeline:** handler mengambil isu via `GetIssueByIndex(ctx.Repo.Repository.ID, ...)` (terikat repo di URL). Kontrol izin unit-isu ada di **middleware rute** (`routers/api/v1/api.go`) — **bukan di berkas yang diberikan ke AI**. Jadi AI tak mungkin tahu dari handler saja apakah rute itu dijaga; ia **menebak**. Klaim itu **tak terkonfirmasi** tanpa menelusuri middleware atau uji hidup. Inilah batas struktural review AI white-box: kontrol akses sering lintas-berkas (middleware/framework), tak terlihat di satu file.

## Pembanding langsung
| Dimensi | AI baca kode (gpt-6.1-terra) | pagar-akses |
|---|---|---|
| Menemukan bug nyata (1.18.0) | Ya (4 fungsi, termasuk deprecated) | Ya (PATCH+DELETE; deprecated tak dilingkupi) |
| Alarm palsu di file rentan | 0 | 0 |
| Perilaku di kode **tambalan** | **tidak stabil** (5 lalu 1), klaim spekulatif tak terkonfirmasi | **diam** (tak ada perubahan teramati → tak ada BERUBAH) — terbukti empiris di Vikunja 2.1→2.3 |
| Determinisme | tidak (5 vs 1 di file tambalan) | ya secara konstruksi — tak ada keacakan di keputusan lolos/gagal (penanda `{acak}` hanya untuk keunikan, tak memengaruhi hasil); diukur 24 Des: temuan identik di 9 lari, tetapi jumlah endpoint teruji bisa bergeser satu di Vikunja (lihat HASIL.md) |
| Konfirmasi temuan | **tidak** — inferensi; tiap temuan = klaim yang perlu triase | **ya** — benar-benar menghapus/menyunting data korban lalu mengukur efeknya |
| Melihat kontrol lintas-berkas (middleware) | tidak (hanya teks dalam konteks) | tak relevan — menguji perilaku, bukan tahu di mana ceknya |
| Token per lari | ~5–6k untuk **satu** berkas; handler API Gitea ≈ 92 berkas ≈ 674 KB ≈ **~200 rb token** untuk ditinjau sekaligus tiap review ulang (perkiraan dari ukuran sumber, bukan diukur end-to-end) | **0** |
| Waktu per lari | ~6–16 dtk/berkas | ~7 dtk seluruh app (lingkup) |
| Prasyarat | kode sumber + manusia memilih berkas yang tepat | app hidup + aturan (AI boleh bantu susun, sekali) + pemodelan jenis |
| Cakupan | apa pun yang ada di konteks (bisa lintas-berkas bila dimuat) | hanya yang dilingkupi/dimodelkan |

## Kesimpulan jujur
1. **AI bagus menemukan kandidat** dari kode, kadang lebih lengkap dari uji dinamis berlingkup (ia menandai rute deprecated — benar — dan satu sudut timeline — tak terkonfirmasi). Untuk penemuan awal & penjelasan root-cause, AI kuat.
2. **AI tak bisa memastikan dan tidak deterministik.** Pada kode yang sudah aman ia tetap mengeluarkan temuan, berubah-ubah antar lari, dan buta pada kontrol yang ada di berkas lain. Tiap temuan AI adalah **klaim yang menuntut verifikasi** — biaya & risiko bila dipakai sebagai gerbang.
3. **pagar-akses menukar cakupan dengan kepastian + biaya teramortisasi.** Ia hanya menemukan yang dilingkupi, tapi tiap temuan **terbukti** (nol FP secara konstruksi), **deterministik**, **0 token/lari** → ideal sebagai **gerbang regresi CI** yang jalan tiap commit.
4. **Keduanya komplementer — dan itulah jawaban tesis.** Cara efisien: pakai AI **sekali** untuk membantu menyusun aturan (penemuan + draf), lalu jalankan konfirmer **gratis, deterministik, tanpa-FP** selamanya. Bukan memanggil AI (berbiaya token, perlu triase, tak stabil) pada tiap commit.

## Batas uji ini (jujur)
- Satu kelas bug (broken access control), satu–dua berkas, kondisi **white-box terbaik untuk AI**. Memberi AI seluruh repo kemungkinan memperburuk recall/presisi (tenggelam) — tak diuji di sini.
- Harga dolar Holver tak dipakai (tak diketahui); biaya diukur dalam **token**, yang nol untuk pagar-akses tiap lari.
- pagar-akses pada versi tambalan Gitea 1.22.0 **tidak dijalankan** (perlu unduh 188 MB); sifat "diam pada tambalan" sudah terbukti empiris pada Vikunja 2.1.0→2.3.0.
- Satu model AI (gpt-6.1-terra); model lain bisa beda.
- **Biaya menyusun aturan tak diukur.** "0 token/lari" hanya berlaku untuk **tiap lari uji**, bukan untuk kerja satu kali menulis aturan + memodelkan jenis (yang bisa dibantu AI). Klaim efisiensi di sini soal biaya teramortisasi di CI, bukan biaya nol total.
- AI diberi **satu berkas yang sudah dipilihkan manusia** dan memang memuat bug — kondisi terbaiknya. Angka cakupan pagar-akses (lihat HASIL.md) rendah; kedua sisi diukur pada ujung yang berbeda, jadi tabel ini soal **sifat**, bukan skor menang-kalah.
