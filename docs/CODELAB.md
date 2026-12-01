# Codelab: contain a defective service on QNX 8.0

Learn native message passing, kernel timeout handling, dependency-aware fault containment and independent trace verification. You will create four small experiments, run them on an isolated QNX development VM, and replay a deliberately seeded invalid application reply. Allow roughly 20–30 minutes with the SDK and VM already configured; SDK setup is separate. No physical hardware or actuators are required.

## 1. Prerequisites

Use QNX SDP 8.0 (qcc GCC 12.2.0, target x86-64), an isolated QNX 8.0 VM in VMware Workstation on Windows, Momentics target file transfer, Python 3 and a browser. Obtain your own non-commercial SDK licence at https://www.qnx.com/getqnx . See the [official SDK quickstart](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html). Boot the VM; run `uname -a` and confirm QNX 8.0. Configure the authorised development agent using the [official IDE guide](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.ide.userguide/topic/file_transfer.html). Do not expose qconn to untrusted networks. Clone/download this repository into a fresh directory; do not mix Linux and QNX builds.

## 2. Build native programs

Open Windows CMD in the repository root. Adjust the environment script path if your SDK lives elsewhere.

```bat
call "%USERPROFILE%\qnx800\qnxsdp-env.bat"
qcc -V
scripts\build_integration_windows.cmd
scripts\build_load_windows.cmd
```

All three compilations must return zero. Preserve `build\sentinel-integration-qnx`, `build\sentinel-service` and `build\sentinel-load-qnx` on your host as the reference for audit. Do not substitute an older downloaded executable or a Linux binary. The QNX source calls `ChannelCreate`, `ConnectAttach`, `MsgReceive`, `MsgReply`, `TimerTimeout` and `MsgSend`; see `src/integration.c` and `src/service.c`. The authorised development configuration must allow the public service channel; do not weaken system-wide security to run the demo.

## 3. Design the four-run experiment

```bat
py -3 workbench\build.py
start "" workbench\SentinelRT_Workbench.html
```

Click **Load four-run demo**, then **Download scenarios.srt6**. Save the file as `configs\scenarios-v07.srt6`. The four cases are clean control, seeded controller defect, sensor stall/crash with one restart, and the same sequence with two restarts. The plan defines 8 ticks per case, 20 ms per service and three healthy replies before explicit re-arm. Keep the original exported plan; it will be compared byte-for-byte with the returned plan. The checked-in `configs/workbench-demo.srt6` is an equivalent ready-to-run plan.

## 4. Execute on QNX

In the isolated VM terminal create a fresh target directory:

```sh
mkdir -p /tmp/sentinelrt-codelab
```

Use Momentics Target File System Navigator to copy the three files from `build/`, `scripts/run_workbench_target.sh` and the exported plan (rename to `scenarios.srt6` on target) into this folder. Run:

```sh
cd /tmp/sentinelrt-codelab
sh run_workbench_target.sh
```

The runner uses zero and four bounded normal-priority interference processes. Expect exit 0 and 32 JSONL records per condition, for 8 runs and 64 ticks total. These are acceptance targets, not a guarantee of successful response timing. Preserve all output and failures. To repeat, use a new directory or archive the old `qnx-workbench-v07` directory first; the script will not overwrite it.

## 5. Verify on the host

Download the entire `qnx-workbench-v07` directory from the VM into the repository's `evidence/` folder. Keep original build outputs. From Windows CMD:

```bat
py -3 workbench\audit.py evidence\qnx-workbench-v07 --plan configs\scenarios-v07.srt6 --reference build --out evidence\workbench-v07-audit.json
py -3 workbench\timing_gate.py evidence\workbench-v07-audit.json --lifecycle-ms 150 --inhibit-ms 30 --out evidence\timing-review.json
```

The first command checks raw state replay, actual plan, returned executables against *your* host reference binaries, load metadata, exit codes, stderr and seeded-defect observations. PASS is policy correctness within these finite experiments. REVIEW or rejection must be investigated. The second command is separate: exit 1 is a timing REVIEW (or no fault samples), exit 2 invalid input. In the author's QNX final demo, policy passed but the loaded lifecycle reached 153.054 ms, so the 150 ms provisional limit produced REVIEW. Do not silently relax the limits to conceal misses. The intervals are logical software measurements, not physical inhibition or WCET.

## 6. Replay and reproduce

Import `evidence/workbench-v07-audit.json` in Evidence workspace. Choose the seeded defect filter, then Tick 4: the controller intentionally returns an invalid value even when its requested fault is normal. Expect `bad_range` and logical permission inhibited. Select the mixed sensor fault runs and inspect skipped downstream requests and restart budget. Under four workers the timing gate can display REVIEW despite policy PASS. Use Download single-run reproduction to save exactly the selected plan row reindexed to zero. Run it in a fresh target directory using the same three executables and script. A reproduction preserves the actions, not the scheduling environment.

## 7. Extend a callback, and learn why independent checks matter

Read `examples/thermal.c` and `src/service.h`; change a copy of the callback implementation, rebuild the service with the same build script, preserve the fresh binary reference and rerun. The existing exact-value oracle expects 42 from the sensor and 84 from the controller; a new application contract requires corresponding supervisor and oracle changes. This is a bounded example SDK, not arbitrary executable integration. For a mutation exercise, copy the returned folder, alter an `enabled` bit in a fault tick, and re-run the Python audit on the copy. It must reject inconsistent policy state. Keep original evidence intact and never present mutated traces as native results.

Further reading: [QNX TimerTimeout](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timertimeout.html), [QNX ChannelCreate](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html). All experiments are isolated synthetic software; no physical outputs or safety certification.
