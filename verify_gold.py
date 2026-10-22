#!/usr/bin/env python
"""
verify_gold.py — translate gold SQLite queries to MySQL / PostgreSQL and verify
that they return the same result set on the ported databases.

Usage:
  python verify_gold.py <unified.jsonl> <prefix> <out.jsonl> [--targets mysql,postgres] [--limit N]

For every question the output line has the original fields plus
  sql_mysql, sql_postgres          : transpiled gold queries (lower-cased, quoted identifiers)
  port: {"mysql": status, "postgres": status}
       status = "match" | "mismatch" | "mismatch_tie" | "mismatch_barecol" | "exec_error: ..." | "transpile_error: ..." | "sqlite_error: ..."
A summary table is printed and saved next to the output as <out>.report.json
"""
import argparse, json, os, sqlite3, sys, threading, time
from decimal import Decimal
import sqlglot
from sqlglot import exp

TIMEOUT = 30  # seconds per query
PG = dict(host="localhost", user="t2sql", password="t2sql")
MY = dict(host="localhost", user="t2sql", password="t2sql")


# ---------------- transpile ----------------
_cols_cache = {}
def column_names(db_path):
    """set of lower-cased column names in the SQLite database (for the double-quote fix)"""
    if db_path not in _cols_cache:
        con = sqlite3.connect(db_path); names = set()
        for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            names.add(t.lower())
            for c in con.execute(f'PRAGMA table_info("{t}")'):
                names.add(c[1].lower())
        con.close(); _cols_cache[db_path] = names
    return _cols_cache[db_path]


def transpile(sql, dialect, colnames=frozenset()):
    tree = sqlglot.parse_one(sql, read="sqlite")
    # SQLite accepts "France" as a string literal when no such column exists; other engines do not
    for col in list(tree.find_all(exp.Column)):
        ident = col.this
        if isinstance(ident, exp.Identifier) and ident.args.get("quoted") and not col.table \
                and ident.name.lower() not in colnames:
            col.replace(exp.Literal.string(ident.name))
    for ident in tree.find_all(exp.Identifier):
        ident.set("this", ident.this.lower())
    # MySQL requires every derived table (subquery in FROM) to have an alias
    for i, sq in enumerate(list(tree.find_all(exp.Subquery))):
        if isinstance(sq.parent, (exp.From, exp.Join)) and not sq.alias:
            sq.set("alias", exp.TableAlias(this=exp.to_identifier(f"sq{i}")))
    n_anyvalue = fix_group_by(tree)
    fix_functions(tree, dialect)
    # SQLite LIKE is case-insensitive (ASCII); MySQL (binary collation) and PostgreSQL are not
    for like in list(tree.find_all(exp.Like)):
        like.replace(exp.Like(this=exp.Lower(this=like.this.copy()), expression=exp.Lower(this=like.expression.copy())))
    return tree.sql(dialect=dialect, identify=True), n_anyvalue


BOOL_OPS = (exp.EQ, exp.NEQ, exp.GT, exp.GTE, exp.LT, exp.LTE, exp.And, exp.Or, exp.Not, exp.In, exp.Like, exp.Is, exp.Between)


def as_int(pred):
    return exp.Case(ifs=[exp.If(this=pred.copy(), true=exp.Literal.number(1))], default=exp.Literal.number(0))


