"""QLoRA pada Qwen2.5-7B-Instruct (4-bit nf4) dengan data latih dari make_train.py. Hanya token jawaban asisten yang dilatih.

Smoke test (10 langkah, cek memori + waktu):
  python src/train_qlora.py --train data/train/train.jsonl --val data/train/val.jsonl --out adapter_smoke --max-steps 10
Latihan penuh:
  python src/train_qlora.py --train data/train/train.jsonl --val data/train/val.jsonl --out adapter_b5 --epochs 2
Mencetak: contoh dibuang (terlalu panjang), panjang token, memori puncak per GPU, detik/langkah, loss latih/validasi; menulis train_log.json di folder adapter.
"""
import argparse, json, time
from pathlib import Path


def encode(tok, messages, max_len):
    prompt = tok.apply_chat_template(messages[:-1], tokenize=False, add_generation_prompt=True)
    ans = messages[-1]["content"] + "<|im_end|>\n"
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    a = tok(ans, add_special_tokens=False)["input_ids"]
    if len(p) + len(a) > max_len:
        return None
    return {"input_ids": p + a, "labels": [-100] * len(p) + a, "attention_mask": [1] * (len(p) + len(a))}


def load(path, tok, max_len):
    rows, skipped, lens = [], 0, []
    for l in open(path, encoding="utf-8"):
        e = encode(tok, json.loads(l)["messages"], max_len)
        if e is None:
            skipped += 1
        else:
            rows.append(e)
            lens.append(len(e["input_ids"]))
    lens.sort()
    info = {"n": len(rows), "dibuang_terlalu_panjang": skipped, "len_median": lens[len(lens) // 2] if lens else 0, "len_max": lens[-1] if lens else 0}
    print(path, info)
    return rows, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True)
    ap.add_argument("--val", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="Qwen/Qwen2.5-7B-Instruct")
    ap.add_argument("--max-len", type=int, default=4096)
    ap.add_argument("--max-steps", type=int, default=-1)
    ap.add_argument("--epochs", type=float, default=2.0)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--r", type=int, default=16)
    ap.add_argument("--ga", type=int, default=8)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()

    import torch
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import (AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, Trainer, TrainerCallback, TrainingArguments)

    tok = AutoTokenizer.from_pretrained(a.model)
    tr, tr_info = load(a.train, tok, a.max_len)
    va, va_info = load(a.val, tok, a.max_len)
    bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True)
    dm = "balanced" if torch.cuda.device_count() > 1 else "auto"
    model = AutoModelForCausalLM.from_pretrained(a.model, quantization_config=bnb, device_map=dm)
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    cfg = LoraConfig(r=a.r, lora_alpha=2 * a.r, lora_dropout=0.05, task_type="CAUSAL_LM",
                     target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
    model = get_peft_model(model, cfg)
    model.print_trainable_parameters()

    def collate(batch):
        m = max(len(x["input_ids"]) for x in batch)
        pad = tok.pad_token_id
        return {"input_ids": torch.tensor([x["input_ids"] + [pad] * (m - len(x["input_ids"])) for x in batch]),
                "labels": torch.tensor([x["labels"] + [-100] * (m - len(x["labels"])) for x in batch]),
                "attention_mask": torch.tensor([x["attention_mask"] + [0] * (m - len(x["attention_mask"])) for x in batch])}

    log = {"args": vars(a), "train": tr_info, "val": va_info, "steps": []}
    t0 = time.time()

    class Cb(TrainerCallback):
        def on_log(self, args, state, control, logs=None, **kw):
            if logs:
                logs = dict(logs, t=round(time.time() - t0), step=state.global_step)
                log["steps"].append(logs)
                print(logs, flush=True)

    import dataclasses
    kw = dict(output_dir=a.out, per_device_train_batch_size=1, per_device_eval_batch_size=1, gradient_accumulation_steps=a.ga,
              num_train_epochs=a.epochs, max_steps=a.max_steps, learning_rate=a.lr, lr_scheduler_type="cosine",
              fp16=True, logging_steps=1 if a.max_steps > 0 else 5, eval_strategy="no", save_strategy="no", seed=a.seed,
              report_to=[], remove_unused_columns=False, gradient_checkpointing=True, optim="paged_adamw_8bit")
    fields = {f.name for f in dataclasses.fields(TrainingArguments)}
    kw["warmup_ratio" if "warmup_ratio" in fields else "warmup_steps"] = 0.05  # versi baru: warmup_steps < 1 = rasio
    dropped = [k for k in kw if k not in fields]
    if dropped:
        print("argumen tidak dikenal versi ini, dilewati:", dropped)
    args = TrainingArguments(**{k: v for k, v in kw.items() if k in fields})
    trainer = Trainer(model=model, args=args, train_dataset=tr, eval_dataset=va, data_collator=collate, callbacks=[Cb()])
    trainer.train()
    secs = time.time() - t0
    mem = {f"gpu{i}": round(torch.cuda.max_memory_allocated(i) / 2**30, 2) for i in range(torch.cuda.device_count())}
    ev = trainer.evaluate() if a.max_steps < 0 else {}
    log.update(detik_total=round(secs), memori_puncak_GiB=mem, eval=ev)
    print("memori puncak (GiB):", mem, "| total detik:", round(secs), "| eval:", ev)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    model.save_pretrained(a.out)
    (Path(a.out) / "train_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
