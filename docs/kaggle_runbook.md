# Menjalankan Verifikator B0–B1 di Kaggle

## Di laptop (sekali per versi benchmark)
```
python scripts/merge_benchmark.py
python src/chunk.py
python src/bm25.py build
python src/make_retrieval_cache.py --config b0
python src/make_retrieval_cache.py --config b1
python src/make_retrieval_cache.py --config b1f
```
Hasil: `runs/cache_b0.jsonl`, `cache_b1.jsonl`, `cache_b1f.jsonl` (kecil, beberapa MB). Jalankan ulang bagian ini setiap benchmark berubah.

## Di Kaggle
1. **Dataset baru** (privat): unggah tiga file `cache_*.jsonl`, `src/verify.py`, dan `benchmark/queries_all.csv`. Beri nama misalnya `verifikator-input`.
2. **Notebook baru**, Accelerator: *GPU T4 x2* (atau P100), Internet: *On* (untuk mengunduh model; butuh akun terverifikasi nomor telepon). Tambahkan dataset tadi.
3. Sel 1:
   ```
   !pip install -q -U bitsandbytes accelerate transformers
   ```
4. Sel 2 (satu konfigurasi per sel; model yang sama untuk semuanya):
   ```
   !python /kaggle/input/verifikator-input/verify.py --cache /kaggle/input/verifikator-input/cache_b0.jsonl  --config b0  --out /kaggle/working/pred_b0.jsonl
   !python /kaggle/input/verifikator-input/verify.py --cache /kaggle/input/verifikator-input/cache_b1.jsonl  --config b1  --out /kaggle/working/pred_b1.jsonl
   !python /kaggle/input/verifikator-input/verify.py --cache /kaggle/input/verifikator-input/cache_b1f.jsonl --config b1f --out /kaggle/working/pred_b1f.jsonl
   ```
   Model bawaan: `Qwen/Qwen2.5-7B-Instruct` (4-bit). Ganti dengan `--model Qwen/Qwen2.5-3B-Instruct` atau `Qwen/Qwen2.5-1.5B-Instruct` bila memori, disk, atau waktu tidak cukup.
5. Hasil dilanjutkan otomatis bila sesi terputus: jalankan perintah yang sama, query yang sudah selesai dilewati.
6. Unduh `pred_*.jsonl` dari *Output*, simpan di `runs/` di laptop.

## Di laptop: ukur
```
python src/eval_verdict.py runs/pred_b0.jsonl --split dev
python src/eval_verdict.py runs/pred_b1.jsonl --split dev
python src/eval_verdict.py runs/pred_b1f.jsonl --split dev
```
Pilih konfigurasi dengan `--split dev`, laporkan sekali pada `--split test`.

## Catatan
- Decoding greedy (tanpa sampling), jadi hasil dapat diulang untuk model dan prompt yang sama.
- Model 7B dalam 4-bit perlu mengunduh bobot penuh (±15 GB). Jika disk Kaggle tidak cukup, pakai model lebih kecil.
- `configs/base.yaml` masih menulis generator kelas 0,5B–1,5B. Samakan dengan model yang akhirnya dipakai, dan catat alasannya di `docs/adr/`.
