#!/usr/bin/env python
"""
make_p2_data.py — build Paper-2 evaluation/training sets, one file per (source, dialect).

Usage: python make_p2_data.py
Inputs : data/ported/{spider,bird,ent}_manifest.json  (from port_sqlite.py)
         data/ported/spider_dev_ported.jsonl, bird_dev_ported.jsonl, ent_gold_ported.jsonl (from verify_gold.py)
Outputs: data/p2/<source>_<dialect>.jsonl with fields
         source, db_id, dialect, db_ref (sqlite path | mysql db | postgres db), question, evidence, difficulty, schema, sql
Only questions whose gold query was verified to MATCH on that dialect are kept (so every gold answer is correct by construction).
"""
import json, os, sqlite3

MAX_CAT = 12   # columns with <= this many distinct values are listed fully (categorical codes)
N_EX = 3       # otherwise this many example values


def value_hints(sqlite_path, cache={}):
    """Sample values per text column, taken from the SQLite copy (identical data in all dialects)."""
    if sqlite_path in cache: return cache[sqlite_path]
    con = sqlite3.connect(sqlite_path); con.text_factory = lambda b: b.decode("utf-8", "replace")
    lines = []
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
        for c in con.execute(f'PRAGMA table_info("{t}")'):
            col = c[1]
            try:
                vals = [r[0] for r in con.execute(f'SELECT DISTINCT "{col}" FROM "{t}" WHERE "{col}" IS NOT NULL AND typeof("{col}") = \'text\' LIMIT {MAX_CAT + 1}')]
            except sqlite3.Error:
                continue
            if not vals: continue
            vals = [str(v)[:40] for v in vals]
            if len(vals) <= MAX_CAT: shown = vals
            else: shown = vals[:N_EX] + ["..."]
            lines.append(f"{t}.{col}: " + ", ".join(shown))
    con.close()
    text = "\n".join(lines)
    if len(text) > 6000: text = text[:6000] + "\n..."
    cache[sqlite_path] = text
    return text

DIALECTS = ["sqlite", "mysql", "postgres"]
SOURCES = {"spider": "data/ported/spider_dev_ported.jsonl", "bird": "data/ported/bird_dev_ported.jsonl", "ent": "data/ported/ent_gold_ported.jsonl",
           "spider_train": "data/ported/spider_train_ported.jsonl", "bird_train": "data/ported/bird_train_ported.jsonl"}
PREFIX = {"spider": "spider", "bird": "bird", "ent": "ent", "spider_train": "spider", "bird_train": "bird"}


def ddl_from_manifest(entry, dialect):
    q = (lambda s: "`" + s + "`") if dialect == "mysql" else (lambda s: '"' + s + '"')
    tmap = {"BIGINT": "BIGINT", "DOUBLE PRECISION": "DOUBLE" if dialect == "mysql" else "DOUBLE PRECISION", "TEXT": "TEXT"}
    lines = []
    for tl, cols in entry["tables"]:
        lines.append(f"CREATE TABLE {q(tl)} (\n" + ",\n".join(f"  {q(cl)} {tmap[typ]}" for cl, typ in cols) + "\n);")
    return "\n".join(lines)


def main():
    os.makedirs("data/p2", exist_ok=True)
    for src, path in SOURCES.items():
        if not os.path.exists(path):
            print(f"skip {src}: {path} missing"); continue
        manifest = {m["db_id"]: m for m in json.load(open(f"data/ported/{PREFIX[src]}_manifest.json"))}
        items = [json.loads(l) for l in open(path)]
        for d in DIALECTS:
            out = []; missing = set()
            for it in items:
                if d != "sqlite" and it.get("port", {}).get(d) != "match":
                    continue
                m = manifest.get(it["db_id"])
                if d != "sqlite" and m is None:
                    missing.add(it["db_id"]); continue
                if d == "sqlite":
                    schema, sql, ref = it["schema"], it["sql"], it["db_path"]
                else:
                    schema, sql, ref = ddl_from_manifest(m, d), it["sql_" + d], m["target_db"]
                hints = value_hints(it["db_path"])
                if hints:
                    if d != "sqlite":  # identifiers are lower-cased in the ported databases
                        hints = "\n".join((l.split(":", 1)[0].lower() + ":" + l.split(":", 1)[1]) if ":" in l else l for l in hints.split("\n"))
                    schema = schema + "\n\n-- Sample values per text column:\n" + hints
                out.append({"source": src, "db_id": it["db_id"], "dialect": d, "db_ref": ref, "question": it["question"],
                            "evidence": it.get("evidence", ""), "difficulty": it.get("difficulty", ""), "schema": schema, "sql": sql,
                            "qid": it.get("id", "")})
            fn = f"data/p2/{src}_{d}.jsonl"
            with open(fn, "w") as f:
                for o in out: f.write(json.dumps(o, ensure_ascii=False) + "\n")
            print(f"{fn:34s} {len(out):5d} questions" + (f"   (skipped, not ported: {sorted(missing)})" if missing else ""))


if __name__ == "__main__":
    main()
