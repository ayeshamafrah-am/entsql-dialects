#!/usr/bin/env python
"""strip_hints.py — copies of the evaluation sets with the sample-value hints removed from the schema (ablation A2)."""
import json, os, glob
os.makedirs("data/p2/nohints", exist_ok=True)
for fn in sorted(glob.glob("data/p2/*_*.jsonl")):
    name = os.path.basename(fn)
    if name.startswith(("spider_train", "bird_train")): continue
    n = 0
    with open(f"data/p2/nohints/{name}", "w") as out:
        for l in open(fn):
            it = json.loads(l); it["schema"] = it["schema"].split("\n\n-- Sample values per text column:")[0]
            out.write(json.dumps(it, ensure_ascii=False) + "\n"); n += 1
    print(name, n)
