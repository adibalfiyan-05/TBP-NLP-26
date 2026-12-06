"""Hitung metrik verifikator dari prediksi.

  python src/eval_verdict.py runs/pred_b1f.jsonl --split test
"""
import argparse, csv, json, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V = ["SUPPORTED", "REFUTED", "NOT_ENOUGH_EVIDENCE"]


def f1_macro(gold, pred):
    scores = {}
    for c in V:
        tp = sum(1 for g, p in zip(gold, pred) if g == c and p == c)
        fp = sum(1 for g, p in zip(gold, pred) if g != c and p == c)
        fn = sum(1 for g, p in zip(gold, pred) if g == c and p != c)
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        scores[c] = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
    return sum(scores.values()) / len(V), scores


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pred")
    ap.add_argument("--split", choices=["dev", "test", "all"], default="all")
    a = ap.parse_args()
    bench = {r["query_id"]: r for r in csv.DictReader(
        (ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig", newline=""))}
    preds = {}
    for line in open(a.pred, encoding="utf-8"):
        d = json.loads(line)
        preds[d["query_id"]] = d
    ids = [q for q in preds if q in bench and (a.split == "all" or bench[q]["split"] == a.split)]
    gold = [bench[q]["verdict"] for q in ids]
    pred = [preds[q]["verdict"] for q in ids]
    f1, per = f1_macro(gold, pred)
    acc = sum(g == p for g, p in zip(gold, pred)) / len(ids)
    print(f"{a.pred}  split={a.split}  n={len(ids)}")
    print(f"Macro-F1 {f1:.3f}   akurasi {acc:.3f}   " + "  ".join(f"F1[{c[:4]}] {per[c]:.2f}" for c in V))
    yakin = [(g, p) for g, p in zip(gold, pred) if p in ("SUPPORTED", "REFUTED")]
    salah = sum(1 for g, p in yakin if g != p)
    print(f"False confident verdict: {salah}/{len(yakin)} = {salah / len(yakin):.2f}" if yakin else "False confident verdict: -")
    nee = [(g, p) for g, p in zip(gold, pred) if g == "NOT_ENOUGH_EVIDENCE"]
    if nee:
        bocor = sum(1 for g, p in nee if p != "NOT_ENOUGH_EVIDENCE")
        print(f"Item NEE yang dijawab yakin: {bocor}/{len(nee)} = {bocor / len(nee):.2f}")
    print("PARSE_ERROR:", sum(1 for p in pred if p == "PARSE_ERROR"))
    # evidence: halaman gold muncul di bukti yang disebut model
    hit = tot = 0
    for q in ids:
        b = bench[q]
        if b["verdict"] == "NOT_ENOUGH_EVIDENCE" or not b["halaman"].isdigit():
            continue
        tot += 1
        ev = (preds[q].get("parsed") or {}).get("evidence") or []
        if any(str(e.get("halaman")) == b["halaman"] for e in ev if isinstance(e, dict)):
            hit += 1
    if tot:
        print(f"Evidence tepat (halaman gold disebut model): {hit}/{tot} = {hit / tot:.2f}")
    for key in ("tipe", "sektor"):
        grp = defaultdict(lambda: [0, 0])
        for q, g, p in zip(ids, gold, pred):
            grp[bench[q][key]][0] += (g == p)
            grp[bench[q][key]][1] += 1
        print(f"Akurasi per {key}: " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in sorted(grp.items())))
    conf = Counter(zip(gold, pred))
    print("Matriks (baris=gold, kolom=pred):")
    cols = V + ["PARSE_ERROR"]
    print(f"{'':<22}" + "".join(f"{c[:8]:>10}" for c in cols))
    for g in V:
        print(f"{g:<22}" + "".join(f"{conf[(g, c)]:>10}" for c in cols))


if __name__ == "__main__":
    main()
