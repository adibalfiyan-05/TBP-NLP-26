"""Evaluasi test penuh (78 query), greedy, SEKALI. Dijalankan di Kaggle setelah label dikunci.

Greedy = deterministik, jadi cukup satu run per konfigurasi. Keluaran: pred_<config>_test.jsonl
Skrip dapat dilanjutkan: query yang sudah ada dilewati. JANGAN mengubah kode atau prompt setelah melihat hasilnya.

Contoh di Kaggle:
  D = "/kaggle/input/datasets/mohammadadibalfiyan/verifikator-input"
  !python {D}/run_test.py --code {D} --data {D} --ids {D}/test_ids.txt --out /kaggle/working/test --configs b0 b1 b2 b3 b4 b6
  (tambahkan b5 dan --adapter <folder adapter_b5_v2> bila adapternya sudah diunggah)
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

VERIFY = {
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
    ap.add_argument("--code", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--ids", required=True, help="benchmark/test_ids.txt (78 query_id split test)")
    ap.add_argument("--out", default="/kaggle/working/test")
    ap.add_argument("--adapter", default=None)
    ap.add_argument("--configs", nargs="+", default=["b4", "b6", "b0", "b1", "b2", "b3"])
    ap.add_argument("--backend", choices=["hf", "mock"], default="hf")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    code, data, out = Path(a.code).resolve(), Path(a.data).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    keep = set(Path(a.ids).resolve().read_text(encoding="utf-8").split())
    print(f"test: {len(keep)} query; konfigurasi {a.configs}; greedy")
    sub = {}
    for name in {POOL, *(v[0] for v in VERIFY.values())}:
        if (data / name).exists():
            sub[name] = out / ("test_" + name)
            print(f"  {name}: {saring(data / name, sub[name], keep)} query")
    env = {k: v for k, v in os.environ.items() if k not in ("LLM_TEMPERATURE", "LLM_SEED")}
    for cfg in a.configs:
        pred = out / f"pred_{cfg}_test.jsonl"
        b4 = out / "pred_b4_test.jsonl"
        if cfg in VERIFY:
            cache, opts = VERIFY[cfg]
            cmd = [sys.executable, str(code / "verify.py"), "--cache", str(sub[cache]), "--config", cfg, "--out", str(pred), "--backend", a.backend, *opts]
        elif cfg in ("b4", "b5"):
            cmd = [sys.executable, str(code / "b4.py"), "--pool", str(sub[POOL]), "--out", str(pred), "--config", cfg, "--mode", "adaptive", "--backend", a.backend]
            if cfg == "b5":
                if not a.adapter:
                    sys.exit("b5 butuh --adapter")
                cmd += ["--adapter", a.adapter]
        elif cfg == "b6":
            if not b4.exists() and not a.dry_run:
                sys.exit("jalankan b4 dulu (b6 memakai pred_b4_test.jsonl sebagai fallback)")
            cmd = [sys.executable, str(code / "b6.py"), "--pool", str(sub[POOL]), "--fallback", str(b4), "--out", str(pred), "--config", cfg, "--backend", "mock"]
        else:
            sys.exit(f"konfigurasi tidak dikenal: {cfg}")
        print("\n$", " ".join(cmd))
        if not a.dry_run:
            r = subprocess.run(cmd, env=env, cwd=str(code))
            if r.returncode != 0:
                sys.exit(f"gagal: {cfg} (kode {r.returncode}); jalankan ulang perintah yang sama untuk melanjutkan")
    print("\nselesai. Salin", out, "ke laptop (runs\\test\\)")


if __name__ == "__main__":
    main()
