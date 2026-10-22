#!/usr/bin/env python
"""
analyze_errors.py — classify failures in the evaluation files (CPU only).

Usage: python analyze_errors.py <tag> [<tag> ...]      e.g. python analyze_errors.py sft_sqlite sft_multi e6a_k30
For every preds/p2/<tag>_<src>_<dialect>.eval.jsonl it prints the distribution of failure causes:
  non-executing: unknown column | unknown table | syntax | dialect function/operator | type mismatch | ambiguous column | group-by rule | other error
  executing but wrong: wrong result
Also writes results/errors_<tag>.json and, for the enterprise set, examples of each category to results/errors_<tag>_examples.txt
"""
import glob, json, os, re, sys
from collections import Counter, defaultdict

RULES = [  # (category, regex on the error message, case-insensitive)
    ("unknown column", r"no such column|unknown column|column .* does not exist|could not find column|has no column"),
    ("unknown table", r"no such table|doesn't exist|relation .* does not exist|table .* does not exist"),
    ("ambiguous column", r"ambiguous"),
    ("group-by rule", r"not in group by|must appear in the group by|nonaggregated column|aggregat"),
    ("dialect function/operator", r"no such function|function .* does not exist|operator does not exist|unknown function|function .* is not|julianday|strftime|date_format|to_char|instr|substr|iif|ilike|not supported"),
    ("type mismatch", r"invalid input syntax|type .* does not|cannot be cast|incorrect .* value|data type|out of range|truncated incorrect"),
    ("syntax", r"syntax error|near \"|you have an error in your sql syntax|unexpected|unterminated|incomplete input|misuse"),
    ("timeout", r"interrupt|timeout|canceling statement|execution time"),
    ("subquery rows", r"more than one row|subquery returns more than"),
]


def classify(status):
    if status == "correct": return "correct"
    if status == "wrong": return "wrong result"
    msg = status.lower()
    if msg.startswith("gold_error"): return "gold error"
    for cat, rx in RULES:
        if re.search(rx, msg): return cat
    return "other error"


def main():
    tags = sys.argv[1:] or ["zs15", "sft_sqlite", "sft_multi", "e6a_k30"]
    os.makedirs("results", exist_ok=True)
    for tag in tags:
        files = sorted(glob.glob(f"preds/p2/{tag}_*.eval.jsonl"))
        if not files: print(f"{tag}: no files"); continue
        summary = {}; examples = defaultdict(list)
        print(f"\n################ {tag}")
        for fn in files:
            name = os.path.basename(fn).replace(".eval.jsonl", "").replace(tag + "_", "")
            rows = [json.loads(l) for l in open(fn)]
            c = Counter(classify(r.get("status", "")) for r in rows); n = len(rows)
            summary[name] = {k: v for k, v in c.items()}
            fails = n - c["correct"]
            print(f"{name:26s} n={n:4d} correct={c['correct']:4d} | " + "  ".join(f"{k}={v}" for k, v in c.most_common() if k != "correct"))
            if name.startswith("ent"):
                for r in rows:
                    cat = classify(r.get("status", ""))
                    if cat not in ("correct",) and len(examples[(name, cat)]) < 3:
                        examples[(name, cat)].append((r["qid"], r["question"], (r.get("pred") or "")[:220], r.get("status", "")[:160]))
        json.dump(summary, open(f"results/errors_{tag}.json", "w"), indent=1)
        with open(f"results/errors_{tag}_examples.txt", "w") as f:
            for (name, cat), exs in sorted(examples.items()):
                f.write(f"\n=== {name} / {cat}\n")
                for qid, q, p, s in exs: f.write(f"[{qid}] Q: {q}\n   P: {p}\n   S: {s}\n")
        # aggregate by dialect across sources
        agg = defaultdict(Counter)
        for name, cnt in summary.items():
            d = name.split("_")[-1]
            for k, v in cnt.items(): agg[d][k] += v
        print("  by dialect (all sources): " + " | ".join(f"{d}: " + ", ".join(f"{k} {v}" for k, v in agg[d].most_common(5) if k != "correct") for d in ("sqlite", "mysql", "postgres")))


if __name__ == "__main__":
    main()
