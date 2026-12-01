# SentinelRT v0.7 — Workbench quick start

This release adds a host-side authoring and replay tool; the v0.6 QNX executables are unchanged. No SDK rebuild is needed for this experiment. Use only the isolated development VM. QNX binaries are included in the local evidence directory as returned by the user's v0.6 experiment; the public source archive does not distribute the SDK or VM. The graph and policy reports remain separate from the workbench.

## Design a scenario

Open `workbench/SentinelRT_Workbench.html` in Edge or Chrome. The four-run demo is preloaded: clean control, deliberately defective controller, sensor stall followed by crash under budgets 1 and 2. Click Download scenarios.srt6 and save the file under the extracted project `configs/scenarios-v07.srt6` (this preserves the original v0.6 plan). If you prefer, use the editable designer to add other runs. The exported plan is bounded to 160 runs; the load wrapper is bounded to 120 seconds per condition. Start with the four-run demo.

## Execute on QNX

In the QNX terminal:

```sh
mkdir -p /tmp/sentinelrt-v07
cp /tmp/sentinelrt-v06/sentinel-integration-qnx /tmp/sentinelrt-v07/
cp /tmp/sentinelrt-v06/sentinel-service /tmp/sentinelrt-v07/
cp /tmp/sentinelrt-v06/sentinel-load-qnx /tmp/sentinelrt-v07/
```

If these files no longer exist in the VM, use the exact files from `evidence/qnx-integration-v06/` in the local archive. Transfer the exported plan, named **scenarios.srt6** on QNX, and `scripts/run_workbench_target.sh` to `/tmp/sentinelrt-v07` using Momentics. Keep the Windows original as `configs/scenarios-v07.srt6`.

```sh
cd /tmp/sentinelrt-v07
sh run_workbench_target.sh
```

Four demo runs per condition; expect exit 0 and 32 JSONL ticks at each of 0 and 4 load workers (8 runs / 64 records total). Actual policy results may differ. Preserve any failures. A timeout preempting a requested fault is a separate observation; a seeded defect masked by an earlier failure produces REVIEW rather than a false claim of successful detection.

## Return and audit

Copy `/tmp/sentinelrt-v07/qnx-workbench-v07` in its entirety into the Windows project's `evidence` directory using Momentics. From Windows CMD, with project extracted to Downloads:

```bat
cd /d "%USERPROFILE%\Downloads\SentinelRT-v07"
py -3 workbench\audit.py evidence\qnx-workbench-v07 --plan configs\scenarios-v07.srt6 --out evidence\workbench-v07-audit.json
```

Use the actual saved plan (not one exported later). PASS means state replay, original plan and reference binary comparisons, load metadata, seeded-defect observations and clean stderr satisfy the audit. REVIEW means intact data requires investigation; invalid evidence is rejected. The browser merely displays this audit bundle and performs limited schema checks; repeat Python audit for trust. Import `evidence/workbench-v07-audit.json` in the Workbench, choose a load level, filter for faults or defects, select a tick and export the selected run for reproduction. A single-run reproduction resets the run index to zero and preserves every scenario action, not the precise scheduling circumstances. The thermal example is a fixed two-service topology with exact 42/84-value demo oracle and an intentionally seeded defect. No live control, arbitrary service graphs, physical command actuation or safety certification.

Package the returned evidence and original plan (CMD):

```bat
powershell -NoProfile -Command "Compress-Archive -Path evidence\qnx-workbench-v07,configs\scenarios-v07.srt6 -DestinationPath SentinelRT_v07_Native_Workbench_Evidence.zip -Force"
```

Include audit JSON separately if generated. If audit rejects, send the raw directory anyway. The previous native logs must remain intact.

## Reproduce host tests

On Linux, use separate host and QNX build trees; do not reuse a target executable named `sentinel-service` as the host build. `make integration-host load-host` then follow `.github/workflows/workbench.yml`. `python3 workbench/recheck_public.py` independently replays published traces; full local audit also requires the returned native executables and original load metadata. `python3 workbench/test_audit.py` uses the full local evidence. `python3 workbench/build.py` generates the HTML, using compressed packaged datasets if the plain JSON is absent. Optional browser test: `pip install playwright`, `playwright install chromium`, `python3 workbench/test_browser.py`.
