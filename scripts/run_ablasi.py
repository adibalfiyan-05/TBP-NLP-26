"""Ablasi A1 dan A7 di Kaggle (greedy, B4 adaptif, semua 104 query; dev dan test dinilai terpisah).

A1: halaman penuh (full) dibanding potongan tetap 1200 karakter di sekitar bagian terbaik halaman (chunk1200).
A7: dua anggaran konteks per halaman: 3000 karakter (budget3000) dibanding halaman penuh (full, maksimum 6000 dari cache).
Hanya konteks yang berbeda; model, prompt, pemeriksa angka, dan kolam halaman sama. Konfigurasi akhir sistem tidak dipilih dari hasil ini.

Contoh di Kaggle:
  D = "/kaggle/input/datasets/mohammadadibalfiyan/verifikator-input"
  !python {D}/run_ablasi.py --code {D} --data {D} --out /kaggle/working/ablasi
Skrip dapat dilanjutkan; query yang sudah ada dilewati.  --dry-run mencetak perintah saja.
"""
import argparse, os, subprocess, sys
from pathlib import Path

VARIAN = {"full": 0, "chunk1200": 1200, "budget3000": 3000}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="/kaggle/working/ablasi")
    ap.add_argument("--varian", nargs="+", default=list(VARIAN), choices=list(VARIAN))
    ap.add_argument("--backend", choices=["hf", "mock"], default="hf")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    code, data, out = Path(a.code).resolve(), Path(a.data).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    pool = data / "cache_pool.jsonl"
    if not pool.exists():
        sys.exit(f"tidak ada {pool}")
    env = {k: v for k, v in os.environ.items() if k not in ("LLM_TEMPERATURE", "LLM_SEED")}
    for v in a.varian:
        cmd = [sys.executable, str(code / "b4.py"), "--pool", str(pool), "--out", str(out / f"pred_abl_{v}.jsonl"), "--config", f"abl_{v}",
               "--mode", "adaptive", "--backend", a.backend, "--ctx-chars", str(VARIAN[v])]
        print("\n$", " ".join(cmd))
        if not a.dry_run:
            r = subprocess.run(cmd, env=env, cwd=str(code))
            if r.returncode != 0:
                sys.exit(f"gagal: {v}; jalankan ulang perintah yang sama untuk melanjutkan")
    print("\nselesai. Salin", out, "ke laptop (runs\\ablasi\\), lalu jalankan scripts\\agg_ablasi.py")


if __name__ == "__main__":
    main()
