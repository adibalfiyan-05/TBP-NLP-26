"""Pilih subset test untuk run berulang (repeatability) dan saring file jsonl ke subset itu.

Pemilihan deterministik (hash query_id), berlapis per verdict, TIDAK memakai hasil model apa pun.

  python scripts/make_subset.py ids                       -> benchmark/subset_test30.txt
  python scripts/make_subset.py filter --in runs/cache_pool.jsonl --out runs/sub_pool.jsonl
"""
import argparse, csv, hashlib, json, math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IDS = ROOT / "benchmark" / "subset_test30.txt"


def pilih(n=30):
    rows = [r for r in csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig", newline=""))
            if r["split"] == "test"]
    key = lambda q: hashlib.sha256((q + "|subset").encode()).hexdigest()
    grup = defaultdict(list)
    for r in rows:
        grup[r["verdict"]].append(r["query_id"])
    chosen = []
    for v, ids in sorted(grup.items()):
        k = math.ceil(n * len(ids) / len(rows))          # jatah proporsional per verdict
        chosen += sorted(ids, key=key)[:k]
    chosen = sorted(chosen, key=key)[:n]                # potong ke n tanpa memihak verdict tertentu
    return sorted(chosen), rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["ids", "filter"])
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--out")
    ap.add_argument("--ids", default=str(IDS))
    a = ap.parse_args()
    if a.cmd == "ids":
        ids, rows = pilih(a.n)
        IDS.write_text("\n".join(ids) + "\n", encoding="utf-8")
        gold = {r["query_id"]: r for r in rows}
        from collections import Counter
        print(f"{len(ids)} query dari {len(rows)} test -> {IDS}")
        print("verdict:", dict(Counter(gold[q]["verdict"] for q in ids)))
        print("tipe   :", dict(Counter(gold[q]["tipe"] for q in ids)))
        print("sektor :", dict(Counter(gold[q]["sektor"] for q in ids)))
    else:
        keep = set(Path(a.ids).read_text(encoding="utf-8").split())
        n = 0
        with open(a.out, "w", encoding="utf-8") as f:
            for line in open(a.inp, encoding="utf-8"):
                if json.loads(line)["query_id"] in keep:
                    f.write(line if line.endswith("\n") else line + "\n")
                    n += 1
        print(f"{a.inp}: {n} dari {len(keep)} query subset -> {a.out}")
        if n != len(keep):
            print("PERINGATAN: ada query subset yang tidak ada di file masukan")


if __name__ == "__main__":
    main()
