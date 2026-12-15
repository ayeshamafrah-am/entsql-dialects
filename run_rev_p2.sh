#!/bin/bash
# Paper 2 revision runs. Run inside tmux from ~/t2sql:  bash run_rev_p2.sh 2>&1 | tee -a results/p2_rev_log.txt
# A. Qwen2.5-Coder-7B-Instruct (4-bit) zero-shot on the 9 sets, and 3-shot (in-domain adaptation examples) on the EntSQL test split.
# B. Adaptation with k=20 and two extra seeds of k=30 (uncertainty of the 30-question result).
# C. CPU analysis (error categories, bootstrap CIs).  Skips anything whose output already exists.
set -e
M15=Qwen/Qwen2.5-Coder-1.5B-Instruct; M7=Qwen/Qwen2.5-Coder-7B-Instruct; S=data/p2/splits
mkdir -p preds/p2 results
echo "=== $(date) revision runs start"
# ---- A1. 7B zero-shot, 9 sets (~4-5 h)
for src in ent spider bird; do for d in sqlite mysql postgres; do
  f=data/p2/${src}_${d}.jsonl; o=preds/p2/qc7b_zs_${src}_${d}.jsonl
  [ -s "$o" ] && { echo "skip $o"; continue; }
  echo "=== 7B zero-shot $src/$d $(date)"; python infer_p2.py $M7 $f $o --4bit
  python evaluate_p2.py $o --out ${o%.jsonl}.eval.jsonl | tee -a results/p2_rev_7b.txt
done; done
# ---- A2. 7B 3-shot on EntSQL test (examples = the 30 adaptation questions of the same database)
for d in sqlite mysql postgres; do
  f=$S/ent_test_${d}.jsonl; o=preds/p2/qc7b_fs_ent_test_${d}.jsonl
  [ -s "$o" ] && { echo "skip $o"; continue; }
  echo "=== 7B 3-shot ent_test/$d $(date)"; python infer_fewshot_p2.py $M7 $f $o --shots $S/ent_adapt_k30_${d}.jsonl --k 3 --4bit
  python evaluate_p2.py $o --out ${o%.jsonl}.eval.jsonl | tee -a results/p2_rev_7b.txt
done
# ---- B1. k=20 split (first 20 of the 30 adaptation questions per db, same seed)
python - <<'PY'
import json
split = json.load(open("data/p2/splits/split_qids.json")); keep = {q for s in split.values() for q in s["adapt"][:20]}
for d in ("sqlite", "mysql", "postgres"):
    rows = [l for l in open(f"data/p2/splits/ent_adapt_k30_{d}.jsonl") if json.loads(l)["qid"] in keep]
    open(f"data/p2/splits/ent_adapt_k20_{d}.jsonl", "w").writelines(rows); print(f"ent_adapt_k20_{d}: {len(rows)}")
PY
if [ ! -d ckpt/p2_adapt_k20 ]; then
  python train_sft_p2.py $M15 ckpt/p2_adapt_k20 $S/ent_adapt_k20_sqlite.jsonl $S/ent_adapt_k20_mysql.jsonl $S/ent_adapt_k20_postgres.jsonl --init-adapter ckpt/p2_sft_multi --epochs 3 --lr 5e-5 --accum 4 --warmup 5 2>&1 | tail -3
fi
./run_eval_split.sh e6a_k20 ckpt/p2_adapt_k20 ent_test
# ---- B2. k=30 with seeds 2 and 3
for s in 2 3; do
  if [ ! -d ckpt/p2_adapt_k30_s$s ]; then
    python train_sft_p2.py $M15 ckpt/p2_adapt_k30_s$s $S/ent_adapt_k30_sqlite.jsonl $S/ent_adapt_k30_mysql.jsonl $S/ent_adapt_k30_postgres.jsonl --init-adapter ckpt/p2_sft_multi --epochs 3 --lr 5e-5 --accum 4 --warmup 5 --seed $s 2>&1 | tail -3
  fi
  ./run_eval_split.sh e6a_k30s$s ckpt/p2_adapt_k30_s$s ent_test
done
# ---- C. analysis
python rev_analysis_p2.py
mkdir -p /mnt/c/Users/osama/PhD/Paper2/rev && cp results/rev_errors.json results/rev_boot.json results/rev_summary.txt results/p2_rev_7b.txt results/p2_e6a_k20_eval.txt results/p2_e6a_k30s2_eval.txt results/p2_e6a_k30s3_eval.txt /mnt/c/Users/osama/PhD/Paper2/rev/ 2>/dev/null || true
echo "=== $(date) ALL DONE — results copied to C:\Users\osama\PhD\Paper2\rev\"
