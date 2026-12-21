# Mimir / veRL preparation

This is CPU-verified preparation, not an end-to-end RL trainer or a launch script.
The controlling plan is `wiki/pages/mimir-v1.8-post-training-plan.md`; the detailed
integration status is `wiki/pages/mimir-verl-preparation.md`.

- `rewards.py`: veRL custom-reward signature; reviewed exact-text/full-JSON-object
  content gates, independent constraint metrics, whole-output parsing.
- `data.py`: explicit EN/DA review/provenance, evaluation exclusion, duplicate and
  cross-split group checks. Semantic deduplication still needs external review.
- `prefixlm.py`: explicit prompt lengths -> padded PrefixLM token types. The V1
  engine/TransferQueue plumbing is not implemented by this helper.
- `weights.py`: lossless HF split <-> our custom vLLM packed weights. It is not yet
  connected to veRL's distributed live-weight-update transport.

Preparation (CPU only, using our existing HF fork; no environment mutation):

```bash
OMP_NUM_THREADS=2 logs/repairs/dfm-helpful-mini-20261127/serving-python \
  scripts/prepare_mimir_verl.py
OMP_NUM_THREADS=1 logs/repairs/dfm-helpful-mini-20261127/serving-python \
  -m pytest -q tests/post_training/test_mimir_verl.py
/home/ucloud/miniforge3/envs/hrm/bin/python scripts/validate_mimir_verl_preparation.py
```

The baseline conversion deliberately refuses to overwrite an existing output;
use `--output` with a fresh artifact directory for a new copy. The default packet
is `logs/analysis/mimir-verl-preparation-20261127`. `--require-launch-ready` on the
validator exits 2 while any recorded qualification gate is missing. Its manifest
is a preparation ledger, not sufficient evidence by itself to authorize training.

The candidate GRPO overrides in `config/post_training/mimir_verl_grpo.yaml`
compose against pinned veRL V1 but leave the SFT parent and reviewed train/dev
files missing. `mimir_verl_qualification.json` specifies the dedicated GPU tests.
Do not launch `verl.trainer.main_ppo` on a production node outside the scheduler.
No GPU job, SFT/RL run, external judge request or dataset generation was started.

Use our custom vLLM for rollout. Initial settings disable prefix caching,
chunked prefill, speculative decoding and multi-turn trajectories; preserve the
entire prompt's bidirectional mask and 4096-token total context. Retain llama.cpp
only for an optional, separately labelled frozen GGUF regression pass.
