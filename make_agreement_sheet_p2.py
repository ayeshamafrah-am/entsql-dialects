#!/usr/bin/env python
"""make_agreement_sheet_p2.py — independent re-check sample for the EntSQL questions (IJCDS revision).
Samples 80 questions (16 per database, stratified over slot types, seed 7) from data/p2/ent_sqlite.jsonl, executes the gold SQL
on the SQLite copy and writes /mnt/c/Users/osama/PhD/Paper2/rev/entsql_recheck.xlsx with the question, the gold SQL and the first
rows of the answer. The second annotator fills column G (Y/N) and, optionally, H. Usage: python make_agreement_sheet_p2.py"""
import json, random, sqlite3, collections
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
random.seed(7)
items = [json.loads(l) for l in open("data/p2/ent_sqlite.jsonl")]
by_db = collections.defaultdict(list)
for it in items: by_db[it["db_id"]].append(it)
sample = []
for db in sorted(by_db):
    rows = by_db[db]; by_type = collections.defaultdict(list)
    for it in rows: by_type[it.get("difficulty", "")].append(it)
    types = sorted(by_type); picked = []
    while len(picked) < 16:
        for t in types:
            if by_type[t] and len(picked) < 16: picked.append(by_type[t].pop(random.randrange(len(by_type[t]))))
    sample += sorted(picked, key=lambda x: x["qid"])
wb = Workbook(); ws = wb.active; ws.title = "recheck"
head = ["#", "qid", "database", "type", "question", "gold SQL", "answer (first rows)", "Does the SQL answer the question correctly? (Y/N)", "comment"]
ws.append(head)
for c in range(1, len(head) + 1): ws.cell(row=1, column=c).font = Font(bold=True, color="FFFFFF"); ws.cell(row=1, column=c).fill = PatternFill("solid", fgColor="1F3864")
for i, it in enumerate(sample, 1):
    try:
        con = sqlite3.connect(it["db_ref"]); con.text_factory = lambda b: b.decode("utf-8", "replace")
        cur = con.execute(it["sql"]); cols = [d[0] for d in cur.description]; rows = cur.fetchmany(6); con.close()
        ans = " | ".join(cols) + "\n" + "\n".join(" | ".join(str(v) for v in r) for r in rows[:5]) + ("\n..." if len(rows) > 5 else "")
    except Exception as e: ans = f"ERROR: {e}"
    ws.append([i, it["qid"], it["db_id"], it.get("difficulty", ""), it["question"], it["sql"], ans, "", ""])
for c, w in zip("ABCDEFGHI", [4, 8, 13, 10, 55, 60, 45, 18, 30]): ws.column_dimensions[c].width = w
for row in ws.iter_rows(min_row=2):
    for cell in row: cell.alignment = Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "E2"
g = wb.create_sheet("instructions")
for line in ["Independent re-check of EntSQL gold questions (80 of 400, 16 per database).",
             "For each row read the question (E), the SQL (F) and the first rows of the answer (G).",
             "Column H: write Y if the SQL correctly answers the question as a database user would understand it, N if not.",
             "Column I: optional comment (what is wrong, or what is ambiguous). Do not change columns A to G.",
             "Judge the SQL against the question, not against your own expectation of the data. About 30 seconds per row; 80 rows."]:
    g.append([line])
g.column_dimensions["A"].width = 120
out = "/mnt/c/Users/osama/PhD/Paper2/rev/entsql_recheck.xlsx"; wb.save(out); print(f"{len(sample)} rows -> {out}")
print(collections.Counter(it["db_id"] for it in sample))
