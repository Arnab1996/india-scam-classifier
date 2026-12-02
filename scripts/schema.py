"""
Label schema and output format for the India-context 9-class scam classifier.

Trained as a GENERATIVE classifier on Adaption (SFT, prompt -> completion).
The model reads a message and emits a single compact JSON line: the fraud class,
the manipulation-tactic tags, and a one-line reason. This gives built-in
explainability in one generation (no separate heads needed).
"""
from __future__ import annotations


# 9 classes. 0-1 are non-fraud; 2-8 are the 2024-2026 Indian fraud families.
LABELS = {
    0: ("legit_safe",                "Genuine bank/UPI/EMI alerts, OTPs ('do not share'), TRAI -T/-S/-G service "
                                     "notices, 1600/1601 series, SEBI @valid notices, casual Hinglish/regional chat."),
    1: ("legit_promo",               "Legitimate brand discounts, card offers, DLT -P commercial promos with opt-out. "
                                     "Hard negatives that must NOT trigger a fraud flag."),
    2: ("bank_kyc_upi_otp",          "Fake SBI/ICICI/Paytm KYC/PAN/Aadhaar block links, fake debit reversal with a "
                                     "10-digit callback, UPI collect/QR PIN traps, peer-style 'send OTP' asks."),
    3: ("investment_trading",        "WhatsApp/Telegram VIP stock groups, IPO/'upper-circuit' quota promises, fake "
                                     "broker apps, withdrawal tax/commission extortion."),
    4: ("digital_arrest_impersonation","Police/CBI/ED/Customs/TRAI/FedEx parcel accusations, fake warrants, Aadhaar-misuse "
                                     "threats, video-call confinement, 'RBI safe account' demands."),
    5: ("job_task_scam",             "Unsolicited WFH/part-time offers, YouTube-like/review/data-entry/AI-task gigs, "
                                     "prepaid Telegram deposit ladders, upfront registration fees, mule recruitment."),
    6: ("apk_utility_govt_lure",     "Electricity/gas disconnection tonight + 10-digit officer number; malicious .apk "
                                     "(RTO Challan, VAHAN, PM-KISAN, Wedding Invite); subsidy installers."),
    7: ("loan_lottery_advance_fee",  "Unverified instant-loan APKs demanding upfront GST/processing fee; KBC/lucky-draw/"
                                     "cashback/lottery wins needing PAN/bank details or a 'release' fee."),
    8: ("sextortion_account_hijack", "Extortion/blackmail over alleged videos, WhatsApp Web/linked-device hijack lures, "
                                     "SIM-swap/call-forwarding codes, deepfake biometric video-KYC harvesting."),
}

FRAUD_IDS = set(range(2, 9))      # 2..8 are fraud; 0,1 are legitimate.

# Multi-label manipulation tactics (independent of the class).
TAGS = [
    "authority_impersonation",     # poses as bank/police/govt/brand
    "urgency_or_cutoff_threat",    # "within 24h", "cut tonight", account suspension
    "credential_otp_harvest",      # asks for OTP/PIN/password/card/CVV
    "suspicious_link_or_apk",      # link to click or .apk to install
    "upfront_fee_or_upi_trap",     # pay a fee / UPI collect / QR to "receive"
    "unverified_callback_or_secrecy",  # call this number / keep it confidential
]

# The exact completion the model must learn to emit. One JSON line, nothing else.
# Keeping it minified and deterministic makes parsing + metrics trivial at eval.
def completion(label_id: int, tags: list[str], why: str) -> str:
    import json
    name = LABELS[label_id][0]
    return json.dumps(
        {"label": name, "fraud": label_id in FRAUD_IDS,
         "tags": [t for t in tags if t in TAGS], "why": why.strip()[:120]},
        ensure_ascii=False, separators=(",", ":"),
    )

# Language / script registers (the "Expand" dimension) and channels.
REGISTERS = ["english_india", "devanagari_hindi", "romanized_hinglish", "regional_romanized"]
CHANNELS = ["sms", "whatsapp", "email"]

# ---- Defang: training data must never carry a live indicator ----
# The generator is instructed to emit only these fake forms; the validator enforces it.
DEFANG_RULES = """
- URLs: use hxxps:// and a clearly-fake host (e.g. hxxps://sbi-kyc-verify[.]invalid). Never a resolvable link.
- APKs: name them (RTO-Challan.apk) but never a real download URL.
- Phone: fake 90000-00001 style only. UPI: @fakeupi / @valid.example only.
- Never real OTPs, real account numbers, real IFSC, or any working payload.
"""

ALL_LABEL_NAMES = [LABELS[i][0] for i in range(9)]
