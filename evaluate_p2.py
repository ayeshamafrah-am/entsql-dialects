#!/usr/bin/env python
"""
evaluate_p2.py — execution accuracy on SQLite / MySQL / PostgreSQL.

Usage: python evaluate_p2.py <pred.jsonl> [--out results.jsonl]
pred.jsonl lines need: dialect, db_ref, sql (gold), pred, difficulty (optional), db_id
Prints overall EX, non-executing count, and a breakdown by difficulty (or slot type) and by db_id.
Comparison: result sets as unordered multisets, numeric tolerance 3 decimals (same rules as verify_gold.py).
"""
import argparse, json, sqlite3, threading, time
from collections import defaultdict
from decimal import Decimal

TIMEOUT = 30
PG = dict(host="localhost", user="t2sql", password="t2sql")
MY = dict(host="localhost", user="t2sql", password="t2sql")


def norm(v):
    if v is None: return "<NULL>"
    if isinstance(v, (bytes, bytearray)): v = bytes(v).decode("utf-8", "replace")
    if isinstance(v, bool): return int(v)
    if isinstance(v, Decimal): v = float(v)
    if isinstance(v, float):
        if v != v: return "<NaN>"
        return int(round(v)) if abs(v - round(v)) < 1e-6 else round(v, 3)
    if isinstance(v, int): return v
    s = str(v)
    if s.strip().lower() in ("", "null", "none"): return "<NULL>"
    try:
        f = float(s)
        if abs(f - round(f)) < 1e-6 and abs(f) < 1e15: return int(round(f))
        return round(f, 3)
    except ValueError:
        return s


def canon(rows):
    return sorted((tuple(norm(v) for v in r) for r in rows), key=lambda r: tuple((type(x).__name__, str(x)) for x in r))


class Runner:
    def __init__(self):
        self.my = None; self.my_db = None; self.pg = None; self.pg_db = None
    def run(self, dialect, ref, sql):
        if dialect == "sqlite":
            con = sqlite3.connect(ref); con.text_factory = lambda b: b.decode("utf-8", "replace")
            t = threading.Timer(TIMEOUT, con.interrupt); t.start()
            try: return con.execute(sql).fetchall()
            finally: t.cancel(); con.close()
        if dialect == "mysql":
            import pymysql
            if self.my is None or self.my_db != ref:
                if self.my: self.my.close()
                self.my = pymysql.connect(database=ref, charset="utf8mb4", autocommit=True, **MY); self.my_db = ref
                self.my.cursor().execute(f"SET SESSION MAX_EXECUTION_TIME={TIMEOUT * 1000}")
            cur = self.my.cursor()
            try: cur.execute(sql); return cur.fetchall()
            finally: cur.close()
        if dialect == "postgres":
            import psycopg
            if self.pg is None or self.pg_db != ref:
                if self.pg: self.pg.close()
                self.pg = psycopg.connect(dbname=ref, autocommit=True, **PG); self.pg_db = ref
                self.pg.execute(f"SET statement_timeout = {TIMEOUT * 1000}")
            with self.pg.cursor() as cur:
                cur.execute(sql); return cur.fetchall()
        raise ValueError(dialect)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pred"); ap.add_argument("--out", default=None)
    a = ap.parse_args()
    items = [json.loads(l) for l in open(a.pred)]
    R = Runner(); t0 = time.time()
    n = correct = errors = 0
    by_diff = defaultdict(lambda: [0, 0]); by_db = defaultdict(lambda: [0, 0, 0])
    out = open(a.out, "w") if a.out else None
    for it in items:
        n += 1; d = it["dialect"]; key = it.get("difficulty") or "all"
        try:
            gold = canon(R.run(d, it["db_ref"], it["sql"]))
        except Exception as e:
            it["status"] = "gold_error: " + str(e).splitlines()[0][:120]; by_diff[key][1] += 1; by_db[it["db_id"]][1] += 1
            if out: out.write(json.dumps(it, ensure_ascii=False) + "\n")
            continue
        pred = (it.get("pred") or "").strip()
        try:
            res = canon(R.run(d, it["db_ref"], pred))
            ok = res == gold
            it["status"] = "correct" if ok else "wrong"
        except Exception as e:
            ok = False; errors += 1; it["status"] = "error: " + str(e).splitlines()[0][:120]; by_db[it["db_id"]][2] += 1
        correct += ok; by_diff[key][0] += ok; by_diff[key][1] += 1; by_db[it["db_id"]][0] += ok; by_db[it["db_id"]][1] += 1
        if out: out.write(json.dumps(it, ensure_ascii=False) + "\n")
    if out: out.close()
    print(f"\n{a.pred}: n={n} dialect={items[0]['dialect']}  EX = {100 * correct / n:.1f}%  ({correct}/{n})  non-executing = {errors}  [{time.time() - t0:.0f}s]")
    print("  by difficulty/type:")
    for k in sorted(by_diff): c, t = by_diff[k]; print(f"    {k:12s} {100 * c / t:5.1f}%  ({c}/{t})")
    print("  by database:")
    for k in sorted(by_db): c, t, e = by_db[k]; print(f"    {k:28s} {100 * c / t:5.1f}%  ({c}/{t})  errors {e}")
    json.dump({"file": a.pred, "n": n, "correct": correct, "ex": round(100 * correct / n, 2), "errors": errors,
               "by_difficulty": {k: v for k, v in by_diff.items()}, "by_db": {k: v for k, v in by_db.items()}}, open(a.pred + ".summary.json", "w"), indent=1)


if __name__ == "__main__":
    main()
