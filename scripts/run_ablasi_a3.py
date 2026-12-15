"""Ablasi A3 di Kaggle: B4 adaptif tanpa pemeriksa angka (numcheck dan repair), semua 104 query, greedy.
Hanya --no-verifier yang berbeda dari B4 biasa. Hasil dinilai terpisah dev dan test oleh scripts/agg_ablasi_a3_a6.py.

  D = "/kaggle/input/datasets/mohammadadibalfiyan/verifikator-input"
  !python {D}/run_ablasi_a3.py --code {D} --data {D} --out /kaggle/working/ablasi
Salin hasilnya ke laptop sebagai runs\\ablasi\\pred_abl_nover.jsonl. Skrip dapat dilanjutkan.
"""
import argparse, os, subprocess, sys
from pathlib import Path
ap = argparse.ArgumentParser()
ap.add_argument("--code", required=True); ap.add_argument("--data", required=True); ap.add_argument("--out", default="/kaggle/working/ablasi")
ap.add_argument("--backend", choices=["hf", "mock"], default="hf")
a = ap.parse_args()
code, data, out = Path(a.code).resolve(), Path(a.data).resolve(), Path(a.out).resolve()
out.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if k not in ("LLM_TEMPERATURE", "LLM_SEED")}
cmd = [sys.executable, str(code / "b4.py"), "--pool", str(data / "cache_pool.jsonl"), "--out", str(out / "pred_abl_nover.jsonl"),
       "--config", "abl_nover", "--mode", "adaptive", "--backend", a.backend, "--no-verifier"]
print("$", " ".join(cmd))
sys.exit(subprocess.run(cmd, env=env, cwd=str(code)).returncode)
