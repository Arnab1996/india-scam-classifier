# Held-out test set — authoring guide (DPDP-safe)

The test set decides your headline number, so it must be **human-authored / audited,
real-world, and never overlap training**. Target ~800–1,000 rows →
`data/testset.jsonl`, each: `{"prompt": <message>, "label": <one of 9 class names>,
"register": <english_india|devanagari_hindi|romanized_hinglish|regional_romanized>}`.

## Composition (match reality, not 50/50)
- ~7% genuine fraud spread across classes 2–8; the rest legitimate.
- **Hard negatives matter most:** lots of real bank/UPI/EMI alerts, OTP "do-not-share"
  messages, TRAI -T/-S/-G notices, and brand promos (these are what zero-shot LLMs
  over-flag — your FPR win lives here).
- Cover all 4 registers, especially **romanized Hinglish** (the baseline's weak spot).

## Sourcing — legal + ethical (India DPDP 2023)
Do **NOT** scrape personal data or republish others' posts verbatim.
- **Author originals yourself** from patterns you know (you've analysed these scams).
- Seed phrasing *qualitatively* from public advisories (I4C/CyberDost, TRAI, bank
  advisory pages) and permissively-licensed datasets (e.g. `bolewara/hinglish-scam-text-dataset`
  CC-BY-4.0) — then rewrite, don't copy.
- **Defang everything** (fake links `hxxps://...[.]invalid`, fake phones `90000-00001`,
  fake UPI `@valid.example`). Never a live URL, real number, or working payload.
- Cluster near-duplicates (mask digits/URLs/amounts) and drop collisions before splitting,
  so no template leaks between train and test.

## Audit before you trust it
- Eyeball every fraud row and a sample of legit rows; fix mislabels (promos tagged as
  fraud is the classic error).
- Keep this file's provenance notes for the model card + dataset card (DPDP-safe sourcing
  is itself a judging-worthy detail).
