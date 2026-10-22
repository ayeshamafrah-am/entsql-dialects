#!/usr/bin/env python
"""
make_ent_splits.py — adaptation / test split of the enterprise gold set, per database.

Usage: python make_ent_splits.py [--adapt 30] [--seed 42]
Reads  data/p2/ent_{sqlite,mysql,postgres}.jsonl
Writes data/p2/splits/ent_test_<dialect>.jsonl             50 held-out questions per db (same qids in every dialect, where portable)
       data/p2/splits/ent_adapt_k30_<dialect>.jsonl        30 adaptation questions per db
       data/p2/splits/ent_adapt_k10_<dialect>.jsonl        first 10 of those
       data/p2/splits/lodo_<heldout_db>_adapt_<dialect>.jsonl   adaptation questions of the OTHER four dbs
       data/p2/splits/split_qids.json                      the qid assignment (for re-scoring older predictions)
The split is made on qids (U001..M080) so every dialect uses the same question partition.
"""
import argparse, json, os, random
from collections import defaultdict

ap = argparse.ArgumentParser(); ap.add_argument("--adapt", type=int, default=30); ap.add_argument("--seed", type=int, default=42)
a = ap.parse_args(); random.seed(a.seed)
D = ["sqlite", "mysql", "postgres"]
items = {d: [json.loads(l) for l in open(f"data/p2/ent_{d}.jsonl")] for d in D}
by_db = defaultdict(list)
for it in items["sqlite"]: by_db[it["db_id"]].append(it["qid"])
split = {}
for db, qids in sorted(by_db.items()):
    qids = sorted(qids); random.shuffle(qids)
    split[db] = {"adapt": sorted(qids[: a.adapt]), "test": sorted(qids[a.adapt:])}
os.makedirs("data/p2/splits", exist_ok=True)
json.dump(split, open("data/p2/splits/split_qids.json", "w"), indent=1)

def write(name, keep):
    for d in D:
        rows = [it for it in items[d] if keep(it)]
        with open(f"data/p2/splits/{name}_{d}.jsonl", "w") as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"  {name}_{d}: {len(rows)}")

adapt_all = {q for s in split.values() for q in s["adapt"]}
adapt10 = {q for s in split.values() for q in s["adapt"][:10]}
test_all = {q for s in split.values() for q in s["test"]}
write("ent_test", lambda it: it["qid"] in test_all)
write(f"ent_adapt_k{a.adapt}", lambda it: it["qid"] in adapt_all)
write("ent_adapt_k10", lambda it: it["qid"] in adapt10)
for db in split:
    others = {q for d2, s in split.items() if d2 != db for q in s["adapt"]}
    write(f"lodo_{db}_adapt", lambda it, o=others: it["qid"] in o)
print("split ->", {db: (len(s["adapt"]), len(s["test"])) for db, s in split.items()})
