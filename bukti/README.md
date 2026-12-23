# bukti/ — ground truth & artefak pembanding

Berkas di sini **membuktikan secara independen** klaim di [../HASIL.md](../HASIL.md) dan
[../PEMBANDING-AI.md](../PEMBANDING-AI.md). Semua dijalankan lokal (127.0.0.1), data palsu.

## Probe ground truth (permintaan mentah, tanpa pagar.py)
Dipakai untuk mengecek apakah hasil pagar-akses cocok dengan kenyataan — bukan menebak dari kode.

| Berkas | Membuktikan |
|---|---|
| `memos_gt.py` | memos 26.11.3: A tak bisa baca/ubah/hapus memo privat B (403), anon 401, daftar A tak bocor — true negative. |
| `gitea_gt.py` | Gitea 1.18.0 tukar-pemilik: A (non-admin) → 12 endpoint repo privat B semua 404; search tak bocor. |
| `gitea_cmt.py` | Gitea 1.18.0 CWE-639: A hapus (204, komentar lenyap) & sunting (200) komentar privat B lewat id global — bug nyata yang ditangkap pagar-akses sebagai BERUBAH. |

(Ground truth Vikunja ada di `../target/buktikan.py`.)

## Artefak pembanding AI
| Berkas | Isi |
|---|---|
| `ai_review.py` | Skrip peninjau LLM (prompt netral, 2 lari, suhu 0,1). Kunci dibaca dari `HOLVER_API_KEY` di lingkungan. |
| `ai-gitea-run1.json`, `ai-gitea-run2.json` | Keluaran mentah AI pada berkas **rentan** (Gitea 1.18.0) — dua lari identik. |
| `ai-gitea-fixed-run1.json`, `ai-gitea-fixed-run2.json` | Keluaran mentah AI pada berkas **tambalan** (1.22.0) — tak stabil (5 lalu 1 temuan). |

Berkas Go yang ditinjau AI adalah **kode sumber milik Gitea** (berlisensi MIT sendiri) dan **tidak**
disertakan di repo ini; unduh dari repo resmi Gitea bila ingin mereproduksi:
`routers/api/v1/repo/issue_comment.go` pada tag `v1.18.0` dan `v1.22.0`.
