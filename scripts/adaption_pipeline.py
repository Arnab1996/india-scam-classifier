#!/usr/bin/env python3
"""
Upload the Floodgate-generated JSONL to Adaption, train Llama-3.2-3B with
AutoScientist, and download the best LoRA checkpoint.

Run on YOUR machine (needs ADAPTION_API_KEY; this sandbox has no access):
    export ADAPTION_API_KEY="<your key>"
    python3 scripts/adaption_pipeline.py --data data/train.jsonl --max-iterations 2

Credit safety: nothing here calls datasets.invent (the paid generator) — we
uploaded our own rows. Training still costs credits; start with --max-iterations 1
to gauge spend, then raise.
"""
from __future__ import annotations
import argparse, os, sys

MODEL = "meta-llama/Llama-3.2-3B-Instruct"   # bigger pick, per decision. Alt: google/gemma-3-4b-it

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/train.jsonl")
    ap.add_argument("--model", default="Qwen/Qwen3.5-4B",
                    help="small default avoids auto-select grabbing a 120B; see --list-models. Pass '' to auto-select")
    ap.add_argument("--dataset-id", default=None, help="reuse an already-uploaded dataset id (skips upload)")
    ap.add_argument("--list-models", action="store_true", help="print current fine-tunable models and exit")
    ap.add_argument("--target-win-rate", type=float, default=0.9)
    ap.add_argument("--max-iterations", type=int, default=2)
    ap.add_argument("--out", default="best-checkpoint.tgz")
    args = ap.parse_args()

    from adaption import Adaption                 # pip install adaption
    client = Adaption()                           # reads ADAPTION_API_KEY

    if args.list_models:
        for m in client.autoscientist.list_models().models:
            print(m.id, "|", getattr(m, "api_model_size", ""), "|", getattr(m, "training_types", ""))
        return

    # 1. Reuse an uploaded dataset if given, else upload the raw prompt/completion JSONL.
    if args.dataset_id:
        dataset_id = args.dataset_id
        print("reusing dataset:", dataset_id)
    else:
        print(f"Uploading {args.data} ...")
        dataset = client.datasets.upload_file(
            args.data,
            processing_mode="raw",
            column_mapping={"prompt": "prompt", "completion": "completion"},
        )
        client.datasets.wait_for_completion(dataset.dataset_id)
        dataset_id = dataset.dataset_id
        print("dataset:", dataset_id)

    # 2. Train. AutoScientist co-optimizes data+recipe; it resolves batch size.
    kw = dict(dataset_id=dataset_id, training_method="instruction",
              target_win_rate=args.target_win_rate, max_iterations=args.max_iterations)
    if args.model:
        kw["model"] = args.model
    run = client.autoscientist.create(**kw)
    print("run:", run.id, run.status)
    run = client.autoscientist.wait_for_completion(run.id)
    if run.status != "succeeded":
        raise SystemExit(f"run ended: {run.status} {getattr(run,'error','')}")
    print("done. best_win_rate:", run.best_win_rate, "iters:", run.iterations_completed)

    # 3. Download the best LoRA checkpoint (adapter_model.safetensors + tokenizer).
    if not getattr(run, "download_available", False):
        raise SystemExit("no downloadable checkpoint")
    with client.autoscientist.with_streaming_response.download(run.id) as resp:
        resp.stream_to_file(args.out)
    print("wrote", args.out, "-> tar xf, then publish to HF + Kaggle with a model card")

if __name__ == "__main__":
    main()
