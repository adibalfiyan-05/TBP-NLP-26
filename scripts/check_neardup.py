"""Cek near-duplicate: (A) antar-dokumen di korpus, (B) antar-klaim di benchmark.

  python scripts/check_neardup.py            # keduanya (A butuh data/processed/pages/*.jsonl dari ingest.py)
  python scripts/check_neardup.py --skip-docs

Keluaran: reports/neardup_queries.csv, reports/neardup_docs.csv, reports/neardup_summary.md

(A) Dokumen: tiap halaman (teks dinormalisasi, >=200 karakter) di-hash; dua dokumen dianggap near-duplicate bila
    berbagi >= 30% halaman identik (dari dokumen yang lebih kecil). Dokumen yang sama-persis memberi 100%.
(B) Klaim: kemiripan Jaccard token >= 0.6 antar query. Pasangan satu entitas dengan as_of berbeda dan verdict berbeda
    adalah pasangan TEMPORAL yang disengaja (mis. T-009/T-016); yang lain, terutama lintas split, perlu dilihat manual.
"""
import argparse, csv, hashlib, json, re, sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REP = ROOT / "reports"
REP.mkdir(exist_ok=True)
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def queries(thr=0.6):
    rows = list(csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig", newline="")))
    tok = {r["query_id"]: set(norm(r["klaim"]).split()) for r in rows}
    by = {r["query_id"]: r for r in rows}
    out = []
    for a, b in combinations(by, 2):
        ta, tb = tok[a], tok[b]
        j = len(ta & tb) / len(ta | tb) if ta | tb else 0
        if j < thr:
            continue
        ra, rb = by[a], by[b]
        temporal = ra["entity_id"] == rb["entity_id"] and ra["as_of"] != rb["as_of"] and ra["verdict"] != rb["verdict"]
        lintas = ra["split"] != rb["split"]
        out.append([a, b, f"{j:.2f}", ra["entity_id"], rb["entity_id"], ra["split"], rb["split"], ra["as_of"], rb["as_of"],
                    ra["verdict"], rb["verdict"], "temporal-disengaja" if temporal else "PERIKSA", "LINTAS-SPLIT" if lintas else ""])
    out.sort(key=lambda r: (r[11] != "PERIKSA", r[12] == "", -float(r[2])))
    head = ["query_a", "query_b", "jaccard", "ent_a", "ent_b", "split_a", "split_b", "as_of_a", "as_of_b", "verdict_a", "verdict_b", "jenis", "lintas_split"]
    with open(REP / "neardup_queries.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(out)
    return out, len(rows)


def docs(min_chars=200, thr=0.30):
    pages = ROOT / "data" / "processed" / "pages"
    files = sorted(pages.glob("*.jsonl"))
    if not files:
        return None, 0
    hashes, owners = {}, defaultdict(set)
    for p in files:
        hs = set()
        for line in p.open(encoding="utf-8"):
            t = norm(json.loads(line)["text"])
            if len(t) >= min_chars:
                hs.add(hashlib.md5(t.encode()).hexdigest())
        hashes[p.stem] = hs
        for h in hs:
            owners[h].add(p.stem)
    shared = defaultdict(int)
    for h, ds in owners.items():
        if len(ds) > 1:
            for a, b in combinations(sorted(ds), 2):
                shared[(a, b)] += 1
    out = []
    for (a, b), n in shared.items():
        frac = n / min(len(hashes[a]), len(hashes[b]))
        if frac >= thr:
            out.append([a, b, n, len(hashes[a]), len(hashes[b]), f"{frac:.2f}", "sama entitas" if a.split("_")[0] == b.split("_")[0] else "BEDA ENTITAS"])
    out.sort(key=lambda r: -float(r[5]))
    with open(REP / "neardup_docs.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["doc_a", "doc_b", "halaman_sama", "halaman_a", "halaman_b", "porsi_terkecil", "catatan"])
        w.writerows(out)
    return out, len(files)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-docs", action="store_true")
    a = ap.parse_args()
    q, nq = queries()
    periksa = [r for r in q if r[11] == "PERIKSA"]
    lintas = [r for r in q if r[12]]
    md = ["# Near-duplicate", "", f"## Klaim benchmark ({nq} query, Jaccard token >= 0.6)", "",
          f"- pasangan mirip: {len(q)}; temporal disengaja: {len(q) - len(periksa)}; perlu diperiksa: {len(periksa)}; lintas split: {len(lintas)}", ""]
    for r in periksa[:20]:
        md.append(f"  - {r[0]} ({r[5]}) vs {r[1]} ({r[6]}): jaccard {r[2]}, verdict {r[9]}/{r[10]} {r[12]}")
    if not a.skip_docs:
        d, nd = docs()
        md += ["", "## Dokumen korpus", ""]
        if d is None:
            md.append("- data/processed/pages tidak ditemukan; jalankan di laptop yang punya hasil ingest.py")
        else:
            md.append(f"- {nd} dokumen dicek; pasangan berbagi >=30% halaman identik: {len(d)}")
            for r in d[:20]:
                md.append(f"  - {r[0]} vs {r[1]}: {r[2]} halaman sama ({r[5]}) {r[6]}")
    (REP / "neardup_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print("\n-> reports/neardup_summary.md, neardup_queries.csv, neardup_docs.csv")


if __name__ == "__main__":
    main()
