"""Lembar audit annotator B (buta): 40 query dari 63 yang belum diaudit, berstrata menurut verdict. Tanpa verdict, halaman, dokumen, nilai.
  python scripts/make_audit_sheet_b.py
Keluaran: benchmark/audit_sheet_B.csv (kirim ke annotator B). Kunci jawaban tetap di benchmark/queries_all.csv (jangan dikirim)."""
import csv, random, collections
rows = list(csv.DictReader(open("benchmark/queries_all.csv", encoding="utf-8-sig")))
sudah = {r["query_id"] for r in csv.DictReader(open("benchmark/audit_sheet.csv", encoding="utf-8-sig"))}
sisa = [r for r in rows if r["query_id"] not in sudah]
nama = {r["entity_id"]: r["nama_entitas"] for r in csv.DictReader(open("registry/source_register.csv", encoding="utf-8-sig"))}
by = collections.defaultdict(list)
for r in sisa: by[r["verdict"]].append(r)
rnd = random.Random(20261202); pick = []
for v, rs in by.items():
    pick += rnd.sample(rs, max(1, round(40 * len(rs) / len(sisa))))
pick = pick[:40] if len(pick) > 40 else pick
rnd.shuffle(pick)
with open("benchmark/audit_sheet_B.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["query_id", "perusahaan", "klaim", "tanggal_acuan", "label_B", "halaman_B", "nilai_di_dokumen_B", "catatan_B"])
    for r in pick:
        w.writerow([r["query_id"], nama.get(r["entity_id"], r["entity_id"]), r["klaim"], r["as_of"], "", "", "", ""])
print(len(pick), "query ->", "benchmark/audit_sheet_B.csv", dict(collections.Counter(r["verdict"] for r in pick)), dict(collections.Counter(r["split"] for r in pick)))
