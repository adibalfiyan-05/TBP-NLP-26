"""Bangkitkan data latih (klaim berlabel) dari 14 entitas yang TIDAK dipakai benchmark, untuk QLoRA (B5) dan ablasi A4.

Label dihitung dengan aturan dari baris laporan (bukan oleh LLM): SUPPORTED, REFUTED (angka salah atau arah dibalik),
NOT_ENOUGH_EVIDENCE (belum rilis pada as_of, periode tak ada, atau beda mata uang).
Prompt identik dengan inferensi (verify.build_messages), konteks hasil BM25 terfilter seperti B3/B4.

  python src/make_train.py --n 600
Keluaran: data/train/train.jsonl, val.jsonl (entitas ditahan, uji OOD), train_meta.csv, audit_sample.csv (30 baris untuk dicek manual)
"""
import argparse, csv, json, random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from numcheck import to_number                      # noqa: E402
from query_parser import rilis, parse_period, sudah_rilis  # noqa: E402

VAL_ENT = {"E14", "E23", "E27"}                     # entitas yang ditahan untuk validasi/OOD
NUM = r"\(?\d{1,3}(?:[.,]\d{3})+\)?"
METRICS = {  # kunci: (regex label, nama di klaim, jenis); lookahead mengecualikan subtotal (lancar, jangka pendek, atribusi, dst.)
    "aset": (r"(?:total aset|jumlah aset|total assets)(?!\s*(?:lancar|tidak|non|tetap|lain|keuangan|produktif|pajak|current|noncurrent|financial|other|beroperasi|neto|bersih|dan|and|sebelum))", "Total aset", "neraca"),
    "liabilitas": (r"(?:total liabilitas|jumlah liabilitas|total liabilities)(?!\s*(?:jangka|pendek|panjang|lancar|current|non|keuangan|sewa|imbalan|dan|and|lain|other|komitmen|kontinjensi|administratif|commitment|contingen))", "Total liabilitas", "neraca"),
    "ekuitas": (r"(?:total ekuitas|jumlah ekuitas|total equity)(?!\s*(?:yang|attributable|kepada|non|neto|dan|and|bersih|pemilik|entitas))", "Total ekuitas", "neraca"),
    "lsp": (r"(?:laba sebelum (?:beban )?pajak(?: penghasilan)?|profit before (?:income )?tax)(?!\s*(?:per|dari|operasi|before|from))", "Laba sebelum pajak penghasilan", "laba"),
    "laba_induk": (r"(?:dapat diatribusikan kepada|diatribusikan kepada|attributable to)\s*:?\s*(?:pemilik entitas induk|owners of the parent(?: entity)?|equity holders of the parent(?: entity)?)(?!\s*(?:per|dan|and))", "Laba bersih", "laba"),
    "laba": (r"(?:laba tahun berjalan|laba periode berjalan|profit for the (?:year|period))(?!\s*(?:yang|attributable|diatribusikan|per|dapat|bersih|neto|dari|before|from))", "Laba tahun berjalan", "laba"),
}
UNITS = [  # (pola di kepala halaman, pengali, mata uang, nama satuan)
    (r"rp juta|rp million|million rp|rp\s*jt", 1e6, "IDR", "jutaan Rp"),
    (r"rp ribu|rp thousand|thousand rp", 1e3, "IDR", "ribuan Rp"),
    (r"dalam jutaan rupiah|in millions of rupiah|jutaan rupiah", 1e6, "IDR", "jutaan Rp"),
    (r"dalam ribuan rupiah|in thousands of rupiah|ribuan rupiah", 1e3, "IDR", "ribuan Rp"),
    (r"dalam jutaan (?:dolar|united states|us)|in millions of (?:us|united states) dollar", 1e6, "USD", "jutaan US$"),
    (r"dalam ribuan (?:dolar|united states|us)|in thousands of (?:us|united states) dollar|ribuan dolar", 1e3, "USD", "ribuan US$"),
    (r"dalam (?:united states|us|dolar amerika)[^,;)]{0,20}dollars?|expressed in (?:united states|us) dollars?|dinyatakan dalam (?:united states|us|dolar amerika)|disajikan dalam dolar as|us\$\s+us\$", 1.0, "USD", "US$"),
]


PARENT_ONLY = re.compile(r"(?:posisi keuangan|laba rugi|penghasilan komprehensif|keuangan|statements? of (?:financial position|profit or loss)|financial information)[^.]{0,60}(?:entitas induk|parent (?:entity|company))(?!\\s+(?:dan|and))|(?:entitas induk|parent (?:entity|company)) (?:saja|only)|informasi (?:keuangan )?tambahan|supplementary information|condensed financial information of the parent", re.I)


