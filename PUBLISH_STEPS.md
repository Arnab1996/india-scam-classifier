# Publish & submit — UI walkthrough

Files to upload live in this repo:
- Dataset: `data/train.jsonl` (1,829 rows), `data/testset.jsonl` (467 rows)
- Dataset card: `DATASET_CARD.md`
- Model adapter: `~/Downloads/Hackathon/adaption_qwen3_5_4b_train_45e77799.tgz` (extract first)
- Model card: `MODEL_CARD.md`
- Submission writeup: `SUBMISSION.md`

---

## 1. Hugging Face — dataset repo

1. huggingface.co → top-right profile → **New Dataset**.
2. Owner = your account. Name: `indiascam-9` (or similar). License: pick **cc-by-4.0** or
   **other** (the train set is synthetic/defanged; benchmark rows seeded from public sets).
   Visibility **Public**. Click **Create dataset**.
3. On the repo page → **Files and versions** tab → **+ Add file** → **Upload files**.
4. Drag in `data/train.jsonl` and `data/testset.jsonl`. Commit.
5. **+ Add file** again → **Create a new file** → name it `README.md` → paste the full
   contents of `DATASET_CARD.md` → Commit. (On HF the dataset README *is* the dataset card.)
6. Copy the repo URL (e.g. `huggingface.co/datasets/<you>/indiascam-9`).

## 2. Hugging Face — model repo (adapter)

You already pushed the `.tgz`. Make it a proper model repo:
1. Extract locally: `tar xf ~/Downloads/Hackathon/adaption_qwen3_5_4b_train_45e77799.tgz`
   → gives `adapter_config.json`, `adapter_model.safetensors`, tokenizer files.
2. huggingface.co → **New Model** → name `indiascam-9-qwen3.5-4b-lora` → Public → Create.
3. **Files** → upload the extracted files (the loose files, not the `.tgz`).
4. **Create a new file** → `README.md` → paste `MODEL_CARD.md` → Commit.
5. Copy the model URL.

## 3. Kaggle — dataset

1. kaggle.com → **Create** (top-left) → **New Dataset**.
2. Drag in `data/train.jsonl` + `data/testset.jsonl`. Title: "IndiaScam-9 + Bench-2026".
3. Below the files there's a **Description** box → paste `DATASET_CARD.md`.
4. Visibility **Public** → **Create**. Copy the dataset URL.

## 4. Kaggle — model (optional, you already uploaded)

If you want it as a Kaggle *Model* (not just a dataset): **Create → New Model**, upload the
extracted adapter files, paste `MODEL_CARD.md` into the description, Public, Create.

## 5. GitHub — code repo

In the repo dir (`~/WebstormProjects/india-scam-classifier`):
1. `git init` (if not already), then stage by explicit path:
   `git add scripts README.md MODEL_CARD.md DATASET_CARD.md SUBMISSION.md PUBLISH_STEPS.md requirements.txt`
   (do NOT add `data/` if you don't want the full sets in git — they're on HF/Kaggle; add a
   `.gitignore` for `data/*.jsonl` and `.venv/` if so).
2. `git commit -m "India scam classifier pipeline and cards"`
3. On github.com → **New repository** → name it, Public, **don't** init with README → Create.
4. Follow the "push an existing repo" block it shows: `git remote add origin ...`,
   `git branch -M main`, `git push -u origin main`.
5. Copy the repo URL.

## 6. Fill the links in SUBMISSION.md

Edit lines 44–47 of `SUBMISSION.md`, replace each `<add>` with the URL from steps 1/2/3/5.
(Paste the 4 URLs to me and I'll do this edit for you.)

## 7. Submit on HackCulture

1. Log in to the HackCulture / Adaptive Intelligence Challenge submission page.
2. Project title + the `SUBMISSION.md` text as the writeup (or attach it).
3. Paste the HF model, HF dataset, Kaggle, and GitHub links.
4. State the headline result: hosted 27B zero-shot = **0.661 macro-F1, 28.6% fraud FPR** on
   the 467-row held-out benchmark (motivates the specialized model).
5. Submit before **17 Dec 2026**.
