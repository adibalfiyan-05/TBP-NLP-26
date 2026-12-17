# Log perbedaan dan adjudikasi audit label (human review)

Annotator 1 adalah penulis (pembuat label benchmark). Annotator 2 (annotator B) memeriksa seluruh 104 query tanpa melihat kunci, dalam tiga lembar: 40, 23, dan 41 query (`benchmark/audit_sheet_B_terisi.csv`, `benchmark/audit_sheet_B2.csv`, `benchmark/audit_sheet_B3_terisi.csv`). Pemeriksaan ulang penulis atas 41 query (`benchmark/audit_sheet.csv`) tercatat terpisah dan tidak dihitung sebagai audit independen.

Kesepakatan label antara annotator B dan benchmark, dihitung dengan `scripts/audit_agreement_b2.py` terhadap `benchmark/queries_all.csv` saat ini:

| Lembar | Query | Sama | Kappa Cohen |
|---|---|---|---|
| Pertama | 40 | 39 | 0,96 (0,92 sebelum adjudikasi T-013, 38 sama) |
| Kedua (B2) | 23 | 23 | 1,00 |
| Ketiga (B3) | 41 | 41 | 1,00 |
| Gabungan | 104 | 103 | tidak digabung |

## Perbedaan label

### T-013 (diadjudikasi: label benchmark diubah)

- Klaim: Laba bersih Trimegah Bangun Persada kuartal I 2022 sebesar Rp1 triliun. Tanggal acuan 2023-12-31. Split: test.
- Label awal benchmark: NOT_ENOUGH_EVIDENCE.
- Label annotator B: REFUTED, halaman 7. Nilai di dokumen: Rp1.596.250.707.792 (pemilik entitas induk), total Rp1.573.131.175.007.
- Catatan annotator B: dokumen D0529 (E29_2023-Q1, perkiraan terbit 2023-06-30, tidak melewati tanggal acuan) memuat kolom pembanding 31 Maret 2022, sehingga laba kuartal I 2022 sekitar Rp1,6 triliun, bukan Rp1 triliun.
- Keputusan: label benchmark diubah menjadi REFUTED dengan halaman 7. Perubahan tercatat di commit `739973c` pada `benchmark/queries_tambang.csv` (tampak di `git diff 6ed78e8 739973c`).
- Dasar keputusan: menurut catatan annotator B, dokumen kuartal I 2023 yang boleh dilihat pada tanggal acuan memuat angka pembanding kuartal I 2022, sehingga klaim dapat dijawab.
- Diputuskan oleh: _(isi oleh penulis)_.

### T-015 (belum diadjudikasi: label benchmark dipertahankan)

- Klaim: Laba tahun berjalan Aneka Tambang 2024 naik lebih dari 20% dibanding 2023. Tanggal acuan 2025-03-31. Split: test.
- Label benchmark: SUPPORTED.
- Label annotator B: REFUTED, halaman 15. Memakai laba yang diatribusikan ke pemilik entitas induk (Rp3.647.210 juta dibanding Rp3.077.646 juta, naik 18,51%), sesuai aturan default panduan (Aturan 3). Catatan annotator B menyebut bahwa total laba tahun berjalan (halaman 14: 3.852.218 dibanding 3.077.648 juta) naik 25,17%.
- Sebab perbedaan: klaim tidak menyebut "induk" atau "total". Benchmark mengikuti total laba tahun berjalan (SUPPORTED), annotator B mengikuti aturan default pemilik entitas induk (REFUTED).
- Status: label tidak diubah, karena T-015 adalah query test dan label test dikunci hash serta dibuka sekali. Perbedaan ini dilaporkan apa adanya. Bila label diubah menjadi REFUTED, satu query test berubah (sekitar 1,3 poin akurasi pada 78 query).
- Diputuskan oleh: _(belum ada keputusan)_.

## Perbedaan halaman (label sama)

- T-027: label sama (SUPPORTED). Benchmark mencatat halaman 7, annotator B halaman 9. Halaman 7 memuat angka dari operasi berlanjut (turun 35,81%), halaman 9 memuat laba periode berjalan (turun 74,50%). Tidak ada perubahan label.

## Kasus yang labelnya sama tetapi ditandai bergantung pada tafsir panduan

- B-002: toleransi 0,5% di panduan (selisih 0,03%) akan membuatnya SUPPORTED, tetapi dipakai aturan angka penuh harus persis dan laba bersih sama dengan laba induk, sehingga REFUTED. Annotator B dan benchmark sama-sama REFUTED.
- B-030: klaim kuartal III saja, sedangkan laporan hanya memuat sembilan bulan kumulatif dan laporan semester I tidak ada di korpus. Dengan aturan ketat "dokumen tidak ada di korpus" labelnya menjadi NOT_ENOUGH_EVIDENCE. Annotator B dan benchmark sama-sama REFUTED, karena angka kumulatif Rp43,4 triliun jelas bukan angka kuartal III saja. Annotator B menandainya "perlu keputusan".
