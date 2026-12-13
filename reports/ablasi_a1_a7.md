# Ablasi A1 dan A7: bentuk dan anggaran konteks

B4 adaptif, greedy, kolam halaman dan model sama; hanya konteks per halaman yang berbeda. Dev (26 query) kecil: selisih di bawah sekitar 0,05 tidak dapat dibedakan dari noise. Konfigurasi akhir tidak dipilih dari hasil ini.

| ablasi | varian | konteks | split | n_query | macroF1 | akurasi | jawaban_yakin_salah | verdict_berbeda_dari_full |
|---|---|---|---|---|---|---|---|---|
| A1 dan A7 | full | halaman penuh (maks 6000 karakter) | dev | 26 | 0.900 | 0.885 | 0.150 |  |
| A1 dan A7 | full | halaman penuh (maks 6000 karakter) | test | 78 | 0.720 | 0.692 | 0.379 |  |
| A1 | chunk1200 | potongan tetap 1200 karakter | dev | 26 | 0.785 | 0.769 | 0.263 | 7 |
| A1 | chunk1200 | potongan tetap 1200 karakter | test | 78 | 0.684 | 0.654 | 0.421 | 19 |
| A7 | budget3000 | anggaran 3000 karakter per halaman | dev | 26 | 0.731 | 0.692 | 0.400 | 5 |
| A7 | budget3000 | anggaran 3000 karakter per halaman | test | 78 | 0.679 | 0.654 | 0.411 | 10 |
