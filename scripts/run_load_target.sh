#!/bin/sh
# Run in the new /tmp/sentinelrt-v04 directory, using only local test processes.
cd "$(dirname "$0")" || exit 2
[ "$(uname -s)" = QNX ] || { echo 'Not QNX'; exit 2; }
[ ! -e qnx-load-v04 ] || { echo 'Preserve qnx-load-v04 before rerun'; exit 2; }
[ -f sentinel-load-qnx ] && [ -f sentinel-graph-qnx ] || { echo 'Missing executables'; exit 2; }
chmod +x sentinel-load-qnx sentinel-graph-qnx || exit 2
mkdir qnx-load-v04 || exit 2
uname -a > qnx-load-v04/qnx-uname.txt || exit 2
pidin info > qnx-load-v04/qnx-pidin.txt 2>&1
cp sentinel-load-qnx sentinel-graph-qnx qnx-load-v04/ || exit 2
failed=0
for n in 0 2 4; do
 d="qnx-load-v04/workers-$n"
 mkdir "$d" || exit 2
 for suite in regression boundary; do
  ./sentinel-load-qnx "$n" 120 ./sentinel-graph-qnx "$suite" "$d/$suite-load.json" > "$d/$suite.jsonl" 2> "$d/$suite-stderr.txt"
  rc=$?
  printf '%s\n' "$rc" > "$d/$suite-exit.txt"
  printf 'workers=%s %s exit: %s\n' "$n" "$suite" "$rc"
  wc -l "$d/$suite.jsonl"
  [ "$rc" -eq 0 ] || { failed=1; cat "$d/$suite-stderr.txt" >&2; }
 done
done
exit "$failed"