def parent_only(text):
    return bool(PARENT_ONLY.search(" ".join(text[:700].split())))


FILE_UNIT = {}  # satuan per dokumen, dipinjam bila pecahan halaman tidak membawa header


def unit_of(text):
    head = text[:1200].lower()
    for pat, mult, cur, name in UNITS:
        if re.search(pat, head):
            return mult, cur, name
    return None


def unit_for(c):
    u = unit_of(c["text"])
    if u:
        FILE_UNIT.setdefault(c["file"], u)
        return u
    return FILE_UNIT.get(c["file"])


def find_metric(flat, key):
    lab = METRICS[key][0]
    m = re.search(lab + r"[^\d(]{0,25}(" + NUM + r")[^\d(]{1,12}(" + NUM + r")", flat, flags=re.I)
    if not m:
        return None
    a, b = to_number(m[1].strip("()")), to_number(m[2].strip("()"))
    if not a or not b or a[0] <= 0 or b[0] <= 0:
        return None
    return a[0], b[0], m.group(0)[:120]


def _id(x, d):
    return f"{x:,.{d}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def fmt_amount(absval, cur, rnd=True):
    """Teks jumlah dalam gaya klaim (dibulatkan seperti kebiasaan analis)."""
    if cur == "IDR":
        return f"Rp{_id(absval/1e12, 1)} triliun" if absval >= 1e12 else f"Rp{_id(absval/1e9, 0)} miliar"
    return f"US${_id(absval/1e9, 1)} miliar" if absval >= 1e9 else f"US${_id(absval/1e6, 0)} juta"


def fmt_exact(v, mult, cur):
    """Klaim angka penuh persis seperti di laporan (dipakai untuk jebakan baris: selisih kecil tidak boleh tersamar oleh pembulatan)."""
    if cur == "IDR":
        return f"Rp{_id(v, 0)} juta" if mult == 1e6 else f"Rp{_id(v, 0)} ribu"
    return f"US${_id(v, 0)}" if mult == 1.0 else (f"US${_id(v, 0)} ribu" if mult == 1e3 else f"US${_id(v, 0)} juta")


