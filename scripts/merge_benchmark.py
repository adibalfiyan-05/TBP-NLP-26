"""Gabungkan benchmark/queries_bank.csv dan queries_tambang.csv menjadi benchmark/queries_all.csv.

Menambah kolom: sektor (dari entity_id), split (dev/test, ditentukan hash query_id,
tetap walau urutan file berubah), dan memeriksa kualitas dasar. Menulis juga
benchmark/queries_all.sha256 sebagai kunci isi file.

Jalankan: python scripts/merge_benchmark.py
"""
import csv, hashlib, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BM = ROOT / "benchmark"
SRC = ["queries_bank.csv", "queries_tambang.csv"]
VERDICTS = {"SUPPORTED", "REFUTED", "NOT_ENOUGH_EVIDENCE"}
DEV_PERCENT = 30  # 30% dev, 70% test


def sektor(e):
    n = int(e[1:])
    return "perbankan" if n <= 15 else "pertambangan"


def split_of(qid):
    h = int(hashlib.sha256(qid.encode()).hexdigest(), 16) % 100
    return "dev" if h < DEV_PERCENT else "test"


def main():
    rows, problems = [], []
    for name in SRC:
        fp = BM / name
        if not fp.exists():
            problems.append(f"file tidak ada: {name}")
            continue
        with fp.open(encoding="utf-8-sig", newline="") as f:
            rows.extend(csv.DictReader(f))
    seen_id, seen_claim = set(), {}
    for r in rows:
        q = r["query_id"]
        if q in seen_id:
            problems.append(f"query_id ganda: {q}")
        seen_id.add(q)
        key = " ".join(r["klaim"].lower().split())
        if key in seen_claim:
            problems.append(f"klaim ganda: {q} sama dengan {seen_claim[key]}")
        seen_claim[key] = q
        if r["verdict"] not in VERDICTS:
            problems.append(f"{q}: verdict tidak dikenal '{r['verdict']}'")
        if "ISI" in (r["evidence_doc_id"], r["halaman"]):
            problems.append(f"{q}: evidence/halaman masih ISI")
        if r["verdict"] != "NOT_ENOUGH_EVIDENCE" and (r["halaman"] in ("", "-")):
            problems.append(f"{q}: verdict berbukti tetapi halaman kosong")
        r["sektor"] = sektor(r["entity_id"])
        r["split"] = split_of(q)
    out = BM / "queries_all.csv"
    cols = list(rows[0].keys())
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (BM / "queries_all.sha256").write_text(digest + "  queries_all.csv\n", encoding="utf-8")
    print(f"{len(rows)} query -> {out.name}  sha256 {digest[:12]}...")
    print("tipe   :", dict(Counter(r["tipe"] for r in rows)))
    print("verdict:", dict(Counter(r["verdict"] for r in rows)))
    print("sektor :", dict(Counter(r["sektor"] for r in rows)))
    print("split  :", dict(Counter(r["split"] for r in rows)))
    for p in problems:
        print("PERINGATAN:", p)


if __name__ == "__main__":
    main()
