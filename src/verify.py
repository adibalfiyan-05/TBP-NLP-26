"""Verifikator klaim: prompt, pemanggilan LLM, dan penguraian keluaran JSON.

Di Kaggle (GPU):
  python verify.py --cache cache_b1f.jsonl --config b1f --out runs/pred_b1f.jsonl
Uji alur tanpa GPU:
  python src/verify.py --cache runs/cache_b1f.jsonl --config b1f --out runs/pred_mock.jsonl --backend mock

Hasil bisa dilanjutkan: query_id yang sudah ada di --out dilewati.
"""
import argparse, json, os, re, sys, time
from pathlib import Path

VERDICTS = ("SUPPORTED", "REFUTED", "NOT_ENOUGH_EVIDENCE")

ATURAN = """Aturan:
1. Jawab HANYA dari dokumen yang diberikan. Jangan memakai pengetahuan luar. Jika dokumen tidak memuat fakta yang diklaim, jawab NOT_ENOUGH_EVIDENCE.
2. SUPPORTED: angka/fakta di dokumen cocok dengan klaim (selisih di bawah 0,5% atau cocok setelah dibulatkan sesuai satuan klaim). REFUTED: dokumen memuat fakta yang sama tetapi nilai atau arahnya berbeda.
3. Perhatikan satuan (jutaan, ribuan, penuh) dan mata uang. Jika klaim memakai Rupiah tetapi laporan memakai Dolar AS (atau sebaliknya) tanpa kurs, jawab NOT_ENOUGH_EVIDENCE.
4. "Laba bersih" tanpa kualifikasi berarti laba yang diatribusikan kepada pemilik entitas induk. "Laba total" atau "laba konsolidasian" berarti sebelum dibagi ke kepentingan nonpengendali. Laporan "entitas induk saja" bukan konsolidasian.
5. Angka kuartal II adalah kumulatif enam bulan dan kuartal III kumulatif sembilan bulan, kecuali klaim jelas menyebut "kuartal saja".
6. Dokumen yang periodenya berakhir SETELAH tanggal acuan (as_of) tidak boleh dipakai. Laporan triwulanan tidak diaudit; hanya laporan tahunan (FY) yang diaudit.
7. Untuk klaim perbandingan (naik, turun, persen), hitung dari dua angka di dokumen dan tuliskan angkanya."""

ATURAN_V2 = ATURAN + """
8. Angka penuh vs pembulatan: jika klaim menyebut angka penuh dalam satuan laporan (mis. "Rp54.851.274 juta"), angka itu harus SAMA PERSIS dengan baris yang dimaksud; selisih sekecil apa pun, atau angka dari baris lain (mis. laba total, bukan laba induk), berarti REFUTED. Toleransi pembulatan hanya berlaku bila klaim sendiri membulatkan (mis. "Rp54,8 triliun", "sekitar").
9. Satuan: sebelum membandingkan, tuliskan angka klaim dalam satuan dokumen. 1 triliun = 1.000.000 juta = 1.000.000.000 ribu. 1 miliar = 1.000 juta = 1.000.000 ribu. 1 juta = 1.000 ribu.
10. Periode harus sama: bandingkan periode klaim dengan periode setiap dokumen. Jika tidak ada dokumen dengan periode yang sama dengan klaim (mis. klaim semester I tetapi dokumen hanya tahunan, atau klaim tahun 2026 tetapi dokumen terbaru 2025), jawab NOT_ENOUGH_EVIDENCE. Jangan membandingkan angka klaim dengan angka periode lain.
11. Mata uang: lihat judul laporan ("dalam ribuan Dolar AS", "US$", "Rupiah"). Klaim Rupiah untuk laporan Dolar AS (atau sebaliknya) tanpa kurs di dokumen berarti NOT_ENOUGH_EVIDENCE."""

FORMAT = """Jawab HANYA dengan satu objek JSON, tanpa teks lain, dengan bentuk:
{"verdict": "SUPPORTED|REFUTED|NOT_ENOUGH_EVIDENCE",
 "claims": [{"teks": "...", "nilai_klaim": "...", "nilai_dokumen": "..."}],
 "evidence": [{"file": "nama file", "halaman": 0, "kutipan": "kutipan singkat angka dari dokumen"}],
 "as_of": "tanggal acuan",
 "abstain_reason": "alasan jika NOT_ENOUGH_EVIDENCE, selain itu kosong"}"""