def fix_functions(tree, dialect):
    """SQLite-isms that have an exact standard equivalent."""
    # SUM(a = b), COUNT-style boolean arithmetic: PostgreSQL has no sum(boolean) / integer * boolean
    for node in list(tree.find_all(exp.Sum, exp.Avg, exp.Max, exp.Min)):
        if isinstance(node.this, BOOL_OPS):
            node.set("this", as_int(node.this))
    for node in list(tree.find_all(exp.Mul, exp.Div, exp.Add, exp.Sub)):
        for side in ("this", "expression"):
            if isinstance(node.args.get(side), BOOL_OPS):
                node.set(side, as_int(node.args[side]))
    # JULIANDAY(x): days since 1970-01-01 + the Julian day number of 1970-01-01
    for fn in list(tree.find_all(exp.Anonymous)):
        if fn.name.upper() == "JULIANDAY" and fn.expressions:
            x = fn.expressions[0].copy()
            if dialect == "postgres":
                days = exp.Sub(this=exp.Cast(this=x, to=exp.DataType.build("date")), expression=exp.Cast(this=exp.Literal.string("1970-01-01"), to=exp.DataType.build("date")))
            else:
                days = exp.Anonymous(this="DATEDIFF", expressions=[x, exp.Literal.string("1970-01-01")])
            fn.replace(exp.Paren(this=exp.Add(this=days, expression=exp.Literal.number("2440587.5"))))
    if dialect == "postgres":
        # SUBSTR on a number and ROUND(double, n) need explicit casts in PostgreSQL
        for fn in list(tree.find_all(exp.Substring)):
            if not isinstance(fn.this, exp.Literal):
                fn.set("this", exp.Cast(this=fn.this.copy(), to=exp.DataType.build("text")))
        for fn in list(tree.find_all(exp.Round)):
            if fn.args.get("decimals") is not None and not isinstance(fn.this, exp.Cast):
                fn.set("this", exp.Cast(this=fn.this.copy(), to=exp.DataType.build("numeric")))


def fix_group_by(tree):
    """SQLite lets a query select columns that are neither aggregated nor in GROUP BY and returns
    an arbitrary row of the group; MySQL (ONLY_FULL_GROUP_BY) and PostgreSQL reject this.
    ANY_VALUE() expresses the same semantics in both engines."""
    n = 0
    for sel in tree.find_all(exp.Select):
        projections = sel.expressions
        has_agg = any(p.find(exp.AggFunc) for p in projections)
        group = sel.args.get("group")
        if not group and not has_agg:
            continue
        keys = {g.sql().lower() for g in group.expressions} if group else set()
        for p in projections:
            inner = p.this if isinstance(p, exp.Alias) else p
            if inner.find(exp.AggFunc) or isinstance(inner, (exp.Literal, exp.Star)):
                continue
            if inner.sql().lower() in keys:
                continue
            if isinstance(inner, exp.Column) and inner.name.lower() in {k.split(".")[-1].strip('"`') for k in keys} and not any("." in k for k in keys):
                continue
            inner.replace(exp.Anonymous(this="ANY_VALUE", expressions=[inner.copy()])); n += 1
        order = sel.args.get("order")
        if order and group:
            for o in order.expressions:
                e = o.this
                if isinstance(e, exp.Column) and e.sql().lower() not in keys and not e.find(exp.AggFunc):
                    e.replace(exp.Anonymous(this="ANY_VALUE", expressions=[e.copy()])); n += 1
    return n


# ---------------- normalise results ----------------
def norm(v):
    if v is None:
        return "<NULL>"
    if isinstance(v, (bytes, bytearray)):
        v = bytes(v).decode("utf-8", "replace")
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, Decimal):
        v = float(v)
    if isinstance(v, float):
        if v != v:
            return "<NaN>"
        if abs(v - round(v)) < 1e-6:
            return int(round(v))
        return round(v, 3)
    if isinstance(v, int):
        return v
    s = str(v)
    if s.strip().lower() in ("", "null", "none"):
        return "<NULL>"
    try:
        f = float(s)
        if abs(f - round(f)) < 1e-6 and abs(f) < 1e15:
            return int(round(f))
        return round(f, 3)
    except ValueError:
        return s


def canon(rows):
    return sorted((tuple(norm(v) for v in r) for r in rows), key=lambda r: tuple((type(x).__name__, str(x)) for x in r))


# ---------------- executors ----------------
def run_sqlite(path, sql):
    con = sqlite3.connect(path)
    con.text_factory = lambda b: b.decode("utf-8", "replace")
    t = threading.Timer(TIMEOUT, con.interrupt); t.start()
    try:
        rows = con.execute(sql).fetchall()
    finally:
        t.cancel(); con.close()
    return rows


