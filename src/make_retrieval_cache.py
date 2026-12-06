"""Siapkan konteks retrieval untuk verifikator, supaya Kaggle tidak perlu indeks BM25 (besar).

  python src/make_retrieval_cache.py --config b0          # tanpa dokumen (closed-book)
  python src/make_retrieval_cache.py --config b1          # BM25 murni, tanpa filter
  python src/make_retrieval_cache.py --config b1f         # BM25 + filter (entitas/periode dari LABEL benchmark = batas atas) + ekspansi + prior 0.5
  python src/make_retrieval_cache.py --config b1p         # sama, tetapi entitas/periode DIPARSE dari teks klaim (tanpa bocoran label)
  python src/make_retrieval_cache.py --config b1t         # b1p + filter temporal (dokumen yang belum rilis pada as_of dibuang)
  python src/make_retrieval_cache.py --config pool --max-chars 6000   # kolam 40 halaman kandidat (b1t) untuk src/rerank.py (B2/B3)

Hasil: runs/cache_<config>.jsonl, satu baris per query benchmark. Ukurannya kecil (beberapa MB),
unggah ke Kaggle bersama src/verify.py.
"""
import argparse, csv, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parent.parent
CHUNKS = ROOT / "data" / "processed" / "chunks.jsonl"
CONFIGS = {
    "b0": dict(retrieve=False),
    "b1": dict(retrieve=True, filter=False, expand=False, prior=0.0),
    "b1f": dict(retrieve=True, filter=True, expand=True, prior=0.5),
    "b1p": dict(retrieve=True, filter="parsed", expand=True, prior=0.5, temporal=False),
    "b1t": dict(retrieve=True, filter="parsed", expand=True, prior=0.5, temporal=True),
    "pool": dict(retrieve=True, filter="parsed", expand=True, prior=0.5, temporal=True, k=40),
}


def nama_entitas():
    out = {}
    fp = ROOT / "registry" / "source_register.csv"
    if fp.exists():
        for r in csv.DictReader(fp.open(encoding="utf-8-sig", newline="")):
            out[r["entity_id"]] = f"{r['nama_entitas']} ({r['kode']})" if r["kode"] not in ("", "-") else r["nama_entitas"]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", choices=list(CONFIGS), required=True)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--max-chars", type=int, default=3500)
    ap.add_argument("--tag", default="", help="akhiran nama file keluaran, mis. _6k -> cache_b1t_6k.jsonl")
    a = ap.parse_args()
    cfg = CONFIGS[a.config]
    a.k = cfg.get("k", a.k)
    rows = list(csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig", newline="")))
    names = nama_entitas()
    picks = {}
    if cfg["retrieve"]:
        from bm25 import Index
        idx = Index()
        from query_parser import parse_entity, parse_period, sudah_rilis
        for r in rows:
            if cfg["filter"] == "parsed":
                ent, per = parse_entity(r["klaim"]), parse_period(r["klaim"])
            elif cfg["filter"]:
                ent = r["entity_id"]
                per = r["periode_dokumen"] if r["periode_dokumen"] not in ("", "-") else None
            else:
                ent = per = None
            if cfg.get("temporal") and per is not None and not sudah_rilis(per, r["as_of"]):
                picks[r["query_id"]] = []  # periode klaim belum dirilis pada as_of
                continue
            kk = a.k if not (cfg.get("temporal") and per is None) else 30
            hits = idx.search(r["klaim"], kk, ent, per, cfg["prior"], cfg["expand"])
            if cfg.get("temporal"):
                hits = [(m, sc) for m, sc in hits if sudah_rilis(m["periode"], r["as_of"])]
            picks[r["query_id"]] = [m for m, _ in hits[: a.k]]
        need = {m["chunk_id"] for v in picks.values() for m in v}
        texts = {}
        with CHUNKS.open(encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if r["chunk_id"] in need:
                    texts[r["chunk_id"]] = r["text"]
    out = ROOT / "runs" / f"cache_{a.config}{a.tag}.jsonl"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            ctx = []
            for m in picks.get(r["query_id"], []):
                ctx.append({"file": m["file"], "periode": m["periode"], "halaman": m["halaman"],
                            "audited": m.get("audited", ""), "text": texts[m["chunk_id"]][: a.max_chars]})
            f.write(json.dumps({
                "query_id": r["query_id"], "klaim": r["klaim"], "as_of": r["as_of"],
                "entitas": names.get(r["entity_id"], r["entity_id"]), "context": ctx,
            }, ensure_ascii=False) + "\n")
    print(f"{len(rows)} query -> {out} (config {a.config}, k={a.k})")


if __name__ == "__main__":
    main()
