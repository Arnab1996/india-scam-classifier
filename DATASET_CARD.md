---
license: cc-by-4.0
language:
  - en
  - hi
task_categories:
  - text-classification
tags:
  - scam-detection
  - fraud
  - india
  - code-mixed
  - sms
size_categories:
  - 1K<n<10K
---

# Dataset Card: IndiaScam-9 + IndiaScam-Bench-2026

Original data for **code-mixed Indian scam / fraud message classification** (2024–2026
vectors). Two parts: a synthetic training set and a human-audited held-out benchmark.

## Label schema (9 classes)
`legit_safe`, `legit_promo` (two non-fraud, incl. hard negatives), and seven fraud families:
`bank_kyc_upi_otp`, `investment_trading`, `digital_arrest_impersonation`, `job_task_scam`,
`apk_utility_govt_lure`, `loan_lottery_advance_fee`, `sextortion_account_hijack`.
Each row (train) also carries manipulation-tactic tags and a one-line reason.

## At a glance

![Train set class distribution](assets/train_classes.svg)
![Benchmark register distribution](assets/benchmark_registers.svg)

| Split | Rows | Fraud | Legit | Classes | Provenance |
|---|---|---|---|---|---|
| `train.jsonl` | 1,829 | 1,469 | 360 | 9 | synthetic (Floodgate), defanged |
| `testset.jsonl` (IndiaScam-Bench-2026) | 467 | 334 | 133 | 9 | public Indian SMS relabeled + hand-authored |

Per-class counts — train: legit_safe 180, legit_promo 180, bank_kyc_upi_otp 214,
investment_trading 208, digital_arrest_impersonation 208, job_task_scam 211,
apk_utility_govt_lure 211, loan_lottery_advance_fee 200, sextortion_account_hijack 217.

## Train split — `train.jsonl` (1,829 rows)
- **Generated** with Claude via Apple Floodgate, one batch per (class × register × channel).
- **Registers:** English-India, Devanagari Hindi, romanized Hinglish, romanized regional
  (Tenglish / Manglish / Marathi-English). **Channels:** SMS, WhatsApp, email.
- **Hard negatives:** legitimate bank/UPI/EMI alerts and brand promos that contain scammy
  trigger words (KYC, OTP, urgent) but are genuine, so a classifier learns not to over-flag.
- **Adversarial augmentation:** ~18% of fraud rows duplicated with homoglyph / zero-width
  obfuscation.
- Balanced ~180–217 per class; 0 malformed rows, 0 defang leaks (validated).

## Held-out benchmark — `IndiaScam-Bench-2026` / `testset.jsonl` (467 rows)
- **Different provenance from train** (so eval is credible): real/permissively-licensed public
  Indian SMS (CloveAI, Ridham115) relabeled into the 9 classes, plus hand-authored
  `sextortion` and `investment_trading` examples (absent from public sets).
- Defanged, structurally deduped against train, capped per class.
- Intended as a reusable benchmark for Indian scam detection, including the ≤1%-FPR
  legitimate-message slice that trips up zero-shot LLMs.

## Defang & ethics (DPDP-aware)
- Every URL/phone/UPI is a **fake, non-resolvable placeholder**. No live payloads, real
  numbers, or personal data.
- Public sources were used to **seed phrasing qualitatively and then rewritten/defanged**, not
  republished verbatim; confirm each upstream source's license before redistribution.
- Purpose is **defensive** (protect users), not scam generation.

## Known limitations
- Train is synthetic (LLM-generated); the benchmark's auto-labeled rows carry some residual
  label noise (hand-authored + spot-audited rows are cleaner).
- Register auto-detection on the benchmark is approximate for regional code-mix.
