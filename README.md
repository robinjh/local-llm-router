![Local LLM Router](docs/cover.svg)

# Model Router: measured-trace policy replay

A software prototype that routes a request to a small, mid, or large local model. It uses only task type and observable prompt features, with an optional syntax-gated escalation. A correct-looking but wrong answer cannot be detected by the format guard. Inject an approved model callback with `dispatcher.dispatch`; transport/protocol failures are not replayed. No background service, API key, remote endpoint, or persistent config is created.

## Reproduce
- `python -B -m unittest -v` in this directory (7 tests).
- `python -B router.py --trace replay_trace.jsonl --out portable_replay.json` uses the bundled normalized trace of real 3080 measurements (no raw questions, outputs, private data, or weights).
- `python -B validate.py` checks exact portable replay equality and all held-out route records.
- `python -B router.py --route math --prompt "If 3 groups each have 2 items..."` returns a model tier and fallback flag from the frozen policy.
- Optional re-ingest `python -B router.py --root <local QuantLab directory>` reconstructs the normalized dataset using the original verified manifests and scorer. No source is downloaded.

100 licensed public GSM8K math requests (3B Q4, OmniCoder 9B Q6, Muse Glimmer T2+3L) and 48 synthetic code-choice requests (3B/9B) on one physical RTX 3080; 88 train / 60 held out by task+ID hash. Candidate policy grid, tolerance 2 train errors below best and warm-service optimization frozen before test evaluation. No ground truth in runtime decisions. 60 held-out: small 33, mid 59, largest available 58, syntax cascade 42, trained router 59. Warm total 50.97/224.62/204.01/83.97/222.77 seconds. At 10 model transitions, any additional cost above ~0.185 s/transition eliminates the learned policy's 1.85 s savings vs fixed 9B; load/switch costs are modeled sensitivity, not measured. This is prior measured-trace replay, not live switching performance; injected callback integration tested only with mocks. Accuracy relates to these datasets, not all queries. Gemini co-plan text recorded in project-level plan.


## Publication scope
Personal educational home-lab project, AI-assisted implementation and verification. Results are limited to the stated experiments, not production guarantees. Original implementation and approved synthetic fixtures/aggregate measurements are published; private data and third-party model weights, binaries and media are not. Dependencies and upstream sources retain their own licenses. No open-source license is granted for the original code by this portfolio publication.

**Verification:** [local checks and limits](VERIFICATION.md).
