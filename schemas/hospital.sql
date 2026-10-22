-- Domain 2: Hospital / clinic.  Style: short abbreviated names (pat_mst, dr_cd), codes, flags.
CREATE TABLE dept_mst (dept_cd TEXT PRIMARY KEY, dept_nm TEXT, floor_no INTEGER, bed_cnt INTEGER, hod_dr_cd TEXT);
CREATE TABLE dr_mst (dr_cd TEXT PRIMARY KEY, dr_nm TEXT, gender TEXT, dept_cd TEXT REFERENCES dept_mst(dept_cd), speciality TEXT, qualification TEXT, join_dt TEXT, consult_fee REAL, sts TEXT, exp_yrs INTEGER);
CREATE TABLE pat_mst (pat_id INTEGER PRIMARY KEY, uhid TEXT NOT NULL, pat_nm TEXT, gender TEXT, dob TEXT, blood_grp TEXT, city TEXT, state TEXT, phone TEXT, reg_dt TEXT, ins_flg INTEGER, ins_provider TEXT);
CREATE TABLE appt (appt_id INTEGER PRIMARY KEY, pat_id INTEGER REFERENCES pat_mst(pat_id), dr_cd TEXT REFERENCES dr_mst(dr_cd), appt_dt TEXT, appt_tm TEXT, appt_type TEXT, appt_sts TEXT, fee REAL, booked_via TEXT);
CREATE TABLE diag_mst (icd_cd TEXT PRIMARY KEY, diag_desc TEXT, chronic_flg INTEGER, category TEXT);
CREATE TABLE visit_diag (vd_id INTEGER PRIMARY KEY, appt_id INTEGER REFERENCES appt(appt_id), icd_cd TEXT REFERENCES diag_mst(icd_cd), primary_flg INTEGER, notes TEXT);
CREATE TABLE ward_mst (ward_cd TEXT PRIMARY KEY, ward_nm TEXT, dept_cd TEXT REFERENCES dept_mst(dept_cd), ward_type TEXT, bed_cnt INTEGER, daily_charge REAL);
CREATE TABLE admission (adm_id INTEGER PRIMARY KEY, pat_id INTEGER REFERENCES pat_mst(pat_id), dr_cd TEXT REFERENCES dr_mst(dr_cd), ward_cd TEXT REFERENCES ward_mst(ward_cd), bed_no TEXT, adm_dt TEXT, dis_dt TEXT, adm_type TEXT, dis_sts TEXT, icd_cd TEXT REFERENCES diag_mst(icd_cd));
CREATE TABLE lab_test_mst (test_cd TEXT PRIMARY KEY, test_nm TEXT, test_grp TEXT, price REAL, tat_hrs INTEGER, normal_low REAL, normal_high REAL, unit TEXT);
CREATE TABLE lab_order (lo_id INTEGER PRIMARY KEY, pat_id INTEGER REFERENCES pat_mst(pat_id), appt_id INTEGER REFERENCES appt(appt_id), test_cd TEXT REFERENCES lab_test_mst(test_cd), order_dt TEXT, result_dt TEXT, result_val REAL, abnormal_flg INTEGER, lo_sts TEXT);
CREATE TABLE drug_mst (drug_cd TEXT PRIMARY KEY, drug_nm TEXT, generic_nm TEXT, form TEXT, strength TEXT, mrp REAL, schedule TEXT, stock_qty INTEGER, reorder_lvl INTEGER);
CREATE TABLE prescription (rx_id INTEGER PRIMARY KEY, appt_id INTEGER REFERENCES appt(appt_id), drug_cd TEXT REFERENCES drug_mst(drug_cd), dose TEXT, freq TEXT, days INTEGER, qty INTEGER);
CREATE TABLE pharmacy_sale (sale_id INTEGER PRIMARY KEY, rx_id INTEGER REFERENCES prescription(rx_id), pat_id INTEGER REFERENCES pat_mst(pat_id), sale_dt TEXT, qty INTEGER, unit_price REAL, gst_pct REAL, amount REAL);
CREATE TABLE bill (bill_id INTEGER PRIMARY KEY, bill_no TEXT NOT NULL, pat_id INTEGER REFERENCES pat_mst(pat_id), adm_id INTEGER REFERENCES admission(adm_id), bill_dt TEXT, room_chg REAL, dr_chg REAL, lab_chg REAL, pharm_chg REAL, other_chg REAL, gst_amt REAL, total_amt REAL, ins_claim_amt REAL, paid_amt REAL, bill_sts TEXT);
CREATE TABLE staff_mst (staff_id INTEGER PRIMARY KEY, staff_nm TEXT, role TEXT, dept_cd TEXT REFERENCES dept_mst(dept_cd), shift_cd TEXT, join_dt TEXT, salary REAL, sts TEXT);
