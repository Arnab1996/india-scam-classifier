# India-Context Scam Classifier — Adaptive Intelligence Challenge

A 9-class, code-mixed (English-India / Hindi / Hinglish / regional) fraud-message
classifier, fine-tuned on **Adaption** and released open-weight. Entry for the
Adaption × HackCulture *Adaptive Intelligence Challenge* (build 10–17 Dec 2026).

**Why this wins the rubric:** beats a weak, documented baseline (GroundLM 2026:
zero-shot LLMs ~0.33 Hinglish F1, 12–38% false-positive rate), original defanged
dataset, high real-world impact (India fraud epidemic), uses Adaptive Data +
Expand + AutoScientist, and ships a clean open release + model card.

## Architecture (fits Adaption, which trains *generative* LLMs only)
Adaption does SFT on decoder LLMs — no BERT/MuRIL encoders. So this is a
**generative classifier**: `prompt` = the message, `completion` = one JSON line
with the class + tactic tags + a one-line reason (explainability built in).

- **Base model:** `meta-llama/Llama-3.2-3B-Instruct` (alt: `google/gemma-3-4b-it`).
- **Baseline to beat:** the same base model, zero-shot.
- **Targets:** 9-class macro-F1 ≥ 0.85, Hinglish F1 ≥ 0.85, binary-fraud FPR ≤ 1%.

## Pipeline
1. **Generate data (Floodgate first — free, full control):**
   `scripts/generate_floodgate.py` → `data/train.jsonl` (prompt/completion rows
   across 9 classes × 4 registers × 3 channels, hard-negatives + obfuscation,
   every indicator defanged + validated).
2. **(Optional, for criterion 4 + weekly prize)** `scripts/invent_demo.py` — a
   small Adaption `invent` + `translate/localize` run. Always `estimate=True` first.
3. **Held-out REAL test set:** author ~800–1,000 rows per `data/testset_authoring.md`
   → `data/testset.jsonl`. Never overlaps training.
4. **Train:** `scripts/adaption_pipeline.py` — upload JSONL raw → AutoScientist
   (Llama-3.2-3B) → download best LoRA checkpoint.
5. **Evaluate:** `scripts/evaluate.py` — base vs tuned: macro-F1, per-register F1,
   fraud FPR. This is the "measurable improvement over baseline" number.
6. **Release:** publish the LoRA adapter + model card to Hugging Face and Kaggle,
   plus the reproducible eval notebook (= `IndiaScam-Bench-2026`).

## Run order (on your machine — this repo was scaffolded in a sandbox with no net)
```bash
pip install -r requirements.txt
# 1. data (Floodgate)
# Floodgate auth is automatic: the generator mints a token via
# ~/.claude/apple/get-apple-token.sh and calls api/anthropic via curl. No API key.
python3 scripts/generate_floodgate.py --per-combo 12 --out data/train.jsonl
# 2. train + download
export ADAPTION_API_KEY="<adaption key>"
python3 scripts/adaption_pipeline.py --data data/train.jsonl --max-iterations 1   # gauge credits first
# 3. evaluate
python3 scripts/evaluate.py --test data/testset.jsonl \
    --base meta-llama/Llama-3.2-3B-Instruct --tuned <tuned-model-id>
```

## Credit budget (1,250 total, fixed)
- Floodgate generation is free to you → the ~18–25k training rows cost **0 Adaption credits**.
- Spend Adaption credits only on: a small `invent` demo (price with `estimate=True`)
  + AutoScientist training. Start `--max-iterations 1`, read `best_win_rate`, then raise.

## Status
Scaffolded 2026-11-30. `schema.py`, `generate_floodgate.py` tested (compile + unit).
`adaption_pipeline.py`, `invent_demo.py`, `evaluate.py` written to the documented SDK
but **not yet run** (no network/keys in the build sandbox). First real run is yours.

## Day-by-day (build window 10–17 Dec)
- **D1** schema freeze + generate `train.jsonl` (Floodgate) + author ~300 test rows.
- **D2** finish ~800–1,000 held-out test rows; dedup/defang audit; estimate invent credits.
- **D3** upload + AutoScientist run (1 iter) to gauge credits; first eval vs baseline.
- **D4** scale data / 2 iters; hard-negative + obfuscation pass; re-eval, lock FPR.
- **D5** finalize; export LoRA; write model card + eval notebook.
- **D6** publish HF + Kaggle; reproducibility check from a clean clone.
- **D7** HackCulture submission (idea, HF + Kaggle links, repo). Submit before 17 Dec 23:59.
