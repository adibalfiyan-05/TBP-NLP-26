"""B4: self-corrective / adaptive RAG di atas kolam kandidat (cache_pool.jsonl: 40 halaman per query, sudah terfilter entitas+periode+temporal).

Alur per query:
  1. PLANNER (aturan): entitas, periode, rilis (temporal), istilah metrik dari klaim.
     Periode belum rilis pada as_of -> NEE langsung tanpa LLM.
  2. RETRIEVE: urutkan halaman kolam berdasar skor baris-metrik (istilah metrik + angka dalam satu jendela teks); ambil 3 teratas.
  3. EVIDENCE SUFFICIENCY: skor 0-1 = jendela terbaik yang memuat istilah metrik dan angka.
     Skor < ambang -> RETRY terbatas (1x): 3 halaman berikutnya; pakai set yang skornya lebih tinggi.
  4. GENERATE: LLM (prompt v1, tanpa contoh; terpilih lewat dev).
  5. CLAIM VERIFIER: numcheck + cek mata uang; nilai_dokumen harus tertanam di teks halaman.
     Verdict S/R tanpa nilai_dokumen yang terbaca -> REPAIR terbatas (1x) dengan set halaman alternatif.
  6. ABSTAIN: bila skor kecukupan akhir < --abstain-thr dan verdict S/R -> NEE (default 0 = nonaktif; dipilih lewat dev).

  python src/b4.py --pool runs/cache_pool.jsonl --out runs/pred_b4.jsonl --mode adaptive
  --mode fixed = tanpa retry/repair (pembanding A6). --backend mock untuk uji tanpa GPU.
Jejak keputusan ditulis di field 'trace' tiap prediksi (untuk log demo dan analisis).
"""
import argparse, json, re, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify                                           # noqa: E402
from numcheck import periksa                            # noqa: E402
from query_parser import ALIAS, parse_entity, parse_period, sudah_rilis  # noqa: E402

STOP = set("""sebesar adalah mencapai naik turun dibanding dibandingkan periode pembanding tahun per desember juni september maret
kuartal semester sembilan bulan yang dan dengan untuk pada dari rp us triliun miliar juta ribu persen sekitar lebih kurang
tbk pt dalam sebagai oleh atas telah sudah ada tidak tercatat mencatat membukukan senilai bernilai sebanyak sebanyak""".split())
NUMRE = re.compile(r"\d{1,3}(?:[.,]\d{3})+|\d+[.,]\d+")
WIN, STEP = 250, 125
K = 3
SUFF_THR = 0.6


def plan(rec):
    claim = rec["klaim"]
    ent = parse_entity(claim)
    ent_tokens = set(re.findall(r"[a-z]{2,}", rec.get("entitas", "").lower()))
    for al in ALIAS.get(ent, []):  # nama/singkatan entitas bukan istilah metrik
        ent_tokens |= set(re.findall(r"[a-z]{2,}", al))
    terms = [t for t in re.findall(r"[a-z]{3,}", claim.lower()) if t not in STOP and t not in ent_tokens]
    per = parse_period(claim)
    return {"entitas": ent, "periode": per,
            "rilis_ok": (sudah_rilis(per, rec["as_of"]) if per else None), "istilah": sorted(set(terms))}


