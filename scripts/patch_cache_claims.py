"""Samakan teks klaim di file cache/pool (jsonl) dengan benchmark/queries_all.csv.

Dipakai setelah teks klaim di benchmark diperbaiki (mis. T-015 menjadi "Total laba tahun berjalan ...")
agar cache lama tidak membawa teks klaim yang usang. Hanya field 'klaim' yang disamakan; hasil retrieval tidak diubah.

  python scripts/patch_cache_claims.py runs/cache_pool.jsonl runs/cache_b0.jsonl runs/cache_b1.jsonl runs/cache_b2.jsonl runs/cache_b3.jsonl
File asli disimpan sebagai <nama>.bak sebelum diubah.
"""
import csv, json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
bench = {r["query_id"]: r["klaim"] for r in csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig", newline=""))}
for name in sys.argv[1:]:
    p = Path(name)
    if not p.exists():
        print(f"{name}: tidak ada, dilewati")
        continue
    lines, changed = [], []
    for line in p.open(encoding="utf-8"):
        d = json.loads(line)
        new = bench.get(d["query_id"])
        if new is not None and d.get("klaim") != new:
            d["klaim"] = new
            changed.append(d["query_id"])
        lines.append(json.dumps(d, ensure_ascii=False))
    if changed:
        shutil.copyfile(p, str(p) + ".bak")
        p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{name}: {len(lines)} baris, diubah {len(changed)} {changed}")
