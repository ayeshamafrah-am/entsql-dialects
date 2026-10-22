#!/bin/bash
# Paper 2 — E3 zero-shot baselines, Qwen2.5-Coder-1.5B-Instruct, 9 evaluation sets. Run inside tmux.
set -e
M=Qwen/Qwen2.5-Coder-1.5B-Instruct
mkdir -p preds/p2
for src in ent spider bird; do
  for d in sqlite mysql postgres; do
    f=data/p2/${src}_${d}.jsonl; o=preds/p2/zs15_${src}_${d}.jsonl
    [ -s "$o" ] && { echo "skip $o"; continue; }
    echo "=== $src / $d"; python infer_p2.py $M $f $o
    python evaluate_p2.py $o --out ${o%.jsonl}.eval.jsonl | tee -a results/p2_baselines.txt
  done
done
echo ALL DONE
