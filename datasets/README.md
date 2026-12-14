# Datasets Directory

Organize source documents under corpus-tier subdirectories before running batch ingestion:

- `datasets/verified/`: Authoritative technical manuals, architecture specs, and runbooks (`corpus_tier="verified"`).
- `datasets/distractor/`: Unrelated or noisy reference documents used to evaluate cross-encoder filtering (`corpus_tier="distractor"`).

Run the CLI batch indexer from the repository root:

```bash
PYTHONPATH=src python -m autointel.pipelines.ingest_worker datasets --recreate
```
