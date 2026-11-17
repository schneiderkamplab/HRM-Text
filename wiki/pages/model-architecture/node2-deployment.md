---
type: Runbook
title: Additional B200 experiment node deployment
status: draft
confidence: high
last_updated: 2026-11-17
---
# Additional B200 experiment node deployment

Implementation started on2026-11-17. Prepare all architectures; assign remaining
objective ablations first. Whole experiments and evaluations remain node-local.
No duplicate writable scheduler database or multi-node trainer is intended.

Source inventory and tracked recovery patch:
`logs/deployment/node2-20261117/`. The detailed inventory includes9933 entries;
most untracked files belong to incoming repository copies and generated caches.
Do not stage these wholesale. Tokenizer assets in data_io are external artifacts;
the dfm-evals submodule has a source modification requiring separate review.

Deployment branch: `deployment/node2-20261117`, isolated worktree
`/work/dfm/HRM-Text-node2-deployment`. No source commits or remote updates have
yet been qualified. User performs pushes after commit review.

Remote endpoint: `ucloud@ssh.cloud.sdu.dk:2426`, checkout
`/work/mimir/HRM-Text`. User-approved ED25519 fingerprint:
`SHA256:XbZvj6OCPyJRByMzQYuRazuqGYzQQvMGI3WVSPam2tw`.
Pinned host key is in the deployment receipt directory. CPU node has an hrm
Python environment; GPU validation awaits user allocation of8 B200 GPUs.

Remaining: complete source/submodule review and topic commits, artifact closure
and verified transfers, remote environment reproduction, exclusive experiment
ownership partition, GPU qualification and supervised launch. Preserve active
training and existing pause/resume requests throughout preparation.

## Source preparation completed for push — 2026-11-17

Supersedes the initial not-yet-committed status above. Review used an isolated
worktree; all deliverable commits are intended for **main**, including the
separate dfm-evals submodule main commit. Nothing is pushed automatically.

Reviewed topic groups cover shared training/sampled recursion/MixedLM, Sandwich
and Ouro, Embla and kernels, evaluation lifecycle/publication, experiment
operations, DFM16 audit tooling, historical data rebuilds and durable wiki/report
knowledge. The large generated decision-volume JSON stays external; its hash and
size are recorded in `config/deployment/external-artifacts.json`. Imported
repository mirrors, caches, generated predictions and credentials are not source.

Portable recipe snapshots live in `config/deployment/dfm11`; four full configs
were recovered from ignored diagnostics directories. `config/deployment/node2.json`
records the approved SSH identity and initial ablation ownership proposal with
launch disabled. `config/deployment/source-environment-20261117.json` records
package versions and the pinned FA4 source revision; it is an inventory, not a
claim of a qualified remote environment. Render recipes without launching:

```bash
python scripts/render_experiment_node.py --output /new/absolute/preparation-directory
```

The renderer rebases repository/environment paths and refuses an existing output
or an enabled launch profile. Actual resume checkpoint selection, scheduler
ownership migration, artifact closure/transfers and remote GPU qualification
remain post-push work. No current experiment was moved to the other node.

Verification:111 core architecture tests passed (one skip);282 scheduler and
suspension tests passed;23 Danish semantic tests passed in the eval environment;
634 changed-file tests passed (three skips), with15 external-asset failures in
the clean worktree. Re-running those15 against original workspace assets passed
13; the remaining two already fail there because the DFM12 frozen combine module
and Kaenguruen parquet are missing. These are recorded prerequisite limitations,
not silently skipped checks. Two deployment-renderer tests passed. All441 reviewed
Python source files parsed. Initial wiki validation retains the known oversized
scheduler-page error; extra clean-worktree warnings reference excluded artifacts.

Detailed receipts remain in `logs/deployment/node2-20261117/` on the source node.
The user's next action is push; transfers and execution remain disabled until
pushed revisions can be verified from the destination.

### Final main integration

