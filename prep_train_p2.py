#!/usr/bin/env python
"""
prep_train_p2.py — select the Paper-2 training questions and list the databases that must be ported.

Usage: python prep_train_p2.py [--bird-n 4000] [--max-mb 300] [--seed 42]
Reads  data/unified/spider_train.jsonl, data/unified/bird_train.jsonl
Writes data/unified/bird_train_p2.jsonl              (BIRD-train subset: questions on databases <= max-mb, sampled)
       data/ported/spider_train_dbs.json, bird_train_dbs.json   (db_id lists for port_sqlite.py --from-json)
"""
import argparse, json, os, random
from collections import Counter

ap = argparse.ArgumentParser(); ap.add_argument("--bird-n", type=int, default=4000); ap.add_argument("--max-mb", type=int, default=300); ap.add_argument("--seed", type=int, default=42)
a = ap.parse_args(); random.seed(a.seed)

spider = [json.loads(l) for l in open("data/unified/spider_train.jsonl")]
bird = [json.loads(l) for l in open("data/unified/bird_train.jsonl")]
print(f"spider train {len(spider)} questions, {len({x['db_id'] for x in spider})} databases")
json.dump([{"db_id": d} for d in sorted({x["db_id"] for x in spider})], open("data/ported/spider_train_dbs.json", "w"))

size = {}
for x in bird:
    if x["db_id"] not in size:
        size[x["db_id"]] = os.path.getsize(x["db_path"]) / 1e6 if os.path.exists(x["db_path"]) else float("inf")
small = {d for d, s in size.items() if s <= a.max_mb}
big = sorted((d, round(s)) for d, s in size.items() if s > a.max_mb)
print(f"bird train {len(bird)} questions, {len(size)} databases; {len(small)} databases <= {a.max_mb} MB; excluded: {big}")
pool = [x for x in bird if x["db_id"] in small]
sub = random.sample(pool, min(a.bird_n, len(pool)))
with open("data/unified/bird_train_p2.jsonl", "w") as f:
    for x in sub: f.write(json.dumps(x, ensure_ascii=False) + "\n")
used = sorted({x["db_id"] for x in sub})
json.dump([{"db_id": d} for d in used], open("data/ported/bird_train_dbs.json", "w"))
print(f"bird subset: {len(sub)} questions on {len(used)} databases, total {sum(size[d] for d in used):.0f} MB; difficulty {Counter(x.get('difficulty') for x in sub)}")
