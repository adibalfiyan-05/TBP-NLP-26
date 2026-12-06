# Hasil Retrieval BM25 (B1) pada Benchmark 72 Query

Tanggal: 25 Nov 2026. Benchmark: `benchmark/queries_all.csv` (72 query; 61 berbukti, 11 NOT_ENOUGH_EVIDENCE dilewati). Metrik: evidence recall@k, yaitu halaman bukti (file + halaman) ada di k hasil teratas. Split: all (dev + test digabung).

## Ablation utama (semua query)
| Konfigurasi | R@1 | R@5 | R@10 | R@20 |
|---|---|---|---|---|
| BM25 murni (tanpa filter) | 0,10 | 0,20 | 0,23 | 0,25 |
| + filter entitas dan periode | 0,30 | 0,46 | 0,57 | 0,74 |
| + perluasan query | 0,34 | 0,59 | 0,75 | 0,89 |
| + dorongan halaman laporan inti (prior 0,5) | 0,66 | 0,92 | 0,95 | 0,97 |

## Per tipe query dan sektor (konfigurasi penuh)
| Kelompok | n | R@1 | R@5 | R@10 | R@20 |
|---|---|---|---|---|---|
| semua | 61 | 0,66 | 0,92 | 0,95 | 0,97 |
| konflik | 11 | 0,64 | 1,00 | 1,00 | 1,00 |
| multi_hop | 23 | 0,78 | 1,00 | 1,00 | 1,00 |
| satu_langkah | 27 | 0,56 | 0,81 | 0,89 | 0,93 |
| perbankan | 35 | 0,63 | 0,86 | 0,91 | 0,94 |
| pertambangan | 26 | 0,69 | 1,00 | 1,00 | 1,00 |

## Catatan dan batasan (jangan diabaikan saat menulis laporan)
1. **Perluasan query dan prior dirancang setelah melihat pola benchmark**, dan diukur pada query yang sama. Angka di atas kemungkinan optimistis. Untuk laporan: pilih konfigurasi dengan `--split dev`, lalu laporkan sekali pada `--split test`.
2. **Query dalam benchmark ditulis dengan pola yang mirip** dan bukti hampir selalu di halaman laporan inti. Prior halaman inti memanfaatkan pola ini. Query yang jawabannya hanya ada di catatan atas laporan keuangan (misalnya B-005, catatan 34) lebih sulit dan perlu diperbanyak.
3. Benchmark kecil (61 berbukti): selisih kecil antar kelompok belum bermakna.
4. Pembanding nanti: embedding (B2) dan hybrid + reranker (B3) pada benchmark yang sama.
