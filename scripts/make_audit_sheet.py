"""Buat lembar audit buta: sampel berstrata dari benchmark/queries_all.csv TANPA verdict, halaman, nilai.
Pakai: python scripts/make_audit_sheet.py [--n 40]
Isi kolom verdict_audit (SUPPORTED / REFUTED / NOT_ENOUGH_EVIDENCE) di benchmark/audit_sheet.csv, lalu jalankan audit_agreement.py."""
import csv, random, argparse, collections
ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=40); a = ap.parse_args()
rows = list(csv.DictReader(open("benchmark/queries_all.csv", encoding="utf-8")))
by = collections.defaultdict(list)
for r in rows: by[r["verdict"]].append(r)
rnd = random.Random(2026); pick = []
for v, rs in by.items():
    k = max(1, round(a.n * len(rs) / len(rows))); pick += rnd.sample(rs, min(k, len(rs)))
rnd.shuffle(pick)
with open("benchmark/audit_sheet.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["query_id", "entity_id", "klaim", "as_of", "verdict_audit", "halaman_audit", "catatan_audit"])
    for r in pick: w.writerow([r["query_id"], r["entity_id"], r["klaim"], r["as_of"], "", "", ""])
print(len(pick), "query ->", "benchmark/audit_sheet.csv", dict(collections.Counter(r["verdict"] for r in pick)))
