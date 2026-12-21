# TODO

## Training reliability and recovery — 2026-11-29

- [ ] Deploy external monitoring for DFM and Mimir, outside their training containers, with alerts for node disappearance, stalled optimizer steps, and exhausted recovery attempts. An internal watchdog cannot survive its own container being reset. Respect intentional pauses and evaluation windows when detecting stalls.
- [ ] Keep automatic, consistent scheduler database backups and recovery configuration on persistent storage outside the containers; verify that backups can be restored.
- [ ] Document and test the complete restart procedure after a node/container reset: restore scheduler state, dependencies and authentication; verify the latest complete native checkpoint; resume through the scheduler with optimizer, EMA, data position and LR schedule preserved; confirm increasing optimizer steps and working evaluation handoffs. Use dedicated hardware for CUDA recovery fault tests.
- [ ] Qualify faster sampler resume using saved row cursors instead of replaying all preceding batches. Verify equivalent batch order and training continuation, and measure restart-time savings before deployment.

Context: [November 29 recovery findings](wiki/pages/training-continuity.md#reset-and-stale-boundary-recovery--2026-11-29).