def tgl(periode, kind):
    y, q = int(periode[:4]), periode[5:]
    if kind == "neraca":
        return {"FY": f"per 31 Desember {y}", "Q1": f"per 31 Maret {y}", "Q2": f"per 30 Juni {y}", "Q3": f"per 30 September {y}"}[q]
    return {"FY": f"tahun {y}", "Q1": f"kuartal I {y}", "Q2": f"semester I {y}", "Q3": f"sembilan bulan {y}"}[q]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=600)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--max-chars", type=int, default=6000, help="panjang maks teks per halaman konteks (logit 152k kosakata membatasi panjang latihan di T4; 1500-2000 untuk QLoRA)")
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    import verify
    from make_retrieval_cache import nama_entitas
    from bm25 import Index

    used = {r["entity_id"] for r in csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig"))}
    names = nama_entitas()
    cand = []  # (chunk, unit, metrik -> (v1, v2, kutipan))
    ada = set()  # (entitas, periode) yang punya dokumen di korpus
    for line in (ROOT / "data" / "processed" / "chunks.jsonl").open(encoding="utf-8"):
        c = json.loads(line)
        ada.add((c["entity_id"], c["periode"]))
        if c["entity_id"] in used or not c.get("stmt") or not re.match(r"\d{4}-(FY|Q[1-3])$", c["periode"]):
            continue
        if parent_only(c["text"]):
            continue
        u = unit_for(c)
        if not u:
            continue
        flat = " ".join(c["text"].split())
        found = {k: r for k in METRICS if (r := find_metric(flat, k))}
        if "aset" in found and "liabilitas" in found and "ekuitas" in found:  # cek konsistensi neraca
            if abs(found["aset"][0] - found["liabilitas"][0] - found["ekuitas"][0]) > 0.01 * found["aset"][0]:
                continue
        if found:
            cand.append((c, u, found))
    first = {}  # laporan konsolidasian ada di depan; lampiran/catatan (entitas induk, subtotal) di belakang
    for c, _, found in cand:
        for k in found:
            first[(c["file"], k)] = min(first.get((c["file"], k), 10**9), c["halaman"])
    cand = [(c, u, {k: v for k, v in f.items() if first[(c["file"], k)] == c["halaman"]}) for c, u, f in cand]
    cand = [x for x in cand if x[2]]
    print(f"{len(cand)} halaman kandidat dari entitas latih: {sorted({c['entity_id'] for c, _, _ in cand})}")

    idx = Index()
    items = []
    plan = ["SUPPORTED"] * 4 + ["REFUTED"] * 3 + ["NOT_ENOUGH_EVIDENCE"] * 3
    rnd.shuffle(cand)
    seen = set()
    for c, (mult, cur, uname), found in cand * 3:  # 3 putaran: variasi klaim berbeda dari halaman yang sama (dideduplikasi)
        for key, (v1, v2, kut) in found.items():
            if len(items) >= a.n * 4:
                break
            label, nama, kind = METRICS[key]
            ent, per = c["entity_id"], c["periode"]
            absv = v1 * mult
            r_date = rilis(per)
            as_of_ok = r_date.isoformat()
            typ = rnd.choice(plan)
            # jebakan baris: angka klaim ADA di halaman tetapi milik baris lain (laba total vs induk; aset vs liabilitas, dst.)
            pair = {"laba": "laba_induk", "laba_induk": "laba"}.get(key)
            other_keys = [k for k in found if k != key and (k == pair or (kind == "neraca" and METRICS[k][2] == "neraca"))]
            other_keys = [k for k in other_keys if abs(found[k][0] - v1) > 0.0005 * v1]
            trap = bool(other_keys) and rnd.random() < (0.55 if pair in found else 0.3)
            sfx = " yang diatribusikan ke pemilik entitas induk" if key == "laba_induk" else ""
            if trap:
                ok_ = rnd.random() < 0.4
                use = v1 if ok_ else found[rnd.choice(other_keys)][0]
                nk = fmt_exact(use, mult, cur)
                klaim = f"{nama} {names.get(ent, ent)} {tgl(per, kind)}{sfx} sebesar {nk}."
                verdict, abst, as_of = ("SUPPORTED" if ok_ else "REFUTED"), "", as_of_ok
            elif typ == "SUPPORTED":
                if rnd.random() < 0.65:
                    klaim, nk = f"{nama} {names.get(ent, ent)} {tgl(per, kind)}{sfx} sebesar {fmt_amount(absv, cur, True)}.", fmt_amount(absv, cur, True)
                else:
                    naik = v1 > v2
                    klaim, nk = f"{nama} {names.get(ent, ent)} {tgl(per, kind)} {'naik' if naik else 'turun'} dibanding periode pembanding.", "naik" if naik else "turun"
                verdict, abst, as_of = "SUPPORTED", "", as_of_ok
            elif typ == "REFUTED":
                if rnd.random() < 0.6:
                    f = rnd.choice([0.7, 0.8, 0.85, 1.15, 1.25, 1.4])
                    nk = fmt_amount(absv * f, cur, True)
                    if nk == fmt_amount(absv, cur, True):
                        continue
                    klaim = f"{nama} {names.get(ent, ent)} {tgl(per, kind)}{sfx} sebesar {nk}."
                else:
                    naik = v1 > v2
                    nk = "turun" if naik else "naik"
                    klaim = f"{nama} {names.get(ent, ent)} {tgl(per, kind)} {nk} dibanding periode pembanding."
                verdict, abst, as_of = "REFUTED", "", as_of_ok
            else:
                sub = rnd.choice(["temporal", "periode", "mata_uang"])
                if sub == "temporal":
                    nk = fmt_amount(absv, cur, True)
                    klaim = f"{nama} {names.get(ent, ent)} {tgl(per, kind)}{sfx} sebesar {nk}."
                    as_of = (r_date.replace(year=r_date.year - 1) if rnd.random() < 0.5 else r_date.replace(day=1)).isoformat()
                    if as_of >= as_of_ok:
                        continue
                    abst = f"Laporan periode {per} belum terbit pada tanggal acuan {as_of}."
                elif sub == "periode":
                    y = int(per[:4]) + rnd.choice([1, 2])
                    if (ent, f"{y}-FY") in ada:
                        continue  # periode itu justru ada di korpus
                    nk = fmt_amount(absv, cur, True)
                    klaim = f"{nama} {names.get(ent, ent)} {tgl(f'{y}-FY', kind)} sebesar {nk}."
                    as_of = f"{y + 1}-03-31" if y <= 2025 else "2026-11-24"
                    abst = f"Tidak ada laporan untuk periode {y}-FY dalam dokumen yang tersedia."
                else:
                    other = "USD" if cur == "IDR" else "IDR"
                    nk = fmt_amount(absv, other, True)
                    klaim = f"{nama} {names.get(ent, ent)} {tgl(per, kind)}{sfx} sebesar {nk}."
                    as_of, abst = as_of_ok, f"Klaim dalam {'Dolar AS' if other == 'USD' else 'Rupiah'} tetapi laporan dalam {'Dolar AS' if cur == 'USD' else 'Rupiah'}, tanpa kurs."
                verdict = "NOT_ENOUGH_EVIDENCE"
                sub_t = sub
            # konteks seperti B3/B4: BM25 terfilter + temporal (teks dimuat sekali di akhir)
            pe = parse_period(klaim)
            if verdict != "NOT_ENOUGH_EVIDENCE" and pe != per:
                continue  # parser tidak membaca periode klaim seperti yang dimaksud
            hits = idx.search(klaim, a.k, ent, pe, 0.5, True) if (pe and sudah_rilis(pe, as_of)) else []
            ctx = [m for m, _ in hits]
            rec_entity = names.get(ent, ent)
            has_gold = any(x["file"] == c["file"] and x["halaman"] == c["halaman"] for x in ctx)
            if verdict != "NOT_ENOUGH_EVIDENCE" and not has_gold:
                continue  # jangan ajarkan menjawab tanpa bukti di konteks
            if verdict == "NOT_ENOUGH_EVIDENCE" and sub_t in ("temporal", "periode"):
                ctx = []
            ev = [{"file": c["file"], "halaman": c["halaman"], "kutipan": kut[:90]}] if verdict != "NOT_ENOUGH_EVIDENCE" else []
            nd = f"{v1:,.0f}".replace(",", ".") + f" {uname}" if verdict != "NOT_ENOUGH_EVIDENCE" else ""
            ans = {"verdict": verdict, "claims": [{"teks": klaim.rstrip("."), "nilai_klaim": nk, "nilai_dokumen": nd}], "evidence": ev, "as_of": as_of, "abstain_reason": abst}
            if (klaim, as_of) in seen:
                continue
            seen.add((klaim, as_of))
            items.append({"id": f"TR{len(items):04d}", "entity": ent, "periode": per, "metrik": key, "verdict": verdict,
                          "tipe": (sub_t if verdict == "NOT_ENOUGH_EVIDENCE" else ("jebakan_baris" if trap else "angka/arah")), "klaim": klaim,
                          "as_of": as_of, "entitas": rec_entity, "ctx": ctx, "ans": ans})
    rnd.shuffle(items)
    jeb = [x for x in items if x["tipe"] == "jebakan_baris"][: int(a.n * 0.28)]  # jebakan baris diprioritaskan (maks 28%): angka klaim ada di halaman tetapi milik baris lain
    rest = [x for x in items if x["tipe"] != "jebakan_baris"][: a.n - len(jeb)]
    items = jeb + rest
    rnd.shuffle(items)
    need = {m["chunk_id"] for x in items for m in x["ctx"]}
    texts = {}
    for line in (ROOT / "data" / "processed" / "chunks.jsonl").open(encoding="utf-8"):
        r = json.loads(line)
        if r["chunk_id"] in need:
            texts[r["chunk_id"]] = r["text"]
    for x in items:
        ctx = [{"file": m["file"], "periode": m["periode"], "halaman": m["halaman"], "audited": m.get("audited", ""),
                "text": texts[m["chunk_id"]][: a.max_chars]} for m in x["ctx"]]
        rec = {"query_id": x["id"], "klaim": x["klaim"], "as_of": x["as_of"], "entitas": x["entitas"], "context": ctx}
        x["messages"] = verify.build_messages(rec, "b4", "v1", 0) + [{"role": "assistant", "content": json.dumps(x["ans"], ensure_ascii=False)}]
    out = ROOT / "data" / "train"
    out.mkdir(parents=True, exist_ok=True)
    tr = [x for x in items if x["entity"] not in VAL_ENT]
    va = [x for x in items if x["entity"] in VAL_ENT]
    for name, part in (("train", tr), ("val", va)):
        with (out / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            for x in part:
                f.write(json.dumps({"id": x["id"], "messages": x["messages"]}, ensure_ascii=False) + "\n")
    with (out / "train_meta.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "entity", "periode", "metrik", "verdict", "tipe", "klaim"])
        for x in items: w.writerow([x["id"], x["entity"], x["periode"], x["metrik"], x["verdict"], x["tipe"], x["klaim"]])
    with (out / "audit_sample.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "klaim", "as_of", "label_otomatis", "halaman_sumber", "kutipan", "label_anda"])
        for x in rnd.sample(items, min(30, len(items))):
            ans = x["ans"]
            w.writerow([x["id"], x["klaim"], ans["as_of"], ans["verdict"], (ans["evidence"] or [{}])[0].get("halaman", ""), (ans["evidence"] or [{}])[0].get("kutipan", ""), ""])
    from collections import Counter
    print(f"train {len(tr)}, val {len(va)} | verdict {dict(Counter(x['verdict'] for x in items))} | entitas {len({x['entity'] for x in items})}")


if __name__ == "__main__":
    main()
