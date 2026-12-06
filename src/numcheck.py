"""Pemeriksa angka deterministik (pasca-LLM): model mengekstrak nilai_dokumen, KODE yang membandingkan dengan klaim.

Aturan (guideline v1.1): klaim berangka PENUH dalam satuan laporan harus sama persis; klaim yang dibulatkan
("Rp68,2 triliun", "Rp2.427 triliun") boleh berbeda setengah satuan digit terakhir. Klaim perbandingan/persen dilewati.

Pemeriksaan tambahan: (a) mata uang pelaporan entitas vs mata uang klaim; (b) bila nilai_dokumen buatan model TIDAK
ditemukan di teks halaman yang diberikan (salah ketik/konversi), pakai angka dari kutipan bukti.

  python src/numcheck.py runs/pred_b1t_v1.jsonl runs/pred_b1t_v1n.jsonl [--cache runs/cache_b1t.jsonl]
"""
import csv, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from query_parser import parse_entity

# Mata uang pelaporan yang sudah diverifikasi dari PDF (atribut registry entitas); entitas lain: tidak diperiksa
CURR = {"E01": "IDR", "E02": "IDR", "E03": "IDR", "E04": "IDR", "E05": "IDR", "E12": "IDR", "E17": "IDR", "E24": "IDR",
        "E29": "IDR", "E16": "USD", "E25": "USD", "E26": "USD"}

MULT = {"triliun": 1e12, "miliar": 1e9, "juta": 1e6, "ribu": 1e3, None: 1.0}
SKIP = re.compile(r"%|persen|naik|turun|lebih (?:dari|tinggi|rendah|besar|kecil)|kurang dari|dibanding|dibandingkan|meningkat|menurun|tumbuh|sama dengan tahun", re.I)


def to_number(s):
    """'54.851.274' -> (54851274.0, desimal=0); '68,2' -> (68.2, 1); '54,836,305' -> (54836305.0, 0)."""
    s = s.strip().strip("().").replace(" ", "")
    if not re.search(r"\d", s):
        return None
    if "," in s and "." in s:
        dec_sep = "," if s.rfind(",") > s.rfind(".") else "."
        th = "." if dec_sep == "," else ","
        s = s.replace(th, "")
        a, b = s.split(dec_sep)
        return float(a + "." + b), len(b)
    sep = "," if "," in s else "." if "." in s else None
    if sep is None:
        return float(s), 0
    parts = s.split(sep)
    if len(parts) > 2 or (len(parts[-1]) == 3 and len(parts[0]) <= 3 and parts[0] != "0"):
        return float("".join(parts)), 0  # pemisah ribuan
    return float(parts[0] + "." + parts[1]), len(parts[1])  # desimal


def parse_claim(klaim):
    """Kembalikan (nilai_mutlak, toleransi_mutlak) atau None bila klaim bukan satu angka mutlak."""
    if SKIP.search(klaim):
        return None
    ms = re.findall(r"(?:Rp|US\$|USD)\s*([\d][\d.,]*)\s*(triliun|miliar|juta|ribu)?", klaim, flags=re.I)
    if len(ms) != 1:
        return None
    num, unit = ms[0]
    unit = unit.lower() or None
    r = to_number(num.rstrip(".,"))
    if r is None:
        return None
    v, dec = r
    m = MULT[unit]
    if dec > 0:
        tol = 0.5 * 10 ** (-dec) * m
    elif unit in ("triliun", "miliar"):
        tol = 0.5 * m
    else:
        tol = 0.0  # angka penuh dalam juta/ribu/rupiah: harus persis
    return v * m, tol + 1e-9 * v * m


def doc_values(s):
    out = []
    for t in re.findall(r"\(?[\d][\d.,]*\)?", str(s)):
        r = to_number(t)
        if r:
            out.append(r[0])
    return out


def cocok(claim_abs, tol, doc_str):
    """True/False jika bisa diputuskan; None jika nilai dokumen tak terbaca."""
    vals = doc_values(doc_str)
    if not vals:
        return None
    best = min(abs(claim_abs - v * s) for v in vals for s in (1.0, 1e3, 1e6, 1e9))
    return best <= tol


def claim_currency(klaim):
    if re.search(r"US\$|USD|dolar", klaim, re.I):
        return "USD"
    if re.search(r"\bRp", klaim):
        return "IDR"
    return None


def digits_in(text):
    return {re.sub(r"\D", "", t) for t in re.findall(r"\d[\d.,]*\d", text or "")}


def periksa(klaim, parsed, konteks=None):
    """-> ('SUPPORTED'|'REFUTED'|None, alasan)."""
    ent, cur = parse_entity(klaim), claim_currency(klaim)
    if ent in CURR and cur and cur != CURR[ent]:
        return "NOT_ENOUGH_EVIDENCE", f"mata uang klaim {cur} != pelaporan {CURR[ent]}"
    pc = parse_claim(klaim)
    if pc is None or not parsed:
        return None, "klaim bukan angka mutlak"
    cl = [c for c in (parsed.get("claims") or []) if isinstance(c, dict) and c.get("nilai_dokumen") not in (None, "", "null")]
    if not cl:
        return None, "model tidak mengekstrak nilai_dokumen"
    nilai = cl[0]["nilai_dokumen"]
    if konteks is not None:  # nilai buatan model harus ada di teks halaman; jika tidak, pakai angka kutipan bukti
        dg = digits_in(konteks)
        if not any(re.sub(r"\D", "", t) in dg for t in re.findall(r"\d[\d.,]*\d", str(nilai))):
            kut = " ".join(str(e.get("kutipan", "")) for e in (parsed.get("evidence") or []) if isinstance(e, dict))
            if doc_values(kut):
                nilai = kut
    ok = cocok(pc[0], pc[1], nilai)
    if ok is None:
        return None, "nilai_dokumen tak terbaca"
    return ("SUPPORTED" if ok else "REFUTED"), f"klaim={pc[0]:.6g} tol={pc[1]:.3g} dok={nilai}"


def main(src, dst, cache=None):
    ctx = {}
    if cache:
        for l in open(cache, encoding="utf-8"):
            d = json.loads(l)
            ctx[d["query_id"]] = " ".join(c["text"] for c in d["context"])
    gold = {r["query_id"]: r for r in csv.DictReader(open(Path(__file__).resolve().parent.parent / "benchmark" / "queries_all.csv", encoding="utf-8-sig"))}
    n = flips = 0
    with open(dst, "w", encoding="utf-8") as f:
        for line in open(src, encoding="utf-8"):
            p = json.loads(line)
            if p["verdict"] in ("SUPPORTED", "REFUTED"):
                v, why = periksa(gold[p["query_id"]]["klaim"], p.get("parsed"), ctx.get(p["query_id"]) if cache else None)
                if v:
                    n += 1
                    if v != p["verdict"]:
                        flips += 1
                        p["verdict_llm"], p["verdict"], p["numcheck"] = p["verdict"], v, why
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print(f"numcheck berlaku pada {n} query, mengubah verdict {flips} -> {dst}")


if __name__ == "__main__":
    a = sys.argv[1:]
    cache = a[a.index("--cache") + 1] if "--cache" in a else None
    main(a[0], a[1], cache)
