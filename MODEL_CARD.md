---
license: other
base_model: togethercomputer/Qwen3.5-4B
library_name: peft
pipeline_tag: text-classification
language:
  - en
  - hi
tags:
  - scam-detection
  - fraud
  - india
  - code-mixed
  - lora
---

# Model Card: India-Context 9-Class Scam Classifier (Qwen3.5-4B LoRA)

**Model:** `adaption_qwen3_5_4b_train_45e77799` — a LoRA adapter fine-tuned with
Adaption AutoScientist for **code-mixed Indian scam / fraud message classification**.
Entry for the Adaptive Intelligence Challenge (Adaption × HackCulture).

## What it does
Given an SMS / WhatsApp / email message (English-India, Hindi, Hinglish, or a romanized
regional code-mix), the model emits one JSON line:
```json
{"label": "<class>", "fraud": true/false, "tags": ["<tactic>", ...], "why": "<reason>"}
```
giving the fraud class, a fraud flag, the manipulation tactics present, and a short reason
(explainability in a single generation).

**9 classes:** `legit_safe`, `legit_promo`, `bank_kyc_upi_otp`, `investment_trading`,
`digital_arrest_impersonation`, `job_task_scam`, `apk_utility_govt_lure`,
`loan_lottery_advance_fee`, `sextortion_account_hijack`.
**6 tactic tags:** authority_impersonation, urgency_or_cutoff_threat, credential_otp_harvest,
suspicious_link_or_apk, upfront_fee_or_upi_trap, unverified_callback_or_secrecy.

## Base & training
- **Base:** `togethercomputer/Qwen3.5-4B` (Adaption/Together-hosted).
- **Method:** instruction SFT, LoRA, via Adaption AutoScientist (3 iterations, recipe
  auto-optimized). Training loss fell ~2.49 → ~0.09; validation plateaued cleanly.
- **Data:** 1,829 rows, 9 classes balanced across 4 language registers × 3 channels, with
  hard-negative legitimate messages and adversarial (homoglyph / zero-width) augmentation.
  See the dataset card.

## Benchmark: why this task needs a specialized model
On the held-out `IndiaScam-Bench-2026` (467 rows), a hosted **27B** general model zero-shot
scores only **0.661** 9-class macro-F1 and a **28.6%** fraud false-positive rate (38 of 133
legitimate messages wrongly flagged). A production filter needs ≤1% FPR, so a large general
model is unusable off the shelf, which is the motivation for this adapted model.

![Baseline macro-F1 by register](assets/baseline_f1.svg)

| Metric | 27B zero-shot | Usable-filter target |
|---|---|---|
| 9-class macro-F1 | 0.661 | ≥ 0.85 |
| Fraud false-positive rate | 28.6% | ≤ 1% |

## Intended use
Defensive: flagging and triaging scam messages to protect Indian users. Not for generating
scams, and not a substitute for human review on high-stakes actions.

## Limitations (read these)
- **Not independently runnable.** The adapter targets `togethercomputer/Qwen3.5-4B`, which is
  **not published on public Hugging Face** and is served only on Adaption/Together. So this
  adapter cannot currently be loaded or merged outside that platform. Reproduction of
  inference requires Adaption's hosted base.
- **General-purpose ability is reduced by design.** The model is specialized to emit scam
  labels; it scores low on Adaption's *general* win-rate precisely because it no longer does
  open-ended chat. That is expected, not a defect.
- **Training data is synthetic** (LLM-generated, defanged) plus a small real/hand-audited test
  set; real-world distribution will differ.
- Covers message text only (SMS / WhatsApp / email); not voice calls or images.

## Ethics & safety
All training and test indicators are **defanged**: fake non-resolvable links
(`hxxps://…[.]invalid`), placeholder phones (`90000-00001`), fake UPI (`@fakeupi.example`).
No live phishing payloads, real numbers, or personal data. DPDP-aware sourcing (see dataset card).

## Reproduction
Pipeline + scripts: see the project repo README (data generation, training via AutoScientist,
evaluation harness). Dataset and held-out benchmark are published separately.
