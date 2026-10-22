#!/usr/bin/env python
"""
infer_p2.py — greedy text-to-SQL inference with a dialect-aware prompt.

Usage: python infer_p2.py <model_or_merged_path> <in.jsonl> <out.jsonl> [adapter_path] [--4bit] [--no-dialect-tag] [--max-new 256]

in.jsonl lines need: question, schema, dialect, evidence (optional), sql (gold, copied through)
out.jsonl = input line + "pred" (the generated SQL) + "gen_s" (seconds)
"""
import argparse, json, re, sys, time, torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig

DIALECT_NAME = {"sqlite": "SQLite", "mysql": "MySQL 8", "postgres": "PostgreSQL 16"}
DIALECT_HINT = {
    "sqlite": "",
    "mysql": " Use MySQL syntax: back-tick quoted identifiers, standard date functions, LIMIT.",
    "postgres": " Use PostgreSQL syntax: double-quoted identifiers (all names are lower-case), standard date functions, LIMIT.",
}


def build_messages(it, dialect_tag=True):
    d = it["dialect"]
    sys_msg = "You are an expert SQL assistant. Given a database schema and a question, write ONE SQL query that answers the question. Output only the SQL query, no explanation."
    if dialect_tag:
        sys_msg += f" The target database engine is {DIALECT_NAME[d]}.{DIALECT_HINT[d]}"
    ev = f"\nEvidence: {it['evidence']}" if it.get("evidence") else ""
    user = f"Database schema:\n{it['schema']}\n{ev}\nQuestion: {it['question']}\nSQL:"
    return [{"role": "system", "content": sys_msg}, {"role": "user", "content": user}]


def extract_sql(text):
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.S)
    if m: text = m.group(1)
    text = text.strip()
    text = re.split(r"\n\s*\n", text)[0].strip()
    return text.rstrip(";").strip() + ";" if text else text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model"); ap.add_argument("infile"); ap.add_argument("outfile"); ap.add_argument("adapter", nargs="?", default=None)
    ap.add_argument("--4bit", dest="q4", action="store_true"); ap.add_argument("--no-dialect-tag", action="store_true")
    ap.add_argument("--max-new", type=int, default=256); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(a.model)
    kw = dict(torch_dtype=torch.bfloat16, device_map="cuda")
    if a.q4:
        kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_use_double_quant=True)
    model = AutoModelForCausalLM.from_pretrained(a.model, **kw)
    if a.adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, a.adapter)
    model.eval()

    items = [json.loads(l) for l in open(a.infile)]
    if a.limit: items = items[: a.limit]
    done = 0
    t_all = time.time()
    with open(a.outfile, "w") as out:
        for i, it in enumerate(items):
            msgs = build_messages(it, dialect_tag=not a.no_dialect_tag)
            inp = tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True).to("cuda")
            t0 = time.time()
            with torch.no_grad():
                gen = model.generate(**inp, max_new_tokens=a.max_new, do_sample=False, pad_token_id=tok.eos_token_id)
            text = tok.decode(gen[0][inp["input_ids"].shape[1]:], skip_special_tokens=True)
            it["pred"] = extract_sql(text); it["gen_s"] = round(time.time() - t0, 2)
            out.write(json.dumps(it, ensure_ascii=False) + "\n"); done += 1
            if (i + 1) % 50 == 0:
                print(f"  {i + 1}/{len(items)}  {time.time() - t_all:.0f}s", flush=True)
    print(f"done {done} -> {a.outfile}  ({time.time() - t_all:.0f}s)")


if __name__ == "__main__":
    main()
