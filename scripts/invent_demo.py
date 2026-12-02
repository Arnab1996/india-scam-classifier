#!/usr/bin/env python3
"""
Small Adaption-native Invent run — exercises Adaptive Data + Expand (translate/
localize) so the submission scores criterion 4 ("use of the platform") and racks
up Adaption token usage for the weekly challenge. ALWAYS prices with estimate=True
first so we never blow the 1,250-credit budget by surprise.

    export ADAPTION_API_KEY="<your key>"
    python3 scripts/invent_demo.py --rows 800        # prints estimate, asks to confirm
"""
from __future__ import annotations
import argparse, os, sys

SCAM_PROMPT = (
    "A dataset for detecting India-context fraud SMS/WhatsApp/email in 2024-2026. "
    "Each row pairs a message (prompt) with a JSON completion giving its fraud class "
    "(one of: legit_safe, legit_promo, bank_kyc_upi_otp, investment_trading, "
    "digital_arrest_impersonation, job_task_scam, apk_utility_govt_lure, "
    "loan_lottery_advance_fee, sextortion_account_hijack), a 'fraud' boolean, "
    "manipulation-tactic tags, and a short reason. Include hard-negative legitimate "
    "bank/UPI/EMI alerts and brand promos. Keep every link/phone/UPI defanged and fake."
)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=800)
    ap.add_argument("--go", action="store_true", help="actually create (otherwise estimate only)")
    args = ap.parse_args()

    from adaption import Adaption
    client = Adaption()

    # translate/localize = the "Expand" pillar: spread a sample across Indian registers.
    kw = dict(
        dataset_prompt=SCAM_PROMPT,
        rows=args.rows,
        name="india-scam-invent-sample",
        translate=["hi", "te", "mr"],              # Hindi, Telugu, Marathi (code-mix signal)
        localize=[{"country": "IN", "language": "en"}],
    )

    est = client.datasets.invent(estimate=True, **kw)
    print("ESTIMATE:", est)                        # credits for THIS exact request
    if not args.go:
        print("\nDry run. Re-run with --go to actually generate (spends credits).")
        return

    ds = client.datasets.invent(**kw)
    print("inventing:", ds.id, ds.status)
    client.datasets.wait_for_completion(ds.id)
    print("done:", ds.id, "-> can be combined with the Floodgate dataset for training")

if __name__ == "__main__":
    main()
