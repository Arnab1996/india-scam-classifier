#!/usr/bin/env python3
"""
Dependency-free SVG charts for the cards (no matplotlib). Reads the real data and
the recorded baseline numbers, writes assets/*.svg. Re-run after data changes:
    python3 scripts/make_figures.py
"""
from __future__ import annotations
import json, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(ASSETS, exist_ok=True)

def load(p):
    return [json.loads(l) for l in open(os.path.join(ROOT, p)) if l.strip()]

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")

def hbar(path, title, rows, unit="", color="#2f6fed"):
    """rows: list of (label, value). Horizontal bars."""
    pad_l, pad_t, row_h, bar_max, right = 230, 48, 26, 360, 70
    w, h = pad_l + bar_max + right, pad_t + row_h * len(rows) + 16
    vmax = max(v for _, v in rows) or 1
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'font-family="Helvetica,Arial,sans-serif" font-size="13">',
           f'<rect width="{w}" height="{h}" fill="white"/>',
           f'<text x="16" y="28" font-size="16" font-weight="600">{esc(title)}</text>']
    for i, (lab, v) in enumerate(rows):
        y = pad_t + i * row_h
        bw = max(2, int(bar_max * v / vmax))
        out.append(f'<text x="{pad_l-8}" y="{y+16}" text-anchor="end">{esc(lab)}</text>')
        out.append(f'<rect x="{pad_l}" y="{y+3}" width="{bw}" height="{row_h-9}" '
                   f'fill="{color}" rx="3"/>')
        txt = f"{v:.3f}" if isinstance(v, float) else str(v)
        out.append(f'<text x="{pad_l+bw+6}" y="{y+16}" fill="#333">{txt}{unit}</text>')
    out.append("</svg>")
    open(os.path.join(ASSETS, path), "w").write("\n".join(out))
    print("wrote assets/" + path)

LABELS = ["legit_safe", "legit_promo", "bank_kyc_upi_otp", "investment_trading",
          "digital_arrest_impersonation", "job_task_scam", "apk_utility_govt_lure",
          "loan_lottery_advance_fee", "sextortion_account_hijack"]

def tlabel(r):
    m = re.search(r'"label"\s*:\s*"([a-z_]+)"', r.get("completion", ""))
    return m.group(1) if m else "??"

tr, te = load("data/train.jsonl"), load("data/testset.jsonl")
tc = collections.Counter(tlabel(r) for r in tr)
rc = collections.Counter(r.get("register", "?") for r in te)

hbar("train_classes.svg", f"Training set: {len(tr)} rows across 9 classes",
     [(l, tc[l]) for l in sorted(LABELS, key=lambda x: -tc[x])], color="#7c3aed")

reg_name = {"english_india": "English-India", "romanized_hinglish": "romanized Hinglish",
            "devanagari_hindi": "Devanagari Hindi", "regional_romanized": "romanized regional"}
hbar("benchmark_registers.svg", f"Benchmark: {len(te)} rows by register",
     [(reg_name.get(k, k), v) for k, v in rc.most_common()], color="#0ea5a3")

# Recorded baseline (qwen3.8-27b zero-shot, full 467-row benchmark)
hbar("baseline_f1.svg", "Baseline macro-F1 by register (27B zero-shot)",
     [("romanized Hinglish", 0.672), ("English-India", 0.647), ("Devanagari Hindi", 0.628)],
     color="#ef4444")
