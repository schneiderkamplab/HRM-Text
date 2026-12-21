#!/bin/bash
set -eu
export PATH="/home/ucloud/miniforge3/envs/hrm/bin:$PATH"
D=data/dfm16/quality-revision/ten-01
run_queue(){
 local log="$D/$1-$2.log"
 for i in {1..20};do
 python -u -m scripts.dfm16_ten.stories "$@" >>"$log" 2>&1 && return 0
 tail -5 "$log"|grep -q EndpointUnavailable || return 1
 sleep 10
 done
 return 1
}
[ -s "$D/seeds.jsonl" ] || python -m scripts.dfm16_ten.stories prepare
mkdir -p "$D/journal"
run_queue screen "$1" &
reader=$!
run_queue write "$@"
touch "$D/finish"
wait "$reader"
