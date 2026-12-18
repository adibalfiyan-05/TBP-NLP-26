# Akurasi per tipe query (irisan A6 dan varian lain)

Tipe query dibaca dari kolom `tipe` di benchmark/queries_all.csv. Tiap sel hanya berisi beberapa query; selisih satu query bisa menggeser akurasi belasan poin, jadi baca sebagai gambaran, bukan bukti selisih.

| ablasi | varian | split | tipe | n_query | akurasi |
|---|---|---|---|---|---|
| A3 | B4 tanpa pemeriksa | dev | konflik | 6 | 0.167 |
| A3 | B4 tanpa pemeriksa | dev | multi_hop | 5 | 0.800 |
| A3 | B4 tanpa pemeriksa | dev | satu_langkah | 9 | 0.667 |
| A3 | B4 tanpa pemeriksa | dev | unanswerable | 6 | 0.833 |
| A3 | B4 tanpa pemeriksa | test | konflik | 6 | 0.167 |
| A3 | B4 tanpa pemeriksa | test | multi_hop | 20 | 0.550 |
| A3 | B4 tanpa pemeriksa | test | satu_langkah | 35 | 0.600 |
| A3 | B4 tanpa pemeriksa | test | unanswerable | 17 | 0.941 |
| A3 | B4 lengkap | dev | konflik | 6 | 0.667 |
| A3 | B4 lengkap | dev | multi_hop | 5 | 0.800 |
| A3 | B4 lengkap | dev | satu_langkah | 9 | 1.000 |
| A3 | B4 lengkap | dev | unanswerable | 6 | 1.000 |
| A3 | B4 lengkap | test | konflik | 6 | 0.833 |
| A3 | B4 lengkap | test | multi_hop | 20 | 0.550 |
| A3 | B4 lengkap | test | satu_langkah | 35 | 0.600 |
| A3 | B4 lengkap | test | unanswerable | 17 | 1.000 |
| A4 | B4 tanpa adapter | test | konflik | 6 | 0.833 |
| A4 | B4 tanpa adapter | test | multi_hop | 20 | 0.550 |
| A4 | B4 tanpa adapter | test | satu_langkah | 35 | 0.600 |
| A4 | B4 tanpa adapter | test | unanswerable | 17 | 1.000 |
| A4 | B5 dengan adapter | test | konflik | 6 | 0.000 |
| A4 | B5 dengan adapter | test | multi_hop | 20 | 0.850 |
| A4 | B5 dengan adapter | test | satu_langkah | 35 | 0.657 |
| A4 | B5 dengan adapter | test | unanswerable | 17 | 0.941 |
| A5 | B6 tanpa alat | dev | konflik | 6 | 0.667 |
| A5 | B6 tanpa alat | dev | multi_hop | 5 | 0.800 |
| A5 | B6 tanpa alat | dev | satu_langkah | 9 | 1.000 |
| A5 | B6 tanpa alat | dev | unanswerable | 6 | 1.000 |
| A5 | B6 tanpa alat | test | konflik | 6 | 0.833 |
| A5 | B6 tanpa alat | test | multi_hop | 20 | 0.550 |
| A5 | B6 tanpa alat | test | satu_langkah | 35 | 0.600 |
| A5 | B6 tanpa alat | test | unanswerable | 17 | 1.000 |
| A5 | B6 dengan alat | dev | konflik | 6 | 1.000 |
| A5 | B6 dengan alat | dev | multi_hop | 5 | 0.600 |
| A5 | B6 dengan alat | dev | satu_langkah | 9 | 1.000 |
| A5 | B6 dengan alat | dev | unanswerable | 6 | 1.000 |
| A5 | B6 dengan alat | test | konflik | 6 | 0.833 |
| A5 | B6 dengan alat | test | multi_hop | 20 | 0.850 |
| A5 | B6 dengan alat | test | satu_langkah | 35 | 0.800 |
| A5 | B6 dengan alat | test | unanswerable | 17 | 1.000 |
| A6 | B4 retrieval tetap | dev | konflik | 6 | 0.833 |
| A6 | B4 retrieval tetap | dev | multi_hop | 5 | 0.800 |
| A6 | B4 retrieval tetap | dev | satu_langkah | 9 | 0.778 |
| A6 | B4 retrieval tetap | dev | unanswerable | 6 | 1.000 |
| A6 | B4 retrieval tetap | test | konflik | 6 | 0.667 |
| A6 | B4 retrieval tetap | test | multi_hop | 20 | 0.500 |
| A6 | B4 retrieval tetap | test | satu_langkah | 35 | 0.600 |
| A6 | B4 retrieval tetap | test | unanswerable | 17 | 1.000 |
| A6 | B4 adaptif | dev | konflik | 6 | 0.667 |
| A6 | B4 adaptif | dev | multi_hop | 5 | 0.800 |
| A6 | B4 adaptif | dev | satu_langkah | 9 | 1.000 |
| A6 | B4 adaptif | dev | unanswerable | 6 | 1.000 |
| A6 | B4 adaptif | test | konflik | 6 | 0.833 |
| A6 | B4 adaptif | test | multi_hop | 20 | 0.550 |
| A6 | B4 adaptif | test | satu_langkah | 35 | 0.600 |
| A6 | B4 adaptif | test | unanswerable | 17 | 1.000 |
