#!/bin/sh
# Isolated development VM only. Preserve earlier evidence on rerun.
cd "$(dirname "$0")" || exit 2
[ "$(uname -s)" = QNX ] || { echo 'Not QNX'; exit 2; }
[ ! -e qnx-integration-v06 ] || { echo 'Preserve qnx-integration-v06 before rerun'; exit 2; }
for f in sentinel-integration-qnx sentinel-service sentinel-load-qnx scenarios.srt6; do [ -f "$f" ] || { echo "Missing $f"; exit 2; }; done
chmod +x sentinel-integration-qnx sentinel-service sentinel-load-qnx || exit 2
mkdir qnx-integration-v06 || exit 2
uname -a > qnx-integration-v06/qnx-uname.txt || exit 2
pidin info > qnx-integration-v06/qnx-pidin.txt 2>&1
cp sentinel-integration-qnx sentinel-service sentinel-load-qnx scenarios.srt6 qnx-integration-v06/ || exit 2
failed=0
for n in 0 4; do
 d="qnx-integration-v06/workers-$n"
 mkdir "$d" || exit 2
 ./sentinel-load-qnx "$n" 120 ./sentinel-integration-qnx regression "$d/integration-load.json" > "$d/integration.jsonl" 2> "$d/integration-stderr.txt"
 rc=$?
 printf '%s\n' "$rc" > "$d/integration-exit.txt"
 printf 'workers=%s integration exit: %s\n' "$n" "$rc"
 wc -l "$d/integration.jsonl"
 [ "$rc" -eq 0 ] || { failed=1; cat "$d/integration-stderr.txt" >&2; }
done
exit "$failed"
