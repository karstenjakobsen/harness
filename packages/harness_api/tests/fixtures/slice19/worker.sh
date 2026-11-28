#!/bin/sh
set -eu
test "$#" -eq 3
test "$1" = run
test "$2" = --attempt-id
test "$3" = "$HARNESS_WORKER_ATTEMPT_ID"
test "$(cat /runtime/sentinel)" = slice19-runtime
# A permission failure alone does not establish a read-only mount.
awk '$2 == "/runtime" && $4 ~ /(^|,)ro(,|$)/ { found=1 } END { exit !found }' /proc/mounts
if touch /runtime/forbidden-write 2>/dev/null; then
    echo 'Runtime mount unexpectedly accepted a write.' >&2
    exit 1
fi
printf '%s\n' "$3" >> /workspace/marker
printf '{"attempt_id":"%s","runtime_read_only":true}\n' "$3"
if test -f /workspace/hold; then
    exec sleep 300
fi
