"""Rekap ablasi A3, A4, A5, A6 dari berkas prediksi yang sudah ada di runs/ (tanpa GPU).

  python scripts/agg_ablasi_a3_a6.py
Menulis reports/ablasi_a3_a6.md dan reports/ablasi_a3_a6.csv.
Tiap varian dinilai terpisah untuk dev dan test. Berkas yang tidak ada dilewati dan dicatat.
Pembanding tiap ablasi adalah konfigurasi lengkapnya; hasil ini tidak dipakai memilih konfigurasi akhir.
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from eval_verdict import f1_macro  # noqa: E402

bench = {r["query_id"]: r for r in csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig", newline=""))}
# (ablasi, varian, deskripsi, berkas, pembanding)
VAR = [
    ("A3", "B4 tanpa pemeriksa", "tanpa numcheck/cek mata uang", "runs/ablasi/pred_abl_nover.jsonl", "B4 lengkap"),
    ("A3", "B4 lengkap", "dengan pemeriksa angka (acuan A3 dan A6)", "runs/pred_b4_adaptive.jsonl", ""),
    ("A4", "B4 tanpa adapter", "model dasar (B4 final)", "runs/test/pred_b4_test.jsonl", ""),
    ("A4", "B5 dengan adapter", "QLoRA adapter-b5-v2 (B5 final)", "runs/test/pred_b5_test.jsonl", "B4 tanpa adapter"),
    ("A5", "B6 tanpa alat", "agen tanpa baca_baris/bandingkan/cek_rilis", "runs/pred_b6_notool.jsonl", "B6 dengan alat"),
    ("A5", "B6 dengan alat", "agen lengkap (planner aturan)", "runs/pred_b6_rule2.jsonl", ""),
    ("A6", "B4 retrieval tetap", "tanpa retry dan repair", "runs/pred_b4_fixed.jsonl", "B4 adaptif"),
    ("A6", "B4 adaptif", "retry bila kecukupan < 0,6 dan repair angka", "runs/pred_b4_adaptive.jsonl", ""),
]


def muat(f):
    p = ROOT / f
    if not p.exists():
        return None
    return {d["query_id"]: d["verdict"] for d in map(json.loads, p.open(encoding="utf-8")) if "verdict" in d}


def hitung(p, split):
    ids = [q for q in p if q in bench and bench[q]["split"] == split]
    gold = [bench[q]["verdict"] for q in ids]
    pr = [p[q] for q in ids]
    f1, _ = f1_macro(gold, pr)
    acc = sum(g == x for g, x in zip(gold, pr)) / len(ids)
    yakin = [(g, x) for g, x in zip(gold, pr) if x in ("SUPPORTED", "REFUTED")]
    fc = sum(g != x for g, x in yakin) / len(yakin) if yakin else float("nan")
    return len(ids), f1, acc, fc


rows, hilang = [], []
for ab, v, desk, f, _ in VAR:
    p = muat(f)
    if p is None:
        hilang.append(f"{ab} {v}: {f}")
        continue
    for split in ("dev", "test"):
        if not any(q in bench and bench[q]["split"] == split for q in p):
            continue
        n, f1, acc, fc = hitung(p, split)
        rows.append([ab, v, desk, split, n, f"{f1:.3f}", f"{acc:.3f}", "n/a" if fc != fc else f"{fc:.3f}", f])
head = ["ablasi", "varian", "deskripsi", "split", "n_query", "macroF1", "akurasi", "jawaban_yakin_salah", "berkas"]
(ROOT / "reports").mkdir(exist_ok=True)
with open(ROOT / "reports" / "ablasi_a3_a6.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh)
    w.writerow(head)
    w.writerows(rows)
md = ["# Ablasi A3 sampai A6", "",
      "Greedy, satu run per varian, dinilai terpisah untuk dev (26 query) dan test (78 query). Selisih di dev di bawah sekitar 0,05 tidak dapat dibedakan dari noise. "
      "Berkas dihasilkan sebelum pembukaan test final (runs/test); hasil ini tidak dipakai memilih konfigurasi akhir.", "",
      "| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]
if hilang:
    md += ["", "Berkas belum ada (varian dilewati):"] + [f"- {h}" for h in hilang]
(ROOT / "reports" / "ablasi_a3_a6.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
