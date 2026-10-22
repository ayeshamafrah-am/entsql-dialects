#!/bin/bash
# usage: ./run_eval_split.sh <tag> <adapter|none> <split_name>   e.g. ./run_eval_split.sh e6a ckpt/p2_adapt_k30 ent_test
set -e
TAG=$1; AD=$2; SPLIT=$3; M=Qwen/Qwen2.5-Coder-1.5B-Instruct
[ "$AD" = "none" ] && AD=""
mkdir -p preds/p2
for d in sqlite mysql postgres; do
  f=data/p2/splits/${SPLIT}_${d}.jsonl; o=preds/p2/${TAG}_${SPLIT}_${d}.jsonl
  [ -s "$o" ] && { echo "skip $o"; continue; }
  python infer_p2.py $M $f $o $AD
  python evaluate_p2.py $o --out ${o%.jsonl}.eval.jsonl | tee -a results/p2_${TAG}_eval.txt
done
