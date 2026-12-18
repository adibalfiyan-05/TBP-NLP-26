"""Endpoint data untuk UI v2 (tanpa b6/GPU; hanya membaca berkas yang sudah ada di repo).

  GET /api/dokumen/{nama}      PDF laporan (inline; browser membuka di halaman #page=N)
  GET /api/emiten              30 entitas dari source_register.csv + jumlah dokumen
  GET /api/perpustakaan        daftar dokumen dari documents.csv (+ apakah PDF tersedia di disk)
  GET /api/riwayat?n=50        riwayat verifikasi dari logs/api.jsonl (server)
  GET /api/ringkasan           angka ringkas untuk halaman Overview (semua dihitung dari data)
Dipasang di api.py dengan: app.include_router(api_data.router)
"""
import csv, json
from collections import Counter
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
LOG = ROOT / "logs" / "api.jsonl"
SKIP = {".git", "venv", ".venv", "node_modules", "__pycache__", "runs"}
_C = {}


def _cari(nama):
    """Cari berkas CSV by nama; utamakan yang berada di bawah data/."""
    hasil = []
    for p in ROOT.rglob(nama):
        if any(x in SKIP for x in p.relative_to(ROOT).parts):
            continue
        hasil.append(p)
    hasil.sort(key=lambda p: (0 if "data" in p.relative_to(ROOT).parts else 1, len(p.parts)))
    return hasil[0] if hasil else None


def _baca(p):
    if not p:
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _pdf_index():
    if "pdf" not in _C:
        _C["pdf"] = {p.name: p for p in RAW.rglob("*.pdf")} if RAW.exists() else {}
    return _C["pdf"]


def _register():
    if "reg" not in _C:
        _C["reg"] = _baca(_cari("source_register.csv"))
    return _C["reg"]


def _docs():
    if "docs" not in _C:
        _C["docs"] = _baca(_cari("documents.csv"))
    return _C["docs"]


def _nama_entitas():
    return {r["entity_id"]: r for r in _register()}


def _jenis_periode(periode):
    return periode.replace("-", " ") if periode else ""


router = APIRouter()


@router.get("/api/dokumen/{nama}")
def api_dokumen(nama: str):
    if "/" in nama or "\\" in nama or ".." in nama or not nama.lower().endswith(".pdf"):
        raise HTTPException(400, "nama berkas tidak valid")
    p = _pdf_index().get(nama)
    if p is None:  # coba muat ulang indeks sekali (berkas baru ditambahkan)
        _C.pop("pdf", None)
        p = _pdf_index().get(nama)
    if p is None or not p.is_file():
        raise HTTPException(404, "PDF tidak ditemukan di data/raw")
    return FileResponse(p, media_type="application/pdf", headers={"Content-Disposition": 'inline; filename="' + nama + '"'})


@router.get("/api/emiten")
def api_emiten():
    n_dok = Counter(d["entity_id"] for d in _docs())
    return [{"id": r["entity_id"], "nama": r["nama_entitas"], "kode": r["kode"], "sektor": r["sektor"],
             "subkelompok": r.get("subkelompok", ""), "status": r.get("status_listing", ""), "n_dokumen": n_dok.get(r["entity_id"], 0)}
            for r in _register()]


@router.get("/api/perpustakaan")
def api_perpustakaan():
    ent, pdf = _nama_entitas(), _pdf_index()
    out = []
    for d in _docs():
        nama = Path(d["path"]).name
        e = ent.get(d["entity_id"], {})
        per = d.get("periode", "")
        out.append({"doc_id": d["doc_id"], "entitas_id": d["entity_id"], "entitas": e.get("nama_entitas", ""), "kode": e.get("kode", ""),
                    "sektor": e.get("sektor", ""), "periode": per, "tahun": per[:4], "jenis": d.get("jenis_dokumen", ""),
                    "audited": d.get("audited", ""), "file": nama, "pdf": nama in pdf, "sumber": d.get("url_sumber", ""),
                    "tanggal_akses": d.get("tanggal_akses", "")})
    return out


def _riwayat(n):
    if not LOG.exists():
        return []
    with LOG.open(encoding="utf-8") as f:
        baris = f.readlines()[-n:]
    out = []
    for b in reversed(baris):
        try:
            x = json.loads(b)
        except ValueError:
            continue
        out.append({k: x.get(k) for k in ("id", "klaim", "tanggal_acuan", "entitas", "verdict", "latensi_ms", "halaman_dibaca", "sumber", "degradasi")})
    return out


@router.get("/api/riwayat")
def api_riwayat(n: int = Query(50, ge=1, le=500)):
    return _riwayat(n)


@router.get("/api/ringkasan")
def api_ringkasan():
    reg, docs = _register(), _docs()
    riw = _riwayat(10000)
    return {"n_emiten": len(reg), "n_dokumen": len(docs), "n_pdf_tersedia": sum(1 for d in docs if Path(d["path"]).name in _pdf_index()),
            "per_sektor": dict(Counter(r["sektor"] for r in reg)),
            "dokumen_per_jenis": dict(Counter(d.get("jenis_dokumen", "") for d in docs)),
            "n_verifikasi": len(riw), "verdict": dict(Counter(x["verdict"] for x in riw)),
            "periode_terbaru": max((d.get("periode", "") for d in docs), default="")}
