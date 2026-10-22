#!/bin/bash
# Paper 2 — build the multi-dialect training data (CPU only). Run inside tmux.
set -e
python prep_train_p2.py
echo "=== porting Spider train databases"
python port_sqlite.py data/spider_data/database spider --from-json data/ported/spider_train_dbs.json | tail -2
echo "=== porting BIRD train subset databases"
python port_sqlite.py data/bird/train/train_databases bird --from-json data/ported/bird_train_dbs.json | tail -2
echo "=== verifying gold queries"
python verify_gold.py data/unified/spider_train.jsonl spider data/ported/spider_train_ported.jsonl | tail -4
python verify_gold.py data/unified/bird_train_p2.jsonl bird data/ported/bird_train_ported.jsonl | tail -4
echo "=== building training files"
python make_p2_data.py
echo TRAIN DATA DONE
