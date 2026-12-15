#!/usr/bin/env python
"""patch_entsql_questions.py — corrections to the EntSQL gold file after the independent re-check (IJCDS revision).
Applies to entsql_questions.jsonl (the released file) and data/p2/ent_sqlite.jsonl if present. Run from ~/t2sql.
  B013, H042, H060, M067: year filter gets an explicit upper bound (results unchanged: generated dates end in 2025)
  B063: question asks for customers, gold returned a count -> gold now lists customer names
  E052: question reworded to state that the average is over customers with at least one order (gold unchanged)
"""
import json, os
FIX = {
 "B013": {"sql": "SELECT Channel, COUNT(*) FROM Transactions WHERE TxnDate >= '2025-01-01' AND TxnDate < '2026-01-01' GROUP BY Channel"},
 "H042": {"sql": "SELECT d.dept_nm, COUNT(*), SUM(a.fee) FROM appt a JOIN dr_mst r ON a.dr_cd = r.dr_cd JOIN dept_mst d ON r.dept_cd = d.dept_cd WHERE a.appt_sts = 'Completed' AND a.appt_dt >= '2025-01-01' AND a.appt_dt < '2026-01-01' GROUP BY d.dept_nm"},
 "H060": {"sql": "SELECT dr_nm FROM dr_mst WHERE dr_cd NOT IN (SELECT dr_cd FROM appt WHERE appt_dt >= '2025-01-01' AND appt_dt < '2026-01-01')"},
 "M067": {"sql": "SELECT AVG(julianday(end_dt) - julianday(start_dt)) FROM t_work_order WHERE end_dt IS NOT NULL AND start_dt >= '2025-01-01' AND start_dt < '2026-01-01'"},
 "B063": {"sql": "SELECT CustomerName FROM Customers WHERE CustomerId NOT IN (SELECT CustomerId FROM Complaints)"},
 "E052": {"question": "Which customers have placed more orders than the average number of orders per customer, counting only customers who have placed at least one order?"},
}
for fn in ("entsql_questions.jsonl", "data/p2/ent_sqlite.jsonl"):
    if not os.path.exists(fn): print("skip", fn); continue
    rows = [json.loads(l) for l in open(fn)]; n = 0
    for r in rows:
        k = r.get("id") or r.get("qid")
        if k in FIX:
            r.update(FIX[k]); n += 1
    with open(fn, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{fn}: {n} rows patched")
print("Note: rebuild data/p2/ent_mysql.jsonl and ent_postgres.jsonl with verify_gold.py / make_p2_data.py if you need the corrected gold in those dialects.")
