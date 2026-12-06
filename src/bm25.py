"""BM25 untuk chunk halaman (B1). Murni scikit-learn + scipy, tanpa GPU.

Bangun indeks :  python src/bm25.py build
Uji cepat     :  python src/bm25.py cari "laba bersih entitas induk" --entitas E01 --periode 2024-FY

Tokenisasi menormalkan angka: 54.836.305 dan 54,836,305 sama-sama menjadi 54836305,
sehingga format Indonesia dan Inggris saling cocok.
"""
import argparse, json, pickle, re, sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from sklearn.feature_extraction.text import CountVectorizer

ROOT = Path(__file__).resolve().parent.parent
CHUNKS = ROOT / "data" / "processed" / "chunks.jsonl"
INDEX_DIR = ROOT / "data" / "processed" / "bm25"
K1, B = 1.5, 0.75
TOKEN = re.compile(r"\d{1,3}(?:[.,]\d{3})+|\w+")
NUMGROUP = re.compile(r"^\d{1,3}(?:[.,]\d{3})+$")


def tokenize(text):
    out = []
    for t in TOKEN.findall(text.lower()):
        if NUMGROUP.match(t):
            t = re.sub(r"[.,]", "", t)
        out.append(t)
    return out


STOP = set("""rp triliun miliar juta ribu tahun periode sebesar sebesar adalah yang ke dibanding naik turun lebih
dari per pada dan di untuk kurang telah akan mencapai sekitar atas dengan saja nilai angka bank pt tbk persen""".split())
SINONIM = [
    ("laba bersih", "laba tahun berjalan laba periode berjalan net income profit for the year"),
    ("diatribusikan", "pemilik entitas induk owners of the parent"),
    ("entitas induk", "pemilik entitas induk owners of the parent"),
    ("total aset", "jumlah aset total assets"),
    ("beban umum dan administrasi", "general and administrative"),
    ("pendapatan", "revenue penjualan"),
    ("simpanan nasabah", "deposits from customers"),
    ("laba sebelum pajak", "income before tax profit before income tax"),
    ("sembilan bulan", "30 september nine-month"),
]


def expand(query):
    q = query.lower()
    q = re.sub(r"\brp\s?(?=\d)", " ", q)             # "Rp54,8" -> "54,8"
    q = re.sub(r"\b\d+[,.]\d{1,2}\b", " ", q)         # angka pembulatan (54,8) tidak ada di dokumen
    tambahan = []
    for kunci, t in SINONIM:
        if kunci in q:
            tambahan += [w for w in t.split() if w not in tambahan]
    kata = [w.strip(".,") for w in re.findall(r"[\w.,]+", q)]
    kata = [w for w in kata if w and w not in STOP]
    return " ".join(kata + tambahan)


def build():
    if not CHUNKS.exists():
        sys.exit(f"{CHUNKS} tidak ada. Jalankan python src/chunk.py dulu.")
    meta, texts = [], []
    with CHUNKS.open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            texts.append(r.pop("text"))
            meta.append(r)
    print(f"{len(texts)} chunk dibaca, membangun indeks ...")
    cv = CountVectorizer(analyzer=tokenize, dtype=np.float32)
    tf = cv.fit_transform(texts).tocsc()
    dl = np.asarray(tf.sum(axis=1)).ravel()
    avgdl = float(dl.mean())
    df = np.diff(tf.indptr)
    n = tf.shape[0]
    idf = np.log(1 + (n - df + 0.5) / (df + 0.5)).astype(np.float32)
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    sp.save_npz(INDEX_DIR / "tf.npz", tf)
    np.save(INDEX_DIR / "dl.npy", dl)
    np.save(INDEX_DIR / "idf.npy", idf)
    with (INDEX_DIR / "meta.pkl").open("wb") as f:
        pickle.dump({"meta": meta, "vocab": cv.vocabulary_, "avgdl": avgdl}, f)
    print(f"selesai: kosakata {len(cv.vocabulary_)}, rata-rata panjang {avgdl:.0f} token -> {INDEX_DIR}")


class Index:
    def __init__(self, folder=INDEX_DIR):
        self.tf = sp.load_npz(folder / "tf.npz").tocsc()
        self.dl = np.load(folder / "dl.npy")
        self.idf = np.load(folder / "idf.npy")
        with (folder / "meta.pkl").open("rb") as f:
            d = pickle.load(f)
        self.meta, self.vocab, self.avgdl = d["meta"], d["vocab"], d["avgdl"]
        self.stmt = np.array([m.get("stmt", 0) for m in self.meta], dtype=np.float32)
        self.entity = np.array([m["entity_id"] for m in self.meta])
        self.periode = np.array([m["periode"] for m in self.meta])
        self.norm = K1 * (1 - B + B * self.dl / self.avgdl)

    def search(self, query, k=20, entity=None, periode=None, prior=0.0, expand_query=False):
        if expand_query:
            query = expand(query)
        scores = np.zeros(self.tf.shape[0], dtype=np.float32)
        for t in set(tokenize(query)):
            j = self.vocab.get(t)
            if j is None:
                continue
            col = self.tf[:, j]
            rows, tfv = col.indices, col.data
            scores[rows] += self.idf[j] * tfv * (K1 + 1) / (tfv + self.norm[rows])
        if prior:
            scores *= 1 + prior * self.stmt  # dorong halaman laporan inti (neraca, laba rugi)
        if entity is not None:
            scores[self.entity != entity] = 0
        if periode is not None:
            scores[self.periode != periode] = 0
        top = np.argpartition(-scores, min(k, len(scores) - 1))[:k]
        top = top[np.argsort(-scores[top])]
        return [(self.meta[i], float(scores[i])) for i in top if scores[i] > 0]


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    c = sub.add_parser("cari")
    c.add_argument("query")
    c.add_argument("--entitas")
    c.add_argument("--periode")
    c.add_argument("--k", type=int, default=5)
    a = ap.parse_args()
    if a.cmd == "build":
        build()
    else:
        for m, s in Index().search(a.query, a.k, a.entitas, a.periode):
            print(f"{s:7.2f}  {m['file']}  hal {m['halaman']}")


if __name__ == "__main__":
    main()