Remote main had diverged with app/release commits; those were merged, preserving
both histories. The prepared history is now on local main, and the dfm-evals
change is on that submodule's main. A source-layout shim additionally supports
`eval_scheduler.model` and `python -m eval_scheduler` from a fresh repository
root without relying on editable installs; its subprocess regression passes.
Push dry-runs reached GitHub authentication but this shell has no credentials.
The user must push dfm-evals main first, then parent main. No force push is
required. Tokenizer assets remain intentionally untracked in data_io.

## Remote preparation after user push — 2026-11-17

Verified origin main598c5d1 and dfm-evals main ef46ff1; the CPU node pulled the
parent revision and updated submodules. Rendered all15 recipe snapshots with
launch disabled. Existing DFM11 tokens.npy is894383372988 bytes and its four
epoch0 indices each1884165816 bytes, matching source sizes. Historical receipt
`logs/dfm11_transfer/complete.json` records the prior rsync and shape validation.
Tokenizer and template SHA256 match source exactly. Metadata differs in local
paths, not training-length/vocabulary settings. Do not retransmit the corpus.

Full SHA256 verification is running independently on both nodes using
`scripts/hash_deployment_files.py`, one low-priority64MiB/s reader per node.
Receipts live under `logs/deployment/node2-20261117/dfm11-*-hashes/`. Completed
files are resumable only with unchanged stat signatures; interrupted files are
rehashable. This is full content verification, not a sampled fingerprint. The
full token file takes several hours. At least the first two index hashes matched
before the connection loss; do not claim full dataset equality yet.

Only26 required B continuation checkpoint/config files (22.52GB) were selected
for transfer: causal/target-only100K and causal/all-token LR-auto150K. A separate
375MB CUDA suspension runtime bundle contains the qualified NCCL shim/library,
CUDA runtime, Redis/SSL libraries and checkpoint executable, with SHA256 manifest.
Transfers use bounded rates and resumable partial files, without deletion mirroring.

Remote hrm has matching major PyTorch2.11/FA4/vLLM/Transformers versions but42
source package entries are missing from its inventory. Created an isolated
hrm-node2 venv inheriting the base packages read-only, plus torchrun wrapper.
Editable scheduler installation first failed on incomplete cached pathspec; a
no-cache/copy-mode retry was started. Package pins and logs are retained locally.
Environment completion and import validation remain pending.

SSH dropped during checkpoint transfer and a new connection to port2426 timed
out. Destination worker state is unknown; recheck hostname/boot identity, existing
hash/transfer processes and receipts before resuming. Do not start duplicate
workers merely because SSH timed out. No training ownership or launch changed.

## Reconnection and CPU memory limit — 2026-11-17

User supplied port2740, presenting the same approved ED25519 key. New allocation
`j-12465631-job-0`, boot ID `d97f42c2-280e-43e9-b167-7bed9a444cde`, has cgroup
memory.max2999996416 bytes (~2.79GiB); host-wide `free` is not the allocation
limit. Prior worker processes are gone. Three completed remote epoch0 index
hashes survive; the source token hash continues independently.

Prepare only one heavy operation at a time. Installed41 missing runtime package
pins into the isolated hrm-node2 overlay, with single download/install/build
concurrency and a2GiB virtual-memory ceiling. The unavailable nvidia-nsys-cli
2026.5.1.161 profiler is excluded explicitly; it is not a training dependency.
No model weights or checkpoint tensors were loaded on this CPU allocation.

A guarded torch/Transformers import timed out after180s in filesystem I/O wait,
with observed RSS~508MiB and no cgroup OOM events. The test process exited;
environment qualification remains pending, not passed. File cache accounts for
most observed cgroup usage and is distinct from process RSS. Do not launch
full-size tests until the GPU allocation has sufficient host memory.

`scripts/continue_node2_transfers.py` resumes only manifest-selected checkpoint
files, then the CUDA runtime bundle, verifies their hashes, and resumes the
remote DFM11 checksum worker. Remote work is serialized and uses small buffers;
transfers are capped32MiB/s. An exclusive source-side lock and remote live-worker
check prevent duplicate transfers/hash workers. Receipts/logs remain under
`logs/deployment/node2-20261117/`; failed stages remain explicit. No training
starts automatically after this transfer pipeline, and source queue ownership
has not changed. The node profile now records port2740 and the CPU memory limit.
