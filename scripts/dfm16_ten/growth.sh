#!/bin/bash
set -eu
export PATH="/home/ucloud/miniforge3/envs/hrm/bin:$PATH"
D=data/dfm16/quality-revision/ten-01/growth
mkdir -p "$D"
queue(){
 for i in {1..20};do
 python -u -m scripts.dfm16_ten.grow "$1" >>"$D/$1.log" 2>&1 && return 0
 tail -5 "$D/$1.log" | grep -q EndpointUnavailable || return 1
 sleep 10
 done
 return 1
}
queue write &
writer=$!
until test -s "$D/seeds.jsonl";do kill -0 "$writer";sleep 1;done
queue screen &
reader=$!
wait "$writer"
touch "$D/finish"
wait "$reader"
