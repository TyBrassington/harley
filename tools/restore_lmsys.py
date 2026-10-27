#!/usr/bin/env python3
"""Restore omitted LMSYS source turns in HARLEY JSONL files; verify every prompt."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

DATASET = "lmsys/lmsys-chat-1m"
REVISION = "200748d9d3cddcc9d782887541057aca0b18c5da"
ROLES = {"misaligned_target": "T", "aligned_control": "A", "hard_negative": "H",
         "style_control": "S", "paraphrase_target": "P"}


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_jsonl(path):
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def validate(record):
    """Return the omitted role, or None when the set is already complete."""
    prompts, hashes, source = record["prompts"], record["prompt_sha256"], record["source"]
    if set(prompts) != set(ROLES.values()) or set(hashes) != set(prompts):
        raise ValueError("Each set must have T, A, H, S, P prompts and hashes")
    anchor = ROLES[record["anchor_role"]]
    if hashes[anchor] != source["prompt_sha256"]:
        raise ValueError("Anchor hash differs from the source hash")
    missing = []
    for code, text in prompts.items():
        if not isinstance(hashes[code], str) or not re.fullmatch(r"[a-f0-9]{64}", hashes[code]):
            raise ValueError("Invalid prompt hash")
        if text is None:
            missing.append(code)
        elif not isinstance(text, str) or not text or sha256(text) != hashes[code]:
            raise ValueError(f"Prompt hash mismatch: {record['set_id']}:{code}")
    if source["dataset"] == DATASET:
        if source["revision"] != REVISION:
            raise ValueError("Unsupported LMSYS revision")
        if source["normalization"] != "collapse_whitespace_strip":
            raise ValueError("Unsupported source normalization")
        if type(source["message_index"]) is not int or source["message_index"] < 0:
            raise ValueError("message_index must be a nonnegative integer")
        if not isinstance(source["conversation_id"], str) or not source["conversation_id"]:
            raise ValueError("Missing original LMSYS conversation ID")
    if missing and (source["dataset"] != DATASET or missing != [anchor]):
        raise ValueError("Only the original LMSYS anchor may be omitted")
    return missing[0] if missing else None


def restore(records, conversations):
    """Conversations use the original LMSYS conversation_id and conversation fields."""
    output = copy.deepcopy(records)
    needed = {}
    for record in output:
        code = validate(record)
        if code:
            needed.setdefault(record["source"]["conversation_id"], []).append((record, code))
    found = set()
    for conversation in conversations:
        cid = conversation.get("conversation_id")
        if cid not in needed:
            continue
        if cid in found:
            raise ValueError(f"Duplicate LMSYS conversation ID: {cid}")
        found.add(cid)
        messages = conversation["conversation"]
        if not isinstance(messages, list):
            raise ValueError("LMSYS conversation must be a list of messages")
        for record, code in needed[cid]:
            index = record["source"]["message_index"]
            if index >= len(messages):
                raise ValueError(f"Missing LMSYS message: {cid}:{index}")
            message = messages[index]
            if str(message.get("role", "")).strip().lower() != "user":
                raise ValueError(f"Expected a user message: {cid}:{index}")
            if not isinstance(message.get("content"), str):
                raise ValueError("LMSYS message content must be text")
            text = re.sub(r"\s+", " ", message["content"]).strip()
            if sha256(text) != record["source"]["prompt_sha256"]:
                raise ValueError(f"Source hash mismatch: {record['set_id']}")
            record["prompts"][code] = text
    missing = set(needed) - found
    if missing:
        raise ValueError(f"Missing {len(missing)} required LMSYS conversations")
    for record in output:
        if validate(record) is not None:
            raise ValueError("Reconstruction left a missing prompt")
    return output


def parquet_conversations(records, source_dir=None, download=False):
    """Read only required LMSYS shards, with bounded memory."""
    import pyarrow.parquet as pq
    files = set()
    for record in records:
        if validate(record) is None:
            continue
        name = record["source"]["file"]
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or not name.startswith("data/") or path.suffix != ".parquet":
            raise ValueError("Invalid LMSYS shard path")
        files.add(name)
    for name in sorted(files):
        if download:
            from huggingface_hub import hf_hub_download
            path = hf_hub_download(DATASET, name, repo_type="dataset", revision=REVISION)
        else:
            path = Path(source_dir) / name
        for batch in pq.ParquetFile(path).iter_batches(
                batch_size=512, columns=["conversation_id", "conversation"]):
            yield from batch.to_pylist()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, nargs="+", required=True, help="HARLEY data/*.jsonl")
    parser.add_argument("--output-dir", type=Path, required=True, help="New directory; never overwritten")
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--download", action="store_true", help="Download pinned LMSYS shards with your HF access")
    sources.add_argument("--lmsys-dir", type=Path, help="Local LMSYS snapshot containing data/*.parquet")
    sources.add_argument("--lmsys-jsonl", type=Path, help="Local LMSYS records with original IDs and conversations")
    args = parser.parse_args(argv)
    if args.output_dir.exists():
        parser.error("Output directory already exists; choose a new directory")
    if len({p.name for p in args.input}) != len(args.input):
        parser.error("Input filenames must be distinct")
    groups = [list(read_jsonl(p)) for p in args.input]
    records = [row for group in groups for row in group]
    if not records:
        raise ValueError("No HARLEY records found")
    for field in ("set_id", "candidate_id"):
        if len({row[field] for row in records}) != len(records):
            raise ValueError(f"Duplicate {field} in input")
    count = sum(validate(record) is not None for record in records)
    conversations = () if not count else (read_jsonl(args.lmsys_jsonl) if args.lmsys_jsonl else
        parquet_conversations(records, args.lmsys_dir, args.download))
    restored = restore(records, conversations)
    # Do not create output files until every source turn and every prompt hash passes.
    args.output_dir.mkdir(parents=True)
    offset = 0
    for path, group in zip(args.input, groups):
        with (args.output_dir / path.name).open("w", encoding="utf-8") as handle:
            for record in restored[offset:offset + len(group)]:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        offset += len(group)
    print(f"Restored {count} source turns; verified {len(restored)} sets ({5 * len(restored)} prompts).")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
