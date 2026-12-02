#!/usr/bin/env python3
"""
Build a REAL, human-audited held-out test set from permissively-licensed public
Indian-SMS datasets (DIFFERENT provenance from the Floodgate train set — this is
what makes the "beats baseline" number credible to judges).

Pipeline per source row:
  load -> defang (never publish a live indicator) -> propose a 9-class label
  (via source subtype tags if present, else a keyword mapper) -> detect register
  -> dedup against data/train.jsonl -> write an audit candidate.

You then AUDIT: open data/testset_candidates.jsonl, fix the proposed labels
(especially rows with needs_review=true), and save the kept rows (prompt/label/
register) as data/testset.jsonl. Only audited rows count.

Run on YOUR machine (needs network + `pip install datasets`):
    python3 scripts/build_testset.py \
        --sources "CloveAI/india-spam-sms" "bolewara/hinglish-scam-text-dataset" \
        --limit 1200

IMPORTANT: confirm each source's LICENSE on its HF card before you publish the
benchmark. DPDP: these are message texts; keep them defanged, no personal data.
"""
from __future__ import annotations
import argparse, json, os, re, sys, hashlib
from schema import ALL_LABEL_NAMES, FRAUD_IDS, LABELS

# ---- 9-class keyword mapper (priority order: most specific first) ----
CLASS_KEYWORDS = [
    ("digital_arrest_impersonation", r"\b(cbi|police|customs|narcotics|arrest|warrant|\bed\b|rbi safe|digital arrest|fedex|parcel|courier)\b"),
    ("sextortion_account_hijack",    r"\b(nude|private (video|clip)|blackmail|sextortion|whatsapp web|link(ed)? device|sim.?swap|call.?forward|\*401#|deepfake|hack(ed)?)\b"),
    ("apk_utility_govt_lure",        r"(\.apk\b|electricity|disconnect|gas (bill|connection)|vahan|rto challan|pm.?kisan|meter|bijli)"),
    ("investment_trading",           r"\b(stock|trading|ipo|demat|broker|zerodha|upper circuit|profit|investment|portfolio|tip)\b"),
    ("loan_lottery_advance_fee",     r"\b(loan|lottery|kbc|lucky draw|winner|prize|cashback|jackpot|processing fee|instant loan)\b"),
    ("job_task_scam",                r"\b(job|part.?time|work from home|wfh|task|data entry|recruit|daily (income|earning)|hiring|like.*video)\b"),
    ("bank_kyc_upi_otp",             r"\b(kyc|otp|debit card|credit card|upi|\bpin\b|net ?banking|account (block|suspend)|pan|aadhaar|cvv|refund)\b"),
]
PROMO_KW = re.compile(r"\b(sale|offer|discount|% off|flat \d+|big billion|deal|cashback offer|coupon|stop \d{4}|\bEMI\b)\b", re.I)

LIVE_URL = re.compile(r"https?://[^\s]+", re.I)
REAL_PHONE = re.compile(r"\b(?:\+?91[\-\s]?)?[6-9]\d{9}\b")
UPI = re.compile(r"\b[\w.\-]{2,}@[a-z]{2,}\b", re.I)
DEVANAGARI = re.compile(r"[ऀ-ॿ]")
HINDI_ROMAN = re.compile(r"\b(hai|karo|kare|kripya|turant|abhi|paise|rupaye|aapka|kijiye|bhej|jaldi)\b", re.I)

def defang(t: str) -> str:
    t = LIVE_URL.sub("hxxps://redacted[.]invalid", t)
    t = REAL_PHONE.sub("90000-00001", t)
    t = UPI.sub("@fakeupi.example", t)
    return t

SUBTYPE_MAP = {   # source subtype-tag substring -> our class (checked before text keywords)
    "fake_bank": "bank_kyc_upi_otp", "bank": "bank_kyc_upi_otp", "kyc": "bank_kyc_upi_otp",
    "otp": "bank_kyc_upi_otp", "upi": "bank_kyc_upi_otp", "card": "bank_kyc_upi_otp",
    "refund": "bank_kyc_upi_otp", "account_block": "bank_kyc_upi_otp",
    "lottery": "loan_lottery_advance_fee", "loan": "loan_lottery_advance_fee",
    "prize": "loan_lottery_advance_fee", "kbc": "loan_lottery_advance_fee",
    "cashback": "loan_lottery_advance_fee", "lucky": "loan_lottery_advance_fee",
    "job": "job_task_scam", "task": "job_task_scam", "parttime": "job_task_scam",
    "part_time": "job_task_scam", "work_from_home": "job_task_scam", "earn": "job_task_scam",
    "invest": "investment_trading", "stock": "investment_trading", "trading": "investment_trading",
    "crypto": "investment_trading", "ipo": "investment_trading",
    "arrest": "digital_arrest_impersonation", "police": "digital_arrest_impersonation",
    "courier": "digital_arrest_impersonation", "parcel": "digital_arrest_impersonation",
    "fedex": "digital_arrest_impersonation", "customs": "digital_arrest_impersonation",
    "cbi": "digital_arrest_impersonation",
    "apk": "apk_utility_govt_lure", "electric": "apk_utility_govt_lure",
    "bill": "apk_utility_govt_lure", "utility": "apk_utility_govt_lure", "gas": "apk_utility_govt_lure",
    "sextortion": "sextortion_account_hijack", "blackmail": "sextortion_account_hijack",
    "nude": "sextortion_account_hijack", "hijack": "sextortion_account_hijack",
}
LEGIT_TAGS = {"ham", "legit", "normal", "0", "safe", "not_spam", "genuine", "false", "no"}
GENERIC_FRAUD = {"spam", "fraud", "scam", "1", "true", "phish", "smish", "smishing", "yes"}

