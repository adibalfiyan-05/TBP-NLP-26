# Rencana Teknis B0–B3 (1–7 Desember 2026)

Status: usulan v0.1, 24 Nov 2026. Definisi B4–B6 (self-corrective, agen bertool, QLoRA) menyusul setelah B0–B3 selesai. Sesuaikan dengan panduan proyek kalau definisi konfigurasinya berbeda.

## 1. Tujuan
Punya empat sistem dasar yang bisa diuji pada benchmark yang sama, dengan angka Macro-F1 dan evidence recall, sebagai titik tolak untuk ablation dan QLoRA.

## 2. Definisi konfigurasi (usulan)
| Kode | Isi | Fungsi dalam eksperimen |
|---|---|---|
| B0 | LLM saja, tanpa retrieval (closed-book) | batas bawah; diharapkan banyak jawaban "yakin tapi salah" |
| B1 | BM25 pada halaman + LLM verifier | baseline leksikal; angka dan istilah keuangan cocok untuk BM25 |
| B2 | Embedding (dense) + LLM verifier | baseline semantik |
| B3 | Hybrid BM25 + dense (RRF) + reranker + LLM verifier + filter metadata | sistem retrieval terbaik sebelum self-correction |

Semua mengeluarkan kontrak yang sama (configs/base.yaml): `verdict`, `claims`, `evidence` (doc, halaman, kutipan), `as_of`, `abstain_reason`.

## 3. Unit retrieval
**Satu halaman PDF = satu potongan (chunk).** Alasannya: bukti yang kita nilai adalah nomor halaman. Metadata tiap chunk: `doc_id`, nama file, `entity_id`, `periode`, `halaman`, `audited`, dan tanggal rilis bila ada. Halaman yang sangat panjang (lebih dari ±6.000 karakter) dipecah menjadi dua dengan metadata halaman yang sama.

Ukuran korpus: ±103 ribu halaman (±635 juta karakter), sebagian besar catatan atas laporan keuangan.

## 4. Aliran data
1. `data/processed/pages/*.jsonl` → `src/chunk.py` → `data/processed/chunks.jsonl`.
2. `src/index_bm25.py` membangun indeks BM25; `src/index_dense.py` membangun embedding dan indeks vektor (dijalankan di Kaggle GPU).
3. `src/retrieve.py` menyediakan `retrieve(klaim, entitas, as_of, k)` untuk tiap konfigurasi.
4. `src/verify.py` menyusun prompt, memanggil LLM, dan memvalidasi JSON keluaran.
5. `src/eval.py` membaca benchmark dan prediksi, menghitung metrik.
6. `runs/<tanggal>_<config>/` menyimpan prediksi, konfigurasi, dan metrik tiap percobaan.

Filter metadata (entitas dan periode ≤ as_of) hanya aktif pada B3. B1 dan B2 tanpa filter, supaya selisihnya terukur sebagai bahan ablation.

## 5. Metrik
- **Macro-F1** untuk tiga verdict.
- **Evidence recall@k**: halaman bukti di benchmark muncul di k hasil teratas (k = 5, 10).
- **Temporal accuracy**: benar pada query yang jawabannya bergantung pada as_of.
- **False confident verdict**: proporsi SUPPORTED/REFUTED yang salah, terutama pada item NOT_ENOUGH_EVIDENCE.
- Dilaporkan terpisah per tipe query (satu langkah, multi-hop, konflik, unanswerable) dan per sektor.

## 6. Jadwal kerja
| Tanggal | Pekerjaan | Butuh LLM? |
|---|---|---|
| 25–27 Nov | Gabung dan bekukan benchmark; split dev/test dengan hash; `chunk.py`; BM25; ukur evidence recall B1 | tidak |
| 28 Nov–1 Des | Pilih model; B0 dan B1 end-to-end; `eval.py` | ya |
| 2–5 Des | Embedding di Kaggle; B2; hybrid RRF dan reranker; B3 | ya |
| 6–7 Des | Evaluasi B0–B3 pada split uji; tabel hasil; analisis kesalahan (20 kasus) | ya |

Langkah 25–27 Nov tidak memerlukan GPU atau LLM, jadi bisa dimulai segera.

## 7. Keputusan yang diperlukan
1. **Model LLM.** Pilih model *terbuka* kelas 7–8B yang bisa di-QLoRA di Kaggle, dan pakai model yang sama untuk semua konfigurasi supaya perbandingan adil. Model API boleh dipakai sebagai pembanding tambahan.
2. **Model embedding.** Pilih model multibahasa (Indonesia dan Inggris) yang muat di T4/P100.
3. **Bentuk benchmark akhir.** Satu file gabungan `benchmark/queries_all.csv` dengan kolom `sektor` dan `split`.

## 8. Risiko
- **Kuota GPU Kaggle.** Embedding 103 ribu halaman memakan waktu; mulai dari subset (hanya halaman laporan inti dan catatan utama) bila perlu.
- **Data harus diunggah ke Kaggle** sebagai dataset privat (teks terkompresi). Tentukan siapa yang mengunggah.
- **Angka sulit dicari secara semantik.** Dense retrieval cenderung lemah pada angka; ini hipotesis yang diuji, bukan dugaan yang dianggap benar.
- **Benchmark kecil** (±100 query): laporkan interval kepercayaan atau variasi antar-seed, jangan hanya satu angka.
