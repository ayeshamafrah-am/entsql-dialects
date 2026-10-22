#!/bin/bash
# Paper 2 — overnight chain: eval E4, train E5 (multi-dialect), eval E5
set -e
./run_eval.sh sft_sqlite ckpt/p2_sft_sqlite
python train_sft_p2.py Qwen/Qwen2.5-Coder-1.5B-Instruct ckpt/p2_sft_multi \
  data/p2/spider_train_sqlite.jsonl data/p2/bird_train_sqlite.jsonl \
  data/p2/spider_train_mysql.jsonl  data/p2/bird_train_mysql.jsonl \
  data/p2/spider_train_postgres.jsonl data/p2/bird_train_postgres.jsonl 2>&1 | tee results/p2_e5_train_log.txt
./run_eval.sh sft_multi ckpt/p2_sft_multi
echo "ALL DONE E4+E5"
