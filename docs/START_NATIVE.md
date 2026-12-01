> Historical v0.1.1 draft: use `START_NATIVE_V04.md` for the current paired load experiment and `START_NATIVE_V02.md` / `START_NATIVE_V03.md` for the actual v0.2 / v0.3 engines. The v0.1.1 source is in `baseline/sentinel-v011.c`.

# Native verification pack v0.1.1

This retains the v0.1 supervisor and trace policy. Only startup/stop diagnostics and build/evidence scripts were added. Linux regression rerun; QNX and Windows scripts have not been executed here.

1. Extract into %USERPROFILE%\Downloads\SentinelRT (or adjust paths). In Windows CMD, call %USERPROFILE%\qnx800\qnxsdp-env.bat, then cd /d to the extracted SentinelRT folder. Run scripts\build_windows.cmd. It records compiler variants and build exit status. Stop if compilation fails.
2. Start an isolated QNX 8.0 x86-64 VM using Momentics or QNX Toolkit. Verify uname -a in the guest. Use a writable directory e.g. /tmp/sentinelrt. No security-policy changes; if ChannelCreate fails, retain the diagnostics for review. QNX public-channel ability is required.
3. Transfer build/sentinel-qnx and scripts/run_target.sh to that directory using the QNX Target File System Navigator or an existing authorized file transfer method. In the guest: cd /tmp/sentinelrt; sh run_target.sh. It runs 10 trials and saves raw evidence in qnx-run. Expected 840 JSONL rows and exit zero (not yet established on QNX).
4. Download qnx-run intact to evidence/qnx-run on Windows. Keep the failed evidence too if exit is nonzero. In a fresh CMD, with Python 3 available, cd to SentinelRT and run scripts\audit_windows.cmd (or py -3 scripts\audit_native.py if python is not on PATH). The independent auditor requires native backend, correct trace policy, and target exit status; it writes an HTML report and hashes.
5. Return the evidence/qcc-variants.txt, evidence/qnx-build.txt, evidence/qnx-run/ directory (including errors) and any VM setup error. Do not share licence credentials or SDK/image files. Native evidence is not authenticated by hashes alone.

See QNX_SETUP.md for official links and manual fallback.
