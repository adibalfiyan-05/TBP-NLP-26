"""B2 (dense) dan B3 (hybrid RRF + cross-encoder reranker) di atas kolam kandidat hasil filter metadata.

Masukan : runs/cache_pool.jsonl  (python src/make_retrieval_cache.py --config pool --max-chars 6000)
Keluaran: runs/cache_b2.jsonl atau cache_b3.jsonl  (format sama dengan cache lain; k halaman terbaik)

  python src/rerank.py --pool cache_pool.jsonl --mode b2 --out cache_b2.jsonl
  python src/rerank.py --pool cache_pool.jsonl --mode b3 --out cache_b3.jsonl
  python src/rerank.py ... --backend mock      # uji alur tanpa GPU

Halaman dipecah menjadi jendela ±1200 karakter (model hanya menerima 512 token); skor halaman = skor jendela terbaik.
Teks yang diteruskan ke LLM: kepala halaman (satuan, judul) + jendela terbaik dan tetangganya.
Model: BAAI/bge-m3 (dense) dan BAAI/bge-reranker-v2-m3 (cross-encoder).
"""
import argparse, json, re

WIN, STEP = 1200, 1000
HEAD = 250


def windows(text):
    if len(text) <= WIN:
        return [(0, len(text))]
    out, i = [], 0
    while i < len(text):
        out.append((i, min(i + WIN, len(text))))
        if i + WIN >= len(text):
            break
        i += STEP
    return out


class Mock:
    """Skor = jumlah kata klaim yang muncul (menguji alur, bukan kualitas)."""
    def dense(self, q, ps): return [self._s(q, p) for p in ps]
    def cross(self, q, ps): return [self._s(q, p) for p in ps]
    @staticmethod
    def _s(q, p):
        qs = set(re.findall(r"\w+", q.lower()))
        return float(len(qs & set(re.findall(r"\w+", p.lower()))))


class HF:
    def __init__(self, need_dense, need_cross):
        import torch
        self.torch = torch
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.dev = dev
        if need_dense:
            from sentence_transformers import SentenceTransformer
            self.emb = SentenceTransformer("BAAI/bge-m3", device=dev)
            self.emb.max_seq_length = 512
            if dev == "cuda":
                self.emb.half()
        if need_cross:
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            self.tok = AutoTokenizer.from_pretrained("BAAI/bge-reranker-v2-m3")
            self.rr = AutoModelForSequenceClassification.from_pretrained("BAAI/bge-reranker-v2-m3").to(dev).eval()
            if dev == "cuda":
                self.rr.half()

    def dense(self, q, ps):
        e = self.emb.encode([q] + ps, batch_size=32, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
        return (e[1:] @ e[0]).tolist()

    def cross(self, q, ps):
        out = []
        with self.torch.no_grad():
            for i in range(0, len(ps), 16):
                b = self.tok([[q, p] for p in ps[i:i + 16]], padding=True, truncation=True, max_length=512, return_tensors="pt").to(self.dev)
                out += self.rr(**b).logits.view(-1).float().cpu().tolist()
        return out


def page_scores(fn, q, pages):
    """Skor jendela terbaik per halaman. Kembalikan (skor_halaman, indeks_jendela_terbaik, daftar_jendela)."""
    flat, owner = [], []
    wins = []
    for i, pg in enumerate(pages):
        w = windows(pg["text"])
        wins.append(w)
        for a, b in w:
            flat.append(pg["text"][a:b]); owner.append(i)
    sc = fn(q, flat)
    best, bidx = [float("-inf")] * len(pages), [0] * len(pages)
    k = 0
    for i, w in enumerate(wins):
        for j in range(len(w)):
            if sc[k] > best[i]:
                best[i], bidx[i] = sc[k], j
            k += 1
    return best, bidx, wins


def rank(scores):
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    r = [0] * len(scores)
    for pos, i in enumerate(order):
        r[i] = pos + 1
    return r


def snippet(text, win, j, budget=3500):
    a = win[max(0, j - 1)][0]
    b = win[min(len(win) - 1, j + 1)][1]
    body = text[a:b]
    if a > HEAD:
        body = text[:HEAD] + "\n...\n" + body
    return body[:budget + HEAD + 10]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True)
    ap.add_argument("--mode", choices=["b2", "b3"], required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--backend", choices=["hf", "mock"], default="hf")
    ap.add_argument("--rrf-top", type=int, default=12, help="B3: jumlah kandidat hasil RRF yang dikirim ke cross-encoder")
    a = ap.parse_args()
    recs = [json.loads(l) for l in open(a.pool, encoding="utf-8")]
    m = Mock() if a.backend == "mock" else HF(True, a.mode == "b3")
    with open(a.out, "w", encoding="utf-8") as f:
        for n, r in enumerate(recs, 1):
            pages = r["context"]
            keep = []
            if pages:
                q = r["klaim"]
                ds, di, dw = page_scores(m.dense, q, pages)
                if a.mode == "b2":
                    order = sorted(range(len(pages)), key=lambda i: -ds[i])[: a.k]
                    keep = [(i, di[i], dw[i]) for i in order]
                else:
                    rb = list(range(1, len(pages) + 1))  # urutan BM25 = urutan kolam
                    rd = rank(ds)
                    fused = [1 / (60 + rb[i]) + 1 / (60 + rd[i]) for i in range(len(pages))]
                    cand = sorted(range(len(pages)), key=lambda i: -fused[i])[: a.rrf_top]
                    sub = [pages[i] for i in cand]
                    cs, ci, cw = page_scores(m.cross, q, sub)
                    order = sorted(range(len(sub)), key=lambda t: -cs[t])[: a.k]
                    keep = [(cand[t], ci[t], cw[t]) for t in order]
            ctx = []
            for i, j, w in keep:
                pg = pages[i]
                ctx.append({"file": pg["file"], "periode": pg["periode"], "halaman": pg["halaman"],
                            "audited": pg.get("audited", ""), "text": snippet(pg["text"], w, j)})
            f.write(json.dumps({**{k: v for k, v in r.items() if k != "context"}, "context": ctx}, ensure_ascii=False) + "\n")
            if n % 20 == 0:
                print(f"  {n}/{len(recs)}", flush=True)
    print(f"{len(recs)} query -> {a.out} (mode {a.mode}, k={a.k})")


if __name__ == "__main__":
    main()
