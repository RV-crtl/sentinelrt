# SentinelRT v0.3 — native two-service graph experiments

## Build on Windows (CMD)
Extract into Downloads/SentinelRT-v03. Keep v0.2 separately.

```
call "%USERPROFILE%\qnx800\qnxsdp-env.bat"
cd /d "%USERPROFILE%\Downloads\SentinelRT-v03"
scripts\build_graph_windows.cmd
```

The expected executable is `build\sentinel-graph-qnx`. The author has verified this source on QNX 8.0 x86-64; repeat on your own target. Stop on errors.

## Transfer and execute
Keep the existing QNX VM and Momentics direct target connection. In QNX shell:

```
mkdir -p /tmp/sentinelrt-v03
```

Transfer `build/sentinel-graph-qnx` and `scripts/run_graph_target.sh` to that folder using the Target File System Navigator. In QNX:

```
cd /tmp/sentinelrt-v03
sh run_graph_target.sh
```

Expect regression exit 0, 480 lines, boundary exit 0, 1680 lines. The script refuses to overwrite existing evidence. Preserve previous results and move the old qnx-run-v03 directory before rerunning.

Copy the entire `qnx-run-v03` folder into the Windows project's `evidence` directory. In a fresh Windows CMD:

```
cd /d "%USERPROFILE%\Downloads\SentinelRT-v03"
py -3 scripts\audit_graph_native.py
```

Use `python scripts\audit_graph_native.py` if the Python launcher is unavailable. Expect regression PASS 60/60 and boundary PASS 210/210 if all policy and scenario checks hold. Boundary near-deadline accepts/timeouts are observations, not a requirement that a specific percentage pass. The auditor generates graph-report.html, two summaries and SHA-256 evidence manifest. If failure occurs, preserve all raw traces and stderr.

To package only new native evidence:

```
powershell -NoProfile -Command "Compress-Archive -Path evidence\qnx-run-v03,evidence\qnx-build-v03.txt,evidence\qcc-variants-v03.txt -DestinationPath SentinelRT_v03_Native_Evidence.zip -Force"
```

Upload the ZIP. If compilation fails send qnx-build-v03.txt instead.

## Scope
Two synthetic workers, one actual validated sensor-to-controller data dependency, sequential per-service deadlines, one restart per service, three healthy graph ticks and explicit arm request. No physical output, no end-to-end deadline enforcement, no arbitrary graph or external service integration. Delay sweep uses 3 deadlines × 7 delays × 10 repetitions. A PASS for the boundary suite means expected safety/policy behavior was observed, not that all delayed messages met deadlines. Per-service deadlines do not guarantee combined end-to-end time. Timing measurements are VM observations, not certified bounds. No additional runtime timing budgets are imposed in v0.3 beyond accepting no late replies and flagging early timeouts; previous v0.2 contracts remain separately available.
