#!/usr/bin/env python
"""
port_sqlite.py — copy SQLite benchmark databases into MySQL and PostgreSQL.

Usage:
  python port_sqlite.py <sqlite_root> <prefix> --from-json <dev.json> [--only db1,db2] [--targets mysql,postgres]

  sqlite_root : folder containing <db_id>/<db_id>.sqlite   (Spider: data/spider_data/database, BIRD: data/bird/dev_databases)
  prefix      : target database name prefix, e.g. spider  -> spider_concert_singer
  --from-json : Spider/BIRD json file; the set of db_id values in it is ported

Design decisions (recorded for the paper):
  * identifiers (table/column names) are lower-cased, always quoted
  * column types are inferred from the DATA, not the declared type:
        all values integers (even if stored as text) -> BIGINT
        all values numeric                           -> DOUBLE PRECISION
        anything else                                -> TEXT
    empty strings in numeric columns become NULL
  * no primary/foreign keys or indexes are created (they do not change SELECT results)
  * MySQL databases use utf8mb4_0900_bin (case-sensitive, NO PAD: trailing spaces matter, like SQLite)
  * the literal strings 'null', 'NULL', 'None' in otherwise numeric columns are treated as NULL
  * NUL bytes in strings are removed (PostgreSQL rejects them)
"""
import argparse, json, os, sqlite3, sys, time

MYSQL = dict(host="localhost", user="t2sql", password="t2sql")
PG = dict(host="localhost", user="t2sql", password="t2sql")
BATCH = 2000


def q_my(name): return "`" + name.replace("`", "``") + "`"

def q_pg(name): return '"' + name.replace('"', '""') + '"'


import re
_INT = re.compile(r"^[+-]?\d{1,18}$")
_NUM = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")


def infer_type(cur, table, col):
    """Type from the DATA: text values that all look numeric are treated as numbers
    (SQLite benchmark databases often store ids/years as text); empty strings count as NULL."""
    is_int = is_num = True
    seen = False
    for (v,) in cur.execute(f'SELECT DISTINCT "{col}" FROM "{table}"'):
        if v is None or (isinstance(v, str) and v.strip().lower() in ("", "null", "none")):
            continue
        seen = True
        if isinstance(v, bool) or isinstance(v, int):
            continue
        if isinstance(v, float):
            is_int = False; continue
        if isinstance(v, (bytes, bytearray)):
            is_int = is_num = False; break
        sv = str(v).strip()
        if _INT.match(sv):
            continue
        is_int = False
        if _NUM.match(sv):
            continue
        is_num = False; break
    if not seen or is_int:
        return "BIGINT"
    if is_num:
        return "DOUBLE PRECISION"
    return "TEXT"


def clean(v, typ):
    if v is None:
        return None
    if typ == "TEXT":
        if isinstance(v, (bytes, bytearray)):
            return None  # BLOBs (images, documents) are not ported
        return str(v).replace("\x00", "")
    if typ == "BIGINT":
        if isinstance(v, str) and v.strip().lower() in ("", "null", "none"):
            return None
        try:
            iv = int(str(v).strip()) if not isinstance(v, (int, float)) else int(v)
            if -9223372036854775808 <= iv <= 9223372036854775807:
                return iv
            return None
        except (TypeError, ValueError):
            return None
    if isinstance(v, str) and v.strip().lower() in ("", "null", "none"):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def read_schema(sqlite_path):
    con = sqlite3.connect(sqlite_path)
    con.text_factory = lambda b: b.decode("utf-8", "replace")
    cur = con.cursor()
    tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    schema = []
    for t in tables:
        cols = cur.execute(f'PRAGMA table_info("{t}")').fetchall()
        seen, spec = set(), []
        for c in cols:
            name = c[1]
            low = name.lower()
            if low in seen:
                print(f"    WARNING: duplicate column after lower-casing: {t}.{name} — skipped")
                continue
            seen.add(low)
            spec.append((name, low, infer_type(cur, t, name)))
        schema.append((t, t.lower(), spec))
    return con, schema


