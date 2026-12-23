# Syarat lulus uji kelayakan

Ditulis 23 Desember 2026, sebelum penguji dibangun atau dijalankan. Jangan diubah sesudah hasil keluar; koreksi ditulis di `HASIL.md`.

## Pertanyaan
Bisakah celah "A mengakses data B" ditemukan dengan aturan akses tertulis dan pengujian semua kombinasi oleh kode biasa, tanpa AI saat pengujian berjalan?

## Target
Vikunja v2.1.0 (rentan) dan v2.3.0 (sudah diperbaiki), hanya di 127.0.0.1, dengan data palsu.

## Celah yang harus tertangkap di v2.1.0
| Kode | Celah | Catatan resmi |
|---|---|---|
| K1 | Membaca komentar orang lain lewat tugas sendiri | GHSA-mr3j-p26x-72x4 |
| K2 | Membaca lampiran orang lain lewat tugas sendiri | GHSA-jfmm-mjcp-8wq2 |
| K3 | Menghapus lampiran orang lain lewat tugas sendiri | GHSA-jfmm-mjcp-8wq2 |
| K4 | Menghapus tautan berbagi proyek orang lain | GHSA-f95f-77jx-fcjc |
| K5 | Membaca label orang lain yang terpasang di tugas | GHSA-hj5c-mhh2-g7jq |

**Diperkirakan lolos:** kebocoran lewat relasi tugas (GHSA-8cmm-j6c4-rr8v), karena butuh proyek yang dibagikan sebagian.

## Lulus bila semuanya terpenuhi
1. Minimal 4 dari 5 celah tertangkap di v2.1.0.
2. Celah yang tertangkap itu tidak berbunyi lagi di v2.3.0.
3. Setiap alarm lain diperiksa satu per satu. Alarm palsu di hasil akhir: 0. Jumlah alarm palsu sebelum aturan dibetulkan tetap dilaporkan.
4. Uji kontrol: pemilik tetap bisa mengakses datanya sendiri. Kombinasi tanpa kontrol yang berhasil dihitung "tidak teruji", bukan "aman".

v2.3.0 punya celah lain yang baru diperbaiki di versi berikutnya. Alarm di sana belum tentu palsu, dan harus dicocokkan dengan catatan resmi.

## Kelemahan yang sudah diketahui
Catatan celah sudah dibaca sebelum penguji dibuat, jadi ini uji kelayakan, bukan uji buta. Karena itu kode penguji tidak boleh menyebut endpoint tertentu; yang khusus aplikasi hanya boleh ada di berkas aturan. Uji buta dilakukan nanti di aplikasi lain.