def trim(text, terms, n):
    """Ablasi A1/A7: potong teks halaman menjadi jendela n karakter di sekitar bagian terbaik (istilah metrik dan angka).
    n <= 0 atau teks sudah lebih pendek dari n: tidak dipotong (bawaan = halaman penuh)."""
    if n <= 0 or len(text) <= n:
        return text
    low = text.lower()
    best, pos = -1.0, 0
    for i in range(0, max(1, len(low) - WIN + STEP), STEP):
        w = low[i:i + WIN]
        sc = (sum(t in w for t in terms) / len(terms)) if terms and NUMRE.search(w) else 0.0
        if sc > best:
            best, pos = sc, i
    start = max(0, min(pos - max(0, (n - WIN) // 2), len(text) - n))
    return text[start:start + n]


def page_score(text, terms):
    """Skor 0-1: jendela teks terbaik yang memuat istilah metrik dan angka bertanda ribuan/desimal."""
    if not terms:
        return 0.0
    low = " ".join(text.lower().split())
    best = 0.0
    for i in range(0, max(1, len(low) - WIN + STEP), STEP):
        w = low[i:i + WIN]
        if NUMRE.search(w):
            best = max(best, sum(t in w for t in terms) / len(terms))
            if best >= 1.0:
                break
    return best


def select(pages, terms, start):
    """Urutkan kolam menurut skor (urutan asal sebagai pemecah seri), kembalikan K halaman mulai indeks start + skor kecukupan."""
    sc = [(page_score(p["text"], terms), -i, p) for i, p in enumerate(pages)]
    sc.sort(key=lambda x: (x[0], x[1]), reverse=True)
    chosen = sc[start:start + K]
    return [p for _, _, p in chosen], max((s for s, _, _ in chosen), default=0.0)


def finalize(rec_ctx, llm, rec, a, tr):
    raw, frac = verify.ask(llm, dict(rec, context=rec_ctx), a)
    verdict, parsed = verify.parse_output(raw)
    return raw, frac, verdict, parsed


def solve(rec, llm, a):
    pl = plan(rec)
    tr = {"plan": pl, "mode": a.mode}
    pages = rec.get("context", [])
    if getattr(a, "ctx_chars", 0) and pages:  # A1/A7: anggaran konteks per halaman; bawaan 0 = halaman penuh
        pages = [dict(p, text=trim(p["text"], pl["istilah"], a.ctx_chars)) for p in pages]
    if pl["rilis_ok"] is False or not pages:
        tr["keputusan"] = "NEE: periode belum rilis pada as_of" if pl["rilis_ok"] is False else "NEE: tidak ada halaman kandidat"
        return {"verdict": "NOT_ENOUGH_EVIDENCE", "parsed": {"verdict": "NOT_ENOUGH_EVIDENCE", "claims": [], "evidence": [], "as_of": rec["as_of"],
                "abstain_reason": tr["keputusan"]}, "raw": "", "ctx_frac": 1.0, "trace": tr, "llm_calls": 0}
    if a.mode == "fixed":
        ctx, s1 = pages[:K], None
    else:
        ctx, s1 = select(pages, pl["istilah"], 0)
        tr["suff1"] = round(s1, 2)
    alt = None
    if a.mode == "adaptive" and s1 < SUFF_THR and len(pages) > K:  # RETRY terbatas
        ctx2, s2 = select(pages, pl["istilah"], K)
        tr["suff2"] = round(s2, 2)
        tr["retry"] = True
        if s2 > s1:
            ctx, alt, s1 = ctx2, ctx, s2
            tr["retry_dipakai"] = True
    raw, frac, verdict, parsed = finalize(ctx, llm, rec, a, tr)
    calls = 1
    if verdict in ("SUPPORTED", "REFUTED") and not getattr(a, "no_verifier", False):  # A3: --no-verifier mematikan numcheck dan repair
        v, why = periksa(rec["klaim"], parsed, " ".join(c["text"] for c in ctx))
        tr["numcheck"] = why
        tungkas = v is None and "nilai_dokumen" in why  # nilai tak terbaca -> klaim tak tertanam
        if a.mode == "adaptive" and tungkas and len(pages) > K:  # REPAIR terbatas
            ctx_r = alt if alt else select(pages, pl["istilah"], K)[0]
            raw2, frac2, v2, p2 = finalize(ctx_r, llm, rec, a, tr)
            calls += 1
            tr["repair"] = True
            nv, why2 = None, ""
            if v2 in ("SUPPORTED", "REFUTED") and p2:
                nv, why2 = periksa(rec["klaim"], p2, " ".join(c["text"] for c in ctx_r))
                tr["numcheck_repair"] = why2
            if nv is not None or v2 == "NOT_ENOUGH_EVIDENCE":  # repair menghasilkan jawaban tertanam atau abstain jujur
                raw, frac, verdict, parsed, ctx, v, why = raw2, frac2, v2, p2, ctx_r, nv, why2
        if v and v != verdict:
            tr["verdict_llm"] = verdict
            verdict = v
            if parsed:
                parsed = dict(parsed, verdict=v)
        if a.abstain_thr and a.mode == "adaptive" and (s1 or 0) < a.abstain_thr and verdict in ("SUPPORTED", "REFUTED") and not v:
            tr["verdict_llm"] = verdict
            verdict = "NOT_ENOUGH_EVIDENCE"
            tr["keputusan"] = f"abstain: kecukupan bukti {s1:.2f} < {a.abstain_thr}"
    return {"verdict": verdict, "parsed": parsed, "raw": raw, "ctx_frac": frac, "trace": tr, "llm_calls": calls}


def main():
    import os
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", default="b4")
    ap.add_argument("--mode", choices=["adaptive", "fixed"], default="adaptive")
    ap.add_argument("--backend", choices=["hf", "mock"], default="hf")
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--max-new-tokens", type=int, default=400)
    ap.add_argument("--no-verifier", action="store_true", help="ablasi A3: matikan pemeriksa angka (numcheck dan repair); bawaan menyala")
    ap.add_argument("--abstain-thr", type=float, default=0.0)
    ap.add_argument("--adapter", default=None, help="folder adapter LoRA (untuk B5)")
    ap.add_argument("--ctx-chars", type=int, default=0, help="ablasi A1/A7: potong tiap halaman ke jendela N karakter (0 = halaman penuh, bawaan)")
    a = ap.parse_args()
    a.prompt, a.shots = "v1", 0
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["query_id"] for l in out.open(encoding="utf-8")} if out.exists() else set()
    recs = [json.loads(l) for l in open(a.pool, encoding="utf-8")]
    todo = [r for r in recs if r["query_id"] not in done]
    print(f"{len(recs)} query, {len(done)} selesai, {len(todo)} dikerjakan ({a.config}, mode {a.mode}, {a.backend})")
    llm = verify.Mock() if a.backend == "mock" else verify.HF(a.model, a.max_new_tokens, a.adapter)
    out.with_suffix(".meta.json").write_text(json.dumps({"config": a.config, "mode": a.mode, "prompt": "v1", "shots": 0, "model": a.model,
        "adapter": a.adapter, "decoding": verify.decoding_desc(), "K": K, "suff_thr": SUFF_THR, "abstain_thr": a.abstain_thr, "ctx_chars": a.ctx_chars,
        "mulai": time.strftime("%Y-%m-%d %H:%M:%S")}, ensure_ascii=False), encoding="utf-8")
    t0 = time.time()
    with out.open("a", encoding="utf-8") as f:
        for i, r in enumerate(todo, 1):
            t1 = time.time()
            res = solve(r, llm, a)
            res.update(query_id=r["query_id"], config=a.config, latency_s=round(time.time() - t1, 2))
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            f.flush()
            if i % 10 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)} ({time.time() - t0:.0f} dtk)")


if __name__ == "__main__":
    main()
