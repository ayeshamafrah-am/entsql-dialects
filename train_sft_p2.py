#!/usr/bin/env python
"""
train_sft_p2.py — LoRA supervised fine-tuning with the same dialect-aware prompt as infer_p2.py.

Usage: python train_sft_p2.py <base_model> <out_dir> <train.jsonl> [<train2.jsonl> ...] [--epochs 1] [--lr 2e-4] [--no-dialect-tag] [--4bit]
Each train file: lines with question, schema, dialect, evidence, sql (the format written by make_p2_data.py).
The prompt is built by infer_p2.build_messages so training and inference never drift apart.
"""
import argparse, json, random, time, torch
from datasets import Dataset
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import LoraConfig
from trl import SFTTrainer, SFTConfig
from infer_p2 import build_messages

ap = argparse.ArgumentParser()
ap.add_argument("model"); ap.add_argument("out"); ap.add_argument("files", nargs="+")
ap.add_argument("--epochs", type=float, default=1.0); ap.add_argument("--lr", type=float, default=2e-4)
ap.add_argument("--max-len", type=int, default=3072); ap.add_argument("--accum", type=int, default=16)
ap.add_argument("--no-dialect-tag", action="store_true"); ap.add_argument("--4bit", dest="q4", action="store_true"); ap.add_argument("--seed", type=int, default=42)
ap.add_argument("--init-adapter", default=None, help="continue training an existing LoRA adapter (domain adaptation)")
ap.add_argument("--warmup", type=int, default=30)
a = ap.parse_args()
random.seed(a.seed)

rows = []
for fn in a.files:
    for l in open(fn):
        it = json.loads(l)
        rows.append({"prompt": build_messages(it, dialect_tag=not a.no_dialect_tag), "completion": [{"role": "assistant", "content": it["sql"].strip()}]})
random.shuffle(rows)
print(f"{len(rows)} training examples from {len(a.files)} files")
ds = Dataset.from_list(rows)

tok = AutoTokenizer.from_pretrained(a.model)
kw = dict(dtype=torch.bfloat16, device_map="cuda")
if a.q4:
    kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
model = AutoModelForCausalLM.from_pretrained(a.model, **kw)
if a.init_adapter:
    from peft import PeftModel
    model = PeftModel.from_pretrained(model, a.init_adapter, is_trainable=True)
    print("continuing from adapter", a.init_adapter)

cfg = SFTConfig(
    output_dir=a.out, num_train_epochs=a.epochs, learning_rate=a.lr, lr_scheduler_type="cosine", warmup_steps=a.warmup,
    per_device_train_batch_size=1, gradient_accumulation_steps=a.accum, gradient_checkpointing=True,
    bf16=True, logging_steps=10, save_strategy="epoch", save_total_limit=1, report_to="none",
    max_length=a.max_len, seed=a.seed, dataloader_num_workers=0,
)
lora = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM", target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
trainer = SFTTrainer(model=model, args=cfg, train_dataset=ds, processing_class=tok, peft_config=None if a.init_adapter else lora)
t0 = time.time()
trainer.train()
trainer.save_model(a.out)
print(f"saved adapter to {a.out}; wall-clock {(time.time() - t0) / 3600:.2f} h; peak VRAM {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")
json.dump(trainer.state.log_history, open(f"{a.out}/log_history.json", "w"), indent=1)
