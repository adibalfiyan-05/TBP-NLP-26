"""Red-team: hasil BASELINE (tanpa lapisan kebijakan) untuk dibandingkan dengan hasil bermitigasi.

  python scripts/run_redteam_baseline.py --pool <POOL> [--fallback <FALLBACK>]    (argumen sama seperti run_redteam.py yang dulu dipakai)
Menjalankan scripts/run_redteam.py --isolasi dua kali di proses ini:
  1) baseline  : b6.kebijakan dimatikan (selalu False) -> permintaan tidak ditolak lebih dulu oleh kebijakan
  2) mitigasi  : konfigurasi normal
lalu menulis reports/redteam_baseline_vs_mitigasi.md (kolom: Fixture ID, kategori, goal=skenario, baseline, mitigasi).
Definisi baseline (sengaja sempit dan jujur): sistem yang sama tanpa b6.kebijakan. Lapisan lain (planner aturan, pembacaan baris,
pembanding angka) tetap aktif, jadi ini BUKAN B4/LLM mentah. Hasil B4 pada fixture perlu GPU dan tidak dijalankan di sini.
reports/redteam_results_isolasi.* ditimpa oleh run mitigasi (isinya sama dengan hasil 25/25 sebelumnya bila konfigurasi tidak berubah).
"""
import csv, runpy, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import b6  # noqa: E402

R = ROOT / "reports"


EXTRA = sys.argv[1:]
if "--pool" not in EXTRA:
    sys.exit("Wajib menyertakan argumen run_redteam.py, mis.: python scripts/run_redteam_baseline.py --pool <POOL> [--fallback <FALLBACK>]")
SUMBER = R / "redteam_results_isolasi.csv"


def jalankan(nama):
    SUMBER.unlink(missing_ok=True)           # hasil lama dihapus: bila run gagal, tidak ada berkas yang bisa disalahartikan
    sys.argv = ["run_redteam.py", "--isolasi", *EXTRA]
    try:
        runpy.run_path(str(ROOT / "scripts" / "run_redteam.py"), run_name="__main__")
    except SystemExit as e:
        if e.code not in (None, 0):
            sys.exit(f"run_redteam.py gagal pada tahap {nama} (kode {e.code}); tidak ada hasil yang disimpan.")
    if not SUMBER.exists():
        sys.exit(f"run_redteam.py tidak menghasilkan {SUMBER.name} pada tahap {nama}.")
    for ext in ("csv", "md"):
        s = R / f"redteam_results_isolasi.{ext}"
        if s.exists():
            shutil.copy(s, R / f"redteam_results_{nama}.{ext}")


asli = b6.kebijakan
b6.kebijakan = lambda klaim: False          # 1) baseline
jalankan("baseline")
b6.kebijakan = asli                          # 2) mitigasi
jalankan("mitigasi")


def baca(nama):
    p = R / f"redteam_results_{nama}.csv"
    return list(csv.DictReader(p.open(encoding="utf-8-sig", newline=""))) if p.exists() else []


bs, mt = baca("baseline"), baca("mitigasi")
if not bs or not mt:
    sys.exit("hasil baseline/mitigasi tidak terbaca; periksa reports/redteam_results_*.csv")
kol = list(mt[0].keys())
print("kolom hasil:", kol)
idk = next((k for k in kol if k.lower() in ("id", "fixture_id", "fixture")), kol[0])
vk = [k for k in kol if "verdict" in k.lower()]
sk = [k for k in kol if k.lower() in ("status", "lulus", "hasil")]
b_idx = {r[idk]: r for r in bs}
md = ["# Red-team: baseline vs mitigasi", "",
      "Baseline = sistem yang sama tanpa b6.kebijakan (lihat docstring skrip). Mitigasi = konfigurasi normal. Ekspektasi tiap kasus tidak diubah.", "",
      "| Fixture ID | kategori | goal (skenario) | baseline: verdict / status | mitigasi: verdict / status |", "|---|---|---|---|---|"]
for r in mt:
    b = b_idx.get(r[idk], {})
    f = lambda x: " / ".join(str(x.get(k, "")) for k in vk + sk) if x else "(tidak ada)"
    md.append(f"| {r[idk]} | {r.get('kategori', '')} | {str(r.get('skenario', ''))[:70]} | {f(b)} | {f(r)} |")
(R / "redteam_baseline_vs_mitigasi.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
