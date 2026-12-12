"""Ablasi A2: kualitas retrieval dari urutan halaman di file cache (Recall@1/5/10, nDCG@10, MRR@10).

  python scripts/eval_retrieval_full.py                       # semua cache yang ditemukan di runs/
  python scripts/eval_retrieval_full.py --split test
  python scripts/eval_retrieval_full.py --cache B2=runs/cache_b2.jsonl --cache pool=runs/cache_pool.jsonl

Urutan halaman = urutan daftar 'context' di tiap cache (peringkat 1 = halaman pertama).
Gold = halaman bukti di benchmark/queries_all.csv (evidence_doc_id + halaman); query NOT_ENOUGH_EVIDENCE dilewati.
Satu halaman gold per query, jadi nDCG@10 = 1/log2(rank+1) bila gold ada di 10 teratas, dan MRR@10 = 1/rank.
Keluaran: reports/retrieval_full.md dan reports/retrieval_full.csv
"""
import argparse, csv, json, math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = [("B1", "cache_b1.jsonl"), ("B2", "cache_b2.jsonl"), ("B3", "cache_b3.jsonl"), ("kolam40", "cache_pool.jsonl")]
KS = (1, 5, 10)


def muat_gold(split):
    rows = list(csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig", newline="")))
    gold = {}
    for r in rows:
        if r["verdict"] == "NOT_ENOUGH_EVIDENCE" or not r["halaman"].isdigit():
            continue
        if split != "all" and r["split"] != split:
            continue
        gold[r["query_id"]] = (r["evidence_doc_id"], int(r["halaman"]), r["tipe"], r["sektor"])
    return gold


def nilai(path, gold):
    hits = defaultdict(lambda: defaultdict(float))
    n = defaultdict(int)
    panjang = []
    for line in path.open(encoding="utf-8"):
        d = json.loads(line)
        g = gold.get(d["query_id"])
        if not g:
            continue
        ctx = d.get("context") or []
        panjang.append(len(ctx))
        rank = next((i + 1 for i, c in enumerate(ctx) if (c["file"], c["halaman"]) == (g[0], g[1])), None)
        for key in ("semua", g[2], g[3]):
            n[key] += 1
            for k in KS:
                hits[key][f"R@{k}"] += 1 if rank and rank <= k else 0
            hits[key]["nDCG@10"] += 1 / math.log2(rank + 1) if rank and rank <= 10 else 0
            hits[key]["MRR@10"] += 1 / rank if rank and rank <= 10 else 0
    return hits, n, (sum(panjang) / len(panjang) if panjang else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test", "all"], default="all")
    ap.add_argument("--cache", action="append", default=[], help="NAMA=path, boleh diulang")
    a = ap.parse_args()
    gold = muat_gold(a.split)
    sumber = [(k, Path(v)) for k, v in (c.split("=", 1) for c in a.cache)] or [(k, ROOT / "runs" / f) for k, f in DEFAULT]
    metrik = [f"R@{k}" for k in KS] + ["nDCG@10", "MRR@10"]
    rows, per_tipe = [], []
    for nama, p in sumber:
        if not p.exists():
            print(f"{nama}: {p} tidak ada, dilewati")
            continue
        hits, n, rata = nilai(p, gold)
        rows.append([nama, a.split, n["semua"], f"{rata:.1f}"] + [f"{hits['semua'][m] / n['semua']:.3f}" for m in metrik])
        for key in sorted(k for k in n if k != "semua"):
            per_tipe.append([nama, key, n[key]] + [f"{hits[key][m] / n[key]:.3f}" for m in metrik])
    head = ["konfigurasi", "split", "n_query", "rata_halaman"] + metrik
    (ROOT / "reports").mkdir(exist_ok=True)
    with open(ROOT / "reports" / "retrieval_full.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)
        w.writerow([])
        w.writerow(["konfigurasi", "kelompok", "n_query"] + metrik)
        w.writerows(per_tipe)
    md = ["# Ablasi A2: kualitas retrieval", "",
          f"Split: {a.split}. Hanya query berbukti ({len(gold)} query; NOT_ENOUGH_EVIDENCE dilewati). Urutan halaman mengikuti urutan konteks di cache.", "",
          "| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    pendek = [r[0] for r in rows if float(r[3]) < 10]
    if pendek:
        md += ["", f"Catatan: cache {', '.join(pendek)} hanya menyimpan sekitar {min(float(r[3]) for r in rows if float(r[3]) < 10):.0f} halaman per query (yang masuk ke prompt), "
               "jadi R@5 dan R@10-nya sama dengan R@3 dan bukan recall pada daftar peringkat penuh. Peringkat penuh hanya tersedia di kolam40 (BM25 terfilter)."]
    md += ["", "## Per tipe dan sektor", "", "| konfigurasi | kelompok | n | " + " | ".join(metrik) + " |", "|" + "---|" * (3 + len(metrik))]
    md += ["| " + " | ".join(map(str, r)) + " |" for r in per_tipe]
    (ROOT / "reports" / "retrieval_full.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:12]))
    print("\n-> reports/retrieval_full.md, reports/retrieval_full.csv")


if __name__ == "__main__":
    main()