def port_one(db_id, sqlite_path, prefix, targets):
    dbname = f"{prefix}_{db_id}".lower()
    con, schema = read_schema(sqlite_path)
    cur = con.cursor()
    t0 = time.time()
    n_rows = 0

    if "mysql" in targets:
        import pymysql
        m = pymysql.connect(charset="utf8mb4", **MYSQL)
        mc = m.cursor()
        mc.execute(f"DROP DATABASE IF EXISTS {q_my(dbname)}")
        mc.execute(f"CREATE DATABASE {q_my(dbname)} CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin")
        mc.execute(f"USE {q_my(dbname)}")
        for t, tl, spec in schema:
            mc.execute(f"CREATE TABLE {q_my(tl)} (" + ", ".join(f"{q_my(cl)} {'LONGTEXT' if typ == 'TEXT' else typ}" for _, cl, typ in spec) + ")")
            cols = ", ".join(f'"{c}"' for c, _, _ in spec)
            ins = f"INSERT INTO {q_my(tl)} VALUES ({', '.join(['%s'] * len(spec))})"
            buf = []
            for row in cur.execute(f'SELECT {cols} FROM "{t}"'):
                buf.append(tuple(clean(v, typ) for v, (_, _, typ) in zip(row, spec)))
                if len(buf) >= BATCH:
                    mc.executemany(ins, buf); buf = []
            if buf:
                mc.executemany(ins, buf)
            m.commit()
        mc.close(); m.close()

    if "postgres" in targets:
        import psycopg
        with psycopg.connect(dbname="postgres", autocommit=True, **PG) as p:
            p.execute(f"DROP DATABASE IF EXISTS {q_pg(dbname)}")
            p.execute(f"CREATE DATABASE {q_pg(dbname)}")
        with psycopg.connect(dbname=dbname, **PG) as p:
            pc = p.cursor()
            for t, tl, spec in schema:
                pc.execute(f"CREATE TABLE {q_pg(tl)} (" + ", ".join(f"{q_pg(cl)} {typ}" for _, cl, typ in spec) + ")")
                cols = ", ".join(f'"{c}"' for c, _, _ in spec)
                ins = f"INSERT INTO {q_pg(tl)} VALUES ({', '.join(['%s'] * len(spec))})"
                buf = []
                for row in cur.execute(f'SELECT {cols} FROM "{t}"'):
                    buf.append(tuple(clean(v, typ) for v, (_, _, typ) in zip(row, spec)))
                    n_rows += 1
                    if len(buf) >= BATCH:
                        pc.executemany(ins, buf); buf = []
                if buf:
                    pc.executemany(ins, buf)
            p.commit()
    con.close()
    print(f"  {db_id:35s} tables={len(schema):3d} rows={n_rows:9d}  {time.time() - t0:6.1f}s")
    return {"db_id": db_id, "target_db": dbname, "tables": [(tl, [(cl, typ) for _, cl, typ in spec]) for _, tl, spec in schema]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sqlite_root"); ap.add_argument("prefix")
    ap.add_argument("--from-json", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--targets", default="mysql,postgres")
    a = ap.parse_args()
    targets = a.targets.split(",")
    data = json.load(open(a.from_json))
    db_ids = sorted({d["db_id"] for d in data})
    if a.only:
        db_ids = [d for d in db_ids if d in a.only.split(",")]
    print(f"porting {len(db_ids)} databases from {a.sqlite_root} -> {targets}")
    manifest = []
    for db_id in db_ids:
        path = os.path.join(a.sqlite_root, db_id, db_id + ".sqlite")
        if not os.path.exists(path):
            print(f"  {db_id}: MISSING {path}"); continue
        try:
            manifest.append(port_one(db_id, path, a.prefix, targets))
        except Exception as e:
            print(f"  {db_id}: FAILED: {type(e).__name__}: {e}")
    os.makedirs("data/ported", exist_ok=True)
    out = f"data/ported/{a.prefix}_manifest.json"
    if os.path.exists(out):  # merge with the existing manifest (a --only run must not drop other databases)
        old = {m["db_id"]: m for m in json.load(open(out))}
        old.update({m["db_id"]: m for m in manifest}); manifest = list(old.values())
    json.dump(manifest, open(out, "w"), indent=1)
    print("manifest ->", out)


if __name__ == "__main__":
    main()
