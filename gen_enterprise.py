#!/usr/bin/env python
"""
gen_enterprise.py — generate the five enterprise SQLite databases with synthetic, internally
consistent data (seeded, reproducible).

Usage:  python gen_enterprise.py <schema_dir> <out_dir> [--scale 1.0]
Creates <out_dir>/<db>/<db>.sqlite for university, hospital, ecommerce, banking, manufacturing.
"""
import argparse, os, random, sqlite3, zlib
from datetime import date, datetime, timedelta

random.seed(42)
R = random

# ---------------- name / place pools (Indian context) ----------------
FIRST_M = ["Aarav", "Vihaan", "Aditya", "Arjun", "Rohan", "Karthik", "Rahul", "Siddharth", "Nikhil", "Pranav", "Harsh", "Varun", "Manish", "Suresh", "Ramesh", "Vikram", "Anand", "Deepak", "Sanjay", "Rajesh", "Mohammed", "Imran", "Farhan", "Zaid", "Joseph", "Thomas", "Gurpreet", "Harjeet", "Abhishek", "Ankit", "Sameer", "Naveen", "Kiran", "Ganesh", "Mahesh", "Prakash", "Dinesh", "Lokesh", "Yash", "Dev"]
FIRST_F = ["Ananya", "Diya", "Priya", "Sneha", "Pooja", "Neha", "Kavya", "Meera", "Shreya", "Aishwarya", "Divya", "Nisha", "Riya", "Anjali", "Lakshmi", "Deepika", "Swati", "Ritika", "Sakshi", "Isha", "Fatima", "Ayesha", "Zara", "Sana", "Mary", "Anita", "Sunita", "Geeta", "Rekha", "Kavitha", "Pallavi", "Bhavana", "Harini", "Nandini", "Tanvi", "Megha", "Jyoti", "Aarti", "Simran", "Komal"]
LAST = ["Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Menon", "Rao", "Gupta", "Singh", "Kumar", "Das", "Bose", "Chatterjee", "Mukherjee", "Joshi", "Desai", "Mehta", "Shah", "Kulkarni", "Deshpande", "Pillai", "Krishnan", "Naidu", "Choudhary", "Yadav", "Mishra", "Pandey", "Tiwari", "Khan", "Ahmed", "Sheikh", "Ali", "Fernandes", "D'Souza", "Kaur", "Gill", "Bhat", "Hegde", "Shetty"]
CITIES = [("Bengaluru", "Karnataka"), ("Mysuru", "Karnataka"), ("Mangaluru", "Karnataka"), ("Chennai", "Tamil Nadu"), ("Coimbatore", "Tamil Nadu"), ("Madurai", "Tamil Nadu"), ("Hyderabad", "Telangana"), ("Mumbai", "Maharashtra"), ("Pune", "Maharashtra"), ("Nagpur", "Maharashtra"), ("Delhi", "Delhi"), ("Noida", "Uttar Pradesh"), ("Lucknow", "Uttar Pradesh"), ("Kolkata", "West Bengal"), ("Ahmedabad", "Gujarat"), ("Surat", "Gujarat"), ("Jaipur", "Rajasthan"), ("Kochi", "Kerala"), ("Thiruvananthapuram", "Kerala"), ("Bhopal", "Madhya Pradesh"), ("Chandigarh", "Punjab"), ("Patna", "Bihar"), ("Bhubaneswar", "Odisha"), ("Guwahati", "Assam"), ("Visakhapatnam", "Andhra Pradesh")]
STATES = sorted({s for _, s in CITIES})


def person(gender=None):
    g = gender or R.choice("MF")
    return (R.choice(FIRST_M if g == "M" else FIRST_F) + " " + R.choice(LAST)), g


def city():
    return R.choice(CITIES)


def d(y0=2021, y1=2025):
    start = date(y0, 1, 1); end = date(y1, 12, 31)
    return start + timedelta(days=R.randint(0, (end - start).days))


def ds(x): return x.isoformat()
def plus(x, lo, hi): return x + timedelta(days=R.randint(lo, hi))
def money(lo, hi, step=1): return round(R.uniform(lo, hi) / step) * step
def email(name, dom): return name.lower().replace(" ", ".").replace("'", "") + "@" + dom
def phone(): return "9" + "".join(R.choice("0123456789") for _ in range(9))
def tm(h0=8, h1=20): return f"{R.randint(h0, h1):02d}:{R.choice(['00','15','30','45'])}"
def pick_weighted(items, weights): return R.choices(items, weights=weights, k=1)[0]


