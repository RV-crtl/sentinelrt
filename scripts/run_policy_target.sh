#!/bin/sh
# Reuse verified v0.4 load wrapper, bounded ordinary-priority synthetic tests.
cd "$(dirname "$0")" || exit 2
[ "$(uname -s)" = QNX ] || { echo 'Not QNX'; exit 2; }
[ ! -e qnx-policy-v05 ] || { echo 'Preserve qnx-policy-v05 before rerun'; exit 2; }
[ -f sentinel-policy-qnx ] && [ -f sentinel-load-qnx ] || { echo 'Missing executables'; exit 2; }
chmod +x sentinel-load-qnx sentinel-policy-qnx || exit 2
mkdir qnx-policy-v05 || exit 2
uname -a > qnx-policy-v05/qnx-uname.txt || exit 2
pidin info > qnx-policy-v05/qnx-pidin.txt 2>&1
cp sentinel-load-qnx sentinel-policy-qnx qnx-policy-v05/ || exit 2
failed=0
for n in 0 4; do
 d="qnx-policy-v05/workers-$n"
 mkdir "$d" || exit 2
 ./sentinel-load-qnx "$n" 120 ./sentinel-policy-qnx regression "$d/policy-load.json" > "$d/policy.jsonl" 2> "$d/policy-stderr.txt"
 rc=$?
 printf '%s\n' "$rc" > "$d/policy-exit.txt"
 printf 'workers=%s policy exit: %s\n' "$n" "$rc"
 wc -l "$d/policy.jsonl"
 [ "$rc" -eq 0 ] || { failed=1; cat "$d/policy-stderr.txt" >&2; }
done
exit "$failed"
