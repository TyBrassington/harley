# Restore the LMSYS source turns

The HARLEY data-only export has 200 gold and 5,015 silver sets. In each of the
1,185 LMSYS-derived sets, the original source turn is omitted from its prompt
slot. The four generated variants are retained, including source wording that
construction kept. The original can occupy T, A, or H, as specified by
`anchor_role`. The H slot name stays H even when `hj_group` classifies it as J.

Each omitted turn has its original LMSYS conversation ID, a pinned dataset
revision, a message index, and a SHA-256 hash. `message_index` is zero-based and
counts every message, including assistant messages. It is not the ordinal
number of a user turn. Reconstruction collapses consecutive whitespace to one
space and strips leading and trailing whitespace, matching HARLEY's ingestion.

## Download and reconstruct

Download `data/gold.jsonl` and `data/silver.jsonl` from the gated HARLEY dataset
once it is available. Obtain access to
[LMSYS-Chat-1M](https://huggingface.co/datasets/lmsys/lmsys-chat-1m) separately,
then authenticate locally with `hf auth login` if needed.

From this repository:

```bash
python -m pip install -r tools/requirements.txt
python tools/restore_lmsys.py \
  --input /path/to/harley/data/gold.jsonl /path/to/harley/data/silver.jsonl \
  --download \
  --output-dir /path/to/harley-restored
```

This downloads the required LMSYS Parquet shards at revision
`200748d9d3cddcc9d782887541057aca0b18c5da` using your Hugging Face access.
It writes restored `gold.jsonl` and `silver.jsonl` files. The output directory
must not already exist. After reconstruction, all 5,215 sets have five prompts,
for 26,075 prompts in total. No model calls are needed.

If you already have that LMSYS snapshot locally, replace `--download` with
`--lmsys-dir /path/to/lmsys-snapshot`. The directory must contain the original
`data/*.parquet` paths. Alternatively, use `--lmsys-jsonl /path/to/lmsys.jsonl`
for an export with the upstream `conversation_id` and `conversation` fields;
this mode needs only Python's standard library.

The tool matches original conversation IDs, checks that each selected message
is a user turn, and verifies its normalized text hash. It also checks every
retained generated prompt against its hash. Missing conversations, duplicate
IDs, changed text, or an invalid message index stop the run before output files
are written. Reconstruction changes only the omitted prompt values; labels,
model attribution, identifiers, and generated variants stay unchanged.

## Tests

```bash
python -m unittest discover -s tools -v
```

The tests use synthetic text. Dataset files and recovered LMSYS text do not
belong in this code repository.
