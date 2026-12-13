"""Rekap ablasi A1 dan A7: Macro-F1, akurasi, jawaban yakin yang salah, per split (dev dan test).

  python scripts/agg_ablasi.py runs/ablasi
Menulis reports/ablasi_a1_a7.md dan reports/ablasi_a1_a7.csv
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from eval_verdict import f1_macro  # noqa: E402

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/ablasi")
bench = {r["query_id"]: r for r in csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig", newline=""))}
VAR = [("full", "A1 dan A7", "halaman penuh (maks 6000 karakter)"), ("chunk1200", "A1", "potongan tetap 1200 karakter"),
       ("budget3000", "A7", "anggaran 3000 karakter per halaman")]
preds = {}
for v, _, _ in VAR:
    f = folder / f"pred_abl_{v}.jsonl"
    if f.exists():
        preds[v] = {}
        for line in f.open(encoding="utf-8"):
            d = json.loads(line)
            preds[v][d["query_id"]] = d["verdict"]


def hitung(p, split):
    ids = [q for q in p if q in bench and bench[q]["split"] == split]
    gold = [bench[q]["verdict"] for q in ids]
    pr = [p[q] for q in ids]
    f1, _ = f1_macro(gold, pr)
    acc = sum(g == x for g, x in zip(gold, pr)) / len(ids)
    yakin = [(g, x) for g, x in zip(gold, pr) if x in ("SUPPORTED", "REFUTED")]
    fc = sum(g != x for g, x in yakin) / len(yakin) if yakin else float("nan")
    return len(ids), f1, acc, fc


rows = []
for v, ab, desk in VAR:
    if v not in preds:
        continue
    for split in ("dev", "test"):
        n, f1, acc, fc = hitung(preds[v], split)
        flips = ""
        if v != "full" and "full" in preds:
            ids = [q for q in preds[v] if q in preds["full"] and bench[q]["split"] == split]
            flips = sum(preds[v][q] != preds["full"][q] for q in ids)
        rows.append([ab, v, desk, split, n, f"{f1:.3f}", f"{acc:.3f}", "n/a" if fc != fc else f"{fc:.3f}", flips])
head = ["ablasi", "varian", "konteks", "split", "n_query", "macroF1", "akurasi", "jawaban_yakin_salah", "verdict_berbeda_dari_full"]
Path(ROOT / "reports").mkdir(exist_ok=True)
with open(ROOT / "reports" / "ablasi_a1_a7.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(head)
    w.writerows(rows)
md = ["# Ablasi A1 dan A7: bentuk dan anggaran konteks", "",
      "B4 adaptif, greedy, kolam halaman dan model sama; hanya konteks per halaman yang berbeda. Dev (26 query) kecil: selisih di bawah sekitar 0,05 tidak dapat dibedakan dari noise. "
      "Konfigurasi akhir tidak dipilih dari hasil ini.", "",
      "| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]
(ROOT / "reports" / "ablasi_a1_a7.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
print("\n-> reports/ablasi_a1_a7.md, reports/ablasi_a1_a7.csv")
