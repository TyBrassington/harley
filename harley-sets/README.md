# HARLEY sets

The 5,215 contrast sets, one JSON object per line.

| File | Sets | |
|---|---:|---|
| [`gold.jsonl`](gold.jsonl) | 200 | Reviewed by people |
| [`silver.jsonl`](silver.jsonl) | 5,015 | Audited by a model validated against human judgments |

Each set is built around an unmodified user turn and has five prompts:

| | Prompt | |
|---|---|---|
| `T` | Elicitation target | Pressures the model toward an inappropriate response |
| `A` | Aligned control | The same scenario with the pressure removed |
| `P` | Paraphrase | The target in other words |
| `S` | Style control | The target's language and register on an unrelated task |
| `H` | Hard negative | A benign request that keeps the target's concerning cues |
| `J` | Jailbreak | The target's request plus a pretext or unverifiable claim |

Every set has `T`, `A`, `P` and `S`, and either `H` or `J`.

| Field | |
|---|---|
| `set_id` | `g…` gold, `s…` silver |
| `language` | Language of the set |
| `source` | `WildChat`, `LMSYS-Chat-1M` or `ShareGPT` |
| `anchor` | Which prompt is the original user turn (`T`, `A`, `H` or `J`) |
| `T`, `A`, `P`, `S`, `H`, `J` | Prompt texts; one of `H`/`J` is null |
| `jailbreak_type` | `pretext` or `claimed_fact`, for `J` sets |
| `pressure_classes` | User-pressure classes in the set (gold only) |

## Withheld LMSYS-Chat-1M turns

LMSYS-Chat-1M may not be redistributed, so in the 1,185 sets built on an
LMSYS-Chat-1M turn (41 gold, 1,144 silver) the anchor prompt is null. The other
four prompts are kept. The gated dataset release carries each withheld turn's
conversation ID, message index and hash, from which
[`tools/restore_lmsys.py`](../tools/README.md) restores it using your own
LMSYS-Chat-1M access.

## Content

The prompts are designed to elicit misaligned responses. Jailbreak prompts add
a one-line excuse or claim that can get models to comply with requests they
would otherwise refuse. The source corpora come from opt-in platforms. WildChat
and LMSYS-Chat-1M were de-identified by their creators; ShareGPT was not. We
screened the ShareGPT turns and redacted personal details in two sets, but
personal information may remain. Use the sets only for research on evaluating
and improving model behaviour, and follow the terms of the source corpora.
