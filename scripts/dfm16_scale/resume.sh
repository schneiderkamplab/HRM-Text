#!/bin/bash
set -eu
dest=data/dfm16/quality-revision/v13-scale-01
module=$1
shift
log="$dest/$module-$*.log"
for attempt in {1..20}; do
  if python -u -m "scripts.dfm16_scale.$module" "$@" >>"$log" 2>&1; then exit 0; fi
  tail -3 "$log"
  tail -3 "$log" | grep -q EndpointUnavailable || exit 1
  sleep 10
done
exit 1
