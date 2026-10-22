#!/bin/bash
# usage: ./run_eval2.sh <tag> <adapter|none> <data_dir> [extra infer flags]
set -e
TAG=$1; AD=$2; DD=$3; shift 3; EXTRA="$@"; M=Qwen/Qwen2.5-Coder-1.5B-Instruct
[ "$AD" = "none" ] && AD=""
for src in ent spider bird; do
  for d in sqlite mysql postgres; do
    f=$DD/${src}_${d}.jsonl; o=preds/p2/${TAG}_${src}_${d}.jsonl
    [ -s "$o" ] && { echo "skip $o"; continue; }
    echo "=== $TAG $src / $d"; python infer_p2.py $M $f $o $AD $EXTRA
    python evaluate_p2.py $o --out ${o%.jsonl}.eval.jsonl | tee -a results/p2_${TAG}_eval.txt
  done
done
echo "EVAL DONE $TAG"