# Contoh few-shot FIKTIF (entitas dan angka karangan; bukan dari benchmark maupun korpus), agar tidak ada kebocoran.
def _fs(entitas, as_of, klaim, dok, jawab):
    d = "\n\n".join(f"[Dokumen: {f} | periode {p} | halaman {h} | {a}]\n{t}" for f, p, h, a, t in dok) or "Tidak ada dokumen relevan yang ditemukan."
    return ({"role": "user", "content": f"Emiten: {entitas}\nTanggal acuan (as_of): {as_of}\nKlaim: {klaim}\n\nDokumen:\n{d}\n\n{{FORMAT}}"},
            {"role": "assistant", "content": json.dumps(jawab, ensure_ascii=False)})


_E = "PT Contoh Sejahtera Tbk (CNTH)"
SHOTS = [
    _fs(_E, "2024-04-15", "Total aset CNTH per 31 Desember 2023 sebesar Rp120 triliun.",
        [("CNTH_2023-FY_laporan-keuangan.pdf", "2023-FY", 5, "diaudit",
          "LAPORAN POSISI KEUANGAN KONSOLIDASIAN (dalam jutaan Rupiah)\nTotal aset lancar 40.100.000\nTotal aset 120.350.000 111.900.000")],
        {"verdict": "SUPPORTED", "claims": [{"teks": "Total aset CNTH per 31 Desember 2023 sebesar Rp120 triliun", "nilai_klaim": "Rp120 triliun = 120.000.000 juta", "nilai_dokumen": "120.350.000 juta"}],
         "evidence": [{"file": "CNTH_2023-FY_laporan-keuangan.pdf", "halaman": 5, "kutipan": "Total aset 120.350.000"}], "as_of": "2024-04-15", "abstain_reason": ""}),
    _fs(_E, "2024-04-15", "Laba bersih CNTH tahun 2023 yang diatribusikan ke pemilik entitas induk turun dibanding 2022.",
        [("CNTH_2023-FY_laporan-keuangan.pdf", "2023-FY", 6, "diaudit",
          "LAPORAN LABA RUGI (dalam jutaan Rupiah)\nLaba tahun berjalan 8.520.000 7.190.000\nDiatribusikan kepada: Pemilik entitas induk 8.400.000 7.100.000\nKepentingan nonpengendali 120.000 90.000")],
        {"verdict": "REFUTED", "claims": [{"teks": "Laba bersih induk 2023 turun dibanding 2022", "nilai_klaim": "turun", "nilai_dokumen": "8.400.000 (2023) vs 7.100.000 (2022): naik 18,3%"}],
         "evidence": [{"file": "CNTH_2023-FY_laporan-keuangan.pdf", "halaman": 6, "kutipan": "Pemilik entitas induk 8.400.000 7.100.000"}], "as_of": "2024-04-15", "abstain_reason": ""}),
    _fs(_E, "2023-09-30", "Laba bersih CNTH tahun 2023 sebesar Rp8,4 triliun.",
        [("CNTH_2022-FY_laporan-keuangan.pdf", "2022-FY", 6, "diaudit",
          "LAPORAN LABA RUGI (dalam jutaan Rupiah)\nDiatribusikan kepada: Pemilik entitas induk 7.100.000")],
        {"verdict": "NOT_ENOUGH_EVIDENCE", "claims": [{"teks": "Laba bersih CNTH tahun 2023 sebesar Rp8,4 triliun", "nilai_klaim": "Rp8,4 triliun", "nilai_dokumen": ""}], "evidence": [], "as_of": "2023-09-30",
         "abstain_reason": "Laporan tahunan 2023 belum terbit pada tanggal acuan; dokumen yang tersedia hanya periode 2022."}),
    _fs(_E, "2024-04-15", "Laba bersih CNTH tahun 2023 sebesar Rp8,4 triliun.", [], 
        {"verdict": "NOT_ENOUGH_EVIDENCE", "claims": [{"teks": "Laba bersih CNTH tahun 2023 sebesar Rp8,4 triliun", "nilai_klaim": "Rp8,4 triliun", "nilai_dokumen": ""}], "evidence": [], "as_of": "2024-04-15",
         "abstain_reason": "Tidak ada dokumen yang diberikan, sehingga klaim tidak dapat diperiksa."}),
]


