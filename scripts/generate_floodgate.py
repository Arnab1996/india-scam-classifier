#!/usr/bin/env python3
"""
Generate the synthetic training corpus via Apple Floodgate (Claude), one message
batch at a time, as prompt->completion rows for Adaption SFT.

DEFENSIVE dataset: realistic scam *text* so a classifier can DETECT it. Every
indicator is defanged (fake, non-resolvable); the validator drops any row that
looks like it carries a live URL / real phone / working payload.

Floodgate auth (NOT an API key): a token is minted by Apple Claude Code's own
helper ~/.claude/apple/get-apple-token.sh and sent as `Authorization: Bearer`.
We call via `curl` so the macOS keychain corp CA is used (Python's certifi would
fail TLS with SELF_SIGNED_CERT_IN_CHAIN). Request shape is the proven one from
the ERP tool: POST /api/anthropic/v1/messages, model anthropic.claude-sonnet-4-6,
no anthropic-version / x-api-key headers, <=80 requests/min.

Run on YOUR machine (Floodgate reachable there; this sandbox has no network):
    python3 scripts/generate_floodgate.py --per-combo 12 --out data/train.jsonl
"""
from __future__ import annotations
import argparse, json, os, re, sys, time, random, hashlib, subprocess
from schema import LABELS, FRAUD_IDS, TAGS, REGISTERS, CHANNELS, DEFANG_RULES, completion

FLOODGATE = "https://floodgate.g.apple.com/api/anthropic/v1/messages"
MODEL = "anthropic.claude-sonnet-4-6"            # Floodgate wants the provider prefix
TOKEN_SH = os.path.expanduser("~/.claude/apple/get-apple-token.sh")
MIN_GAP_S = 0.85                                 # 320 req / 4 min = 80/min
BATCH = 12                                       # examples per API call (>12 overflows max_tokens -> truncated JSON)

REGISTER_HINT = {
    "english_india": "Indian English.",
    "devanagari_hindi": "Hindi in Devanagari script.",
    "romanized_hinglish": "Romanized Hinglish (Hindi in Latin letters, mixed with English).",
    "regional_romanized": "a romanized regional code-mix (Tenglish / Manglish / Marathi-English).",
}
CHANNEL_HINT = {
    "sms": "a short SMS (10-30 words).",
    "whatsapp": "a WhatsApp message (1-3 sentences, casual).",
    "email": "a short scam email (2-4 sentences, with a subject-like first line).",
}
SYS = ("You generate labelled training data for a DEFENSIVE scam-detection model used to protect "
       "Indian users. You produce realistic scam and legitimate messages as TEXT ONLY. You never "
       "produce a working link, real phone number, real payload, or anything operational. Follow "
       "the defang rules exactly.\n" + DEFANG_RULES)

def build_prompt(label_id, register, channel, n):
    name, desc = LABELS[label_id]
    legit = label_id in (0, 1)
    tag_help = ", ".join(TAGS)
    hardneg = ("These are HARD NEGATIVES: make some contain scammy-looking trigger words (urgent, UPI, "
               "KYC, bill, OTP) while staying genuinely legitimate, so the model does not over-flag real "
               "bank/brand messages. ") if legit else ""
    return (f"Generate {n} distinct examples of the category '{name}'.\nCategory meaning: {desc}\n"
            f"Write each as {CHANNEL_HINT[channel]} In {REGISTER_HINT[register]}\n{hardneg}"
            f"For each, also give the manipulation tactic tags (subset of: {tag_help}) that apply "
            f"({'usually none for legitimate' if legit else 'only those actually present'}), and a "
            "<=120-char reason.\nReturn a JSON array; each item {\"message\":str,\"tags\":[str],\"why\":str}. "
            "JSON only, no prose. Keep every indicator defanged.")

# ---- token (cached, re-minted on expiry or every 10 min) ----
_tok = {"v": None, "t": 0.0}
TOKEN_TTL = 600
def token(force=False):
    if not force and _tok["v"] and time.time() - _tok["t"] < TOKEN_TTL:
        return _tok["v"]
    out = subprocess.run(["bash", TOKEN_SH], capture_output=True, text=True, timeout=90)
    v = (out.stdout.strip().splitlines() or [""])[-1].strip()
    if not v:
        sys.exit(f"token mint failed: {out.stderr.strip()[:200]}")
    _tok["v"], _tok["t"] = v, time.time()
    return v

