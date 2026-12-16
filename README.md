# EntSQL — Cross-Dialect and Cross-Domain Text-to-SQL on One Laptop GPU

Code, data and logs for the paper *From Benchmarks to Real Databases: Cross-Dialect and Cross-Domain Generalization of a Small Text-to-SQL Model*.

Everything was run on a single laptop (NVIDIA RTX 5070 Ti, 12 GB) with Qwen2.5-Coder-1.5B-Instruct. LoRA adapters (thirteen, ~74 MB each): https://huggingface.co/ayeshmaffi/entsql-adapters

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
| `content_hash.py` | content fingerprint of a SQLite database (EntSQL hashes are in the paper, Table II) |
| `infer_fewshot_p2.py`, `run_rev_p2.sh` | revision experiments: Qwen2.5-Coder-7B-Instruct (4-bit) zero-shot on the 9 sets and 3-shot on EntSQL test, k = 20 adaptation, k = 30 with seeds 2 and 3 |
| `rev_analysis_p2.py` | structural error categories (wrong table / column, joins, aggregation, dialect function, filter, syntax) via sqlglot, and paired bootstrap 95% confidence intervals (1,000 resamples) |
| `make_agreement_sheet_p2.py`, `results/revision/entsql_recheck_completed.xlsx` | the 80-question stratified sheet used for the independent gold re-check (74/80 agreed) |
| `patch_entsql_questions.py` | the six gold corrections that followed the re-check (B013, H042, H060, M067, B063, E052); already applied to `entsql_questions.jsonl` |
| `splits/ent_adapt_k20_*.jsonl` | the 20-question adaptation subsets (first 20 of the k = 30 adaptation ids, per engine) |
| `results/revision/` | 7B, k = 20 and seed results, bootstrap CIs (`rev_boot.json`), error categories (`rev_errors.json`), log of the revision runs |
| `make_fig1_fig2.py` | regenerates the framework and portability figures |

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

## Revision (IJCDS, December 2026)

The revision added a 7B reference model (zero-shot and 3-shot), a k = 20 adaptation point, two extra seeds for k = 30, bootstrap confidence intervals, structural error categories and an independent re-check of 80 gold queries. Reproduce with `./run_rev_p2.sh` followed by `python rev_analysis_p2.py`. Adapters `p2_adapt_k20`, `p2_adapt_k30_s2` and `p2_adapt_k30_s3` are on Hugging Face next to the original ten.

## License

Code (all `.py` and `.sh` files): MIT, see `LICENSE`.
EntSQL data (`schemas/`, `entsql_questions.jsonl`, `splits/`, and the databases produced by `gen_enterprise.py`): CC BY 4.0, see `LICENSE-DATA`; please cite the paper when you use it.
Spider and BIRD are not redistributed here and retain their original licenses.
