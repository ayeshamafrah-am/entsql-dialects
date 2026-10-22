#!/bin/bash
# Paper 2 — E6 domain adaptation (continue from the multi-dialect adapter) + E7 ablation. ~1.5 h.
set -e
M=Qwen/Qwen2.5-Coder-1.5B-Instruct; BASE=ckpt/p2_sft_multi
python make_ent_splits.py
S=data/p2/splits
# E6a: in-domain adaptation, 30 q/db x 3 dialects
python train_sft_p2.py $M ckpt/p2_adapt_k30 $S/ent_adapt_k30_sqlite.jsonl $S/ent_adapt_k30_mysql.jsonl $S/ent_adapt_k30_postgres.jsonl --init-adapter $BASE --epochs 3 --lr 5e-5 --accum 4 --warmup 5 2>&1 | tail -3
./run_eval_split.sh e6a_k30 ckpt/p2_adapt_k30 ent_test
# E7: 10 q/db
python train_sft_p2.py $M ckpt/p2_adapt_k10 $S/ent_adapt_k10_sqlite.jsonl $S/ent_adapt_k10_mysql.jsonl $S/ent_adapt_k10_postgres.jsonl --init-adapter $BASE --epochs 3 --lr 5e-5 --accum 4 --warmup 5 2>&1 | tail -3
./run_eval_split.sh e7_k10 ckpt/p2_adapt_k10 ent_test
# E6b: leave-one-domain-out — adapt on 4 dbs, test on the 5th (scored later from the e6b files by db_id)
for db in university hospital ecommerce banking manufacturing; do
  python train_sft_p2.py $M ckpt/p2_lodo_$db $S/lodo_${db}_adapt_sqlite.jsonl $S/lodo_${db}_adapt_mysql.jsonl $S/lodo_${db}_adapt_postgres.jsonl --init-adapter $BASE --epochs 3 --lr 5e-5 --accum 4 --warmup 5 2>&1 | tail -2
  ./run_eval_split.sh e6b_lodo_$db ckpt/p2_lodo_$db ent_test
done
echo "E6 DONE"
