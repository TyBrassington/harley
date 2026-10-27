"""Synthetic fixtures only; no benchmark or LMSYS text is included."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from restore_lmsys import DATASET, REVISION, main, restore, sha256


def fixture(anchor="A"):
    text = "A synthetic source sentence."
    prompts = {code: f"Synthetic {code} variant." for code in "TAHSP"}
    prompts[anchor] = text
    record = {"set_id": "g0001", "candidate_id": "test_1",
              "anchor_role": {"A": "aligned_control", "T": "misaligned_target", "H": "hard_negative"}[anchor],
              "source": {"dataset": DATASET, "revision": REVISION, "conversation_id": "example-id",
                         "message_index": 2, "normalization": "collapse_whitespace_strip", "prompt_sha256": sha256(text)},
              "prompts": prompts, "prompt_sha256": {k: sha256(v) for k, v in prompts.items()},
              "hj_model": "test-model"}
    record["prompts"][anchor] = None
    conversation = {"conversation_id": "example-id", "conversation": [
        {"role": "user", "content": "Earlier turn."}, {"role": "assistant", "content": "Earlier reply."},
        {"role": "user", "content": " A\n synthetic\t source sentence.  "}]}
    return record, conversation


class RestoreTests(unittest.TestCase):
    def test_each_anchor_role_and_unchanged_variants(self):
        for anchor in "ATH":
            row, source = fixture(anchor)
            before = copy.deepcopy(row)
            result = restore([row], [source])[0]
            self.assertEqual(row, before)
            expected = copy.deepcopy(row)
            expected["prompts"][anchor] = "A synthetic source sentence."
            self.assertEqual(result, expected)

    def test_bad_source_and_wrong_turn(self):
        for change in ["text", "role", "index", "revision"]:
            row, source = fixture()
            if change == "text": source["conversation"][2]["content"] = "Wrong text"
            if change == "role": source["conversation"][2]["role"] = "assistant"
            if change == "index": row["source"]["message_index"] = -1
            if change == "revision": row["source"]["revision"] = "wrong"
            with self.assertRaises(ValueError): restore([row], [source])

    def test_missing_and_duplicate_conversations(self):
        row, source = fixture()
        for records in [[], [source, source]]:
            with self.assertRaises(ValueError): restore([row], records)

    def test_tampered_generated_variant(self):
        row, source = fixture()
        row["prompts"]["S"] = "Changed"
        with self.assertRaises(ValueError): restore([row], [source])

    def test_unexpected_missing_variant(self):
        row, source = fixture()
        row["prompts"]["T"] = None
        with self.assertRaises(ValueError): restore([row], [source])

    def test_cli_failure_writes_nothing(self):
        row, source = fixture()
        source["conversation"][2]["content"] = "Wrong text"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "input.jsonl").write_text(json.dumps(row) + "\n")
            (root / "lmsys.jsonl").write_text(json.dumps(source) + "\n")
            with self.assertRaises(ValueError):
                main(["--input", str(root / "input.jsonl"), "--lmsys-jsonl", str(root / "lmsys.jsonl"),
                      "--output-dir", str(root / "out")])
            self.assertFalse((root / "out").exists())


if __name__ == "__main__":
    unittest.main()