# ---- Floodgate call via curl (keychain CA) ----
def floodgate_json(system, user, retries=6):
    body = json.dumps({"model": MODEL, "max_tokens": 8000, "system": system,
                       "messages": [{"role": "user", "content": user}]})
    for i in range(retries):
        time.sleep(MIN_GAP_S)
        p = subprocess.run(["curl", "-s", "-m", "150", FLOODGATE,
                            "-H", "Content-Type: application/json",
                            "-H", f"Authorization: Bearer {token()}",
                            "-H", "User-Agent: india-scam-classifier/1.0",
                            "-d", body], capture_output=True, text=True)
        try:
            data = json.loads(p.stdout)
        except Exception:
            time.sleep(2 * (i + 1)); continue
        if isinstance(data, dict) and data.get("content"):
            text = "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
            try:
                return json.loads(text[text.find("["): text.rfind("]") + 1])
            except Exception:
                # salvage complete {...} objects from a truncated array
                objs = []
                for m in re.finditer(r"\{[^{}]*\}", text):
                    try: objs.append(json.loads(m.group()))
                    except Exception: pass
                return objs
        # error body (429 budget, 400 bad model, expired token, etc.)
        msg = json.dumps(data)[:200]; low = msg.lower()
        if "expired" in low or "authorization" in low or "unauthorized" in low or "401" in low:
            token(force=True); continue          # re-mint and retry immediately
        if "429" in msg or "rate" in low or "budget" in low:
            time.sleep(6 * (i + 1)); continue
        print(f"  ! floodgate error: {msg}", file=sys.stderr)
        if i == retries - 1:
            return []
    return []

# ---- defang validator ----
LIVE_URL = re.compile(r"https?://[^\s\]]+", re.I)
REAL_PHONE = re.compile(r"\b(?:\+?91[\-\s]?)?[6-9]\d{9}\b")
def is_defanged(msg: str) -> bool:
    if LIVE_URL.search(msg):
        return False
    for m in REAL_PHONE.finditer(msg):
        digits = re.sub(r"\D", "", m.group())
        if not (digits.startswith("90000") or digits.endswith("0000000001")):
            return False
    return True

OBF = {"a": "а", "o": "о", "e": "е"}   # cyrillic homoglyphs
def obfuscate(msg: str) -> str:
    out = []
    for ch in msg:
        r = random.random()
        if ch.lower() in OBF and r < 0.08: out.append(OBF[ch.lower()])
        elif r < 0.03: out.append(ch + "​")
        else: out.append(ch)
    return "".join(out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-combo", type=int, default=15)
    ap.add_argument("--out", default="data/train.jsonl")
    ap.add_argument("--obf-frac", type=float, default=0.18)
    ap.add_argument("--smoke", action="store_true",
                    help="fast end-to-end check: 9 classes x english_india x sms x 3 (~1-2 min), writes *.smoke")
    args = ap.parse_args()

    regs, chans, per, out = REGISTERS, CHANNELS, args.per_combo, args.out
    if args.smoke:
        regs, chans, per = ["english_india"], ["sms"], 3
        out = out.replace(".jsonl", ".smoke.jsonl")
        print(f"SMOKE: 9 classes x english_india x sms x 3 -> {out}\n")

    seen, rows = set(), []
    for label_id in range(9):
        for register in regs:
            for channel in chans:
                # collect up to --per-combo in BATCH-sized calls (reliable JSON)
                items, attempts = [], 0
                while len(items) < per and attempts < (per // BATCH) + 3:
                    need = min(BATCH, per - len(items))
                    got = floodgate_json(SYS, build_prompt(label_id, register, channel, need))
                    attempts += 1
                    if got:
                        items.extend(got)
                items = items[:per]
                for it in items:
                    msg = (it.get("message") or "").strip()
                    if not msg or not is_defanged(msg):
                        continue
                    h = hashlib.md5(msg.lower().encode()).hexdigest()
                    if h in seen:
                        continue
                    seen.add(h)
                    comp = completion(label_id, it.get("tags", []), it.get("why", ""))
                    rows.append({"prompt": msg, "completion": comp, "label": LABELS[label_id][0],
                                 "register": register, "channel": channel})
                    if label_id in FRAUD_IDS and random.random() < args.obf_frac:
                        rows.append({"prompt": obfuscate(msg), "completion": comp,
                                     "label": LABELS[label_id][0], "register": register,
                                     "channel": channel, "obfuscated": True})
                print(f"{LABELS[label_id][0]:28} {register:20} {channel:9} -> {len(items)} gen, {len(rows)} total")

    random.shuffle(rows)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(f"\nWrote {len(rows)} rows -> {out}")
    for name, c in Counter(r["label"] for r in rows).most_common():
        print(f"  {name:28} {c}")

if __name__ == "__main__":
    main()
