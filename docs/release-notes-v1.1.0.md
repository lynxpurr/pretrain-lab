# ZhenLM-140M v1.1.0

The 2026-12-18 model release uses **SFT v2e-30b**. The 137,847,552-parameter
architecture and v2e SFT data are unchanged. The new base saw 30B tokens
from FineWeb-Edu, Cosmopedia v2 and SkyPile-150B. The
[previous release](release-notes-v1.0.0.md) used 3B tokens.

- [Transformers weights and evaluation checkpoint](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b)
- [GGUF weights and Modelfiles](https://huggingface.co/lynxpurr/ZhenLM-140M-SFT-v2e-30b-GGUF)
- [Quick start](quickstart.md) and [reproduction](reproduction.md)

On the same 90 questions the keyword score went from 59 to 60. That
difference is within the uncertainty of this comparison. SFT perplexity
fell from 4.847 to 4.320 and holdout rep-4 from 0.138 to 0.106. Translation
rose from 4/14 to 7/14, calibration fell from 6/6 to 4/6, and math stayed
at 1/14. The model may claim to be MiniMind or Qwen. The four follow-up
variants v2h through v2k failed their original acceptance tests.

The 2026-12-19 tooling update verifies the release inventory, runs both
question sets on a download-only installation and points the local demo
at `zhenlm-140m-sft-v2e-30b-q8`. The expanded overlap check flags reverse
substring matches for review. Identity diagnostics are separate from the
frozen keyword scores. See the [verification report](../reports/2026-12-19-v110-repro.md)
and [evaluation protocol](evaluation.md).
