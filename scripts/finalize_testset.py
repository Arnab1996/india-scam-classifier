#!/usr/bin/env python3
"""
Finalize the held-out test set: merge confident auto-labeled candidates with the
hand-authored rows, balance per class, dedup, write data/testset.jsonl.

Pure local file processing (no network). Safe to run repeatedly.
    python3 scripts/finalize_testset.py
"""
from __future__ import annotations
import argparse, json, os, re
from collections import Counter, defaultdict

def norm(t):
    t = re.sub(r"https?://\S+", "<u>", t.lower()); t = re.sub(r"\d+", "#", t)
    return re.sub(r"\s+", " ", t).strip()

def load(path):
    return [json.loads(l) for l in open(path)] if os.path.exists(path) else []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", default="data/testset_candidates.jsonl")
    ap.add_argument("--handauthored", default="data/testset_handauthored.jsonl")
    ap.add_argument("--out", default="data/testset.jsonl")
    ap.add_argument("--cap-fraud", type=int, default=60, help="max rows per fraud class")
    ap.add_argument("--cap-legit", type=int, default=100, help="max rows per legit class")
    args = ap.parse_args()

    LEGIT = {"legit_safe", "legit_promo"}
    # hand-authored first (highest trust), then confident auto candidates
    pool = [{"prompt": r["prompt"], "label": r["label"], "register": r.get("register", "english_india"),
             "src": "hand"} for r in load(args.handauthored)]
    for r in load(args.candidates):
        if not r.get("needs_review"):               # drop low-confidence auto rows
            pool.append({"prompt": r["prompt"], "label": r["label"],
                         "register": r.get("register", "english_india"), "src": "auto"})

    seen, by_cls = set(), defaultdict(list)
    for r in pool:
        k = norm(r["prompt"])
        if k in seen:
            continue
        seen.add(k)
        by_cls[r["label"]].append(r)

    rows = []
    for cls, items in by_cls.items():
        cap = args.cap_legit if cls in LEGIT else args.cap_fraud
        rows.extend(items[:cap])                    # hand-authored are first, so kept preferentially

    import random; random.seed(0); random.shuffle(rows)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        for r in rows:
            f.write(json.dumps({"prompt": r["prompt"], "label": r["label"],
                                "register": r["register"]}, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} rows -> {args.out}")
    for cls, c in Counter(r["label"] for r in rows).most_common():
        hand = sum(1 for r in rows if r["label"] == cls and r.get("src") == "hand")
        print(f"  {cls:28} {c}")
    missing = [c for c in
               ["legit_safe","legit_promo","bank_kyc_upi_otp","investment_trading",
                "digital_arrest_impersonation","job_task_scam","apk_utility_govt_lure",
                "loan_lottery_advance_fee","sextortion_account_hijack"]
               if c not in by_cls]
    if missing:
        print("MISSING classes:", missing)

if __name__ == "__main__":
    main()