class DB:
    def __init__(self, path, ddl):
        if os.path.exists(path): os.remove(path)
        self.con = sqlite3.connect(path); self.con.executescript(ddl); self.cur = self.con.cursor()
    def ins(self, table, rows):
        if not rows: return
        n = len(rows[0]); self.cur.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * n)})", rows)
    def done(self):
        self.con.commit()
        counts = {t: self.cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for (t,) in self.cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        self.con.close(); return counts


# =====================================================================
def gen_university(ddl, path, S):
    db = DB(path, ddl)
    campuses = [(1, "MAIN", "Main Campus", "Bengaluru", "Karnataka", 1998), (2, "NTH", "North Campus", "Mysuru", "Karnataka", 2009), (3, "CHN", "Chennai Campus", "Chennai", "Tamil Nadu", 2014)]
    db.ins("tbl_Campus", campuses)
    depts = [("CSE", "Computer Science and Engineering"), ("ECE", "Electronics and Communication"), ("ME", "Mechanical Engineering"), ("CE", "Civil Engineering"), ("MBA", "Management Studies"), ("PHY", "Physics"), ("MAT", "Mathematics"), ("BIO", "Biotechnology"), ("EEE", "Electrical Engineering"), ("CHE", "Chemical Engineering")]
    dept_rows = [(i + 1, c, n, R.choice([1, 1, 2, 3]), None, money(50, 400, 5)) for i, (c, n) in enumerate(depts)]
    # faculty
    fac = []; fid = 0
    desig = ["Professor", "Associate Professor", "Assistant Professor", "Lecturer"]
    for dep in dept_rows:
        for _ in range(int(14 * S)):
            fid += 1; nm, g = person()
            fac.append((fid, f"F{fid:04d}", nm, g, pick_weighted(desig, [1, 2, 4, 2]), dep[0], ds(d(2005, 2024)), R.choice(["PhD", "PhD", "M.Tech", "MBA", "M.Sc"]), email(nm, "univ.edu.in"), pick_weighted(["A", "A", "A", "L", "R"], [8, 1, 1, 1, 1])))
    db.ins("tbl_Faculty", fac)
    dept_rows = [(a, b, c, e, R.choice([f[0] for f in fac if f[5] == a]), g) for (a, b, c, e, _, g) in dept_rows]
    db.ins("tbl_Department", dept_rows)
    # programs
    progs = []; pid = 0
    for dep in dept_rows:
        for lvl, dur, cr, fee in [("B.Tech", 4, 160, 185000), ("M.Tech", 2, 80, 120000), ("PhD", 5, 40, 45000)]:
            if dep[1] == "MBA" and lvl == "B.Tech": lvl, dur, cr, fee = "MBA", 2, 90, 350000
            elif dep[1] == "MBA" and lvl == "M.Tech": lvl, dur, cr, fee = "Executive MBA", 1, 45, 420000
            if dep[1] in ("PHY", "MAT") and lvl == "B.Tech": lvl, dur, cr, fee = "B.Sc", 3, 120, 60000
            pid += 1; progs.append((pid, f"{dep[1]}-{lvl.replace(' ', '')}", f"{lvl} in {dep[2]}", lvl, dur, dep[0], cr, fee + R.randint(-5, 5) * 1000))
    db.ins("tbl_Program", progs)
    # students
    studs = []; sid = 0
    for p in progs:
        n = int((120 if p[3] in ("B.Tech", "B.Sc") else 40 if p[3] != "PhD" else 12) * S)
        for _ in range(n):
            sid += 1; nm, g = person(); ay = R.randint(2019, 2025); c, st = city()
            sem = min(p[4] * 2, max(1, (2025 - ay) * 2 + R.choice([0, 1])))
            status = "Graduated" if (2025 - ay) >= p[4] else pick_weighted(["Active", "Active", "Active", "Dropped", "Suspended"], [20, 20, 20, 1, 1])
            studs.append((sid, f"{ay}{p[1][:3]}{sid:04d}", nm, g, ds(d(1996, 2006)), pick_weighted(["GEN", "OBC", "SC", "ST", "EWS"], [4, 3, 1.5, 0.5, 1]), st, p[0], ay, sem, status, R.choice([0, 1, 1]), email(nm, "student.univ.edu.in"), ds(date(ay, R.randint(6, 8), R.randint(1, 28)))))
    db.ins("tbl_Student", studs)
    # courses & sections
    courses = []; cid = 0
    for dep in dept_rows:
        for k in range(int(18 * S) + 4):
            cid += 1
            courses.append((cid, f"{dep[1]}{R.randint(101, 499)}", f"{R.choice(['Introduction to', 'Advanced', 'Applied', 'Principles of', 'Fundamentals of'])} {R.choice(['Algorithms', 'Thermodynamics', 'Circuits', 'Structures', 'Marketing', 'Data Science', 'Quantum Mechanics', 'Linear Algebra', 'Genetics', 'Control Systems', 'Networks', 'Fluid Mechanics', 'Finance', 'Statistics', 'Materials'])} {k}", dep[0], R.choice([3, 3, 4, 2]), R.choice(["Core", "Core", "Elective", "Lab"]), R.randint(1, 8)))
    db.ins("tbl_Course", courses)
    secs = []; scid = 0
    for c in courses:
        for ay in ["2022-23", "2023-24", "2024-25"]:
            for term in ["Odd", "Even"]:
                if R.random() < 0.55: continue
                scid += 1; f = R.choice([x for x in fac if x[5] == c[3]])
                secs.append((scid, c[0], ay, term, f[0], f"{R.choice('ABC')}-{R.randint(101, 420)}", R.choice([40, 60, 60, 80, 120])))
    db.ins("tbl_Section", secs)
    # enrollments
    enr = []; eid = 0
    by_dept = {}
    for s in secs: by_dept.setdefault(courses[s[1] - 1][3], []).append(s)
    for s in studs:
        dep = progs[s[7] - 1][5]
        for sec in R.sample(by_dept.get(dep, []), min(len(by_dept.get(dep, [])), R.randint(4, 9))):
            eid += 1; im = round(R.uniform(8, 40), 1); ex = round(R.uniform(15, 60), 1); tot = round(im + ex, 1)
            gr, gp = ("O", 10) if tot >= 90 else ("A+", 9) if tot >= 80 else ("A", 8) if tot >= 70 else ("B+", 7) if tot >= 60 else ("B", 6) if tot >= 50 else ("C", 5) if tot >= 40 else ("F", 0)
            enr.append((eid, s[0], sec[0], ds(d(2022, 2024)), "Completed" if sec[2] != "2024-25" else R.choice(["Completed", "In Progress"]), im, ex, tot, gr, gp))
    db.ins("tbl_Enrollment", enr)
    att = []; aid = 0
    for e in R.sample(enr, int(len(enr) * 0.3)):
        for k in range(R.randint(10, 25)):
            aid += 1; att.append((aid, e[0], ds(plus(date(2024, 1, 10), k * 3, k * 3)), 1 if R.random() < 0.82 else 0))
    db.ins("tbl_Attendance", att)
    fs = []; k = 0
    for p in progs:
        for ay in ["2022-23", "2023-24", "2024-25"]:
            k += 1; fs.append((k, p[0], ay, p[7] * 0.8, 45000, 5000, p[7] * 0.2 - 50000 if p[7] > 60000 else 3000))
    db.ins("tbl_FeeStructure", fs)
    fp = []; k = 0
    for s in studs:
        for sem in range(1, s[9] + 1):
            k += 1; due = progs[s[7] - 1][7] / 2; paid = due if R.random() < 0.85 else round(due * R.uniform(0.3, 0.9), -2)
            fp.append((k, s[0], f"{s[8] + (sem - 1) // 2}-{str(s[8] + (sem - 1) // 2 + 1)[2:]}", sem, due, paid, ds(d(s[8], 2025)), R.choice(["UPI", "NetBanking", "Card", "DD", "Cash"]), f"RC{k:07d}", 0 if paid == due else R.choice([500, 1000, 1500])))
    db.ins("tbl_FeePayment", fp)
    sch = [(1, "Merit Scholarship", "University", 50000, 8.5), (2, "Post-Matric SC/ST", "State Government", 35000, 6.0), (3, "Minority Scholarship", "Central Government", 30000, 6.5), (4, "Sports Excellence", "University", 25000, 5.0), (5, "Industry Sponsored", "Corporate", 100000, 8.0)]
    db.ins("tbl_Scholarship", sch)
    ss = []; k = 0
    for s in R.sample(studs, int(len(studs) * 0.18)):
        k += 1; sc = R.choice(sch); ss.append((k, s[0], sc[0], R.choice(["2023-24", "2024-25"]), sc[3] * R.choice([1, 1, 0.5]), R.choice(["Disbursed", "Disbursed", "Approved", "Rejected"])))
    db.ins("tbl_StudentScholarship", ss)
    hostels = [[i + 1, n, c, g, 0, R.choice(fac)[0]] for i, (n, c, g) in enumerate([("Kaveri Hostel", 1, "F"), ("Krishna Hostel", 1, "M"), ("Godavari Hostel", 1, "M"), ("Narmada Hostel", 2, "F"), ("Ganga Hostel", 2, "M"), ("Tamiraparani Hostel", 3, "M"), ("Vaigai Hostel", 3, "F")])]
    ha = []; k = 0
    for s in studs:
        if s[11]:
            k += 1; h = R.choice([x for x in hostels if x[3] == s[3]]); ha.append((k, s[0], h[0], f"{R.randint(1, 4)}{R.randint(1, 40):02d}", ds(date(s[8], 7, 15)), None if s[10] == "Active" else ds(date(s[8] + progs[s[7] - 1][4], 5, 30))))
    for h in hostels:
        occ = sum(1 for a in ha if a[2] == h[0] and a[5] is None)
        h[4] = int(occ / R.uniform(0.70, 0.95)) + R.choice([0, 2, 4])
    db.ins("tbl_Hostel", [tuple(h) for h in hostels])
    db.ins("tbl_HostelAllocation", ha)
    pl = []; k = 0
    comps = ["Infosys", "TCS", "Wipro", "Accenture", "Deloitte", "Amazon", "Flipkart", "Zoho", "L&T", "Bosch", "Byju's", "HDFC Bank", "ICICI Bank", "Microsoft", "Google", "Cognizant", "Capgemini", "Mahindra"]
    for s in [x for x in studs if x[10] == "Graduated" and R.random() < 0.7]:
        for _ in range(R.choice([1, 1, 1, 2])):
            k += 1; pl.append((k, s[0], R.choice(comps), R.choice(["Software Engineer", "Analyst", "Graduate Trainee", "Design Engineer", "Consultant", "Associate"]), round(R.choice([3.5, 4.5, 6, 7.5, 9, 12, 18, 24]) + R.uniform(-0.5, 0.5), 1), ds(d(s[8] + 3, s[8] + 4) if s[8] + 4 <= 2025 else d(2024, 2025)), R.choice([1, 1, 1, 0])))
    db.ins("tbl_Placement", pl)
    return db.done()


# =====================================================================
def gen_hospital(ddl, path, S):
    db = DB(path, ddl)
    depts = [("CARD", "Cardiology"), ("ORTH", "Orthopaedics"), ("PAED", "Paediatrics"), ("GYN", "Gynaecology"), ("GEN", "General Medicine"), ("NEUR", "Neurology"), ("ONC", "Oncology"), ("ENT", "ENT"), ("DERM", "Dermatology"), ("EMER", "Emergency"), ("NEPH", "Nephrology"), ("PSY", "Psychiatry")]
    drs = []; k = 0
    spec = {"CARD": "Cardiologist", "ORTH": "Orthopaedic Surgeon", "PAED": "Paediatrician", "GYN": "Gynaecologist", "GEN": "Physician", "NEUR": "Neurologist", "ONC": "Oncologist", "ENT": "ENT Surgeon", "DERM": "Dermatologist", "EMER": "Emergency Physician", "NEPH": "Nephrologist", "PSY": "Psychiatrist"}
    for dc, dn in depts:
        for _ in range(int(R.choice([4, 6, 8, 9, 11, 14]) * S)):
            k += 1; nm, g = person(); drs.append((f"DR{k:03d}", "Dr. " + nm, g, dc, spec[dc], R.choice(["MBBS, MD", "MBBS, MS", "MBBS, DM", "MBBS, DNB", "MBBS"]), ds(d(2008, 2024)), R.choice([300, 400, 500, 600, 800, 1000]), pick_weighted(["A", "A", "A", "L", "R"], [9, 1, 1, 0.5, 0.5]), R.randint(2, 30)))
    db.ins("dr_mst", drs)
    db.ins("dept_mst", [(dc, dn, R.randint(0, 6), R.choice([20, 30, 40, 60]), R.choice([x[0] for x in drs if x[3] == dc])) for dc, dn in depts])
    pats = []
    for i in range(int(6000 * S)):
        nm, g = person(); c, st = city(); ins = R.choice([0, 0, 1])
        pats.append((i + 1, f"UH{i + 1:07d}", nm, g, ds(d(1940, 2022)), R.choice(["A+", "A-", "B+", "B-", "O+", "O+", "O-", "AB+", "AB-"]), c, st, phone(), ds(d(2019, 2025)), ins, R.choice(["Star Health", "HDFC Ergo", "ICICI Lombard", "New India Assurance", "Niva Bupa", "Ayushman Bharat"]) if ins else None))
    db.ins("pat_mst", pats)
    diags = [("I10", "Essential hypertension", 1, "Circulatory"), ("E11", "Type 2 diabetes mellitus", 1, "Endocrine"), ("J06", "Acute upper respiratory infection", 0, "Respiratory"), ("K21", "Gastro-oesophageal reflux", 0, "Digestive"), ("M54", "Dorsalgia (back pain)", 0, "Musculoskeletal"), ("I25", "Chronic ischaemic heart disease", 1, "Circulatory"), ("A09", "Gastroenteritis", 0, "Infectious"), ("J45", "Asthma", 1, "Respiratory"), ("N18", "Chronic kidney disease", 1, "Genitourinary"), ("G43", "Migraine", 1, "Nervous"), ("O80", "Normal delivery", 0, "Pregnancy"), ("S52", "Fracture of forearm", 0, "Injury"), ("C50", "Malignant neoplasm of breast", 1, "Neoplasm"), ("L20", "Atopic dermatitis", 1, "Skin"), ("F32", "Depressive episode", 1, "Mental"), ("A90", "Dengue fever", 0, "Infectious"), ("B54", "Malaria", 0, "Infectious"), ("H66", "Otitis media", 0, "Ear"), ("E66", "Obesity", 1, "Endocrine"), ("I50", "Heart failure", 1, "Circulatory")]
    db.ins("diag_mst", diags)
    appts = []; k = 0
    for p in pats:
        for _ in range(R.choice([1, 1, 2, 2, 3, 5, 8])):
            k += 1; dr = R.choice(drs); dt = d(2022, 2025)
            if dr[8] == "R" and dt.year >= 2025: dt = d(2022, 2024)
            appts.append((k, p[0], dr[0], ds(dt), tm(9, 18), pick_weighted(["OPD", "Follow-up", "Emergency", "Teleconsult"], [5, 3, 1, 1]), pick_weighted(["Completed", "Completed", "Completed", "No-show", "Cancelled"], [8, 8, 8, 1, 1]), dr[7], R.choice(["Walk-in", "App", "Phone", "Web"])))
    db.ins("appt", appts)
    vd = []; k = 0
    for a in appts:
        if a[6] != "Completed": continue
        k += 1; vd.append((k, a[0], R.choice(diags)[0], 1, None))
        if R.random() < 0.25: k += 1; vd.append((k, a[0], R.choice(diags)[0], 0, None))
    db.ins("visit_diag", vd)
    wards = [("GW1", "General Ward A", "GEN", "General", 30, 1500), ("GW2", "General Ward B", "GEN", "General", 30, 1500), ("CCU", "Cardiac Care Unit", "CARD", "ICU", 12, 9000), ("ICU", "Intensive Care Unit", "EMER", "ICU", 16, 12000), ("PW", "Paediatric Ward", "PAED", "General", 20, 1800), ("MW", "Maternity Ward", "GYN", "Semi-Private", 24, 3500), ("OW", "Orthopaedic Ward", "ORTH", "General", 25, 1800), ("PVT", "Private Rooms", "GEN", "Private", 20, 7500), ("ONW", "Oncology Ward", "ONC", "Semi-Private", 18, 4000)]
    db.ins("ward_mst", wards)
    adms = []; k = 0
    for p in R.sample(pats, int(len(pats) * 0.22)):
        for _ in range(R.choice([1, 1, 1, 2])):
            k += 1; w = R.choice(wards); dr = R.choice([x for x in drs if x[3] == w[2]] or drs); a = d(2022, 2025); los = R.choice([1, 2, 2, 3, 3, 4, 5, 7, 10, 14])
            WARD_DIAG = {"CCU": ["I10", "I25", "I50"], "ICU": ["I50", "N18", "A90", "I25", "C50"], "PW": ["J06", "A09", "J45", "H66", "B54", "A90"], "MW": ["O80"], "OW": ["S52", "M54"], "ONW": ["C50"], "GW1": ["E11", "I10", "A09", "B54", "A90", "K21", "N18"], "GW2": ["E11", "J06", "G43", "F32", "E66", "A90", "L20"], "PVT": ["E11", "I10", "C50", "S52", "O80", "I25"]}
            adms.append((k, p[0], dr[0], w[0], f"{R.randint(1, w[4])}", ds(a), ds(plus(a, los, los)) if R.random() < 0.95 else None, pick_weighted(["Planned", "Emergency", "Transfer"], [5, 4, 1]), pick_weighted(["Discharged", "Discharged", "LAMA", "Referred", "Expired"], [8, 8, 0.5, 0.5, 0.3]), R.choice(WARD_DIAG[w[0]])))
    db.ins("admission", adms)
    tests = [("CBC", "Complete Blood Count", "Haematology", 350, 4, 4.0, 11.0, "x10^9/L"), ("FBS", "Fasting Blood Sugar", "Biochemistry", 120, 2, 70, 100, "mg/dL"), ("HBA1C", "HbA1c", "Biochemistry", 550, 24, 4.0, 5.7, "%"), ("LFT", "Liver Function Test", "Biochemistry", 800, 6, 7, 56, "U/L"), ("KFT", "Kidney Function Test", "Biochemistry", 750, 6, 0.6, 1.2, "mg/dL"), ("LIPID", "Lipid Profile", "Biochemistry", 900, 12, 0, 200, "mg/dL"), ("TSH", "Thyroid Stimulating Hormone", "Hormone", 400, 24, 0.4, 4.0, "mIU/L"), ("URINE", "Urine Routine", "Pathology", 150, 2, 0, 5, "cells/hpf"), ("XRAY", "Chest X-Ray", "Radiology", 500, 1, 0, 0, None), ("ECG", "Electrocardiogram", "Cardiology", 300, 1, 60, 100, "bpm"), ("ECHO", "Echocardiogram", "Cardiology", 2500, 24, 55, 70, "% EF"), ("MRI", "MRI Scan", "Radiology", 8000, 48, 0, 0, None), ("CT", "CT Scan", "Radiology", 5500, 24, 0, 0, None), ("DENGUE", "Dengue NS1 Antigen", "Serology", 900, 6, 0, 0, None), ("VITD", "Vitamin D", "Biochemistry", 1200, 24, 30, 100, "ng/mL")]
    db.ins("lab_test_mst", tests)
    los_ = []; k = 0
    for a in appts:
        if a[6] != "Completed" or R.random() > 0.45: continue
        for t in R.sample(tests, R.choice([1, 1, 2, 3])):
            k += 1; val = round(R.uniform(t[5] * 0.6, t[6] * 1.5), 2) if t[6] else None
            los_.append((k, a[1], a[0], t[0], a[3], ds(plus(date.fromisoformat(a[3]), 0, 2 if t[3] < 24 else 5)), val, (1 if val is not None and (val < t[5] or val > t[6]) else 0), R.choice(["Reported", "Reported", "Reported", "Pending"])))
    db.ins("lab_order", los_)
    drugs = [("D001", "Dolo 650", "Paracetamol", "Tablet", "650 mg", 32, "OTC", 5000, 1000), ("D002", "Augmentin 625", "Amoxicillin-Clavulanate", "Tablet", "625 mg", 210, "H", 1200, 300), ("D003", "Pan 40", "Pantoprazole", "Tablet", "40 mg", 150, "H", 3000, 500), ("D004", "Metformin", "Metformin", "Tablet", "500 mg", 45, "H", 4000, 800), ("D005", "Amlodipine", "Amlodipine", "Tablet", "5 mg", 60, "H", 3500, 700), ("D006", "Atorvastatin", "Atorvastatin", "Tablet", "10 mg", 95, "H", 2500, 500), ("D007", "Azithromycin", "Azithromycin", "Tablet", "500 mg", 120, "H", 1500, 300), ("D008", "Cetirizine", "Cetirizine", "Tablet", "10 mg", 25, "OTC", 6000, 1000), ("D009", "Insulin Glargine", "Insulin", "Injection", "100 IU/mL", 1450, "H", 300, 100), ("D010", "Ondansetron", "Ondansetron", "Tablet", "4 mg", 55, "H", 2000, 400), ("D011", "Salbutamol Inhaler", "Salbutamol", "Inhaler", "100 mcg", 180, "H", 900, 200), ("D012", "ORS Sachet", "Oral Rehydration Salts", "Sachet", "21 g", 22, "OTC", 8000, 1500), ("D013", "Diclofenac Gel", "Diclofenac", "Gel", "1%", 110, "OTC", 1800, 400), ("D014", "Losartan", "Losartan", "Tablet", "50 mg", 85, "H", 2200, 500), ("D015", "Sertraline", "Sertraline", "Tablet", "50 mg", 130, "H", 700, 200), ("D016", "Ceftriaxone", "Ceftriaxone", "Injection", "1 g", 95, "H", 1100, 300), ("D017", "Vitamin D3", "Cholecalciferol", "Capsule", "60000 IU", 90, "OTC", 2500, 500), ("D018", "Iron Folic Acid", "Ferrous sulphate", "Tablet", "100 mg", 35, "OTC", 4500, 800), ("D019", "Clopidogrel", "Clopidogrel", "Tablet", "75 mg", 140, "H", 120, 300), ("D020", "Levothyroxine", "Levothyroxine", "Tablet", "50 mcg", 110, "H", 60, 250), ("D021", "Tramadol", "Tramadol", "Capsule", "50 mg", 95, "H1", 900, 200), ("D022", "Rabies Vaccine", "Rabies vaccine", "Injection", "1 mL", 350, "H", 40, 100)]
    drugs = [tuple(list(x[:7]) + [int(x[7] * R.choice([0.3, 0.6, 1, 1, 1.5, 3])), x[8]]) for x in drugs]
    db.ins("drug_mst", drugs)
    rx_drugs = drugs[:20]  # the last two are stocked but never prescribed
    rx = []; k = 0
    for a in appts:
        if a[6] != "Completed" or R.random() > 0.8: continue
        for dr_ in R.sample(rx_drugs, R.choice([1, 2, 2, 3])):
            k += 1; days = R.choice([3, 5, 5, 7, 10, 30]); fq = R.choice(["OD", "BD", "BD", "TDS"]); qty = days * {"OD": 1, "BD": 2, "TDS": 3}[fq]
            rx.append((k, a[0], dr_[0], R.choice(["1 tab", "1 tab", "2 tab", "5 ml", "1 puff"]), fq, days, qty))
    db.ins("prescription", rx)
    ps = []; k = 0
    appt_pat = {a[0]: (a[1], a[3]) for a in appts}
    for r in rx:
        if R.random() > 0.75: continue
        k += 1; dr_ = next(x for x in drugs if x[0] == r[2]); pat, dt = appt_pat[r[1]]; gst = R.choice([5, 12])
        ps.append((k, r[0], pat, dt, r[6], dr_[5] / 10, gst, round(r[6] * dr_[5] / 10 * (1 + gst / 100), 2)))
    db.ins("pharmacy_sale", ps)
    bills = []; k = 0
    for a in adms:
        k += 1; w = next(x for x in wards if x[0] == a[3]); los = (date.fromisoformat(a[6]) - date.fromisoformat(a[5])).days if a[6] else 3
        room = w[5] * max(1, los); drc = R.choice([2000, 3000, 5000]) * max(1, los); lab = money(500, 15000, 50); ph = money(300, 20000, 10); oth = money(0, 8000, 100)
        gst = round((lab + ph + oth) * 0.05, 2); tot = round(room + drc + lab + ph + oth + gst, 2); pat = pats[a[1] - 1]
        claim = round(tot * R.uniform(0.5, 0.9), 2) if pat[10] and R.random() < 0.9 else 0; paid = tot - claim if R.random() < 0.8 else round((tot - claim) * R.uniform(0.2, 0.8), 2)
        bills.append((k, f"IP{k:07d}", a[1], a[0], a[6] or a[5], room, drc, lab, ph, oth, gst, tot, claim, paid, "Settled" if paid >= tot - claim - 1 else "Pending"))
    db.ins("bill", bills)
    staff = []; k = 0
    for dc, _ in depts:
        for _ in range(int(12 * S)):
            k += 1; nm, g = person(); role = pick_weighted(["Nurse", "Nurse", "Technician", "Ward Boy", "Receptionist", "Pharmacist", "Admin"], [5, 5, 2, 2, 1, 1, 1])
            staff.append((k, nm, role, dc, R.choice(["MOR", "EVE", "NGT", "GEN"]), ds(d(2010, 2025)), money(18000, 65000, 500), pick_weighted(["A", "A", "A", "L", "R"], [9, 1, 1, 0.5, 0.5])))
    db.ins("staff_mst", staff)
    return db.done()


# =====================================================================
def gen_ecommerce(ddl, path, S):
    db = DB(path, ddl)
    custs = []; addrs = []; ak = 0
    for i in range(int(8000 * S)):
        nm, g = person(); c, st = city()
        custs.append((i + 1, f"C{i + 1:06d}", nm, g, email(nm + str(i), "gmail.com"), phone(), c, st, f"{R.randint(110001, 695615)}", ds(d(2020, 2025)), pick_weighted(["App", "Web", "Referral", "Social"], [5, 3, 1, 1]), pick_weighted(["Bronze", "Silver", "Gold", "Platinum"], [6, 3, 1, 0.3]), 1 if R.random() < 0.92 else 0))
        for j in range(R.choice([1, 1, 2])):
            ak += 1; c2, st2 = city() if j else (c, st); addrs.append((ak, i + 1, "Home" if j == 0 else "Office", c2, st2, f"{R.randint(110001, 695615)}", 1 if j == 0 else 0))
    db.ins("customers", custs); db.ins("customer_addresses", addrs)
    cats = [(1, "Electronics", None, 18), (2, "Mobiles", 1, 18), (3, "Laptops", 1, 18), (4, "Audio", 1, 18), (5, "Fashion", None, 12), (6, "Men's Clothing", 5, 12), (7, "Women's Clothing", 5, 12), (8, "Footwear", 5, 12), (9, "Home & Kitchen", None, 18), (10, "Cookware", 9, 18), (11, "Furniture", 9, 18), (12, "Grocery", None, 5), (13, "Beauty", None, 18), (14, "Books", None, 0), (15, "Sports", None, 12), (16, "Toys", None, 12)]
    db.ins("product_categories", cats)
    brands = [(i + 1, b, c) for i, (b, c) in enumerate([("Samsung", "South Korea"), ("Xiaomi", "China"), ("Apple", "USA"), ("boAt", "India"), ("Noise", "India"), ("Lenovo", "China"), ("HP", "USA"), ("Allen Solly", "India"), ("Biba", "India"), ("Puma", "Germany"), ("Bata", "India"), ("Prestige", "India"), ("Pigeon", "India"), ("Nilkamal", "India"), ("Tata", "India"), ("Amul", "India"), ("Lakme", "India"), ("Mamaearth", "India"), ("Penguin", "UK"), ("Cosco", "India"), ("Funskool", "India"), ("Fabindia", "India"), ("Nike", "USA"), ("Sony", "Japan")])]
    db.ins("brands", brands)
    prods = []
    leaf = [c for c in cats if c[2] is not None or c[0] in (12, 13, 14, 15, 16)]
    BRAND_CATS = {"Samsung": [2, 3, 4], "Xiaomi": [2, 4], "Apple": [2, 3, 4], "boAt": [4], "Noise": [4], "Lenovo": [3], "HP": [3], "Allen Solly": [6], "Biba": [7], "Puma": [8, 15], "Bata": [8], "Prestige": [10], "Pigeon": [10], "Nilkamal": [11], "Tata": [12], "Amul": [12], "Lakme": [13], "Mamaearth": [13], "Penguin": [14], "Cosco": [15], "Funskool": [16], "Fabindia": [6, 7], "Nike": [8, 15], "Sony": [4]}
    for i in range(int(1200 * S)):
        b = R.choice(brands); cid = R.choice(BRAND_CATS[b[1]]); c = next(x for x in cats if x[0] == cid); mrp = money(99, 80000, 10) if c[0] in (2, 3, 4, 11) else money(49, 5000, 10)
        sp = round(mrp * R.uniform(0.6, 0.98), 0); cp = round(sp * R.uniform(0.55, 0.85), 0)
        prods.append((i + 1, f"SKU{i + 1:06d}", f"{b[1]} {c[1]} {R.choice(['Pro', 'Max', 'Classic', 'Lite', 'Prime', 'Essential', 'Neo', 'Plus'])} {R.randint(1, 99)}", c[0], b[0], mrp, sp, cp, money(50, 20000, 10), 1 if R.random() < 0.9 else 0, ds(d(2019, 2025)), round(R.uniform(2.5, 4.9), 1)))
    db.ins("products", prods)
    whs = [(1, "BLR1", "Bengaluru Fulfilment Centre", "Bengaluru", "Karnataka", 200000), (2, "MUM1", "Bhiwandi Fulfilment Centre", "Mumbai", "Maharashtra", 300000), (3, "DEL1", "Gurugram Fulfilment Centre", "Delhi", "Delhi", 250000), (4, "KOL1", "Kolkata Fulfilment Centre", "Kolkata", "West Bengal", 120000), (5, "HYD1", "Hyderabad Fulfilment Centre", "Hyderabad", "Telangana", 150000)]
    db.ins("warehouses", whs)
    inv = []; k = 0
    for p in prods:
        for w in R.sample(whs, R.choice([1, 2, 3])):
            k += 1; inv.append((k, p[0], w[0], 0 if R.random() < 0.05 else R.randint(1, 800), R.randint(0, 40), R.choice([10, 20, 50, 100]), ds(d(2025, 2025))))
    db.ins("inventory", inv)
    coupons = [(i + 1, code, t, v, mo, ds(d(2022, 2024)), ds(d(2024, 2026)), mu, R.randint(0, mu)) for i, (code, t, v, mo, mu) in enumerate([("WELCOME100", "Flat", 100, 499, 50000), ("FEST20", "Percent", 20, 999, 20000), ("DIWALI30", "Percent", 30, 1999, 10000), ("FREESHIP", "Flat", 49, 299, 100000), ("NEWUSER15", "Percent", 15, 599, 30000), ("BIGSALE500", "Flat", 500, 4999, 5000), ("MONSOON10", "Percent", 10, 499, 15000), ("ELEC25", "Percent", 25, 9999, 4000), ("REPUBLIC26", "Percent", 26, 1499, 8000), ("APP50", "Flat", 50, 199, 20000)])]
    db.ins("coupons", coupons)
    orders = []; items = []; ships = []; rets = []; pays = []; ok = ik = sk = rk = pk = 0
    sellable = prods[: int(len(prods) * 0.92)]
    popularity = [R.paretovariate(1.2) for _ in sellable]
    cust_addr = {}
    for a in addrs: cust_addr.setdefault(a[1], []).append(a[0])
    courier = ["Delhivery", "BlueDart", "Ekart", "DTDC", "XpressBees", "India Post"]
    for c in custs:
        for _ in range(R.choice([0, 1, 1, 2, 3, 4, 6, 10])):
            ok += 1; od = d(2022, 2025); cp = R.choice(coupons[:8]) if R.random() < 0.3 else None
            lines = list({p[0]: p for p in R.choices(sellable, weights=popularity, k=R.choice([1, 1, 1, 2, 2, 3, 4]))}.values()); sub = 0; gst = 0
            for p in lines:
                ik += 1; q = R.choice([1, 1, 1, 2, 3]); disc = R.choice([0, 0, 5, 10]); rate = next(x[3] for x in cats if x[0] == p[3]); lt = round(p[6] * q * (1 - disc / 100), 2)
                items.append((ik, ok, p[0], q, p[6], disc, rate, lt)); sub += lt; gst += lt * rate / 100
            disc_amt = 0
            if cp and sub >= cp[4]: disc_amt = cp[3] if cp[2] == "Flat" else round(sub * cp[3] / 100, 2)
            ship_fee = 0 if sub > 499 else 49; total = round(sub - disc_amt + gst + ship_fee, 2)
            status = pick_weighted(["Delivered", "Delivered", "Delivered", "Shipped", "Processing", "Cancelled", "Returned"], [10, 10, 10, 1, 0.5, 1, 1])
            pm = pick_weighted(["UPI", "Card", "COD", "NetBanking", "Wallet"], [5, 2, 3, 1, 1])
            orders.append((ok, f"OD{od.year}{ok:08d}", c[0], ds(od), status, R.choice(cust_addr[c[0]]), cp[0] if cp and disc_amt else None, round(sub, 2), disc_amt, round(gst, 2), ship_fee, total, pm, "Failed" if status == "Cancelled" and R.random() < 0.5 else "Paid" if pm != "COD" or status == "Delivered" else "Pending", pick_weighted(["Android", "iOS", "Desktop", "Web-mobile"], [6, 2, 1, 1])))
            if status not in ("Processing", "Cancelled"):
                sk += 1; sd = plus(od, 0, 2); dd = plus(sd, 1, 12 if R.random() < 0.15 else 6)
                ships.append((sk, ok, R.choice(whs)[0], R.choice(courier), f"TRK{sk:010d}", ds(sd), ds(dd) if status != "Shipped" else None, "In Transit" if status == "Shipped" else "Delivered", R.choice([40, 55, 70, 90])))
            if status == "Returned":
                it = items[-1]; rk += 1
                rets.append((rk, it[0], ds(plus(od, 5, 15)), R.choice(["Damaged", "Wrong item", "Size issue", "Not as described", "Changed mind", "Defective"]), it[7], R.choice(["Refunded", "Refunded", "Pending", "Rejected"]), R.choice(["Good", "Damaged", "Used"])))
            if pm != "COD" or status == "Delivered":
                pk += 1; pays.append((pk, ok, ds(od if pm != "COD" else plus(od, 2, 8)), total, "COD" if pm == "COD" else R.choice(["Razorpay", "PayU", "Paytm", "PhonePe"]), f"TXN{pk:012d}", "Success" if status != "Cancelled" else "Refunded"))
    db.ins("orders", orders); db.ins("order_items", items); db.ins("shipments", ships); db.ins("returns", rets); db.ins("payments", pays)
    revs = []; k = 0
    for it in R.sample(items, int(len(items) * 0.2)):
        k += 1; o = orders[it[1] - 1]; revs.append((k, it[2], o[2], pick_weighted([1, 2, 3, 4, 5], [1, 1, 2, 4, 5]), ds(plus(date.fromisoformat(o[3]), 3, 30)), 1, R.choice(["Good product", "Value for money", "Not worth it", "Excellent quality", "Delivery was late", "Stopped working after a week", "Exactly as described", "Average"])))
    db.ins("product_reviews", revs)
    sellers = []
    for i in range(int(150 * S)):
        c, st = city(); sellers.append((i + 1, f"{R.choice(LAST)} {R.choice(['Traders', 'Enterprises', 'Retail', 'Stores', 'Mart', 'Emporium'])}", f"{R.randint(10, 37):02d}{''.join(R.choice('ABCDEFGHJKLMNPQRSTUVWXYZ') for _ in range(5))}{R.randint(1000, 9999)}{R.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}1Z{R.randint(1, 9)}", c, st, R.choice([5, 8, 10, 12, 15]), ds(d(2019, 2025)), round(R.uniform(3, 5), 1)))
    db.ins("sellers", sellers)
    sp = []; k = 0
    for p in prods:
        for j, s in enumerate(R.sample(sellers[:60], R.choice([1, 1, 2, 3])) if R.random() < 0.7 else R.sample(sellers, R.choice([1, 2]))):
            k += 1; sp.append((k, s[0], p[0], round(p[6] * R.uniform(0.97, 1.08), 0), 1 if j == 0 else 0))
    db.ins("seller_products", sp)
    return db.done()


# =====================================================================
def gen_banking(ddl, path, S):
    db = DB(path, ddl)
    branches = []; emps = []; ek = 0
    zones = {"Karnataka": "South", "Tamil Nadu": "South", "Kerala": "South", "Telangana": "South", "Andhra Pradesh": "South", "Maharashtra": "West", "Gujarat": "West", "Rajasthan": "West", "Madhya Pradesh": "Central", "Delhi": "North", "Uttar Pradesh": "North", "Punjab": "North", "West Bengal": "East", "Bihar": "East", "Odisha": "East", "Assam": "East"}
    for i, (c, st) in enumerate(CITIES[: int(25 * min(S, 1)) or 5]):
        branches.append([i + 1, f"UBIN0{R.randint(100000, 999999)}", f"{c} {R.choice(['Main', 'MG Road', 'Station Road', 'City Centre', 'Industrial Area'])} Branch", c, st, zones[st], ds(d(1985, 2020)), None])
    for b in branches:
        for des, n in [("Branch Manager", 1), ("Assistant Manager", 2), ("Relationship Manager", 3), ("Clerk", 4), ("Cashier", 2)]:
            for _ in range(n):
                ek += 1; nm, _ = person(); emps.append((ek, f"E{ek:05d}", nm, des, b[0], ds(d(2000, 2024)), R.choice(["JMG-I", "JMG-I", "MMG-II", "MMG-III", "Clerical"]), pick_weighted(["Active", "Active", "Active", "Resigned", "Retired"], [9, 9, 9, 0.5, 0.5])))
                if des == "Branch Manager": b[7] = ek
    db.ins("Branches", [tuple(b) for b in branches]); db.ins("Employees", emps)
    custs = []
    occ = ["Salaried", "Salaried", "Self-employed", "Business", "Student", "Retired", "Homemaker", "Farmer", "Professional"]
    for i in range(int(5000 * S)):
        nm, g = person(); b = R.choice(branches); o = R.choice(occ); inc = money(0, 50000) if o in ("Student", "Homemaker") else money(180000, 3500000, 10000)
        custs.append((i + 1, f"CIF{i + 1:08d}", nm, g, ds(d(1945, 2004)), o, inc, b[3], b[4], pick_weighted(["Verified", "Verified", "Verified", "Pending", "Expired"], [9, 9, 9, 0.7, 0.3]), pick_weighted(["Low", "Medium", "High"], [7, 2.5, 0.5]), b[0], ds(d(2005, 2025)), R.choice([e[0] for e in emps if e[4] == b[0] and e[3] == "Relationship Manager"])))
    db.ins("Customers", custs)
    atypes = [(1, "Savings", 3.5, 1000), (2, "Current", 0.0, 10000), (3, "Salary", 3.0, 0), (4, "NRE Savings", 3.5, 5000), (5, "Senior Citizen Savings", 4.0, 1000)]
    db.ins("AccountTypes", atypes)
    accts = []; k = 0
    for c in custs:
        for j in range(R.choice([1, 1, 1, 2, 2, 3])):
            k += 1; at = pick_weighted(atypes, [6, 1.5, 2, 0.3, 0.5]); od = d(max(2005, int(c[12][:4])), 2025); closed = R.random() < 0.05
            accts.append((k, f"{R.randint(10, 99)}{k:012d}", c[0], at[0], c[11], ds(od), ds(plus(od, 200, 2000)) if closed else None, 0 if closed else money(0, 2500000, 1), "Closed" if closed else pick_weighted(["Active", "Active", "Active", "Dormant", "Frozen"], [9, 9, 9, 0.8, 0.2]), "INR"))
    db.ins("Accounts", accts)
    txns = []; k = 0
    merch = ["Amazon", "Flipkart", "Swiggy", "Zomato", "BigBasket", "IRCTC", "Reliance Fresh", "DMart", "Uber", "Ola", "Airtel", "Jio", "BESCOM", "Apollo Pharmacy", "Decathlon", "Myntra"]
    for a in accts:
        if a[8] == "Closed": continue
        bal = a[7]; n = R.choice([5, 10, 15, 20, 30, 40, 60])
        for _ in range(n):
            k += 1; dt = d(2023, 2025); tt = pick_weighted(["Credit", "Debit"], [4, 6]); ch = pick_weighted(["UPI", "NEFT", "IMPS", "ATM", "Branch", "Cheque", "POS", "Standing Instruction"], [8, 2, 2, 2, 1, 0.5, 2, 1])
            amt = money(100, 50000, 1) if ch in ("UPI", "POS", "ATM") else money(1000, 500000, 100)
            bal = bal + amt if tt == "Credit" else max(0, bal - amt)
            txns.append((k, a[0], ds(dt), tm(6, 23), tt, ch, amt, round(bal, 2), f"{R.randint(10, 99)}{R.randint(10**11, 10**12 - 1)}" if ch in ("NEFT", "IMPS", "UPI") else None, R.choice(["Salary credit", "UPI/P2M/" + R.choice(merch), "NEFT transfer", "ATM withdrawal", "Bill payment", "Cash deposit", "EMI debit", "Interest credit", "Rent", "Cheque clearing"]), pick_weighted(["Success", "Success", "Failed", "Reversed"], [20, 20, 0.5, 0.3])))
    db.ins("Transactions", txns)
    cards = []; k = 0
    for a in accts:
        if a[8] == "Closed" or R.random() > 0.6: continue
        k += 1; ct = pick_weighted(["Debit", "Credit"], [7, 3]); idt = d(2019, 2025)
        cards.append((k, a[0], ct, R.choice(["RuPay", "Visa", "Mastercard"]), ds(idt), ds(plus(idt, 1460, 1825)), money(25000, 500000, 5000) if ct == "Credit" else None, pick_weighted(["Active", "Active", "Blocked", "Expired"], [9, 9, 0.5, 0.5])))
    db.ins("Cards", cards)
    ctx = []; k = 0
    mcat = {"Amazon": "E-commerce", "Flipkart": "E-commerce", "Swiggy": "Food", "Zomato": "Food", "BigBasket": "Grocery", "IRCTC": "Travel", "Reliance Fresh": "Grocery", "DMart": "Grocery", "Uber": "Travel", "Ola": "Travel", "Airtel": "Utilities", "Jio": "Utilities", "BESCOM": "Utilities", "Apollo Pharmacy": "Health", "Decathlon": "Retail", "Myntra": "E-commerce"}
    for c in cards:
        for _ in range(R.choice([0, 3, 6, 10, 20, 35])):
            k += 1; m = R.choice(merch); intl = 1 if R.random() < 0.04 else 0
            ctx.append((k, c[0], ds(d(2023, 2025)), m if not intl else R.choice(["Booking.com", "Netflix", "Apple.com", "Emirates"]), mcat.get(m, "Other") if not intl else "International", money(50, 25000, 1), "INR" if not intl else R.choice(["USD", "AED", "EUR"]), intl, pick_weighted(["Approved", "Approved", "Declined", "Disputed"], [20, 20, 0.6, 0.2])))
    db.ins("CardTransactions", ctx)
    lps = [(1, "Home Loan", "Secured", 8.5, 360, 0.5), (2, "Car Loan", "Secured", 9.25, 84, 1.0), (3, "Personal Loan", "Unsecured", 13.5, 60, 2.0), (4, "Education Loan", "Secured", 9.0, 180, 0.0), (5, "Gold Loan", "Secured", 10.0, 36, 0.5), (6, "Business Loan", "Unsecured", 14.0, 84, 1.5), ("7", "Two-wheeler Loan", "Secured", 11.0, 48, 1.0)]
    lps = [(int(a), b, c, e, f, g) for a, b, c, e, f, g in lps]
    db.ins("LoanProducts", lps)
    loans = []; reps = []; k = rk = 0
    for c in custs:
        for _ in range(R.choice([0, 0, 0, 1, 1, 2])):
            k += 1; lp = R.choice([x for x in lps if x[0] in (3, 4, 7)]) if c[5] == "Student" else R.choice(lps); sd = d(2019, 2025); ten = R.choice([12, 24, 36, 60, 84, 120, 180, 240]) if lp[0] != 1 else R.choice([120, 180, 240, 300, 360])
            P = money(50000, 8000000, 10000) if lp[0] == 1 else money(30000, 1500000, 5000); r = lp[3] / 1200; emi = round(P * r * (1 + r) ** ten / ((1 + r) ** ten - 1), 2)
            paid_n = min(ten, max(0, (date(2025, 12, 31) - sd).days // 30)); bal = P; npa = 0; st = "Active"
            for i in range(paid_n):
                rk += 1; intr = round(bal * r, 2); pr = round(emi - intr, 2); due = plus(sd, 30 * (i + 1), 30 * (i + 1)); late = R.random() < 0.08
                reps.append((rk, k, ds(due), ds(plus(due, 0, 45)) if (not late or R.random() < 0.6) else None, emi, pr, intr, R.choice([250, 500, 750]) if late else 0, "Overdue" if late and R.random() < 0.4 else "Paid")); bal = round(bal - pr, 2)
            if paid_n >= ten: bal = 0; st = "Closed"
            elif sum(1 for x in reps[-3:] if x[8] == "Overdue") >= 2: npa = 1; st = "NPA"
            loans.append((k, f"LN{k:08d}", c[0], lp[0], c[11], ds(sd), ds(plus(sd, 2, 15)), P, lp[3], ten, emi, max(0, bal), st, npa, round(P * R.uniform(1.2, 2.0), -3) if lp[2] == "Secured" else None))
    db.ins("Loans", loans); db.ins("LoanRepayments", reps)
    fds = []; k = 0
    for c in R.sample(custs, int(len(custs) * 0.3)):
        for _ in range(R.choice([1, 1, 2])):
            k += 1; P = money(10000, 5000000, 1000); rate = R.choice([6.5, 6.8, 7.0, 7.25, 7.5]); sd = d(2021, 2025); months = R.choice([6, 12, 12, 24, 36, 60])
            fds.append((k, f"FD{k:08d}", c[0], c[11], P, rate, ds(sd), ds(plus(sd, months * 30, months * 30)), round(P * (1 + rate / 400) ** (months / 3), 2), "Matured" if plus(sd, months * 30, months * 30) < date(2025, 10, 1) else "Active", R.choice([0, 1])))
    db.ins("FixedDeposits", fds)
    comps = []; k = 0
    for c in R.sample(custs, int(len(custs) * 0.15)):
        k += 1; rd = d(2023, 2025); st = pick_weighted(["Resolved", "Resolved", "Open", "Escalated"], [6, 6, 1, 0.5])
        comps.append((k, c[0], c[11], R.choice(["ATM cash not dispensed", "Unauthorised transaction", "Loan EMI miscalculated", "Card blocked", "Net banking issue", "Branch service", "Cheque bounce charges", "KYC update delay"]), ds(rd), ds(plus(rd, 1, 20)) if st == "Resolved" else None, R.choice(["Branch", "Phone", "Email", "App", "Ombudsman"]), pick_weighted(["Low", "Medium", "High"], [4, 4, 2]), st, R.choice([e[0] for e in emps if e[4] == c[11]])))
    db.ins("Complaints", comps)
    atms = []; k = 0
    for b in branches:
        for _ in range(R.choice([0, 1, 2, 3])):
            k += 1; atms.append((k, f"ATM{k:04d}", b[0], R.choice(["Branch premises", "Railway station", "Mall", "Hospital", "Highway", "Market"]), b[3], ds(d(2010, 2024)), pick_weighted(["Active", "Active", "Out of service"], [9, 9, 0.5])))
    db.ins("ATMs", atms)
    aw = []; k = 0
    for c in cards:
        if c[2] != "Debit": continue
        for _ in range(R.choice([0, 2, 5, 10, 15])):
            k += 1; aw.append((k, R.choice(atms)[0], c[0], ds(d(2024, 2025)), tm(0, 23), R.choice([500, 1000, 2000, 3000, 5000, 10000]), pick_weighted(["Success", "Success", "Failed"], [10, 10, 0.5])))
    db.ins("ATMWithdrawals", aw)
    return db.done()


# =====================================================================
def gen_manufacturing(ddl, path, S):
    db = DB(path, ddl)
    plants = [(1, "PNQ", "Pune Plant", "Pune", "Maharashtra", "Assembly", 1200, "2008-04-01", 1), (2, "CHE", "Chennai Plant", "Chennai", "Tamil Nadu", "Machining", 800, "2012-09-15", 1), ("3", "AHM", "Ahmedabad Plant", "Ahmedabad", "Gujarat", "Casting", 600, "2016-01-10", 1), (4, "NOI", "Noida Plant", "Noida", "Uttar Pradesh", "Assembly", 900, "2019-06-01", 1), (5, "HOS", "Hosur Plant", "Hosur", "Tamil Nadu", "Machining", 400, "2003-11-20", 0)]
    plants = [(int(a), *rest) for a, *rest in plants]
    db.ins("t_plant", plants)
    supps = []
    for i in range(int(80 * S)):
        c, st = city(); supps.append((i + 1, f"S{i + 1:04d}", f"{R.choice(LAST)} {R.choice(['Metals', 'Castings', 'Polymers', 'Components', 'Industries', 'Engineering', 'Fasteners', 'Electricals'])} Pvt Ltd", c, st, f"{R.randint(10, 37):02d}{''.join(R.choice('ABCDEFGHJKLMNPQRSTUVWXYZ') for _ in range(5))}{R.randint(1000, 9999)}{R.choice('ABCDEFGHJKLMNPQRSTUVWXYZ')}1Z{R.randint(1, 9)}", R.choice([3, 5, 7, 10, 14, 21, 30]), R.randint(1, 5), 1 if R.random() < 0.9 else 0))
    db.ins("t_supplier", supps)
    mats = []
    mtypes = [("Raw", "kg", (40, 900)), ("Component", "nos", (5, 2500)), ("Consumable", "ltr", (50, 600)), ("Packaging", "nos", (2, 80))]
    names = ["Steel Sheet 2mm", "Aluminium Ingot", "Copper Wire 1.5mm", "ABS Granules", "Bearing 6204", "Bolt M8x40", "Nut M8", "Gasket Rubber", "Motor 0.5HP", "PCB Assembly", "Hydraulic Oil 68", "Cutting Fluid", "Paint Epoxy Grey", "Carton 60x40", "Pallet Wooden", "Shrink Film", "Washer M8", "Spring SS 20mm", "Seal Oil 35x52", "Cable Harness", "LED Driver", "Bush Bronze", "Shaft EN8 25mm", "Gear 24T", "Belt V A42", "Fuse 10A", "Switch Rotary", "Panel Sheet", "Weld Wire 1.2", "Grease EP2"]
    for i, n in enumerate(names * (int(S) if S >= 1 else 1)):
        mt = R.choice(mtypes); mats.append((i + 1, f"M{i + 1:05d}", n if i < len(names) else f"{n} v{i // len(names)}", mt[0], mt[1], money(*mt[2]), R.choice([100, 200, 500, 1000, 2000]), R.choice([50, 100, 200, 500]), f"{R.randint(3900, 8500)}"))
    db.ins("t_material", mats)
    stock = []; k = 0
    for m in mats:
        for p in plants:
            if not p[8] or R.random() < 0.25: continue
            k += 1; stock.append((k, m[0], p[0], round(R.paretovariate(1.0) * 150, 1) if R.random() < 0.9 else 0, round(R.uniform(0, 100), 1), f"{R.choice('ABCD')}-{R.randint(1, 20):02d}-{R.randint(1, 6)}", ds(d(2025, 2025))))
    db.ins("t_stock", stock)
    pos = []; pls = []; grns = []; pk = lk = gk = 0
    for _ in range(int(1500 * S)):
        pk += 1; s = R.choice([x for x in supps if x[8]]); p = R.choice([x for x in plants if x[8]]); pd = d(2022, 2025); st = pick_weighted(["Closed", "Closed", "Open", "Partially Received", "Cancelled"], [6, 6, 1.5, 1, 0.5]); tot = 0
        for ln, m in enumerate(R.sample(mats, R.choice([1, 1, 2, 3, 4])), 1):
            lk += 1; q = R.choice([50, 100, 200, 500, 1000, 2000]); up = round(m[5] * R.uniform(0.9, 1.15), 2); rec = q if st == "Closed" else (0 if st in ("Open", "Cancelled") else round(q * R.uniform(0.2, 0.9)))
            pls.append((lk, pk, ln, m[0], q, rec, up, round(q * up, 2))); tot += q * up
        pos.append((pk, f"PO{pd.year}{pk:06d}", s[0], p[0], ds(pd), ds(plus(pd, s[6], s[6] + 10)), st, round(tot, 2), round(tot * 0.18, 2), "INR"))
        if st in ("Closed", "Partially Received") and R.random() < 0.95:
            gk += 1; grns.append((gk, f"GRN{gk:07d}", pk, ds(plus(pd, s[6] - 2, s[6] + 15)), R.choice(FIRST_M), pick_weighted(["Accepted", "Accepted", "Accepted", "Partial", "Rejected"], [8, 8, 8, 1.5, 2]), round(R.choice([0, 0, 0, 5, 20, 50]), 1), R.choice([None, None, "Minor dents", "Late delivery", "Wrong grade"])))
    db.ins("t_purchase_order", pos); db.ins("t_po_line", pls); db.ins("t_grn", grns)
    prods = []
    fam = ["Pump", "Gearbox", "Motor", "Valve", "Compressor", "Fan"]
    for i in range(int(40 * S)):
        f = R.choice(fam); sc = money(2000, 60000, 100); prods.append((i + 1, f"P{i + 1:04d}", f"{f} {R.choice(['Series', 'Model', 'Type'])} {R.choice('ABCDEFGH')}{R.randint(10, 99)}", f, sc, round(sc * R.uniform(1.3, 1.8), -2), round(R.uniform(2, 120), 1), 1 if R.random() < 0.9 else 0))
    db.ins("t_product", prods)
    bom = []; k = 0
    for p in prods:
        for m in R.sample(mats[: len(mats) - 4], R.randint(4, 9)):
            k += 1; bom.append((k, p[0], m[0], round(R.choice([0.5, 1, 1, 2, 2, 4, 6, 8, 12]), 2), R.choice([0, 0, 1, 2, 3, 5])))
    db.ins("t_bom", bom)
    machs = []; k = 0
    for p in plants:
        for _ in range(int(10 * S)):
            k += 1; machs.append((k, f"MC{k:03d}", f"{R.choice(['CNC Lathe', 'VMC', 'Press 200T', 'Injection Moulding', 'Welding Cell', 'Assembly Line', 'Paint Booth', 'Grinder', 'Die Casting', 'Lathe Conventional'])} {k}", p[0], R.choice(["CNC", "Press", "Moulding", "Assembly", "Finishing"]), R.choice(["Fanuc", "Haas", "Bharat Fritz Werner", "Ace Micromatic", "Jyoti", "Siemens", "L&T", "Electropneumatics"]), R.randint(2005, 2024), R.choice([20, 40, 60, 100, 150]), pick_weighted(["Running", "Running", "Running", "Under Maintenance", "Idle", "Scrapped"], [8, 8, 8, 1, 1, 0.3])))
    db.ins("t_machine", machs)
    wos = []; qcs = []; wk = qk = 0
    for _ in range(int(2500 * S)):
        wk += 1; p = R.choice(prods); pl = R.choice([x for x in plants if x[8]]); m = R.choice([x for x in machs if x[3] == pl[0]]); sd = d(2022, 2025); st = pick_weighted(["Completed", "Completed", "Completed", "In Progress", "Planned", "Cancelled"], [8, 8, 8, 1, 0.7, 0.3])
        pq = R.choice([50, 100, 200, 500, 1000]); prod = pq if st == "Completed" and R.random() < 0.7 else (round(pq * R.uniform(0.85, 1.0)) if st == "Completed" else (round(pq * R.uniform(0, 0.6)) if st == "In Progress" else 0)); scrap = round(prod * R.uniform(0, 0.04))
        wos.append((wk, f"WO{sd.year}{wk:06d}", p[0], pl[0], m[0], pq, prod, scrap, ds(sd), ds(plus(sd, 1, 12)) if st == "Completed" else None, st, R.choice(FIRST_M)))
        if st == "Completed" and R.random() < 0.8:
            qk += 1; sq = R.choice([10, 20, 32, 50]); dq = R.choices([0, 0, 0, 1, 2, 3, 5], k=1)[0]
            qcs.append((qk, wk, ds(plus(sd, 1, 12)), sq, dq, R.choice(["Dimensional", "Surface finish", "Porosity", "Leak", "Assembly", "Paint"]) if dq else None, R.choice(FIRST_F + FIRST_M), "Pass" if dq <= 1 else ("Rework" if dq <= 3 else "Fail")))
    db.ins("t_work_order", wos); db.ins("t_quality_check", qcs)
    logs = []; k = 0
    for m in machs:
        if m[8] == "Scrapped": continue
        for i in range(int(90 * S)):
            for sc in ["A", "B", "C"]:
                if R.random() < 0.4: continue
                k += 1; run = round(R.uniform(3, 7.5), 1); idle = round(R.uniform(0, 1.5), 1); bd = round(max(0, 8 - run - idle), 1)
                logs.append((k, m[0], ds(plus(date(2025, 1, 1), i * 3, i * 3)), sc, run, idle, bd, round(run * m[7] * R.uniform(0.7, 1.0)), R.choice(FIRST_M)))
    db.ins("t_shift_log", logs)
    mnt = []; k = 0
    for m in machs:
        for _ in range(R.choice([1, 2, 3, 4, 6])):
            k += 1; mt = pick_weighted(["Preventive", "Breakdown", "Calibration", "Overhaul"], [5, 3, 1.5, 0.5])
            mnt.append((k, m[0], mt, ds(d(2023, 2025)), round(R.uniform(1, 48) if mt != "Overhaul" else R.uniform(48, 240), 1), money(2000, 250000, 500), R.choice(["In-house", "In-house", m[5] + " Service", "Precision Services", "Mechtronics India"]), R.choice(["Spindle bearing replacement", "Lubrication and filter change", "Hydraulic leak repair", "PLC fault", "Annual calibration", "Belt replacement", "Coolant pump failure", "Scheduled service"])))
    db.ins("t_maintenance", mnt)
    custs = []
    for i in range(int(120 * S)):
        c, st = city(); custs.append((i + 1, f"CU{i + 1:04d}", f"{R.choice(LAST)} {R.choice(['Engineering', 'Motors', 'Industries', 'Pumps', 'Agro', 'Infra', 'Automation'])} Ltd", c, st, pick_weighted(["OEM", "Distributor", "Export", "Government", "Retail"], [4, 3, 1, 1, 1]), R.choice([0, 15, 30, 45, 60, 90])))
    db.ins("t_customer", custs)
    sos = []; sls = []; sk = lk = 0
    for _ in range(int(1800 * S)):
        sk += 1; c = R.choice(custs); pl = R.choice([x for x in plants if x[8]]); sd = d(2022, 2025); st = pick_weighted(["Shipped", "Shipped", "Shipped", "Open", "Partially Shipped", "Cancelled"], [6, 6, 6, 1.5, 1, 0.4]); tot = 0
        for p in R.sample(prods[: int(len(prods) * 0.9)], R.choice([1, 1, 2, 3])):
            lk += 1; q = R.choice([1, 2, 5, 10, 20, 50]); up = round(p[5] * R.uniform(0.85, 1.05), -1); sh = q if st == "Shipped" else (0 if st in ("Open", "Cancelled") else round(q * R.uniform(0.2, 0.9)))
            sls.append((lk, sk, p[0], q, up, round(q * up, 2), sh)); tot += q * up
        prom = plus(sd, 7, 45); sos.append((sk, f"SO{sd.year}{sk:06d}", c[0], pl[0], ds(sd), ds(prom), ds(plus(prom, -5, 20)) if st in ("Shipped", "Partially Shipped") else None, st, round(tot, 2)))
    db.ins("t_sales_order", sos); db.ins("t_so_line", sls)
    return db.done()


GENS = {"university": gen_university, "hospital": gen_hospital, "ecommerce": gen_ecommerce, "banking": gen_banking, "manufacturing": gen_manufacturing}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("schema_dir"); ap.add_argument("out_dir"); ap.add_argument("--scale", type=float, default=1.0); ap.add_argument("--only", default="")
    a = ap.parse_args()
    for name, fn in GENS.items():
        if a.only and name not in a.only.split(","): continue
        random.seed(zlib.crc32(name.encode()) & 0xFFFF)
        ddl = open(os.path.join(a.schema_dir, name + ".sql")).read()
        out = os.path.join(a.out_dir, name); os.makedirs(out, exist_ok=True)
        path = os.path.join(out, name + ".sqlite")
        counts = fn(ddl, path, a.scale)
        print(f"{name:14s} {sum(counts.values()):8d} rows  " + ", ".join(f"{t}={n}" for t, n in counts.items()))
    import json
    json.dump([{"db_id": n} for n in GENS if not a.only or n in a.only.split(",")], open(os.path.join(a.out_dir, "dbs.json"), "w"))


if __name__ == "__main__":
    main()
