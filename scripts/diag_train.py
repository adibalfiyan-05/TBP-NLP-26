"""Diagnosis: kenapa halaman neraca suatu entitas tidak lolos make_train.
  python scripts/diag_train.py E10 2024-FY
Menampilkan: satuan terdeteksi, hasil ekstraksi metrik, dan 700 karakter awal halaman neraca."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import make_train as mt

ent, per = sys.argv[1], sys.argv[2]
n = 0
for line in (ROOT / "data" / "processed" / "chunks.jsonl").open(encoding="utf-8"):
    c = json.loads(line)
    if c["entity_id"] != ent or c["periode"] != per or not c.get("stmt"):
        continue
    flat = " ".join(c["text"].split())
    print(f"--- hal {c['halaman']} (stmt={c['stmt']}) satuan terdeteksi: {mt.unit_for(c)}")
    print("metrik:", {k: (r[0], r[1]) if (r := mt.find_metric(flat, k)) else None for k in mt.METRICS})
    m = re.search(r"(dalam|expressed|in thousands|in millions|ribuan|jutaan|thousand|million)[^.]{0,80}", flat, re.I)
    print("frasa satuan pertama:", m.group(0) if m else "TIDAK ADA")
    print("awal:", flat[:700], "\n")
    n += 1
    if n >= 2:
        break
if not n:
    print("tidak ada halaman stmt untuk entitas/periode ini")
