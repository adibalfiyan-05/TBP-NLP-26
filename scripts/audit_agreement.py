"""Kesepakatan antar-annotator: lembar audit terisi vs label asli. Cohen's kappa + log ketidaksepakatan.
  python scripts/audit_agreement.py                               (lembar lama: benchmark/audit_sheet.csv)
  python scripts/audit_agreement.py benchmark/audit_sheet_B.csv   (annotator B)
Menulis reports/audit_disagreement_log.csv (id, label asli, label audit, klaim, catatan) untuk diputuskan lewat PDF."""
import csv, sys
from pathlib import Path
path = sys.argv[1] if len(sys.argv) > 1 else "benchmark/audit_sheet.csv"
gold = {r["query_id"]: r for r in csv.DictReader(open("benchmark/queries_all.csv", encoding="utf-8-sig"))}
rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
col = "label_B" if "label_B" in rows[0] else "verdict_audit"
note = "catatan_B" if col == "label_B" else "catatan_audit"
aud = [r for r in rows if r[col].strip()]
L = ["SUPPORTED", "REFUTED", "NOT_ENOUGH_EVIDENCE"]
bad = [r["query_id"] for r in aud if r[col].strip().upper() not in L]
if bad: sys.exit(f"label tidak valid (harus SUPPORTED/REFUTED/NOT_ENOUGH_EVIDENCE): {bad}")
a = [gold[r["query_id"]]["verdict"] for r in aud]; b = [r[col].strip().upper() for r in aud]
n = len(aud); po = sum(x == y for x, y in zip(a, b)) / n
pe = sum((a.count(l) / n) * (b.count(l) / n) for l in L)
kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
print(f"{path}: terisi {n}/{len(rows)} | kesepakatan {po:.1%} | Cohen's kappa {kappa:.2f}")
Path("reports").mkdir(exist_ok=True)
with open("reports/audit_disagreement_log.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["query_id", "label_asli", "label_audit", "klaim", "catatan_audit", "keputusan_akhir", "alasan"])
    for r, x, y in zip(aud, a, b):
        if x != y:
            print(f"  {r['query_id']}: asli={x} audit={y} | {r['klaim'][:70]} | {r[note]}")
            w.writerow([r["query_id"], x, y, r["klaim"], r[note], "", ""])
print("log ketidaksepakatan -> reports/audit_disagreement_log.csv")
