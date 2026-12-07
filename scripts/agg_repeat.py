"""Rekap run berulang: rata-rata dan simpangan baku Macro-F1, akurasi, false confident per konfigurasi.

  python scripts/agg_repeat.py runs/repeat            (folder berisi pred_<config>_s<seed>.jsonl)
Menulis reports/repeatability.md dan reports/repeatability.csv
"""
import csv, json, re, statistics, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from eval_verdict import f1_macro  # noqa: E402

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/repeat")
bench = {r["query_id"]: r for r in csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig", newline=""))}
runs = defaultdict(dict)
for f in sorted(folder.glob("pred_*_s*.jsonl")):
    m = re.match(r"pred_(.+)_s(\d+)\.jsonl", f.name)
    if not m:
        continue
    preds = {}
    for line in f.open(encoding="utf-8"):
        d = json.loads(line)
        preds[d["query_id"]] = d["verdict"]
    ids = [q for q in preds if q in bench and bench[q]["split"] == "test"]
    gold = [bench[q]["verdict"] for q in ids]
    pred = [preds[q] for q in ids]
    f1, _ = f1_macro(gold, pred)
    acc = sum(g == p for g, p in zip(gold, pred)) / len(ids)
    yakin = [(g, p) for g, p in zip(gold, pred) if p in ("SUPPORTED", "REFUTED")]
    fc = sum(g != p for g, p in yakin) / len(yakin) if yakin else float("nan")
    runs[m.group(1)][int(m.group(2))] = (len(ids), f1, acc, fc)


def ms(xs):
    xs = [x for x in xs if x == x]  # buang nan (mis. run tanpa jawaban yakin sama sekali)
    if not xs:
        return (float("nan"), float("nan"))
    return (statistics.mean(xs), statistics.stdev(xs) if len(xs) > 1 else float("nan"))


rows = []
for cfg in sorted(runs):
    seeds = sorted(runs[cfg])
    n = runs[cfg][seeds[0]][0]
    f1m, f1s = ms([runs[cfg][s][1] for s in seeds])
    am, asd = ms([runs[cfg][s][2] for s in seeds])
    fm, fs = ms([runs[cfg][s][3] for s in seeds])
    rows.append([cfg, len(seeds), n, f"{f1m:.3f}", f"{f1s:.3f}", f"{am:.3f}", f"{asd:.3f}", f"{fm:.3f}", f"{fs:.3f}",
                 " / ".join(f"{runs[cfg][s][1]:.3f}" for s in seeds),
                 " / ".join("n/a" if runs[cfg][s][3] != runs[cfg][s][3] else f"{runs[cfg][s][3]:.3f}" for s in seeds)])
head = ["config", "run", "n_query", "macroF1_mean", "macroF1_sd", "akurasi_mean", "akurasi_sd", "false_conf_mean", "false_conf_sd", "macroF1_per_run", "false_conf_per_run"]
Path(ROOT / "reports").mkdir(exist_ok=True)
with open(ROOT / "reports" / "repeatability.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(head)
    w.writerows(rows)
md = ["# Repeatability: run berulang pada subset test", "",
      "Setiap konfigurasi dijalankan beberapa kali dengan seed berbeda (sampling, bukan greedy). Simpangan baku = sampel (n-1).", "",
      "| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]
(ROOT / "reports" / "repeatability.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
print("\n-> reports/repeatability.md, reports/repeatability.csv")
