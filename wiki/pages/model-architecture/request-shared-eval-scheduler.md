---
type: Knowledge Collection
collection_type: Runbook
title: SQLite and Request-Shared Evaluation Scheduler
description: Opt-in durable job state, CPU-bounded clients, and demand-driven shared inference without changing live TSV campaigns.
tags: [evaluation, scheduler, sqlite, vllm, performance]
status: draft
last_updated: 2026-12-14
confidence: high
---

# SQLite and Request-Shared Evaluation Scheduler

[Browse all sections](request-shared-eval-scheduler/index.md)

[Scheduler rollout and recovery history](request-shared-eval-scheduler/rollout.md)

## Scope and Rollout

[Read this section](request-shared-eval-scheduler/rollout.md#scope-and-rollout)

### 2026-10-19: Bound startup client imbalance

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-19-bound-startup-client-imbalance)

### 2026-10-13: Comparable epoch-10 backfill before 3600K

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-13-comparable-epoch-10-backfill-before-3600k)

### 2026-10-12: Client environment-lock starvation

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-12-client-environment-lock-starvation)

### 2026-10-11: Full-campaign elapsed-time comparison

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-11-full-campaign-elapsed-time-comparison)

### 2026-10-11: Maintenance recovery at 3438K

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-11-maintenance-recovery-at-3438k)

### 2026-10-10: Broker code removed

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-10-broker-code-removed)

### 2026-10-10: Resume training despite exhausted evaluation failures

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-10-resume-training-despite-exhausted-evaluation-failures)

### 2026-10-10: Admission starvation and 3400K tail recovery

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-10-admission-starvation-and-3400k-tail-recovery)

### 2026-10-10: Judge-first future checkpoints

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-10-judge-first-future-checkpoints)

### 2026-10-10: Reboot recovery during the 3400K evaluation

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-10-reboot-recovery-during-the-3400k-evaluation)

### 2026-10-10: Legacy-style read-only monitor

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-10-legacy-style-read-only-monitor)

### 2026-10-10: CPU publication split and 64-client follow-up

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-10-cpu-publication-split-and-64-client-follow-up)

### 2026-10-10: direct-server replacement (current implementation)

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-10-direct-server-replacement-current-implementation)

### 2026-10-10: authorized comparison and production migration

[Read this section](request-shared-eval-scheduler/rollout.md#2026-10-10-authorized-comparison-and-production-migration)

### Mixed-latency CPU campaign

[Read this section](request-shared-eval-scheduler/rollout.md#mixed-latency-cpu-campaign)

[Scheduler commands and deployment checks](request-shared-eval-scheduler/operations.md)

## Ownership and Capacity

[Read this section](request-shared-eval-scheduler/operations.md#ownership-and-capacity)

## Commands

[Read this section](request-shared-eval-scheduler/operations.md#commands)

## Deployment Boundaries

[Read this section](request-shared-eval-scheduler/operations.md#deployment-boundaries)

## Isolated State Simulation

[Read this section](request-shared-eval-scheduler/operations.md#isolated-state-simulation)

## Isolated HTTP Simulation

[Read this section](request-shared-eval-scheduler/operations.md#isolated-http-simulation)

## Simplicity Refactor

[Read this section](request-shared-eval-scheduler/operations.md#simplicity-refactor)

## Production Hardening and Evidence

[Read this section](request-shared-eval-scheduler/operations.md#production-hardening-and-evidence)

## Remaining Cutover Checks

[Read this section](request-shared-eval-scheduler/operations.md#remaining-cutover-checks)

### 2026-10-10 validation and training pause

[Read this section](request-shared-eval-scheduler/operations.md#2026-10-10-validation-and-training-pause)

### 100-row multilingual comparison (2026-10-10)

[Read this section](request-shared-eval-scheduler/operations.md#100-row-multilingual-comparison-2026-10-10)