class MySQLRunner:
    def __init__(self):
        import pymysql
        self.lib = pymysql; self.con = None; self.db = None
    def run(self, db, sql):
        if self.con is None or self.db != db:
            if self.con: self.con.close()
            self.con = self.lib.connect(database=db, charset="utf8mb4", autocommit=True, **MY); self.db = db
            self.con.cursor().execute(f"SET SESSION MAX_EXECUTION_TIME={TIMEOUT * 1000}")
        cur = self.con.cursor()
        try:
            cur.execute(sql); rows = cur.fetchall()
        finally:
            cur.close()
        return rows


class PGRunner:
    def __init__(self):
        import psycopg
        self.lib = psycopg; self.con = None; self.db = None
    def run(self, db, sql):
        if self.con is None or self.db != db:
            if self.con: self.con.close()
            self.con = self.lib.connect(dbname=db, autocommit=True, **PG); self.db = db
            self.con.execute(f"SET statement_timeout = {TIMEOUT * 1000}")
        with self.con.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


def short(e):
    return f"{type(e).__name__}: {str(e).splitlines()[0][:160]}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("infile"); ap.add_argument("prefix"); ap.add_argument("outfile")
    ap.add_argument("--targets", default="mysql,postgres"); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    targets = a.targets.split(",")
    runners = {}
    if "mysql" in targets: runners["mysql"] = MySQLRunner()
    if "postgres" in targets: runners["postgres"] = PGRunner()

    items = [json.loads(l) for l in open(a.infile)]
    if a.limit: items = items[: a.limit]
    KEYS = ["match", "mismatch", "mismatch_tie", "mismatch_barecol", "exec_error", "transpile_error"]
    stats = {d: {k: 0 for k in KEYS} for d in targets}
    n_sqlite_err = 0
    t0 = time.time()
    with open(a.outfile, "w") as out:
        for i, it in enumerate(items):
            port = {}
            try:
                gold = canon(run_sqlite(it["db_path"], it["sql"]))
            except Exception as e:
                n_sqlite_err += 1
                for d in targets: port[d] = "sqlite_error: " + short(e)
                it["port"] = port; out.write(json.dumps(it, ensure_ascii=False) + "\n"); continue
            dbname = f"{a.prefix}_{it['db_id']}".lower()
            for d in targets:
                try:
                    tsql, n_av = transpile(it["sql"], d, column_names(it["db_path"]))
                except Exception as e:
                    it["sql_" + d] = None; port[d] = "transpile_error: " + short(e); stats[d]["transpile_error"] += 1; continue
                it["sql_" + d] = tsql
                try:
                    res = canon(runners[d].run(dbname, tsql))
                except Exception as e:
                    port[d] = "exec_error: " + short(e); stats[d]["exec_error"] += 1; continue
                if res == gold:
                    port[d] = "match"; stats[d]["match"] += 1
                else:
                    up = it["sql"].upper()
                    kind = "mismatch_barecol" if n_av else ("mismatch_tie" if ("LIMIT" in up and "ORDER BY" in up) else "mismatch")
                    port[d] = kind; stats[d][kind] += 1
            it["port"] = port
            out.write(json.dumps(it, ensure_ascii=False) + "\n")
            if (i + 1) % 100 == 0:
                print(f"  {i + 1}/{len(items)}  {time.time() - t0:.0f}s", flush=True)

    n = len(items)
    print(f"\n{a.infile}: {n} questions, sqlite gold errors = {n_sqlite_err}")
    print(f"{'dialect':10s} {'match':>6s} {'mism':>6s} {'tie':>6s} {'barecol':>8s} {'exec_err':>9s} {'transp':>7s}   match%")
    for d in targets:
        s = stats[d]
        print(f"{d:10s} {s['match']:6d} {s['mismatch']:6d} {s['mismatch_tie']:6d} {s['mismatch_barecol']:8d} {s['exec_error']:9d} {s['transpile_error']:7d}   {100 * s['match'] / n:5.1f}")
    print("tie = ORDER BY ... LIMIT with equal keys (engine may pick a different row); barecol = SQLite-only bare-column semantics rewritten with ANY_VALUE")
    json.dump({"file": a.infile, "n": n, "sqlite_errors": n_sqlite_err, "stats": stats}, open(a.outfile + ".report.json", "w"), indent=1)


if __name__ == "__main__":
    main()
