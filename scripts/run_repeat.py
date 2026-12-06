"""Run berulang di Kaggle: tiap konfigurasi dijalankan N kali (seed berbeda) pada subset test.

Decoding berulang memakai sampling (LLM_TEMPERATURE>0) agar run benar-benar independen; seed diatur lewat LLM_SEED.
Greedy (T=0) selalu menghasilkan keluaran yang sama, jadi tidak bisa dipakai untuk mengukur variasi.
Skrip dapat dilanjutkan: keluaran yang sudah ada dilewati (verify.py/b4.py/b6.py melanjutkan query_id yang belum selesai).

Contoh di Kaggle:
  !python /kaggle/input/verifikator-input/run_repeat.py --code /kaggle/input/verifikator-input \
      --data /kaggle/input/verifikator-input --ids /kaggle/input/verifikator-input/subset_test30.txt \
      --adapter /kaggle/input/<dataset-adapter>/adapter_b5_v2 --out /kaggle/working/repeat --configs b4 b6 b5 b2 b3 b1 b0

Uji tanpa GPU:  tambahkan --backend mock  (b0-b5 memakai mock; hasil tidak bermakna)
Lihat perintah tanpa menjalankan:  --dry-run
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

# nama cache -> perintah. SESUAIKAN bila dulu kamu menjalankan konfigurasi ini dengan opsi lain
# (cek runs/pred_*.meta.json: field prompt, shots, adapter).
VERIFY = {  # config: (file cache, opsi verify.py)
    "b0": ("cache_b0.jsonl", ["--prompt", "zero"]),
    "b1": ("cache_b1.jsonl", ["--prompt", "v1", "--shots", "4"]),
    "b2": ("cache_b2.jsonl", ["--prompt", "v2"]),
    "b3": ("cache_b3.jsonl", ["--prompt", "v2"]),
}
POOL = "cache_pool.jsonl"


def saring(src, dst, keep):
    n = 0
    with open(dst, "w", encoding="utf-8") as f:
        for line in open(src, encoding="utf-8"):
            if json.loads(line)["query_id"] in keep:
                f.write(line if line.endswith("\n") else line + "\n")
                n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", required=True, help="folder berisi verify.py, b4.py, b6.py (+ modul pendukungnya)")
    ap.add_argument("--data", required=True, help="folder berisi cache_b0..b3.jsonl dan cache_pool.jsonl")
    ap.add_argument("--ids", required=True, help="benchmark/subset_test30.txt")
    ap.add_argument("--out", default="/kaggle/working/repeat")
    ap.add_argument("--adapter", default=None, help="folder adapter B5 (wajib bila b5 dijalankan)")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--temp", type=float, default=0.3)
    ap.add_argument("--configs", nargs="+", default=["b4", "b6", "b5", "b2", "b3", "b1", "b0"])
    ap.add_argument("--backend", choices=["hf", "mock"], default="hf")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    code, data, out = Path(a.code).resolve(), Path(a.data).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    keep = set(Path(a.ids).resolve().read_text(encoding="utf-8").split())
    print(f"subset: {len(keep)} query; konfigurasi {a.configs}; seed {a.seeds}; T={a.temp}")
    sub = {}
    for name in {POOL, *(v[0] for v in VERIFY.values())}:
        if (data / name).exists():
            sub[name] = out / ("sub_" + name)
            print(f"  {name}: {saring(data / name, sub[name], keep)} query")
    for cfg in a.configs:
        for seed in a.seeds:
            env = dict(os.environ, LLM_TEMPERATURE=str(a.temp), LLM_SEED=str(seed), PYTHONHASHSEED=str(seed))
            pred = out / f"pred_{cfg}_s{seed}.jsonl"
            b4 = out / f"pred_b4_s{seed}.jsonl"
            if cfg in VERIFY:
                cache, opts = VERIFY[cfg]
                cmd = [sys.executable, str(code / "verify.py"), "--cache", str(sub[cache]), "--config", cfg, "--out", str(pred),
                       "--backend", a.backend, *opts]
            elif cfg in ("b4", "b5"):
                cmd = [sys.executable, str(code / "b4.py"), "--pool", str(sub[POOL]), "--out", str(pred), "--config", cfg,
                       "--mode", "adaptive", "--backend", a.backend]
                if cfg == "b5":
                    if not a.adapter:
                        sys.exit("b5 butuh --adapter")
                    cmd += ["--adapter", a.adapter]
            elif cfg == "b6":  # planner aturan (tanpa LLM) + fallback ke B4 run yang seed-nya sama
                if not b4.exists() and not a.dry_run:
                    sys.exit(f"jalankan b4 dulu (b6 memakai {b4} sebagai fallback)")
                cmd = [sys.executable, str(code / "b6.py"), "--pool", str(sub[POOL]), "--fallback", str(b4), "--out", str(pred),
                       "--config", cfg, "--backend", "mock"]
            else:
                sys.exit(f"konfigurasi tidak dikenal: {cfg}")
            print("\n$", f"LLM_TEMPERATURE={a.temp} LLM_SEED={seed}", " ".join(cmd))
            if not a.dry_run:
                r = subprocess.run(cmd, env=env, cwd=str(code))
                if r.returncode != 0:
                    sys.exit(f"gagal: {cfg} seed {seed} (kode {r.returncode}); jalankan ulang perintah yang sama untuk melanjutkan")
    print("\nselesai. Salin folder", out, "ke laptop (runs\\repeat\\), lalu jalankan scripts\\agg_repeat.py")


if __name__ == "__main__":
    main()