def build_messages(rec, config, prompt="v1", shots=0):
    """prompt: v1 (aturan), v2 (aturan tambahan), zero (polos, untuk B0). shots: jumlah contoh few-shot fiktif (0-4)."""
    if prompt == "zero":
        system = "Anda memverifikasi klaim kinerja keuangan perusahaan Indonesia. Jawab dengan satu dari: SUPPORTED, REFUTED, NOT_ENOUGH_EVIDENCE."
    else:
        system = "Anda verifikator klaim kinerja keuangan emiten Indonesia (perbankan dan pertambangan).\n" + (ATURAN_V2 if prompt == "v2" else ATURAN)
    ctx = rec.get("context") or []
    if not ctx:
        dok = "Tidak ada dokumen yang diberikan." if prompt == "zero" else "Tidak ada dokumen relevan yang ditemukan."
    else:
        parts = []
        for c in ctx:
            audit = {"ya": "diaudit", "tidak": "tidak diaudit"}.get(c.get("audited", ""), "status audit tidak diketahui")
            parts.append(f"[Dokumen: {c['file']} | periode {c['periode']} | halaman {c['halaman']} | {audit}]\n{c['text']}")
        dok = "\n\n".join(parts)
    user = (f"Emiten: {rec['entitas']}\nTanggal acuan (as_of): {rec['as_of']}\n"
            f"Klaim: {rec['klaim']}\n\nDokumen:\n{dok}\n\n{FORMAT}")
    msgs = [{"role": "system", "content": system}]
    for u, a in SHOTS[: max(0, min(shots, len(SHOTS)))]:
        msgs += [{"role": "user", "content": u["content"].replace("{FORMAT}", FORMAT)}, a]
    return msgs + [{"role": "user", "content": user}]


def parse_output(text):
    """Ambil objek JSON pertama yang seimbang; jika gagal, cari kata verdict. Kembalikan (verdict, dict|None)."""
    start = text.find("{")
    if start >= 0:
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        d = json.loads(text[start:i + 1])
                        v = str(d.get("verdict", "")).strip().upper()
                        if v in VERDICTS:
                            return v, d
                    except json.JSONDecodeError:
                        pass
                    break
    m = re.search(r"NOT_ENOUGH_EVIDENCE|SUPPORTED|REFUTED", text.upper())
    return (m.group(0), None) if m else ("PARSE_ERROR", None)


class Mock:
    """Pengganti LLM untuk menguji alur tanpa GPU: abstain jika tak ada dokumen, selain itu SUPPORTED."""
    def __call__(self, messages):
        has_doc = "[Dokumen:" in messages[-1]["content"]
        v = "SUPPORTED" if has_doc else "NOT_ENOUGH_EVIDENCE"
        return json.dumps({"verdict": v, "claims": [], "evidence": [], "as_of": "", "abstain_reason": ""})


def decoding_desc():
    """Deskripsi decoding dari variabel lingkungan: bawaan greedy; LLM_TEMPERATURE>0 + LLM_SEED untuk run berulang (repeatability)."""
    t = float(os.environ.get("LLM_TEMPERATURE", "0") or 0)
    return "greedy" if t <= 0 else f"sampling T={t} top_p=0.95 seed={os.environ.get('LLM_SEED', '0')}"


