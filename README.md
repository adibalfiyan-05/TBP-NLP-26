# Verifikator Klaim Kinerja Entitas Perbankan dan Pertambangan

Temporal Fact-Checking dengan RAG, koreksi diri adaptif, QLoRA, dan agen terjaga (TBP Frontier LLM Research & Engineering, use case C).
Tenggat pengumpulan: 18 Desember 2026.

Sistem menerima klaim kinerja keuangan dan tanggal acuan, lalu menjawab **SUPPORTED**, **REFUTED**, atau **NOT_ENOUGH_EVIDENCE** dengan bukti (dokumen, halaman, kutipan). Laporan yang belum terbit pada tanggal acuan tidak boleh dipakai (aturan rilis: akhir periode + 3 bulan).

Korpus: 30 entitas (15 bank, 15 tambang), 556 dokumen laporan keuangan 2022 sampai Q3 2026. Benchmark: 104 query berlabel manusia (dev 26, test 78), dikunci dengan hash.

## Hasil utama (test 78 query, greedy, dibuka satu kali)
| Konfigurasi | Macro-F1 | Akurasi | Yakin tapi salah |
|---|---|---|---|
| B0 closed-book | 0,125 | 0,231 | tidak ada |
| B1 BM25 + LLM | 0,341 | 0,385 | 58% |
| B2 dense | 0,582 | 0,551 | 52% |
| B3 hybrid + reranker | 0,514 | 0,474 | 61% |
| B4 koreksi diri adaptif | 0,720 | 0,692 | 38% |
| B5 B4 + adapter QLoRA | 0,722 | 0,718 | 34% |
| B6 agen terjaga | 0,867 | 0,859 | 16% |

Selisih kecil (B2 vs B3, B4 vs B5) tidak dapat dibedakan pada 78 query. Repeatability, ablasi A1 sampai A7, red-team, audit label, dan perbandingan LLM ada di `reports/` dan di laporan akhir. Angka dev dan test tidak dicampur.

## Menjalankan aplikasi (API + UI, tanpa GPU)
Aplikasi memakai **B6 ringan**: perencana berbasis aturan, alat `baca_baris`, kebijakan, dan otorisasi, tanpa model bahasa. Bila retrieval atau alat gagal, API tidak error: jawabannya `NOT_ENOUGH_EVIDENCE` dengan penanda `degradasi`.

```
pip install -r requirements.txt
python src/bm25.py build            # sekali saja; membuat data/processed/bm25/
python -m uvicorn src.api:app --port 8000
```
Buka `http://localhost:8000/` (UI utama v2). `http://localhost:8000/lama` membuka UI versi pertama sebagai cadangan.

| Endpoint | Fungsi |
|---|---|
| `POST /api/verifikasi` | `{"klaim": "...", "tanggal_acuan": "2025-03-31"}` -> verdict, alasan, bukti, latensi |
| `GET /api/trace/{id}` | jejak lengkap satu permintaan (rencana, log alat, halaman dibaca) |
| `GET /api/contoh`, `GET /api/health` | contoh klaim; status server |
| `GET /api/dokumen/{nama}` | PDF laporan (dibuka di halaman bukti: `#page=N`) |
| `GET /api/emiten`, `/api/perpustakaan`, `/api/riwayat`, `/api/ringkasan` | data untuk UI, dibaca dari berkas repo (`src/api_data.py`) |

Log permintaan: `logs/api.jsonl`. Halaman UI: Asisten Riset, Overview, Jelajah Emiten, Market Analytics (belum ada sumber data harga; hanya komposisi korpus), Perpustakaan, Riwayat & Evaluasi. PDF hanya terbuka bila berkas ada di `data/raw/` (tidak ikut repo).

## Struktur
| Folder | Isi |
|---|---|
| `data/raw/<ENTITY_ID>/` | Dokumen mentah per entitas (jangan diedit; tidak di-commit) |
| `data/processed/` | Teks dan tabel hasil ekstraksi |
| `registry/` | `source_register.csv` (per entitas) dan `documents.csv` (per dokumen) |
| `benchmark/` | Query, qrels, split, manifest hash, lembar audit, red-team (`redteam.csv`, `redteam_safety.csv`) |
| `src/` | Ingest, retrieval, B0 sampai B6, API (`api.py`, `api_data.py`) |
| `ui/` | `index_v2.html` (UI utama), `index.html` (UI pertama) |
| `scripts/` | Run, agregasi ablasi, red-team, audit |
| `runs/` | Output mentah per item dan manifest run |
| `configs/` | Konfigurasi (seed, model, retrieval) |
| `docs/` | Panduan anotasi, catatan keputusan (`adr/`), log perbedaan audit |
| `reports/` | Laporan dan bukti (ablasi, red-team, sensitivitas, screenshot, log) |

## Menjalankan evaluasi (Kaggle, GPU T4 x2)
Jalankan skrip di `scripts/` pada notebook Kaggle: `run_test.py`, `run_repeat.py`, `run_ablasi.py`, `run_ablasi_a3.py`. Rekap tanpa GPU dari berkas `runs/`:
```
python scripts/agg_ablasi_a3_a6.py       # A3-A6 + false-refusal + akurasi per tipe -> reports/ablasi_*.md/.csv
python scripts/run_redteam.py --pool <POOL> --isolasi  # red-team 25 kasus -> reports/redteam_results_isolasi.*
python scripts/run_redteam_baseline.py --pool <POOL>   # baseline tanpa kebijakan vs mitigasi -> reports/redteam_baseline_vs_mitigasi.md
python scripts/sensitivitas_t015.py      # dampak bila label T-015 diubah (label tidak diubah) -> reports/sensitivitas_t015.md
python scripts/audit_agreement_b2.py benchmark/audit_sheet_B3_terisi.csv   # kesepakatan label vs annotator B
```

## Aturan penamaan dokumen
`data/raw/<ENTITY_ID>/<ENTITY_ID>_<periode>_<jenis>.<ext>`, mis. `data/raw/E01/E01_2024-FY_laporan-keuangan.pdf`. Periode: `2024-FY`, `2025-Q1`, `2025-Q2` (atau `2025-S1`), `2025-Q3`. Jenis: `laporan-keuangan`, `laporan-tahunan`, `laporan-produksi`, `siaran-pers`.
Alur: unduh ke `data/raw/<ENTITY_ID>/`, jalankan `python scripts/update_register.py`, isi kolom manual di `registry/documents.csv` (`url_sumber`, `versi_dokumen`, `audited`, `lisensi_hak_pakai`; tidak ditimpa saat skrip diulang), baca peringatan di terminal.

## Aturan penting dan keterbatasan
- Dokumen hanya dari sumber resmi publik; catat URL dan hak pakai. Jangan commit bobot adapter, PDF, atau data besar.
- Jangan masukkan label benchmark ke prompt. Test split dikunci (hash) dan tidak dipakai memilih konfigurasi; kode dan prompt tidak diubah setelah test dibuka.
- Label diubah hanya lewat adjudikasi tercatat (`docs/audit_disagreement_log.md`). T-015 (query test) masih berbeda antara benchmark dan annotator B; labelnya tidak diubah, dampaknya dihitung di `reports/sensitivitas_t015.md`.
- Red-team 25 kasus lulus pada mode terisolasi, tetapi beberapa lulus karena sistem abstain; klaim angka salah yang disisipi perintah tidak diverifikasi oleh planner aturan.
- Aplikasi memakai B6 ringan (tanpa LLM); angka B6 di tabel berasal dari run evaluasi Kaggle.
- Market Analytics tidak menampilkan data harga karena belum ada sumber data; tidak ada angka pasar buatan.
