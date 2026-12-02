# Submission — Adaptive Intelligence Challenge (Adaption × HackCulture)

## Idea
**A code-mixed Indian scam/fraud classifier.** India's fraud losses run into tens of
thousands of crores, and the hardest cases, Hinglish/regional code-mix and 2024–2026 scam
types (digital arrest, UPI/APK, fake-job), are exactly where generic zero-shot LLMs fail
(over-flagging legitimate bank SMS, collapsing on romanized Hindi). We built an original
9-class dataset + benchmark and fine-tuned a small model end-to-end on Adaption to specialize
for this task.

## What we built, on Adaption
1. **Adaptive Data:** an original 1,829-row training set across 9 classes × 4 Indian language
   registers × 3 channels, with hard-negative legitimate messages and adversarial
   (homoglyph / zero-width) augmentation. All indicators defanged, DPDP-aware.
2. **AutoScientist:** instruction SFT (LoRA) on Qwen3.5-4B, recipe auto-optimized over 3
   iterations; training loss ~2.49 → ~0.09.
3. **Open release:** adapter published to Hugging Face + Kaggle; dataset + held-out
   `IndiaScam-Bench-2026` published as a reusable benchmark.

## Novelty
- **9-class 2024–2026 Indian taxonomy** with explainable output (class + manipulation tactics
  + reason in one generation), not binary spam/ham.
- **An original, defanged, code-mixed dataset and held-out benchmark** that targets the two
  documented failure modes of zero-shot LLMs: Hinglish and legitimate-message false positives.
- **Defensive + ethics-first**: no live payloads, synthetic + hand-audited, DPDP-aware sourcing.

## Results & honest scope
- **Baseline on our held-out benchmark (`IndiaScam-Bench-2026`, 467 rows), `qwen3.8-27b`
  zero-shot via the Responses API:** 9-class **macro-F1 = 0.661**, and a **fraud
  false-positive rate of 28.6%** (38 of 133 legitimate messages wrongly flagged). Per
  register: Hinglish 0.67, English-India 0.65, Devanagari 0.63. A capable 27B general model
  over-flags more than 1 in 4 legitimate bank/UPI/promo messages, unusable at the ≤1% FPR a
  real filter needs. This independently reproduces the 12–38% FPR failure band reported in the
  literature (GroundLM 2026), and is the core motivation for a specialized model + benchmark.
- AutoScientist adapted the model on our dataset (training loss ~2.49 → ~0.09; on-dataset
  win-rate reported in-platform).
- **Limitation we're transparent about:** the fine-tune's base (`togethercomputer/Qwen3.5-4B`)
  is Adaption/Together-hosted and not on public HF, and Adaption's API serves base models /
  stacks but not a downloaded adapter. So an *independent* head-to-head (our model vs baseline)
  on the held-out set isn't runnable outside the platform. The dataset and benchmark are fully
  reusable; the adapter is runnable on Adaption.

## Links
- Hugging Face (model / adapter): https://huggingface.co/ArnabSaha1996/indiascam-9-qwen3.5-4b-lora
- Kaggle (model + eval notebook): https://www.kaggle.com/datasets/arnabsaha1996/indiascam-9-bench-2026
- Dataset + IndiaScam-Bench-2026: https://huggingface.co/datasets/ArnabSaha1996/indiascam-9
- Code (pipeline, data gen, eval): https://github.com/Arnab1996/india-scam-classifier

## Reproduce
`generate_floodgate.py` (data) → `build_testset.py` + hand-authored rows → `finalize_testset.py`
→ `adaption_pipeline.py` (AutoScientist) → `evaluate.py`. See README.
