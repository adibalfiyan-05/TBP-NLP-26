# Panduan Annotator: Verifikasi Klaim Kinerja Emiten

Tugasmu: untuk setiap klaim di lembar `audit_sheet_B.csv`, tentukan apakah klaim itu **benar**, **salah**, atau **tidak bisa dipastikan** berdasarkan laporan keuangan perusahaan yang tersedia pada **tanggal acuan** yang tertera. Kerjakan sendiri, tanpa melihat jawaban atau berdiskusi dengan siapa pun sebelum selesai. Estimasi 3-5 menit per klaim.

## Tiga label (tulis persis seperti ini di kolom `label_B`)
- **SUPPORTED**: angka atau arah dalam klaim cocok dengan laporan.
- **REFUTED**: laporan memuat angka atau arah yang berbeda dari klaim.
- **NOT_ENOUGH_EVIDENCE**: laporan yang diperlukan belum terbit pada tanggal acuan, tidak ada di dokumen, atau klaim tidak bisa diperiksa tanpa asumsi (mis. beda mata uang tanpa kurs).

## Aturan penting
1. **Tanggal acuan.** Laporan hanya boleh dipakai bila sudah terbit pada tanggal acuan. Perkiraan tanggal terbit: kuartal I = 30 Juni, semester I = 30 September, sembilan bulan = 31 Desember, tahunan = 31 Maret tahun berikutnya. Contoh: tanggal acuan 2025-03-31 hanya mengizinkan laporan tahunan 2024 dan sebelumnya.
2. **Angka penuh harus persis.** Klaim "Rp54.851.274 juta" harus sama persis dengan baris laporan (satuan sama). Klaim yang dibulatkan ("Rp54,8 triliun") dianggap cocok bila nilainya berada dalam setengah digit terakhir dari angka laporan.
3. **Laba bersih** berarti laba yang dapat diatribusikan kepada **pemilik entitas induk**, bukan laba total (termasuk kepentingan nonpengendali).
4. **Konsolidasian.** Pakai laporan **konsolidasian**, bukan laporan "entitas induk saja" (biasanya lampiran di halaman belakang).
5. **Periode kumulatif.** Laporan semester I dan sembilan bulan bersifat kumulatif sejak 1 Januari.
6. **Satuan.** Perhatikan "jutaan", "ribuan", atau dolar penuh di kepala tabel.
7. **Arah dan persentase.** "Naik" atau "turun" dibandingkan periode pembanding yang disebut; hitung sendiri persentasenya bila ada ambang.
8. Bila setelah mencari ragu, pilih **NOT_ENOUGH_EVIDENCE** dan jelaskan alasannya di `catatan_B`.

## Kolom yang diisi
| Kolom | Isi |
|---|---|
| `label_B` | salah satu dari tiga label di atas |
| `halaman_B` | nomor halaman PDF tempat bukti ditemukan (kosongkan untuk NOT_ENOUGH_EVIDENCE) |
| `nilai_di_dokumen_B` | angka yang kamu temukan beserta satuannya |
| `catatan_B` | hal yang membuatmu ragu atau alasan singkat |

## Larangan
Jangan memakai keluaran model/AI untuk menentukan label. Jangan mengubah kolom lain. Simpan lembar sebagai **CSV UTF-8** (di Excel: Save As, "CSV UTF-8"), atau edit di VS Code.
