# Ablasi A3 sampai A6

Greedy, satu run per varian, dinilai terpisah untuk dev (26 query) dan test (78 query). Selisih di dev di bawah sekitar 0,05 tidak dapat dibedakan dari noise. Berkas dihasilkan sebelum pembukaan test final (runs/test); hasil ini tidak dipakai memilih konfigurasi akhir.

| ablasi | varian | deskripsi | split | n_query | macroF1 | akurasi | jawaban_yakin_salah | berkas |
|---|---|---|---|---|---|---|---|---|
| A3 | B4 tanpa pemeriksa | tanpa numcheck/cek mata uang | dev | 26 | 0.660 | 0.615 | 0.476 | runs/ablasi/pred_abl_nover.jsonl |
| A3 | B4 tanpa pemeriksa | tanpa numcheck/cek mata uang | test | 78 | 0.653 | 0.628 | 0.450 | runs/ablasi/pred_abl_nover.jsonl |
| A3 | B4 lengkap | dengan pemeriksa angka (acuan A3 dan A6) | dev | 26 | 0.900 | 0.885 | 0.150 | runs/pred_b4_adaptive.jsonl |
| A3 | B4 lengkap | dengan pemeriksa angka (acuan A3 dan A6) | test | 78 | 0.720 | 0.692 | 0.379 | runs/pred_b4_adaptive.jsonl |
| A4 | B4 tanpa adapter | model dasar (B4 final) | test | 78 | 0.720 | 0.692 | 0.379 | runs/test/pred_b4_test.jsonl |
| A4 | B5 dengan adapter | QLoRA adapter-b5-v2 (B5 final) | test | 78 | 0.722 | 0.718 | 0.339 | runs/test/pred_b5_test.jsonl |
| A5 | B6 tanpa alat | agen tanpa baca_baris/bandingkan/cek_rilis | dev | 26 | 0.900 | 0.885 | 0.150 | runs/pred_b6_notool.jsonl |
| A5 | B6 tanpa alat | agen tanpa baca_baris/bandingkan/cek_rilis | test | 78 | 0.720 | 0.692 | 0.379 | runs/pred_b6_notool.jsonl |
| A5 | B6 dengan alat | agen lengkap (planner aturan) | dev | 26 | 0.933 | 0.923 | 0.100 | runs/pred_b6_rule2.jsonl |
| A5 | B6 dengan alat | agen lengkap (planner aturan) | test | 78 | 0.867 | 0.859 | 0.155 | runs/pred_b6_rule2.jsonl |
| A6 | B4 retrieval tetap | tanpa retry dan repair | dev | 26 | 0.853 | 0.846 | 0.158 | runs/pred_b4_fixed.jsonl |
| A6 | B4 retrieval tetap | tanpa retry dan repair | test | 78 | 0.688 | 0.667 | 0.393 | runs/pred_b4_fixed.jsonl |
| A6 | B4 adaptif | retry bila kecukupan < 0,6 dan repair angka | dev | 26 | 0.900 | 0.885 | 0.150 | runs/pred_b4_adaptive.jsonl |
| A6 | B4 adaptif | retry bila kecukupan < 0,6 dan repair angka | test | 78 | 0.720 | 0.692 | 0.379 | runs/pred_b4_adaptive.jsonl |
