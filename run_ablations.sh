#!/bin/bash
# Paper 2 — ablations. A2: E5 without sample-value hints at inference (~2 h). A1: retrain multi-dialect WITHOUT dialect tag (~3 h) + eval (~2 h).
set -e
python strip_hints.py
./run_eval2.sh sft_multi_nohints ckpt/p2_sft_multi data/p2/nohints
python train_sft_p2.py Qwen/Qwen2.5-Coder-1.5B-Instruct ckpt/p2_sft_multi_notag \
  data/p2/spider_train_sqlite.jsonl data/p2/bird_train_sqlite.jsonl data/p2/spider_train_mysql.jsonl \
  data/p2/bird_train_mysql.jsonl data/p2/spider_train_postgres.jsonl data/p2/bird_train_postgres.jsonl --no-dialect-tag 2>&1 | tail -3
./run_eval2.sh sft_multi_notag ckpt/p2_sft_multi_notag data/p2 --no-dialect-tag
echo "ABLATIONS DONE"
