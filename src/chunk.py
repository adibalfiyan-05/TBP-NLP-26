"""Ubah data/processed/pages/*.jsonl menjadi data/processed/chunks.jsonl.

Satu halaman PDF = satu chunk. Halaman panjang (> MAX_CHARS) dipecah di batas baris,
semua pecahan membawa nomor halaman yang sama. Halaman kosong dilewati.

Jalankan: python src/chunk.py
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "data" / "processed" / "pages"
OUT = ROOT / "data" / "processed" / "chunks.jsonl"
DOCS = ROOT / "registry" / "documents.csv"
MAX_CHARS = 6000
MIN_CHARS = 30


def load_docs():
    docs = {}
    if DOCS.exists():
        with DOCS.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                docs[Path(r["path"]).stem] = r
    return docs


def split_text(text):
    if len(text) <= MAX_CHARS:
        return [text]
    parts, cur = [], []
    size = 0
    for line in text.split("\n"):
        if size + len(line) + 1 > MAX_CHARS and cur:
            parts.append("\n".join(cur))
            cur, size = [], 0
        cur.append(line)
        size += len(line) + 1
    if cur:
        parts.append("\n".join(cur))
    return parts


def main():
    docs = load_docs()
    files = sorted(PAGES.glob("*.jsonl"))
    if not files:
        sys.exit(f"Tidak ada file di {PAGES}. Jalankan src/ingest.py dulu.")
    n_chunks = n_skip = 0
    with OUT.open("w", encoding="utf-8") as out:
        for fp in files:
            stem = fp.name[: -len(".jsonl")]
            meta = docs.get(stem, {})
            for line in fp.open(encoding="utf-8"):
                r = json.loads(line)
                text = r.get("text", "").strip()
                if len(text) < MIN_CHARS:
                    n_skip += 1
                    continue
                for i, part in enumerate(split_text(text)):
                    out.write(json.dumps({
                        "chunk_id": f"{stem}#p{r['page']}" + (f"-{i+1}" if i else ""),
                        "file": stem + ".pdf",
                        "entity_id": r.get("entity_id") or meta.get("entity_id", ""),
                        "periode": r.get("periode") or meta.get("periode", ""),
                        "halaman": r["page"],
                        "audited": meta.get("audited", ""),
                        "stmt": 1 if (r.get("is_balance_sheet") or r.get("is_income_statement")) else 0,
                        "text": part,
                    }, ensure_ascii=False) + "\n")
                    n_chunks += 1
    print(f"{len(files)} dokumen -> {n_chunks} chunk ({n_skip} halaman kosong dilewati) -> {OUT}")


if __name__ == "__main__":
    main()
