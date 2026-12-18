"""Sensitivitas T-015 (query TEST, label terkunci): dampak bila label SUPPORTED diganti REFUTED (usul annotator B).

  python scripts/sensitivitas_t015.py
Label di benchmark TIDAK diubah. Skrip hanya menghitung ulang metrik test dari runs/test/pred_*.jsonl
dengan dua versi label T-015, supaya keputusan (mempertahankan atau mengadjudikasi) bisa dicatat dengan dampaknya.
Menulis reports/sensitivitas_t015.md.
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from eval_verdict import f1_macro  # noqa: E402

QID, ALT = "T-015", "REFUTED"
bench = {r["query_id"]: r for r in csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig", newline=""))}
if QID not in bench:
    sys.exit(f"{QID} tidak ada di queries_all.csv")
asli = bench[QID]["verdict"]
rows = []
for f in sorted((ROOT / "runs" / "test").glob("pred_*.jsonl")):
    p = {d["query_id"]: d["verdict"] for d in map(json.loads, f.open(encoding="utf-8")) if "verdict" in d}
    ids = [q for q in p if q in bench and bench[q]["split"] == "test"]
    if QID not in ids:
        continue
    gold = [bench[q]["verdict"] for q in ids]
    pr = [p[q] for q in ids]
    gold2 = [ALT if q == QID else bench[q]["verdict"] for q in ids]
    f_a, _ = f1_macro(gold, pr)
    f_b, _ = f1_macro(gold2, pr)
    a_a = sum(g == x for g, x in zip(gold, pr)) / len(ids)
    a_b = sum(g == x for g, x in zip(gold2, pr)) / len(ids)
    rows.append([f.stem, len(ids), p[QID], f"{f_a:.3f}", f"{f_b:.3f}", f"{a_a:.3f}", f"{a_b:.3f}", f"{a_b - a_a:+.3f}"])
md = [f"# Sensitivitas {QID}", "",
      f"Label terkunci di benchmark: **{asli}** (total laba, +25,17%). Usul annotator B: **{ALT}** (laba induk, +18,51%, sesuai Aturan #3 panduan). "
      "Label tidak diubah oleh skrip ini. Tabel menunjukkan metrik test bila label diganti.", "",
      "| berkas | n test | verdict sistem utk T-015 | F1 (label asli) | F1 (label usul) | akurasi asli | akurasi usul | selisih akurasi |", "|---|---|---|---|---|---|---|---|"]
md += ["| " + " | ".join(map(str, r)) + " |" for r in rows] or ["| (tidak ada berkas runs/test/pred_*.jsonl yang memuat T-015) |||||||"]
(ROOT / "reports").mkdir(exist_ok=True)
(ROOT / "reports" / "sensitivitas_t015.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
