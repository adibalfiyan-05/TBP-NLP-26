"""API verifikasi klaim (B6 tanpa GPU: planner aturan + tool baca_baris + kebijakan + otorisasi).

  pip install fastapi uvicorn
  uvicorn src.api:app --port 8000          (dari folder repo)      atau:  python src/api.py
  POST /api/verifikasi   {"klaim": "...", "tanggal_acuan": "2025-03-31"}
  GET  /api/trace/{id}   jejak lengkap satu permintaan (rencana, log tool, halaman yang dibaca)
  GET  /api/contoh       contoh klaim untuk demo
  GET  /api/health
  GET  /  dan /v2        UI utama v2 (ui/index_v2.html);  GET /lama = UI versi pertama (ui/index.html)
  GET  /api/dokumen/{nama}, /api/emiten, /api/perpustakaan, /api/riwayat, /api/ringkasan   (src/api_data.py)
  GET  /                 halaman demo minimal (ui/index.html; diganti desain UI dari tim UI/UX)
Prasyarat: data/processed/bm25/ (python src/bm25.py build) dan data/processed/chunks.jsonl.
Fallback: bila retrieval/tool gagal atau bukti tidak cukup, API TIDAK error: verdict NOT_ENOUGH_EVIDENCE + alasan + flag 'degradasi'.
Log: logs/api.jsonl (satu baris JSON per permintaan, memuat id, klaim, verdict, latensi, tool_log).
"""
import json, re, sys, time, uuid
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import b6                                                       # noqa: E402
from query_parser import parse_entity, parse_period, sudah_rilis  # noqa: E402

CHUNKS = ROOT / "data" / "processed" / "chunks.jsonl"
LOG = ROOT / "logs" / "api.jsonl"
STATE = {"idx": None, "off": None, "names": None}
TRACES = {}
CONTOH = [
    {"klaim": "Laba bersih BCA tahun 2024 yang diatribusikan ke pemilik entitas induk sebesar Rp54.851.274 juta.", "tanggal_acuan": "2025-03-31"},
    {"klaim": "Beban umum dan administrasi BCA tahun 2024 naik dibanding 2023.", "tanggal_acuan": "2025-03-31"},
    {"klaim": "Total aset BCA per 30 September 2026 sebesar Rp1.500 triliun.", "tanggal_acuan": "2026-01-01"},
]


class A:  # argumen untuk b6.solve
    no_tools = False


def _load():
    if STATE["idx"] is not None:
        return
    from bm25 import Index
    from make_retrieval_cache import nama_entitas
    STATE["idx"], STATE["names"] = Index(), nama_entitas()
    off, pos = {}, 0
    with CHUNKS.open("rb") as f:
        for line in f:
            m = re.search(rb'"chunk_id":\s*"([^"]+)"', line[:400])
            if m:
                off[m.group(1).decode()] = pos
            pos += len(line)
    STATE["off"] = off


def _text(cid):
    with CHUNKS.open("rb") as f:
        f.seek(STATE["off"][cid])
        return json.loads(f.readline())["text"]


def retrieve(klaim, as_of, k=40, max_chars=6000):
    ent, per = parse_entity(klaim), parse_period(klaim)
    hits = STATE["idx"].search(klaim, k, ent, per, 0.5, True)
    hits = [(m, sc) for m, sc in hits if sudah_rilis(m["periode"], as_of)]
    return [{"file": m["file"], "periode": m["periode"], "halaman": m["halaman"], "audited": m.get("audited", ""), "text": _text(m["chunk_id"])[:max_chars]} for m, _ in hits]


