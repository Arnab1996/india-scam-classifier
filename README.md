# IndiaScam-9 — Code-Mixed Indian Scam/Fraud Classifier

A **9-class, code-mixed** (English-India / Hindi / Hinglish / romanized-regional) scam and
fraud message classifier, fine-tuned end-to-end on **Adaption AutoScientist** and released
open-weight. Entry for the Adaption × HackCulture *Adaptive Intelligence Challenge*
(deadline 17 Dec 2026).

- **Model (LoRA adapter):** https://huggingface.co/ArnabSaha1996/indiascam-9-qwen3.5-4b-lora
- **Dataset + benchmark:** https://huggingface.co/datasets/ArnabSaha1996/indiascam-9
- **Kaggle mirror:** https://www.kaggle.com/datasets/arnabsaha1996/indiascam-9-bench-2026

## Why this matters

India's digital-fraud losses run into tens of thousands of crores a year, and the hardest
cases are exactly where generic LLMs fail: **Hinglish / regional code-mix** and 2024–2026 scam
types (digital arrest, UPI/APK lures, fake-job tasks). A real filter has to clear a brutal bar:
flag scams **without** over-flagging genuine bank/UPI/promo SMS, because a false positive means
blocking a real OTP or payment alert.

**How hard is that for a big model?** On our held-out benchmark, a capable **27B** general model
(zero-shot) scores only **0.661 macro-F1** and wrongly flags **28.6%** of legitimate messages as
fraud. That one in four false-positive rate is unusable in production, and it is the whole
motivation for a small, specialized, adapted model.

## Results

Baseline = hosted `qwen3.8-27b`, zero-shot, via the Adaption Responses API, scored on the full
467-row held-out `IndiaScam-Bench-2026`.

| Metric | 27B zero-shot baseline | Target for a usable filter |
|---|---|---|
| 9-class macro-F1 | **0.661** | ≥ 0.85 |
| Fraud false-positive rate | **28.6%** (38 / 133 legit) | ≤ 1% |
| F1 — romanized Hinglish | 0.672 | — |
| F1 — English-India | 0.647 | — |
| F1 — Devanagari Hindi | 0.628 | — |

```mermaid
xychart-beta
    title "Baseline macro-F1 by language register (27B zero-shot)"
    x-axis ["Hinglish", "English-India", "Devanagari"]
    y-axis "macro-F1" 0 --> 1
    bar [0.672, 0.647, 0.628]
```

The baseline independently reproduces the 12–38% FPR failure band reported in the literature
(GroundLM 2026), confirming the benchmark is a genuinely hard, discriminative test.

## The data

An original, fully **defanged** (no live URLs/phones/UPI), DPDP-aware corpus in two parts.

**Training set — `data/train.jsonl` (1,829 rows)**, generated with Claude via Apple Floodgate,
one batch per (class × register × channel), with hard-negative legitimate messages and
adversarial homoglyph / zero-width augmentation. Balanced ~180–217 per class:

```mermaid
pie showData
    title Train set — 1,829 rows across 9 classes
    "sextortion_account_hijack" : 217
    "bank_kyc_upi_otp" : 214
    "job_task_scam" : 211
    "apk_utility_govt_lure" : 211
    "investment_trading" : 208
    "digital_arrest_impersonation" : 208
    "loan_lottery_advance_fee" : 200
    "legit_safe" : 180
    "legit_promo" : 180
```

**Held-out benchmark — `IndiaScam-Bench-2026` / `data/testset.jsonl` (467 rows)**, separate
provenance from train (public permissively-licensed Indian SMS relabeled into the 9 classes +
hand-authored sextortion/investment rows), so evaluation is credible. 334 fraud / 133 legit.
Register mix:

```mermaid
pie showData
    title Benchmark — 467 rows by language register
    "English-India" : 315
    "romanized Hinglish" : 112
    "Devanagari Hindi" : 36
    "romanized regional" : 4
```

## The model

A **generative classifier**: Adaption fine-tunes decoder LLMs (no BERT/MuRIL encoders), so
`prompt` = the message and `completion` = one JSON line carrying the class, a fraud flag, the
manipulation tactics, and a one-line reason (explainability in a single generation):

```json
{"label": "bank_kyc_upi_otp", "fraud": true, "tags": ["urgency_or_cutoff_threat", "credential_otp_harvest"], "why": "Threatens account block to harvest OTP/KYC."}
```

- **Base:** `togethercomputer/Qwen3.5-4B` (Adaption/Together-hosted).
- **Method:** instruction SFT, LoRA, via AutoScientist (recipe auto-optimized over 3 iterations;
  training loss ~2.49 → ~0.09).
- **9 classes:** `legit_safe`, `legit_promo`, `bank_kyc_upi_otp`, `investment_trading`,
  `digital_arrest_impersonation`, `job_task_scam`, `apk_utility_govt_lure`,
  `loan_lottery_advance_fee`, `sextortion_account_hijack`.

See `MODEL_CARD.md` and `DATASET_CARD.md` for the full cards, intended use, and honest limits
(the base is not on public HF, so the adapter is runnable on Adaption but not loadable with a
plain `from_pretrained`).

## Pipeline (reproduce)

```bash
pip install -r requirements.txt

# 1. Training data (Floodgate; auth is automatic via ~/.claude/apple/get-apple-token.sh)
python3 scripts/generate_floodgate.py --out data/train.jsonl       # add --smoke for a cheap dry run

# 2. Benchmark: ingest public sets + hand-authored rows, defang, cap, dedup
python3 scripts/build_testset.py && python3 scripts/finalize_testset.py   # -> data/testset.jsonl

# 3. Train on Adaption + download the best LoRA checkpoint
export ADAPTION_API_KEY="<adaption key>"
python3 scripts/adaption_pipeline.py --data data/train.jsonl --max-iterations 2

# 4. Evaluate on the held-out benchmark
python3 scripts/evaluate.py --base qwen3.8-27b --base-only      # baseline number above
```

`scripts/schema.py` holds the 9 labels, 6 tactic tags, defang rules, and the completion format.
`notebooks/indiascam_bench_eval.ipynb` is a self-contained Kaggle notebook that loads the
benchmark, plots the distributions, and computes the metrics live (offline; an optional cell
reproduces the hosted-LLM baseline if an Adaption key is provided).

## Ethics

Defensive use only (protect users), not scam generation. Every indicator is a fake,
non-resolvable placeholder (`hxxps://…[.]invalid`, `90000-00001`, `@fakeupi.example`). Public
sources seeded phrasing and were rewritten/defanged, not republished verbatim.
