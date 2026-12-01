#!/bin/sh
cd "$(dirname "$0")" || exit 2
[ "$(uname -s)" = QNX ] || { echo 'Not QNX'; exit 2; }
[ ! -e qnx-run-v03 ] || { echo 'Preserve existing qnx-run-v03 before rerun'; exit 2; }
[ -f sentinel-graph-qnx ] || exit 2
mkdir qnx-run-v03 || exit 2
uname -a > qnx-run-v03/qnx-uname.txt || exit 2
pidin info > qnx-run-v03/qnx-pidin.txt 2>&1
chmod +x sentinel-graph-qnx || exit 2
cp sentinel-graph-qnx qnx-run-v03/ || exit 2
failed=0
for suite in regression boundary; do
 ./sentinel-graph-qnx --"$suite" > "qnx-run-v03/$suite.jsonl" 2> "qnx-run-v03/$suite-stderr.txt"
 rc=$?
 printf '%s\n' "$rc" > "qnx-run-v03/$suite-exit.txt"
 printf '%s exit: %s\n' "$suite" "$rc"
 wc -l "qnx-run-v03/$suite.jsonl"
 [ "$rc" -eq 0 ] || { cat "qnx-run-v03/$suite-stderr.txt" >&2; failed=1; }
done
exit "$failed"
