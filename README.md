# EntSQL — Cross-Dialect and Cross-Domain Text-to-SQL on One Laptop GPU

Code, data and logs for the paper *From Benchmarks to Real Databases: Cross-Dialect and Cross-Domain Generalization of a Small Text-to-SQL Model*.

Everything was run on a single laptop (NVIDIA RTX 5070 Ti, 12 GB) with Qwen2.5-Coder-1.5B-Instruct. LoRA adapters are on Hugging Face: see the link in the paper's Reproducibility section.

## What is here

| Folder / file | Content |
|---|---|
| `port_sqlite.py` | copies a SQLite benchmark database into MySQL 8.4 and PostgreSQL 18 (data-driven typing, lower-cased quoted identifiers) |
| `verify_gold.py` | transpiles gold SQL with sqlglot, applies the SQLite-idiom rewrites, executes on each engine and keeps a query only if the result set matches |
| `gen_enterprise.py`, `schemas/` | the seeded EntSQL generator and the five schemas (university, hospital, ecommerce, banking, manufacturing) |
| `entsql_questions.jsonl` | the 400 EntSQL questions with gold SQLite SQL (80 per database, 10 slot types) |
| `splits/split_qids.json` | the adaptation / test split (30 / 50 per database, seed 42) |
| `make_ent_unified.py`, `make_p2_data.py`, `prep_train_p2.py`, `make_ent_splits.py` | data preparation |
| `infer_p2.py`, `evaluate_p2.py`, `train_sft_p2.py` | dialect-aware inference, execution-accuracy evaluation on three engines, LoRA fine-tuning / adaptation |
| `score_ent_split.py`, `analyze_errors.py`, `strip_hints.py` | re-scoring on the test split, failure classification, the no-hints ablation |
| `run_*.sh` | the exact chains that produced every number in the paper |
| `results/` | experiment log (date, config, wall-clock, VRAM for every run), evaluation summaries, error analysis |
| `content_hash.py` | content fingerprint of a SQLite database (EntSQL hashes are in the paper, Table 2) |

## Reproduce

```bash
python3 -m venv venv && source venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
sudo apt install mysql-server postgresql          # then create user t2sql / t2sql in both (see paper, Section 3)

# 1. EntSQL databases (deterministic; compare with content_hash.py)
python gen_enterprise.py schemas data/enterprise
python port_sqlite.py data/enterprise ent --from-json data/enterprise/dbs.json

# 2. Benchmarks: download Spider and BIRD from their official sources into data/, build data/unified/*.jsonl, then
python port_sqlite.py data/spider_data/database spider --from-json data/spider_data/dev.json
python verify_gold.py data/unified/spider_dev.jsonl spider data/ported/spider_dev_ported.jsonl
# (same for BIRD dev, Spider train, BIRD train subset — see run_train_data.sh)
python make_ent_unified.py entsql_questions.jsonl data/unified/ent_gold.jsonl
python verify_gold.py data/unified/ent_gold.jsonl ent data/ported/ent_gold_ported.jsonl
python make_p2_data.py

# 3. Experiments
./run_baselines.sh                 # zero-shot, 9 sets
python train_sft_p2.py Qwen/Qwen2.5-Coder-1.5B-Instruct ckpt/p2_sft_sqlite data/p2/spider_train_sqlite.jsonl data/p2/bird_train_sqlite.jsonl
./run_e4e5.sh                      # SQLite-only and multi-dialect SFT + evaluation
./run_e6.sh                        # domain adaptation (in-domain, k=10/30, leave-one-domain-out)
./run_ablations.sh                 # no sample values; no dialect tag
python score_ent_split.py; python analyze_errors.py zs15 sft_sqlite sft_multi e6a_k30
```

Spider and BIRD are not redistributed. EntSQL regenerates from `gen_enterprise.py` (seed = crc32 of the database name).

## Main results (execution accuracy %, SQLite / MySQL / PostgreSQL)

| Model | Spider dev | BIRD dev | EntSQL |
|---|---|---|---|
| Zero-shot | 61.0 / 57.8 / 57.6 | 23.5 / 21.3 / 21.2 | 21.0 / 23.7 / 22.4 |
| SFT SQLite-only | 74.6 / 65.6 / 67.5 | 35.5 / 29.9 / 28.3 | 24.0 / 24.0 / 20.0 |
| SFT multi-dialect | 76.8 / 76.0 / 75.7 | 39.2 / 38.8 / 38.7 | 27.0 / 24.0 / 23.7 |
| + 30 in-domain q/db (EntSQL test, 250 q) | — | — | 44.0 / 43.7 / 45.4 |

## License

Code and EntSQL: MIT. Spider and BIRD retain their original licenses.
