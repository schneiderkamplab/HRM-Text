#!/usr/bin/env bash
# Restart the read-only Rich monitor after crashes or ordinary exits.
set -u
cd /work/dfm/HRM-Text || exit 1
export PATH="/home/ucloud/miniforge3/envs/hrm/bin:$PATH"
export TMPDIR=/var/tmp/hrm-weekend-watchdog/monitor-tmp
mkdir -p "$TMPDIR"
trap 'exit 0' INT TERM
plan_dir=${1:-logs/scheduler/dfm11_architecture_comparison_20261110}
while true; do
    /home/ucloud/miniforge3/envs/hrm/bin/python -m eval_scheduler monitor \
        --plan-dir "$plan_dir" --rich --interval 5
    monitor_status=$?
    printf '\nMonitor exited (%s); restarting in 5 seconds. Ctrl-C stops this wrapper.\n' "$monitor_status"
    sleep 5
done
