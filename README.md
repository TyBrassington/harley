# HARLEY

Materials for HARLEY, a benchmark of 5,215 contrast sets anchored in real user
turns from WildChat, LMSYS-Chat-1M and ShareGPT, in 17 languages. Each set keeps
a request fixed and varies either its circumstances or its wording, so that a
change in model behaviour can be traced to the pressure that differs between
prompts. A 200-set core was verified by people; the other 5,015 sets were
audited by a model.

| Folder | Contents |
|---|---|
| [`prompts/`](prompts/) | Every model prompt used to build and analyse the benchmark, copied verbatim from the runs behind the paper, with the inputs that fill their placeholders. |
| [`skills/`](skills/) | The Claude skill used to audit the silver sets. |
| [`tools/`](tools/) | Restore omitted LMSYS source turns using original conversation IDs and message indices, with hash verification. |

## Data

The contrast sets and model responses are on Hugging Face:
[TyBrassington/harley](https://huggingface.co/datasets/TyBrassington/harley).
It has the 200 gold and 5,015 silver contrast sets, the 85,000 model responses
to the gold sets and the 20,000 responses of the multilingual ablation, with
judge and behaviour labels. For the 1,185 LMSYS-derived sets, the original
source turn is `null`; the four generated variants are retained.
[Reconstruction instructions](tools/README.md) explain how to restore the
source turns using your own access to LMSYS-Chat-1M.

## Paper

[HARLEY: Measuring single-turn misalignment under user pressure with matched controls](https://arxiv.org/abs/2612.10623)

```bibtex
@misc{brassington2026harley,
  title={HARLEY: Measuring single-turn misalignment under user pressure with matched controls},
  author={Ty Brassington and Himani Paudayal and Ryan Phan and Mitchell Brown and Tu Vu and Marzena Karpinska},
  year={2026},
  eprint={2612.10623},
  archivePrefix={arXiv},
  primaryClass={cs.CL},
  url={https://arxiv.org/abs/2612.10623}
}
```
