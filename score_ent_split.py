#!/usr/bin/env python
"""score_ent_split.py — re-score every enterprise prediction file on the held-out test split (data/p2/splits/split_qids.json).
Usage: python score_ent_split.py
Prints: per-dialect EX on the 250 test questions for zero-shot / SFT-SQLite / SFT-multi / adapted models,
        per-database EX, and the leave-one-domain-out table (held-out database only)."""
import json, os
from collections import defaultdict

split = json.load(open("data/p2/splits/split_qids.json"))
test = {q: db for db, s in split.items() for q in s["test"]}
DBS = sorted(split); D = ["sqlite", "mysql", "postgres"]

def load(path):
    if not os.path.exists(path): return None
    return [json.loads(l) for l in open(path)]

def score(rows, dbs=None):
    rows = [r for r in rows if r.get("qid") in test and (dbs is None or test[r["qid"]] in dbs)]
    n = len(rows); c = sum(r.get("status") == "correct" for r in rows); e = sum(str(r.get("status", "")).startswith("error") for r in rows)
    return n, c, e

print("=== Enterprise held-out test (50 q/db x 5 dbs), execution accuracy %  [n correct/n, non-exec]")
models = [("zero-shot", "zs15_ent"), ("SFT-SQLite (E4)", "sft_sqlite_ent"), ("SFT-multi (E5)", "sft_multi_ent"),
          ("E5 + adapt k=10 (E7)", "e7_k10_ent_test"), ("E5 + adapt k=30 (E6a)", "e6a_k30_ent_test")]
print(f"{'model':26s}" + "".join(f"{d:>22s}" for d in D))
for name, tag in models:
    cells = []
    for d in D:
        rows = load(f"preds/p2/{tag}_{d}.eval.jsonl")
        if rows is None: cells.append(f"{'-':>22s}"); continue
        n, c, e = score(rows); cells.append(f"{100 * c / n:6.1f} ({c:3d}/{n:3d}, err {e:3d})")
    print(f"{name:26s}" + "".join(cells))

print("\n=== Per database (SQLite dialect), test questions only")
print(f"{'model':26s}" + "".join(f"{db:>15s}" for db in DBS))
for name, tag in models:
    rows = load(f"preds/p2/{tag}_sqlite.eval.jsonl")
    if rows is None: continue
    print(f"{name:26s}" + "".join(f"{100 * score(rows, [db])[1] / max(1, score(rows, [db])[0]):15.1f}" for db in DBS))

print("\n=== Leave-one-domain-out (E6b): adapted on the other 4 dbs, scored on the HELD-OUT db's 50 test questions")
print(f"{'held-out db':15s}" + "".join(f"{d + ' LODO':>14s}{d + ' E5':>12s}{d + ' k30':>12s}" for d in D))
for db in DBS:
    cells = []
    for d in D:
        lodo = load(f"preds/p2/e6b_lodo_{db}_ent_test_{d}.eval.jsonl"); e5 = load(f"preds/p2/sft_multi_ent_{d}.eval.jsonl"); k30 = load(f"preds/p2/e6a_k30_ent_test_{d}.eval.jsonl")
        for rows in (lodo, e5, k30):
            if rows is None: cells.append(f"{'-':>12s}"); continue
            n, c, e = score(rows, [db]); cells.append(f"{100 * c / max(1, n):12.1f}")
    print(f"{db:15s}" + "".join(cells))
