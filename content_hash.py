#!/usr/bin/env python
"""content_hash.py — SHA-256 of a SQLite database's CONTENT (schema + all rows, sorted), independent of file layout.
Usage: python content_hash.py file1.sqlite [file2.sqlite ...]"""
import hashlib, sqlite3, sys

for path in sys.argv[1:]:
    con = sqlite3.connect(path); h = hashlib.sha256()
    for (t, ddl) in con.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"):
        h.update(ddl.encode())
        for row in con.execute(f'SELECT * FROM "{t}" ORDER BY 1'):
            h.update(repr(row).encode())
    print(h.hexdigest(), path)