def propose_label(text: str, source_tag: str | None):
    """Return (label, needs_review). Explicit subtype tags map directly; a GENERIC
    spam/fraud tag is mapped from the TEXT (never dumped into one class by a token
    collision), and falls to needs_review when the text gives no signal."""
    low = text.lower()
    tag = (source_tag or "").lower().strip()
    if tag:
        if tag in LEGIT_TAGS:
            return ("legit_promo" if PROMO_KW.search(text) else "legit_safe"), False
        for key, cls in SUBTYPE_MAP.items():               # specific subtype wins
            if key in tag:
                return cls, False
        if tag in GENERIC_FRAUD or "scam" in tag or "fraud" in tag or "spam" in tag:
            hits = [n for n, p in CLASS_KEYWORDS if re.search(p, low)]
            return (hits[0], False) if hits else ("bank_kyc_upi_otp", True)  # fraud, class unsure
    hits = [n for n, p in CLASS_KEYWORDS if re.search(p, low)]
    if hits:
        return hits[0], len(hits) > 1
    return ("legit_promo" if PROMO_KW.search(text) else "legit_safe"), True

def register_of(t: str) -> str:
    if DEVANAGARI.search(t):
        return "devanagari_hindi"
    if HINDI_ROMAN.search(t):
        return "romanized_hinglish"
    return "english_india"                      # regional_romanized: set by hand at audit

def norm(t: str) -> str:                         # structural key for dedup
    t = LIVE_URL.sub("<u>", t.lower()); t = re.sub(r"\d+", "#", t)
    return re.sub(r"\s+", " ", t).strip()

def load_rows(source: str, limit: int):
    from datasets import load_dataset
    ds = load_dataset(source, split="train", streaming=False)
    cols = ds.column_names
    N = min(60, len(ds))
    def avglen(c):
        strs = [len(ds[i][c]) for i in range(N) if isinstance(ds[i].get(c), str)]
        return sum(strs) / len(strs) if strs else -1.0
    score, txt = max((avglen(c), c) for c in cols)
    if score < 0:                                 # no usable text column
        return [], None, None
    tagcol = next((c for c in cols if c.lower() in
                   ("label", "category", "subtype", "type", "class", "target", "is_spam")), None)
    out = []
    for i, r in enumerate(ds):
        if i >= limit: break
        out.append((str(r.get(txt, "")).strip(), (str(r.get(tagcol)) if tagcol else None)))
    return out, txt, tagcol

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", nargs="+",
                    default=["CloveAI/india-spam-sms",
                             "Ridham115/indian-scam-sms-synthetic-audited",
                             "bolewara/hinglish-scam-text-dataset"])
    ap.add_argument("--limit", type=int, default=1500, help="max rows per source before dedup")
    ap.add_argument("--max-legit", type=int, default=300,
                    help="cap legit rows so the set isn't dominated by bank SMS (keeps all fraud)")
    ap.add_argument("--train", default="data/train.jsonl")
    ap.add_argument("--out", default="data/testset_candidates.jsonl")
    args = ap.parse_args()

    train_keys = set()
    if os.path.exists(args.train):
        for l in open(args.train):
            try: train_keys.add(norm(json.loads(l)["prompt"]))
            except Exception: pass
    print(f"train dedup keys: {len(train_keys)}")

    seen, cand = set(), []
    for src in args.sources:
        try:
            rows, txtcol, tagcol = load_rows(src, args.limit)
        except Exception as e:
            print(f"  ! {src}: {e}", file=sys.stderr); continue
        print(f"{src}: {len(rows)} rows (text='{txtcol}', tag='{tagcol}')")
        for text, tag in rows:
            if not text or len(text) < 8: continue
            msg = defang(text)
            k = norm(msg)
            if k in train_keys or k in seen: continue   # no leak / no dup
            seen.add(k)
            label, review = propose_label(msg, tag)
            cand.append({"prompt": msg, "label": label, "register": register_of(msg),
                         "source": src, "fraud": LABELS_ID[label] in FRAUD_IDS,
                         "needs_review": review})

    # cap legit so real bank SMS doesn't swamp the set (keep all fraud rows)
    import random
    legit = [c for c in cand if not c["fraud"]]
    fraud = [c for c in cand if c["fraud"]]
    random.shuffle(legit)
    cand = fraud + legit[:args.max_legit]
    random.shuffle(cand)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        for c in cand:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    from collections import Counter
    print(f"\nWrote {len(cand)} candidates -> {args.out}")
    print("by label:", dict(Counter(c["label"] for c in cand)))
    print("needs_review:", sum(c["needs_review"] for c in cand))
    print("\nNEXT: audit the candidates (fix labels, especially needs_review=true & all fraud rows),")
    print("set register=regional_romanized where it applies, then save the kept rows")
    print("(prompt/label/register only) as data/testset.jsonl for evaluate.py.")

LABELS_ID = {LABELS[i][0]: i for i in range(9)}

if __name__ == "__main__":
    main()
