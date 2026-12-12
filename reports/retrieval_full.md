# Ablasi A2: kualitas retrieval

Split: dev. Hanya query berbukti (20 query; NOT_ENOUGH_EVIDENCE dilewati). Urutan halaman mengikuti urutan konteks di cache.

| konfigurasi | split | n_query | rata_halaman | R@1 | R@5 | R@10 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|---|---|---|
| B1 | dev | 20 | 3.0 | 0.050 | 0.100 | 0.100 | 0.075 | 0.067 |
| B2 | dev | 20 | 3.0 | 0.400 | 0.600 | 0.600 | 0.520 | 0.492 |
| B3 | dev | 20 | 3.0 | 0.350 | 0.550 | 0.550 | 0.470 | 0.442 |
| kolam40 | dev | 20 | 40.0 | 0.550 | 1.000 | 1.000 | 0.779 | 0.706 |

Catatan: cache B1, B2, B3 hanya menyimpan sekitar 3 halaman per query (yang masuk ke prompt), jadi R@5 dan R@10-nya sama dengan R@3 dan bukan recall pada daftar peringkat penuh. Peringkat penuh hanya tersedia di kolam40 (BM25 terfilter).

## Per tipe dan sektor

| konfigurasi | kelompok | n | R@1 | R@5 | R@10 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|---|---|
| B1 | konflik | 6 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| B1 | multi_hop | 5 | 0.200 | 0.200 | 0.200 | 0.200 | 0.200 |
| B1 | perbankan | 13 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| B1 | pertambangan | 7 | 0.143 | 0.286 | 0.286 | 0.214 | 0.190 |
| B1 | satu_langkah | 9 | 0.000 | 0.111 | 0.111 | 0.056 | 0.037 |
| B2 | konflik | 6 | 0.667 | 0.833 | 0.833 | 0.772 | 0.750 |
| B2 | multi_hop | 5 | 0.400 | 0.600 | 0.600 | 0.500 | 0.467 |
| B2 | perbankan | 13 | 0.385 | 0.538 | 0.538 | 0.472 | 0.449 |
| B2 | pertambangan | 7 | 0.429 | 0.714 | 0.714 | 0.609 | 0.571 |
| B2 | satu_langkah | 9 | 0.222 | 0.444 | 0.444 | 0.362 | 0.333 |
| B3 | konflik | 6 | 0.833 | 1.000 | 1.000 | 0.938 | 0.917 |
| B3 | multi_hop | 5 | 0.000 | 0.400 | 0.400 | 0.226 | 0.167 |
| B3 | perbankan | 13 | 0.385 | 0.538 | 0.538 | 0.472 | 0.449 |
| B3 | pertambangan | 7 | 0.286 | 0.571 | 0.571 | 0.466 | 0.429 |
| B3 | satu_langkah | 9 | 0.222 | 0.333 | 0.333 | 0.292 | 0.278 |
| kolam40 | konflik | 6 | 0.500 | 1.000 | 1.000 | 0.720 | 0.631 |
| kolam40 | multi_hop | 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| kolam40 | perbankan | 13 | 0.538 | 1.000 | 1.000 | 0.755 | 0.676 |
| kolam40 | pertambangan | 7 | 0.571 | 1.000 | 1.000 | 0.823 | 0.762 |
| kolam40 | satu_langkah | 9 | 0.333 | 1.000 | 1.000 | 0.696 | 0.593 |
