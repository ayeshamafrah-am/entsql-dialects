#!/usr/bin/env python
"""make_ent_unified.py — turn the reviewed gold questions into the unified JSONL format used by verify_gold.py.
Usage: python make_ent_unified.py <gold.jsonl> <out.jsonl>
  gold.jsonl : one line per question {id, db_id, type, question, sql}
Adds db_path, schema (SQLite DDL from the database itself), difficulty (= slot type), evidence ''."""
import json, sqlite3, sys

gold, out = sys.argv[1], sys.argv[2]
schemas = {}
n = 0
with open(out, "w") as f:
    for line in open(gold):
        g = json.loads(line)
        db = g["db_id"]; path = f"data/enterprise/{db}/{db}.sqlite"
        if db not in schemas:
            con = sqlite3.connect(path)
            schemas[db] = "\n".join(r[0] + ";" for r in con.execute("SELECT sql FROM sqlite_master WHERE type='table' ORDER BY rowid"))
            con.close()
        f.write(json.dumps({"source": "ent", "id": g["id"], "db_id": db, "db_path": path, "question": g["question"], "evidence": "",
                            "sql": g["sql"], "difficulty": g["type"], "schema": schemas[db]}, ensure_ascii=False) + "\n"); n += 1
print(n, "questions ->", out)
