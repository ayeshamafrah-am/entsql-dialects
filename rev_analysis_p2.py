#!/usr/bin/env python
"""rev_analysis_p2.py  (Paper 2 revision, CPU only)
Reads preds/p2/*.eval.jsonl and produces, for the IJCDS revision:
  1. Structural error categories for every failure (schema linking: tables / columns; joins; aggregation or grouping;
     dialect-specific functions; filter / value / other), per model, source, dialect and (for EntSQL) database.
  2. Bootstrap 95% confidence intervals (1,000 resamples) for the EntSQL held-out test accuracies, the gain of each adapted
     model over the multi-dialect model (paired), and the leave-one-domain-out gain per held-out database.
  3. Optional: the same for the 7B reference (tags qc7b_zs, qc7b_fs) and the k=20 / seed runs if their files exist.
Writes results/rev_errors.json, results/rev_boot.json and results/rev_summary.txt. Usage: python rev_analysis_p2.py
"""
import glob, json, os, re, random, sys
from collections import Counter, defaultdict
import sqlglot
from sqlglot import exp

random.seed(42)
DIAL = {"sqlite": "sqlite", "mysql": "mysql", "postgres": "postgres"}
DATE_FUNCS = r"strftime|julianday|date_format|to_char|extract\(|datediff|date_sub|date_add|interval|now\(\)|curdate|year\(|month\(|iif\(|instr\(|substr\(|substring\(|ilike|::|cast\("

RULES = [
    ("schema: column", r"no such column|unknown column|column .* does not exist|could not find column|has no column"),
    ("schema: table", r"no such table|doesn't exist|relation .* does not exist|table .* does not exist"),
    ("schema: column", r"ambiguous"),
    ("aggregation / grouping", r"not in group by|must appear in the group by|nonaggregated column|aggregat"),
    ("dialect function", r"no such function|function .* does not exist|operator does not exist|unknown function|function .* is not|julianday|strftime|date_format|to_char|instr|substr|iif|ilike|not supported"),
    ("dialect function", r"invalid input syntax|type .* does not|cannot be cast|incorrect .* value|data type|out of range|truncated incorrect"),
    ("syntax / other", r"syntax error|near \"|you have an error in your sql syntax|unexpected|unterminated|incomplete input|misuse"),
    ("syntax / other", r"interrupt|timeout|canceling statement|execution time|more than one row|subquery returns more than"),
]


def parse(sql, d):
    try: return sqlglot.parse_one(sql, read=DIAL[d])
    except Exception: return None


def feats(tree):
    tables = {t.name.lower() for t in tree.find_all(exp.Table)}
    cols = {c.name.lower() for c in tree.find_all(exp.Column)}
    joins = len(list(tree.find_all(exp.Join)))
    aggs = Counter(type(a).__name__ for a in tree.find_all(exp.AggFunc))
    group = tree.find(exp.Group) is not None; having = tree.find(exp.Having) is not None
    sub = len(list(tree.find_all(exp.Subquery))) + len(list(tree.find_all(exp.Select))) - 1
    order = tree.find(exp.Order) is not None; limit = tree.find(exp.Limit) is not None
    return dict(tables=tables, cols=cols, joins=joins, aggs=aggs, group=group, having=having, sub=sub, order=order, limit=limit)


def classify(row):
    st = str(row.get("status", "")); d = row["dialect"]
    if st == "correct": return "correct"
    if st.startswith("gold_error"): return "gold error"
    if st != "wrong":
        msg = st.lower()
        for cat, rx in RULES:
            if re.search(rx, msg): return cat
        return "syntax / other"
    # executing but wrong: first structural difference between prediction and gold
    g = parse(row["sql"], d); p = parse(row.get("pred") or "", d)
    if g is None or p is None: return "syntax / other"
    fg, fp = feats(g), feats(p)
    if fg["tables"] != fp["tables"]: return "schema: table"
    if fg["joins"] != fp["joins"]: return "joins"
    if fg["sub"] != fp["sub"] or fg["group"] != fp["group"] or fg["having"] != fp["having"] or fg["aggs"] != fp["aggs"]: return "aggregation / grouping"
    if re.search(DATE_FUNCS, (row.get("pred") or "").lower()) and not re.search(DATE_FUNCS, row["sql"].lower()) or \
       re.search(DATE_FUNCS, row["sql"].lower()) and not re.search(DATE_FUNCS, (row.get("pred") or "").lower()): return "dialect function"
    if fg["cols"] != fp["cols"]: return "schema: column"
    return "filter / value / other"


CATS = ["schema: table", "schema: column", "joins", "aggregation / grouping", "dialect function", "filter / value / other", "syntax / other"]
split = json.load(open("data/p2/splits/split_qids.json")) if os.path.exists("data/p2/splits/split_qids.json") else {}
test = {q: db for db, s in split.items() for q in s["test"]}

# ---------------- 1. error categories
MODELS = [("zs15", "Zero-shot 1.5B"), ("sft_sqlite", "SFT SQLite-only"), ("sft_multi", "SFT multi-dialect"), ("e6a_k30_ent_test", "+ adapt 30 q/db"),
          ("qc7b_zs", "Qwen2.5-Coder-7B zero-shot"), ("qc7b_fs_ent_test", "Qwen2.5-Coder-7B 3-shot")]
