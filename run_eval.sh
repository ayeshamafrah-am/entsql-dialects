#!/bin/bash
# usage: ./run_eval.sh <tag> <adapter_path|none>   — evaluates one model on the 9 dev sets
set -e
TAG=$1; AD=$2; M=Qwen/Qwen2.5-Coder-1.5B-Instruct
[ "$AD" = "none" ] && AD=""
mkdir -p preds/p2
for src in ent spider bird; do
  for d in sqlite mysql postgres; do
    f=data/p2/${src}_${d}.jsonl; o=preds/p2/${TAG}_${src}_${d}.jsonl
    [ -s "$o" ] && { echo "skip $o"; continue; }
    echo "=== $TAG $src / $d"; python infer_p2.py $M $f $o $AD
    python evaluate_p2.py $o --out ${o%.jsonl}.eval.jsonl | tee -a results/p2_${TAG}_eval.txt
  done
done
echo "EVAL DONE $TAG"
