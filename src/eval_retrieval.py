"""Ukur evidence recall@k untuk BM25 (B1) pada benchmark/queries_all.csv.

  python src/eval_retrieval.py                 # tanpa filter (B1 murni)
  python src/eval_retrieval.py --filter        # filter entitas dan periode dokumen (cikal B3)
  python src/eval_retrieval.py --split dev     # hanya split dev
  python src/eval_retrieval.py --filter --expand --prior 0.5   # dengan perluasan query dan dorongan halaman inti

Query NOT_ENOUGH_EVIDENCE dilewati (tidak punya halaman bukti).
Hasil per query disimpan di runs/retrieval_<mode>.csv.
"""
import argparse, csv, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bm25 import Index  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KS = (1, 5, 10, 20)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--filter", action="store_true")
    ap.add_argument("--expand", action="store_true", help="buang kata bantu dan angka pembulatan, tambah sinonim")
    ap.add_argument("--prior", type=float, default=0.0, help="dorongan skor untuk halaman neraca/laba rugi, mis. 0.5")
    ap.add_argument("--split", choices=["dev", "test", "all"], default="all")
    a = ap.parse_args()
    qfile = ROOT / "benchmark" / "queries_all.csv"
    if not qfile.exists():
        sys.exit("Jalankan python scripts/merge_benchmark.py dulu.")
    idx = Index()
    rows = list(csv.DictReader(qfile.open(encoding="utf-8-sig", newline="")))
    rows = [r for r in rows if r["verdict"] != "NOT_ENOUGH_EVIDENCE" and r["halaman"].isdigit()]
    if a.split != "all":
        rows = [r for r in rows if r["split"] == a.split]
    hits = defaultdict(lambda: defaultdict(int))
    count = defaultdict(int)
    out = []
    for r in rows:
        ent = r["entity_id"] if a.filter else None
        per = r["periode_dokumen"] if a.filter else None
        res = idx.search(r["klaim"], max(KS), ent, per, a.prior, a.expand)
        gold = (r["evidence_doc_id"], int(r["halaman"]))
        rank = next((i + 1 for i, (m, _) in enumerate(res) if (m["file"], m["halaman"]) == gold), None)
        file_rank = next((i + 1 for i, (m, _) in enumerate(res) if m["file"] == gold[0]), None)
        for key in ("semua", r["tipe"], r["sektor"]):
            count[key] += 1
            for k in KS:
                if rank is not None and rank <= k:
                    hits[key][k] += 1
        out.append({"query_id": r["query_id"], "tipe": r["tipe"], "gold": f"{gold[0]}#{gold[1]}",
                    "rank_halaman": rank or "", "rank_dokumen": file_rank or ""})
    mode = ("filter" if a.filter else "murni") + ("_expand" if a.expand else "") + (f"_prior{a.prior}" if a.prior else "")
    runs = ROOT / "runs"
    runs.mkdir(exist_ok=True)
    with (runs / f"retrieval_{mode}.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print(f"BM25 {mode}, split {a.split}, {count['semua']} query berbukti")
    print(f"{'kelompok':<14}{'n':>4}" + "".join(f"{'R@'+str(k):>8}" for k in KS))
    for key in ["semua"] + sorted(k for k in count if k != "semua"):
        print(f"{key:<14}{count[key]:>4}" + "".join(f"{hits[key][k]/count[key]:>8.2f}" for k in KS))


if __name__ == "__main__":
    main()