def verifikasi(klaim, tanggal_acuan):
    t0 = time.time()
    rid = uuid.uuid4().hex[:10]
    degradasi = None
    resp = {"id": rid, "klaim": klaim, "tanggal_acuan": tanggal_acuan}
    try:
        date.fromisoformat(tanggal_acuan)
    except (TypeError, ValueError):
        tanggal_acuan = date.today().isoformat()
        degradasi = "tanggal_acuan tidak valid; memakai tanggal hari ini"
    try:
        _load()
        pages = [] if b6.kebijakan(klaim) else retrieve(klaim, tanggal_acuan)
        rec = {"query_id": rid, "klaim": klaim, "as_of": tanggal_acuan, "entitas": STATE["names"].get(parse_entity(klaim) or "", ""), "context": pages}
        out = b6.solve(rec, None, A(), {})
    except Exception as e:  # fallback: jangan 500
        out = {"verdict": "NOT_ENOUGH_EVIDENCE", "parsed": {"evidence": [], "abstain_reason": "kesalahan internal"}, "trace": {"keputusan": f"degradasi: {type(e).__name__}"}, "tool_log": []}
        degradasi = f"{type(e).__name__}: {e}"[:200]
        pages = []
    p = out.get("parsed") or {}
    tr = out.get("trace", {})
    alasan = tr.get("keputusan") or p.get("abstain_reason") or ""
    try:
        ent_nama = (STATE["names"] or {}).get(parse_entity(klaim) or "", "")
    except Exception:
        ent_nama = ""
    resp.update(entitas=ent_nama, verdict=out["verdict"], alasan=alasan, bukti=p.get("evidence", []), sumber=tr.get("sumber"), degradasi=degradasi,
                latensi_ms=round((time.time() - t0) * 1000), halaman_dibaca=len(pages))
    TRACES[rid] = {**resp, "rencana": tr.get("rencana"), "tool_log": out.get("tool_log", [])}
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(TRACES[rid], ensure_ascii=False) + "\n")
    return resp


try:
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import FileResponse
    from pydantic import BaseModel, Field

    class Req(BaseModel):
        klaim: str = Field(..., max_length=2000)
        tanggal_acuan: str = Field(default_factory=lambda: date.today().isoformat())

    app = FastAPI(title="Verifikator Klaim Emiten", version="1.1")
    try:  # endpoint data untuk UI v2 (emiten, perpustakaan, riwayat, PDF); gagal -> API lama tetap jalan
        import api_data                                          # noqa: E402
        app.include_router(api_data.router)
    except Exception as _e:
        print("api_data tidak dimuat:", _e)

    @app.post("/api/verifikasi")
    def api_verifikasi(r: Req):
        return verifikasi(r.klaim, r.tanggal_acuan)

    @app.get("/api/trace/{rid}")
    def api_trace(rid: str):
        if rid not in TRACES:
            raise HTTPException(404, "trace tidak ditemukan")
        return TRACES[rid]

    @app.get("/api/contoh")
    def api_contoh():
        return CONTOH

    @app.get("/api/health")
    def api_health():
        return {"status": "ok", "indeks_dimuat": STATE["idx"] is not None, "permintaan": len(TRACES)}

    @app.get("/v2")
    def home_v2():
        f = ROOT / "ui" / "index_v2.html"
        return FileResponse(f) if f.exists() else {"pesan": "ui/index_v2.html belum dipasang"}

    @app.get("/lama")
    def home_lama():  # UI versi pertama, dipertahankan sebagai cadangan
        f = ROOT / "ui" / "index.html"
        return FileResponse(f) if f.exists() else {"pesan": "ui/index.html tidak ada"}

    @app.get("/")
    def home():  # UI utama = v2; jatuh ke UI lama bila v2 tidak ada
        for nama in ("index_v2.html", "index.html"):
            f = ROOT / "ui" / nama
            if f.exists():
                return FileResponse(f)
        return {"pesan": "UI belum dipasang; gunakan POST /api/verifikasi"}
except ImportError:  # fastapi belum terpasang: modul tetap bisa diimpor untuk uji
    app = None

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="127.0.0.1", port=8000, app_dir=str(Path(__file__).resolve().parent))
