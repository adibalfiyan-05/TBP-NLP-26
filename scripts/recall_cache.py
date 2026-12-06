"""Seberapa sering halaman bukti (gold) masuk ke konteks suatu cache? Tanpa LLM.
  python scripts/recall_cache.py runs/cache_b1t.jsonl [runs/cache_b3.jsonl ...] [--split dev|test|all]"""
import csv, json, sys, collections
args = [a for a in sys.argv[1:] if not a.startswith("--")]
split = sys.argv[sys.argv.index("--split") + 1] if "--split" in sys.argv else "dev"
if split in args: args.remove(split)
gold = {r["query_id"]: r for r in csv.DictReader(open("benchmark/queries_all.csv", encoding="utf-8-sig"))}
for fp in args:
    tot = hit = 0; first = 0; miss = []
    for l in open(fp, encoding="utf-8"):
        d = json.loads(l); g = gold[d["query_id"]]
        if (split != "all" and g["split"] != split) or g["verdict"] == "NOT_ENOUGH_EVIDENCE" or g["halaman"] in ("", "-"):
            continue
        tot += 1
        pages = [(c["file"], str(c["halaman"])) for c in d["context"]]
        ok = (g["evidence_doc_id"], g["halaman"]) in pages
        hit += ok; first += bool(pages) and pages[0] == (g["evidence_doc_id"], g["halaman"])
        if not ok: miss.append(g["query_id"])
    print(f"{fp}: halaman gold dalam konteks {hit}/{tot} = {hit/tot:.0%}; di peringkat 1: {first}/{tot}; luput: {miss}")
