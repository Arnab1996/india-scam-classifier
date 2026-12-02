#!/usr/bin/env python3
"""
Evaluate BASE (zero-shot) vs TUNED (AutoScientist) on the human-authored held-out
test set, and print the numbers the judges want: 9-class macro-F1, per-register F1,
and binary-fraud false-positive rate (the <=1% gate).

Test file: data/testset.jsonl with rows {"prompt","label","register"} (label = one
of the 9 class names). Authoring guidance: data/testset_authoring.md.

    export ADAPTION_API_KEY="<key>"
    python3 scripts/evaluate.py --test data/testset.jsonl \
        --base meta-llama/Llama-3.2-3B-Instruct --tuned <tuned-model-id>

Get <tuned-model-id> from the finished run (client.autoscientist.list_models()).
"""
from __future__ import annotations
import argparse, json, re, sys
from collections import defaultdict
from schema import ALL_LABEL_NAMES, FRAUD_IDS, LABELS

NAME_TO_ID = {LABELS[i][0]: i for i in range(9)}
INSTRUCT = ("Classify this Indian message. Reply with ONE JSON line only: "
            '{"label": <one of ' + ", ".join(ALL_LABEL_NAMES) + ">}.")

def parse_label(text: str) -> str | None:
    m = re.search(r'"label"\s*:\s*"([a-z_]+)"', text or "")
    if m and m.group(1) in NAME_TO_ID:
        return m.group(1)
    for n in ALL_LABEL_NAMES:                       # fallback: bare mention
        if n in (text or ""):
            return n
    return None

def classify(client, model, message):
    r = client.responses.create(model=model, instructions=INSTRUCT, input=message)
    return parse_label(getattr(r, "output_text", "") or "")

def macro_f1(pairs):                                 # pairs: (gold, pred) names
    f1s = []
    for cls in ALL_LABEL_NAMES:
        tp = sum(1 for g, p in pairs if g == cls and p == cls)
        fp = sum(1 for g, p in pairs if g != cls and p == cls)
        fn = sum(1 for g, p in pairs if g == cls and p != cls)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    return sum(f1s) / len(f1s)

def fraud_fpr(pairs):                                # false positives among true-legit
    legit = [(g, p) for g, p in pairs if NAME_TO_ID[g] not in FRAUD_IDS]
    fp = sum(1 for g, p in legit if p and NAME_TO_ID.get(p) in FRAUD_IDS)
    return fp / len(legit) if legit else 0.0

def score(name, client, model, rows):
    pairs, by_reg = [], defaultdict(list)
    for r in rows:
        pred = classify(client, model, r["prompt"]) or "legit_safe"
        pairs.append((r["label"], pred))
        by_reg[r.get("register", "all")].append((r["label"], pred))
    print(f"\n== {name} ({model}) ==")
    print(f"  9-class macro-F1 : {macro_f1(pairs):.3f}")
    print(f"  binary fraud FPR : {fraud_fpr(pairs):.3%}   (target <=1%)")
    for reg, pr in sorted(by_reg.items()):
        print(f"  F1[{reg:20}]: {macro_f1(pr):.3f}  (n={len(pr)})")
    return macro_f1(pairs), fraud_fpr(pairs)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", default="data/testset.jsonl")
    ap.add_argument("--base", required=True, help="hosted model id for zero-shot baseline, e.g. qwen3.8-27b")
    ap.add_argument("--tuned", default=None, help="trained model id or stack:<slug>; omit with --base-only")
    ap.add_argument("--base-only", action="store_true", help="only score the hosted baseline (fine-tune not servable)")
    ap.add_argument("--limit", type=int, default=0, help="only eval first N rows (smoke test); 0 = all")
    args = ap.parse_args()
    import random
    rows = [json.loads(l) for l in open(args.test) if l.strip()]
    if args.limit:
        random.seed(0); random.shuffle(rows); rows = rows[:args.limit]
    tuned = args.tuned                               # pass verbatim (direct model id or stack:slug)
    print(f"{len(rows)} held-out rows | base={args.base} | tuned={tuned}")
    from adaption import Adaption
    client = Adaption()
    b_f1, b_fpr = score("BASE zero-shot", client, args.base, rows)
    if args.base_only or not tuned:
        print(f"\nBASELINE only: macro-F1 {b_f1:.3f}, fraud-FPR {b_fpr:.3%} (fine-tune not servable on this platform)")
        return
    t_f1, t_fpr = score("TUNED", client, tuned, rows)
    print(f"\nLIFT: macro-F1 {b_f1:.3f} -> {t_f1:.3f} ({t_f1-b_f1:+.3f}); "
          f"FPR {b_fpr:.3%} -> {t_fpr:.3%}")

if __name__ == "__main__":
    main()