class HF:
    def __init__(self, name, max_new_tokens, adapter=None):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
        self.tok = AutoTokenizer.from_pretrained(name)
        dm = "balanced" if torch.cuda.device_count() > 1 else "auto"  # bagi bobot ke dua T4 agar GPU 0 punya ruang untuk prefill panjang
        self.model = AutoModelForCausalLM.from_pretrained(name, quantization_config=bnb, device_map=dm)
        if adapter:  # B5: adapter LoRA/QLoRA di atas model dasar yang sama
            from peft import PeftModel
            self.model = PeftModel.from_pretrained(self.model, adapter)
        self.model.eval()
        self.max_new = max_new_tokens
        self.torch = torch
        self.temperature = float(os.environ.get("LLM_TEMPERATURE", "0") or 0)  # 0 = greedy (bawaan, deterministik)
        if self.temperature > 0:
            seed = int(os.environ.get("LLM_SEED", "0") or 0)
            torch.manual_seed(seed)
            torch.cuda.manual_seed_all(seed)

    def __call__(self, messages):
        prompt = self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        enc = self.tok(prompt, return_tensors="pt", add_special_tokens=False).to(self.model.device)
        n = enc["input_ids"].shape[1]
        try:
            with self.torch.no_grad():
                kw = dict(do_sample=True, temperature=self.temperature, top_p=0.95) if self.temperature > 0 else dict(do_sample=False)
                out = self.model.generate(**enc, max_new_tokens=self.max_new, **kw)
        except self.torch.OutOfMemoryError:
            del enc
            self.torch.cuda.empty_cache()
            raise
        return self.tok.decode(out[0][n:], skip_special_tokens=True)


def shrink(rec, frac):
    """Salinan rec dengan teks tiap halaman konteks dipotong ke frac panjang awal (dipakai hanya bila GPU kehabisan memori)."""
    r = dict(rec)
    r["context"] = [dict(c, text=c["text"][: int(len(c["text"]) * frac)]) for c in rec.get("context", [])]
    return r


def ask(llm, rec, a):
    """Panggil LLM; bila OOM, ulangi dengan konteks dipotong (60% lalu 35%). Mengembalikan (raw, frac) dengan frac=1.0 bila tanpa pemotongan."""
    for frac in (1.0, 0.6, 0.35):
        try:
            return llm(build_messages(shrink(rec, frac) if frac < 1 else rec, a.config, a.prompt, a.shots)), frac
        except Exception as e:
            if type(e).__name__ != "OutOfMemoryError" or frac == 0.35:
                raise
            print(f"  OOM pada {rec['query_id']}: konteks dipotong dari {frac:.0%} menjadi {(0.6 if frac == 1.0 else 0.35):.0%}")


def main():
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--config", required=True, help="label konfigurasi (b0, b1, b2, ..., atau r1t dst.); hanya untuk pencatatan")
    ap.add_argument("--out", required=True)
    ap.add_argument("--backend", choices=["hf", "mock"], default="hf")
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--max-new-tokens", type=int, default=400)
    ap.add_argument("--adapter", default=None, help="folder adapter LoRA (B5)")
    ap.add_argument("--shots", type=int, default=0, help="jumlah contoh few-shot fiktif (0-4); B1 dan seterusnya memakai 4")
    ap.add_argument("--prompt", choices=["v1", "v2", "zero"], default="v1", help="zero = polos tanpa aturan (B0); v1 = prompt awal (bawaan; terbaik pada dev), v2 = aturan tambahan (angka penuh, satuan, periode, mata uang; lebih buruk pada dev)")
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {json.loads(l)["query_id"] for l in out.open(encoding="utf-8")}
    recs = [json.loads(l) for l in open(a.cache, encoding="utf-8")]
    todo = [r for r in recs if r["query_id"] not in done]
    print(f"{len(recs)} query, {len(done)} sudah selesai, {len(todo)} dikerjakan (config {a.config}, {a.backend})")
    llm = Mock() if a.backend == "mock" else HF(a.model, a.max_new_tokens, a.adapter)
    meta = out.with_suffix(".meta.json")
    meta.write_text(json.dumps({"config": a.config, "prompt": a.prompt, "shots": a.shots, "model": a.model if a.backend == "hf" else "mock",
                                "max_new_tokens": a.max_new_tokens, "decoding": decoding_desc(),
                                "mulai": time.strftime("%Y-%m-%d %H:%M:%S")}, ensure_ascii=False), encoding="utf-8")
    with out.open("a", encoding="utf-8") as f:
        for i, r in enumerate(todo, 1):
            raw, frac = ask(llm, r, a)
            verdict, parsed = parse_output(raw)
            f.write(json.dumps({"query_id": r["query_id"], "config": a.config, "verdict": verdict,
                                "parsed": parsed, "raw": raw, "ctx_frac": frac}, ensure_ascii=False) + "\n")
            f.flush()
            if i % 10 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}")


if __name__ == "__main__":
    main()
