# SentinelRT v0.4 — Studio and controlled CPU interference

## Open the studio immediately (Windows)
Open `studio/SentinelRT_Studio.html` in Edge/Chrome. It contains the independently checked v0.3 QNX traces, earlier Linux graph traces and the three new Linux load datasets. It is fully offline, and its replay is **not live telemetry**. Select a dataset, click a heatmap cell, choose a trial and replay ticks. Use the post-run thresholds to explore observed timing margins. Export selected evidence to CSV/JSON. The single-service contract builder downloads a real v0.2 `.srt` file; a different contract does not change the v0.3 compiled graph.

## Next QNX run: only the new load wrapper requires compilation
1. Extract to `%USERPROFILE%\Downloads\SentinelRT-v04` (retain v0.3).
2. CMD: `call "%USERPROFILE%\qnx800\qnxsdp-env.bat"`; `cd /d "%USERPROFILE%\Downloads\SentinelRT-v04"`; `scripts\build_load_windows.cmd`.
3. In the existing QNX VM, `mkdir -p /tmp/sentinelrt-v04` and `cp /tmp/sentinelrt-v03/sentinel-graph-qnx /tmp/sentinelrt-v04/`. The copied graph must be the same executable as the verified v0.3 return. If the VM directory no longer exists, use `evidence/qnx-run-v03/sentinel-graph-qnx` in this private local package. Do not rebuild the graph for this paired experiment.
4. Transfer `build/sentinel-load-qnx` and `scripts/run_load_target.sh` using the existing Momentics connection into `/tmp/sentinelrt-v04/`.
5. VM: `cd /tmp/sentinelrt-v04`; `sh run_load_target.sh`. Six suites, three worker counts (0, 2, 4), each regression 480 ticks and boundary 1,680 ticks. Each suite has a 120 s limit; no elevated scheduler priority, CPU affinity or changes to system security. Run only in the isolated VM. Ctrl+C requests cleanup; preserve all logs including failures.
6. Copy entire `/tmp/sentinelrt-v04/qnx-load-v04` into the Windows project's `evidence/` directory. Fresh CMD: `cd /d "%USERPROFILE%\Downloads\SentinelRT-v04"`; `py -3 scripts\audit_load_native.py`.
7. Build updated interactive evidence: `py -3 studio\build.py --load-native evidence\qnx-load-v04 --load-host evidence\load-host-v04`. Open `studio\SentinelRT_Studio.html`. Audit or timing failures must be preserved, not replaced with a passing run. Invalid/missing load metadata is rejected rather than included as verified.
8. Package in CMD: `powershell -NoProfile -Command "Compress-Archive -Path evidence\qnx-load-v04,evidence\qnx-build-v04.txt,evidence\qcc-variants-v04.txt -DestinationPath SentinelRT_v04_Native_Load_Evidence.zip -Force"`.

Acceptance target: 810 graph scenario runs and 6,480 ticks, plus independent workload metadata (worker count, readiness, actual CPU time, duration, iterations and clean termination). A boundary timeout is an observation, not a policy violation. If normal runs miss timing deadlines, the audit may report FAIL. This is useful experimental evidence. CPU worker counts are nominal offered interference; CPU/graph wall ratio is approximate aggregate worker-core use, not overall utilisation or a controlled cross-OS benchmark. No physical outputs are connected.
