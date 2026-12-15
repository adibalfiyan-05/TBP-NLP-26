"""Kesepakatan label untuk 23 query sisa (lembar audit_sheet_B2 yang diisi annotator B) terhadap label di benchmark.

  python scripts/audit_agreement_b2.py benchmark/audit_sheet_B2.csv
Mencetak kesepakatan, Cohen's kappa, dan daftar perbedaan (label dan halaman). Tidak mengubah berkas apa pun.
"""
import csv, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
f = Path(sys.argv[1] if len(sys.argv) > 1 else "benchmark/audit_sheet_B2.csv")
rd = lambda p: list(csv.DictReader(p.open(encoding="utf-8-sig", newline="")))
bench = {r["query_id"]: r for r in rd(ROOT / "benchmark" / "queries_all.csv")}
rows = [r for r in rd(f) if r.get("query_id")]
CL = ["SUPPORTED", "REFUTED", "NOT_ENOUGH_EVIDENCE"]
gold, ann, beda, hal_beda, tanpa = [], [], [], [], 0
for r in rows:
    q = bench.get(r["query_id"])
    b = (r.get("label_B") or "").strip().upper()
    if q is None or b not in CL:
        tanpa += 1
        print("dilewati (id tak ada atau label_B kosong/tidak valid):", r["query_id"], repr(b))
        continue
    gold.append(q["verdict"]); ann.append(b)
    if q["verdict"] != b:
        beda.append((r["query_id"], q["split"], q["verdict"], b, r.get("catatan_B", "")))
    elif b != "NOT_ENOUGH_EVIDENCE" and str(q.get("halaman", "")).strip() and str(r.get("halaman_B", "")).strip():
        if str(q["halaman"]).strip() != str(r["halaman_B"]).strip():
            hal_beda.append((r["query_id"], q["halaman"], r["halaman_B"]))
n = len(gold)
po = sum(g == a for g, a in zip(gold, ann)) / n
cg, ca = Counter(gold), Counter(ann)
pe = sum(cg[c] * ca[c] for c in CL) / n ** 2
kappa = (po - pe) / (1 - pe) if pe < 1 else float("nan")
print(f"\nn = {n} (dilewati {tanpa}); sama {sum(g == a for g, a in zip(gold, ann))}/{n} = {po:.3f}; kappa = {kappa:.2f}")
print("distribusi label benchmark:", dict(cg), "| label B:", dict(ca))
print("\nPERBEDAAN LABEL:", "tidak ada" if not beda else "")
for b in beda:
    print(" ", *b[:4], "|", b[4][:200])
print("\nLabel sama tetapi halaman beda:", "tidak ada" if not hal_beda else "")
for h in hal_beda:
    print("  ", *h)
