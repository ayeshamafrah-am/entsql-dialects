#!/usr/bin/env python
"""infer_fewshot_p2.py  (Paper 2 revision) — same prompt as infer_p2.py plus k in-context examples (question -> SQL pairs) drawn
from a given file, matched by db_id when possible (in-domain examples), otherwise the first k of the file.
Usage: python infer_fewshot_p2.py <model> <in.jsonl> <out.jsonl> --shots <examples.jsonl> [--k 3] [--4bit] [--max-new 256]
"""
import argparse, json, time, torch
from collections import defaultdict
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from infer_p2 import build_messages, extract_sql

ap = argparse.ArgumentParser()
ap.add_argument("model"); ap.add_argument("infile"); ap.add_argument("outfile"); ap.add_argument("--shots", required=True)
ap.add_argument("--k", type=int, default=3); ap.add_argument("--4bit", dest="q4", action="store_true"); ap.add_argument("--max-new", type=int, default=256)
a = ap.parse_args()
shots = [json.loads(l) for l in open(a.shots)]
by_db = defaultdict(list)
for s in shots: by_db[s["db_id"]].append(s)
tok = AutoTokenizer.from_pretrained(a.model)
kw = dict(dtype=torch.bfloat16, device_map="cuda")
if a.q4: kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
model = AutoModelForCausalLM.from_pretrained(a.model, **kw).eval()
items = [json.loads(l) for l in open(a.infile)]; t_all = time.time()
with open(a.outfile, "w") as out:
    for i, it in enumerate(items):
        ex = (by_db.get(it["db_id"]) or shots)[: a.k]
        msgs = build_messages(it)
        demo = "\n\n".join(f"Question: {e['question']}\nSQL: {e['sql'].strip()}" for e in ex)
        msgs[1]["content"] = f"Examples of questions on this database with their {it['dialect']} SQL:\n\n{demo}\n\n" + msgs[1]["content"]
        inp = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True).to("cuda")
        t0 = time.time()
        with torch.no_grad(): gen = model.generate(**inp, max_new_tokens=a.max_new, do_sample=False, pad_token_id=tok.eos_token_id)
        it["pred"] = extract_sql(tok.decode(gen[0][inp["input_ids"].shape[1]:], skip_special_tokens=True)); it["gen_s"] = round(time.time() - t0, 2)
        out.write(json.dumps(it, ensure_ascii=False) + "\n")
        if (i + 1) % 50 == 0: print(f"  {i + 1}/{len(items)}  {time.time() - t_all:.0f}s", flush=True)
print(f"done {len(items)} -> {a.outfile} ({time.time() - t_all:.0f}s)")
