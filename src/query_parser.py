"""Ekstraksi entitas dan periode dari teks klaim (tanpa membaca label benchmark), serta tanggal rilis dokumen.

Dipakai untuk filter metadata tanpa 'bocoran' label (b1p) dan filter temporal (b1t).
  python src/query_parser.py          # uji akurasi terhadap benchmark/queries_all.csv
"""
import csv, re, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# alias huruf kecil -> entity_id; yang lebih panjang dicocokkan lebih dulu
ALIAS = {
    "E01": ["bank central asia", "bbca", "bca"],
    "E02": ["bank rakyat indonesia", "bbri", "bri"],
    "E03": ["bank mandiri", "bmri", "mandiri"],
    "E04": ["bank negara indonesia", "bbni", "bni"],
    "E05": ["bank syariah indonesia", "bris", "bsi"],
    "E06": ["cimb niaga", "bnga"],
    "E07": ["bank tabungan negara", "bbtn", "btn"],
    "E08": ["bank danamon", "danamon", "bdmn"],
    "E09": ["ocbc nisp", "nisp"],
    "E10": ["pan indonesia", "panin", "pnbn"],
    "E11": ["bank mega", "mega"],
    "E12": ["bank jateng", "jawa tengah"],
    "E13": ["bank jatim", "jawa timur", "bjtm"],
    "E14": ["btpn syariah", "btps"],
    "E15": ["bank jago", "arto"],
    "E16": ["adaro energy", "adaro", "adro"],
    "E17": ["bukit asam", "ptba"],
    "E18": ["indo tambangraya", "itmg"],
    "E19": ["bayan resources", "bayan", "byan"],
    "E20": ["harum energy", "harum", "hrum"],
    "E21": ["indika energy", "indika", "indy"],
    "E22": ["bumi resources", "bumi", "bumi resources"],
    "E23": ["alamtri minerals", "adaro minerals", "admr"],
    "E24": ["aneka tambang", "antam", "antm"],
    "E25": ["vale indonesia", "vale", "inco"],
    "E26": ["merdeka copper gold", "mdka"],
    "E27": ["timah", "tins"],
    "E28": ["merdeka battery materials", "mbma"],
    "E29": ["trimegah bangun persada", "nckl"],
    "E30": ["amman mineral", "ammn", "amman"],
}
_PAIRS = sorted(((a, e) for e, al in ALIAS.items() for a in al), key=lambda x: -len(x[0]))

BULAN = {"januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6, "juli": 7, "agustus": 8,
         "september": 9, "oktober": 10, "november": 11, "desember": 12}
_Q = {3: "Q1", 6: "Q2", 9: "Q3", 12: "FY"}


def parse_entity(klaim):
    t = " " + re.sub(r"[^\w\s]", " ", klaim.lower()) + " "
    for alias, ent in _PAIRS:
        if f" {alias} " in t:
            return ent
    return None


def parse_periods(klaim):
    """Semua periode yang disebut, berbentuk 'YYYY-FY|Q1|Q2|Q3', urut kemunculan."""
    t = klaim.lower()
    found = []
    for m in re.finditer(r"\b(\d{1,2})\s+(" + "|".join(BULAN) + r")\s+(20\d\d)", t):
        mo = BULAN[m[2]]
        if mo in _Q:
            found.append((m.start(), f"{m[3]}-{_Q[mo]}"))
    pola = [
        (r"(?:kuartal|triwulan)\s*(?:i|1)\b\D{0,6}(20\d\d)", "Q1"), (r"(?:kuartal|triwulan)\s*(?:ii|2)\b\D{0,6}(20\d\d)", "Q2"),
        (r"(?:kuartal|triwulan)\s*(?:iii|3)\b\D{0,6}(20\d\d)", "Q3"), (r"semester\s*(?:i|1)\b\D{0,6}(20\d\d)", "Q2"),
        (r"(?:sembilan bulan|9 bulan)\D{0,12}(20\d\d)", "Q3"), (r"(?:tahun|fy)\s*(?:buku\s*)?(20\d\d)", "FY"),
    ]
    for p, q in pola:
        for m in re.finditer(p, t):
            found.append((m.start(), f"{m[1]}-{q}"))
    found.sort()
    return [p for _, p in found]


def parse_period(klaim):
    """Periode utama klaim: periode paling akhir (yang dibandingkan dengan periode awal), atau None."""
    ps = parse_periods(klaim)
    if not ps:
        m = re.search(r"\b(20\d\d)\b", klaim)  # tahun polos -> tahun buku penuh
        return f"{m[1]}-FY" if m else None
    return max(ps, key=lambda p: (int(p[:4]), {"Q1": 1, "Q2": 2, "Q3": 3, "FY": 4}[p[5:]]))


def rilis(periode):
    """Perkiraan tanggal rilis laporan: akhir periode + 3 bulan (konvensi as_of benchmark)."""
    m = re.match(r"(\d{4})-(FY|Q[1-3])$", periode or "")
    if not m:
        return None
    mo, d = {"FY": (12, 31), "Q1": (3, 31), "Q2": (6, 30), "Q3": (9, 30)}[m[2]]
    mo += 3
    y = int(m[1]) + (mo - 1) // 12
    mo = (mo - 1) % 12 + 1
    nxt = dt.date(y + (mo == 12), mo % 12 + 1, 1)
    return nxt - dt.timedelta(days=1)


def sudah_rilis(periode, as_of):
    r = rilis(periode)
    return r is not None and r <= dt.date.fromisoformat(as_of)


if __name__ == "__main__":
    rows = list(csv.DictReader((ROOT / "benchmark" / "queries_all.csv").open(encoding="utf-8-sig")))
    e_ok = sum(parse_entity(r["klaim"]) == r["entity_id"] for r in rows)
    pr = [r for r in rows if r["periode_dokumen"] not in ("", "-")]
    p_ok = sum(parse_period(r["klaim"]) == r["periode_dokumen"] for r in pr)
    print(f"entitas benar : {e_ok}/{len(rows)}")
    print(f"periode benar : {p_ok}/{len(pr)} (query dengan periode_dokumen berlabel)")
    for r in rows:
        e, p = parse_entity(r["klaim"]), parse_period(r["klaim"])
        if e != r["entity_id"] or (r["periode_dokumen"] not in ("", "-") and p != r["periode_dokumen"]):
            print(f"  {r['query_id']} ent {e}/{r['entity_id']} per {p}/{r['periode_dokumen']} | {r['klaim'][:90]}")
