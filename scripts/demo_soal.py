"""Menjalankan soal benchmark ke aplikasi yang sedang hidup, lalu memilih contoh demo per tingkat.
Langkah: (1) jalankan server:  python -m uvicorn src.api:app --port 8000
         (2) di terminal lain:  python scripts/demo_soal.py
Keluaran: reports/soal_demo.md (soal siap tempel + hasil aplikasi) dan reports/soal_demo_semua.csv
"""
import argparse, csv, glob, json, os, sys, urllib.request
from collections import defaultdict

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:8000")
ap.add_argument("--queries", default=None)
ap.add_argument("--split", default="test")
ap.add_argument("--n", type=int, default=3, help="maks contoh benar & salah per tingkat")
a = ap.parse_args()

TINGKAT = {"satu_langkah": "1. Faktual, mudah", "multi_hop": "2. Perlu berpikir"}
DEFAULT = "3. Competency question (temporal, konflik, bukti tidak cukup)"

qpath = a.queries or next(iter(glob.glob("**/queries_all.csv", recursive=True)), None)
if not qpath: sys.exit("queries_all.csv tidak ditemukan; beri --queries <path>")
rows = list(csv.DictReader(open(qpath, encoding="utf-8-sig")))
cols = list(rows[0].keys())
pick = lambda c: next((x for x in c if x in cols), None)
ID, GOLD = pick(["query_id", "id", "qid"]), pick(["label", "gold", "gold_verdict", "verdict", "label_final"])
TIPE, TXT = pick(["tipe", "type", "tipe_query"]), pick(["klaim", "claim", "query", "teks", "text"])
ASOF, SPL = pick(["tanggal_acuan", "as_of", "tanggal"]), pick(["split", "set", "subset"])
if not (ID and GOLD and TXT):
    sys.exit(f"Kolom tidak terdeteksi. Kolom yang ada: {cols}")
print("Kolom dipakai:", dict(id=ID, gold=GOLD, tipe=TIPE, klaim=TXT, tanggal=ASOF, split=SPL))
if not ASOF: print("PERINGATAN: kolom tanggal acuan tidak ada; aplikasi memakai tanggal hari ini (aturan rilis bisa berbeda)")

def ask(klaim, tgl):
    body = {"klaim": klaim}
    if tgl: body["tanggal_acuan"] = tgl
    req = urllib.request.Request(a.url + "/api/verifikasi", json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=120))

qs = [r for r in rows if not SPL or a.split == "semua" or r.get(SPL, "").strip().lower() == a.split]
try:
    urllib.request.urlopen(a.url + "/api/health", timeout=10)
except Exception as e:
    sys.exit(f"Server tidak terjangkau di {a.url}: {e}\nJalankan dulu: python -m uvicorn src.api:app --port 8000")

res, by = [], defaultdict(lambda: {"ok": [], "bad": []})
for i, r in enumerate(qs, 1):
    tgl = (r.get(ASOF) or "").strip() if ASOF else ""
    out = ask(r[TXT], tgl)
    g, v = r[GOLD].strip(), out.get("verdict", "")
    t = TINGKAT.get(r.get(TIPE, ""), DEFAULT) if TIPE else DEFAULT
    item = dict(query_id=r[ID], tingkat=t, tipe=r.get(TIPE, ""), klaim=r[TXT], tanggal=out.get("tanggal_acuan"), gold=g,
                aplikasi=v, benar=int(g == v), alasan=out.get("alasan", ""), bukti=out.get("bukti", []))
    res.append(item); by[t]["ok" if g == v else "bad"].append(item)
    print(f"[{i}/{len(qs)}] {r[ID]} gold={g} app={v}")

def guess(g, p):
    if g == "NOT_ENOUGH_EVIDENCE": return "Abstain: menjawab padahal bukti tidak cukup"
    if p == "NOT_ENOUGH_EVIDENCE": return "Abstain/retrieval: menolak padahal bukti ada"
    return "Penalaran/ekstraksi: verdict salah"

def blk(items, bad):
    o = []
    for x in items:
        e = (x["bukti"] or [{}])[0]
        o.append(f"**{x['query_id']}** (tanggal acuan {x['tanggal']})\n\n> {x['klaim']}\n\n"
                 f"- label manusia: {x['gold']}; jawaban aplikasi: **{x['aplikasi']}**\n"
                 f"- alasan aplikasi: {x['alasan']}\n- bukti: {e.get('file', '-')} hal. {e.get('halaman', '-')}\n"
                 + (f"- dugaan awal tingkat kesalahan: {guess(x['gold'], x['aplikasi'])} (periksa manual di PDF)\n" if bad else ""))
    return "\n".join(o) or "_tidak ada_\n"

L = ["# Soal demo (tempel klaim ke Asisten Riset)\n", f"Split: {a.split}. Hasil dari aplikasi sungguhan; dugaan kesalahan perlu diverifikasi manual.\n"]
for t, d in sorted(by.items()):
    n = len(d["ok"]) + len(d["bad"])
    L.append(f"\n## {t}: {len(d['ok'])}/{n} benar\n\n### Dijawab benar\n\n{blk(d['ok'][:a.n], False)}\n### Dijawab salah\n\n{blk(d['bad'][:a.n], True)}")
os.makedirs("reports", exist_ok=True)
open("reports/soal_demo.md", "w", encoding="utf-8").write("\n".join(L))
with open("reports/soal_demo_semua.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["query_id", "tingkat", "tipe", "klaim", "tanggal", "gold", "aplikasi", "benar", "alasan"])
    for x in res: w.writerow([x[k] for k in ["query_id", "tingkat", "tipe", "klaim", "tanggal", "gold", "aplikasi", "benar", "alasan"]])
print("\nDitulis: reports/soal_demo.md, reports/soal_demo_semua.csv")
for t, d in sorted(by.items()): print(f"{t}: benar {len(d['ok'])}, salah {len(d['bad'])}")
