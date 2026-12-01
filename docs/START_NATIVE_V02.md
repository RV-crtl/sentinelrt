# Native QNX verification — v0.2

Keep your previous v0.1.1 folder and target data. Extract this package into a new folder, e.g. `%USERPROFILE%\Downloads\SentinelRT-v02` (the directory containing Makefile, scripts, configs and src).

## 1. Windows CMD
```
call "%USERPROFILE%\qnx800\qnxsdp-env.bat"
cd /d "%USERPROFILE%\Downloads\SentinelRT-v02"
scripts\build_windows.cmd
```
Expect exit code 0 and `build\sentinel-qnx-v02`. Send any compilation failure, without running old executables.

## 2. Existing VM
```
mkdir -p /tmp/sentinelrt-v02
```
Use the existing Momentics target (previously 192.168.9.128; confirm if it changed). In Target File System Navigator, transfer exactly five files into `/tmp/sentinelrt-v02/` (flat, no subdirectories):
- build/sentinel-qnx-v02
- scripts/run_target.sh
- configs/balanced.srt
- configs/fast.srt
- configs/strict.srt

## 3. Target shell
```
cd /tmp/sentinelrt-v02
ls -l
sh run_target.sh
```
Expected counts: balanced 840, fast 220, strict 220, all exit 0. Total 1,280. Counts alone are not evidence of contract compliance. Runner does not overwrite an existing qnx-run-v02; rename it to a distinct directory before a rerun. If a run fails, preserve all files and send them. Do not change deadlines to hide failures.

## 4. Retrieve native evidence
Copy the entire `/tmp/sentinelrt-v02/qnx-run-v02` directory using Momentics to the Windows v0.2 `evidence` directory. This must include the returned executable and all three .srt files, not just logs.

In a fresh Windows CMD:
```
cd /d "%USERPROFILE%\Downloads\SentinelRT-v02"
scripts\audit_windows.cmd
```
Expected independent audit: balanced 70/70, fast 30/30, strict 30/30. Budgets can fail on a VM; report measured failures instead of pretending a pass. `evidence\qnx-run-v02\qnx-report.html` is created for structurally valid traces even when timing fails.

Package the data (includes original native baseline and host tests, and new target binary):
```
powershell -NoProfile -Command "Compress-Archive -Path evidence -DestinationPath SentinelRT_v02_Native_Evidence.zip -Force"
```
Upload ZIP. If the build fails, send `evidence\qnx-build-v02.txt` and `evidence\qcc-variants-v02.txt`. If run/audit fails, send ZIP and console output. No need to change VMware settings.
