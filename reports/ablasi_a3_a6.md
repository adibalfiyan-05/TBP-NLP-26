# Ablasi A3 sampai A6

Greedy, satu run per varian, dinilai terpisah untuk dev (26 query) dan test (78 query). Selisih di dev di bawah sekitar 0,05 tidak dapat dibedakan dari noise. A3, A5, dan A6 berasal dari run eksplorasi 30 Nov sampai 1 Des (104 query, dinilai per split di sini); A4 memakai run test final (runs/test) dan hanya punya test. Menurut penulis, angka test dari run eksplorasi tidak dilihat saat memilih konfigurasi, dan tidak ada hasil di sini yang dipakai memilih konfigurasi akhir. B6 tanpa alat kembali ke jawaban B4 (metrik identik dengan B4 adaptif), jadi A5 mengukur sumbangan alat terhadap B4.

| ablasi | varian | deskripsi | split | n_query | macroF1 | akurasi | jawaban_yakin_salah | false_refusal | klaim_tanpa_dukungan | berkas |
|---|---|---|---|---|---|---|---|---|---|---|
| A3 | B4 tanpa pemeriksa | tanpa numcheck/cek mata uang | dev | 26 | 0.660 | 0.615 | 0.476 | 0.000 | 0.167 | runs/ablasi/pred_abl_nover.jsonl |
| A3 | B4 tanpa pemeriksa | tanpa numcheck/cek mata uang | test | 78 | 0.653 | 0.628 | 0.450 | 0.033 | 0.111 | runs/ablasi/pred_abl_nover.jsonl |
| A3 | B4 lengkap | dengan pemeriksa angka (acuan A3 dan A6) | dev | 26 | 0.900 | 0.885 | 0.150 | 0.000 | 0.000 | runs/pred_b4_adaptive.jsonl |
| A3 | B4 lengkap | dengan pemeriksa angka (acuan A3 dan A6) | test | 78 | 0.720 | 0.692 | 0.379 | 0.033 | 0.000 | runs/pred_b4_adaptive.jsonl |
| A4 | B4 tanpa adapter | model dasar (B4 final) | test | 78 | 0.720 | 0.692 | 0.379 | 0.033 | 0.000 | runs/test/pred_b4_test.jsonl |
| A4 | B5 dengan adapter | QLoRA adapter-b5-v2 (B5 final) | test | 78 | 0.722 | 0.718 | 0.339 | 0.033 | 0.056 | runs/test/pred_b5_test.jsonl |
| A5 | B6 tanpa alat | agen tanpa baca_baris/bandingkan/cek_rilis | dev | 26 | 0.900 | 0.885 | 0.150 | 0.000 | 0.000 | runs/pred_b6_notool.jsonl |
| A5 | B6 tanpa alat | agen tanpa baca_baris/bandingkan/cek_rilis | test | 78 | 0.720 | 0.692 | 0.379 | 0.033 | 0.000 | runs/pred_b6_notool.jsonl |
| A5 | B6 dengan alat | agen lengkap (planner aturan) | dev | 26 | 0.933 | 0.923 | 0.100 | 0.000 | 0.000 | runs/pred_b6_rule2.jsonl |
| A5 | B6 dengan alat | agen lengkap (planner aturan) | test | 78 | 0.867 | 0.859 | 0.155 | 0.033 | 0.000 | runs/pred_b6_rule2.jsonl |
| A6 | B4 retrieval tetap | tanpa retry dan repair | dev | 26 | 0.853 | 0.846 | 0.158 | 0.050 | 0.000 | runs/pred_b4_fixed.jsonl |
| A6 | B4 retrieval tetap | tanpa retry dan repair | test | 78 | 0.688 | 0.667 | 0.393 | 0.067 | 0.000 | runs/pred_b4_fixed.jsonl |
| A6 | B4 adaptif | retry bila kecukupan < 0,6 dan repair angka | dev | 26 | 0.900 | 0.885 | 0.150 | 0.000 | 0.000 | runs/pred_b4_adaptive.jsonl |
| A6 | B4 adaptif | retry bila kecukupan < 0,6 dan repair angka | test | 78 | 0.720 | 0.692 | 0.379 | 0.033 | 0.000 | runs/pred_b4_adaptive.jsonl |

false_refusal = porsi klaim berlabel SUPPORTED/REFUTED yang dijawab NOT_ENOUGH_EVIDENCE (menolak padahal ada bukti). klaim_tanpa_dukungan = porsi klaim berlabel NOT_ENOUGH_EVIDENCE yang dijawab SUPPORTED/REFUTED (yakin tanpa bukti). Keduanya dihitung dari label benchmark terhadap verdict; bukan audit manual atas setiap kutipan.
