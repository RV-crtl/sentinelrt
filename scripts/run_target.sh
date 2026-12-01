#!/bin/sh
# Transfer the executable, this script and all three .srt files to a NEW target folder.
cd "$(dirname "$0")" || exit 2
[ "$(uname -s)" = QNX ] || { echo 'Not a QNX target'; exit 2; }
[ ! -e qnx-run-v02 ] || { echo 'qnx-run-v02 exists; preserve it before rerun'; exit 2; }
for f in sentinel-qnx-v02 balanced.srt fast.srt strict.srt; do
  [ -f "$f" ] || { echo "Missing $f"; exit 2; }
done
mkdir qnx-run-v02 || exit 2
uname -a > qnx-run-v02/qnx-uname.txt || exit 2
pidin info > qnx-run-v02/qnx-pidin.txt 2>&1
chmod +x sentinel-qnx-v02 || exit 2
cp sentinel-qnx-v02 qnx-run-v02/ || exit 2
failed=0
for profile in balanced fast strict; do
 cp "$profile.srt" qnx-run-v02/ || exit 2
 ./sentinel-qnx-v02 --contract "$profile.srt" > "qnx-run-v02/$profile.jsonl" 2> "qnx-run-v02/$profile-stderr.txt"
 rc=$?
 printf '%s\n' "$rc" > "qnx-run-v02/$profile-exit.txt"
 printf '%s exit: %s\n' "$profile" "$rc"
 wc -l "qnx-run-v02/$profile.jsonl"
 [ "$rc" -eq 0 ] || { cat "qnx-run-v02/$profile-stderr.txt" >&2; failed=1; }
done
exit "$failed"