errors = {}; out_lines = []
for tag, label in MODELS:
    for fn in sorted(glob.glob(f"preds/p2/{tag}_*.eval.jsonl")):
        name = os.path.basename(fn).replace(".eval.jsonl", "")
        if name.startswith(tag + "_") is False: continue
        rest = name[len(tag) + 1:]
        parts = rest.split("_"); d = parts[-1]; src = "_".join(parts[:-1])
        rows = [json.loads(l) for l in open(fn)]
        if src.startswith("ent"): rows = [r for r in rows if r.get("qid") in test] if test else rows
        c = Counter(classify(r) for r in rows)
        errors[name] = {"model": label, "source": src, "dialect": d, "n": len(rows), "counts": dict(c)}
        out_lines.append(f"{label:28s} {src:9s} {d:9s} n={len(rows):4d} correct={c['correct']:4d} | " + "  ".join(f"{k}={c[k]}" for k in CATS if c[k]))
        if src.startswith("ent"):
            by_db = defaultdict(Counter)
            for r in rows: by_db[r["db_id"]][classify(r)] += 1
            errors[name]["by_db"] = {db: dict(cnt) for db, cnt in by_db.items()}
json.dump(errors, open("results/rev_errors.json", "w"), indent=1)

# ---------------- 2. bootstrap CIs
def load(path):
    if not os.path.exists(path): return None
    rows = [json.loads(l) for l in open(path)]
    return {r["qid"]: int(r.get("status") == "correct") for r in rows if r.get("qid") in test} if test else None


def boot(vals, B=1000):
    n = len(vals); ms = []
    for _ in range(B):
        s = [vals[random.randrange(n)] for _ in range(n)]; ms.append(100 * sum(s) / n)
    ms.sort(); return 100 * sum(vals) / n, ms[int(0.025 * B)], ms[int(0.975 * B)]


def pboot(a, b, B=1000):   # paired difference a - b over common qids
    q = sorted(set(a) & set(b)); n = len(q); diffs = [a[k] - b[k] for k in q]; ms = []
    for _ in range(B):
        s = [diffs[random.randrange(n)] for _ in range(n)]; ms.append(100 * sum(s) / n)
    ms.sort(); return 100 * sum(diffs) / n, ms[int(0.025 * B)], ms[int(0.975 * B)], n


boots = {}
CONF = [("sft_multi_ent", "SFT multi-dialect"), ("e7_k10_ent_test", "+ adapt 10"), ("e6a_k20_ent_test", "+ adapt 20"), ("e6a_k30_ent_test", "+ adapt 30"),
        ("e6a_k30s2_ent_test", "+ adapt 30 (seed 2)"), ("e6a_k30s3_ent_test", "+ adapt 30 (seed 3)"), ("qc7b_zs_ent", "7B zero-shot"), ("qc7b_fs_ent_test", "7B 3-shot")]
for d in ("sqlite", "mysql", "postgres"):
    base = load(f"preds/p2/sft_multi_ent_{d}.eval.jsonl")
    for tag, label in CONF:
        v = load(f"preds/p2/{tag}_{d}.eval.jsonl")
        if not v: continue
        m, lo, hi = boot(list(v.values()))
        rec = {"ex": round(m, 1), "ci": [round(lo, 1), round(hi, 1)], "n": len(v)}
        if base and tag != "sft_multi_ent":
            dm, dlo, dhi, n = pboot(v, base); rec["gain_vs_multi"] = [round(dm, 1), round(dlo, 1), round(dhi, 1)]
        boots[f"{label} | {d}"] = rec
        out_lines.append(f"CI  {label:24s} {d:9s} EX {m:5.1f} [{lo:5.1f}, {hi:5.1f}]" + (f"   gain vs multi {rec['gain_vs_multi'][0]:+5.1f} [{rec['gain_vs_multi'][1]:+5.1f}, {rec['gain_vs_multi'][2]:+5.1f}]" if "gain_vs_multi" in rec else ""))
    # LODO per held-out db
    for db in sorted(split):
        lodo = load(f"preds/p2/e6b_lodo_{db}_ent_test_{d}.eval.jsonl")
        if not lodo or not base: continue
        a = {q: v for q, v in lodo.items() if test[q] == db}; b = {q: v for q, v in base.items() if test[q] == db}
        m, lo, hi = boot(list(a.values())); dm, dlo, dhi, n = pboot(a, b)
        boots[f"LODO {db} | {d}"] = {"ex": round(m, 1), "ci": [round(lo, 1), round(hi, 1)], "gain_vs_multi": [round(dm, 1), round(dlo, 1), round(dhi, 1)], "n": n}
        out_lines.append(f"CI  LODO {db:14s} {d:9s} EX {m:5.1f} [{lo:5.1f}, {hi:5.1f}]   gain vs multi {dm:+5.1f} [{dlo:+5.1f}, {dhi:+5.1f}]  n={n}")
    # LODO pooled (all five held-out sets together)
    pa, pb = {}, {}
    for db in sorted(split):
        lodo = load(f"preds/p2/e6b_lodo_{db}_ent_test_{d}.eval.jsonl")
        if lodo and base:
            pa.update({q: v for q, v in lodo.items() if test[q] == db}); pb.update({q: v for q, v in base.items() if test[q] == db})
    if pa:
        m, lo, hi = boot(list(pa.values())); dm, dlo, dhi, n = pboot(pa, pb)
        boots[f"LODO pooled | {d}"] = {"ex": round(m, 1), "ci": [round(lo, 1), round(hi, 1)], "gain_vs_multi": [round(dm, 1), round(dlo, 1), round(dhi, 1)], "n": n}
        out_lines.append(f"CI  LODO pooled        {d:9s} EX {m:5.1f} [{lo:5.1f}, {hi:5.1f}]   gain vs multi {dm:+5.1f} [{dlo:+5.1f}, {dhi:+5.1f}]  n={n}")
json.dump(boots, open("results/rev_boot.json", "w"), indent=1)
open("results/rev_summary.txt", "w").write("\n".join(out_lines) + "\n")
print("\n".join(out_lines)); print("\nwrote results/rev_errors.json, results/rev_boot.json, results/rev_summary.txt")
