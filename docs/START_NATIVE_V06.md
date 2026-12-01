# SentinelRT v0.6 — external application integration and holdout replay

The v0.5 native matrix passed 1080/1080 runs. The selected policy was 3 healthy replies, 2 restarts per service, with 39.58% worst observed enabled ticks. This release compares it with the previous 3-reply/1-restart policy on 24 paired, pre-generated eight-tick plans at each of 0 and 4 interference workers. It deliberately includes one clean example and one deliberately defective example per policy. Randomised case order uses seed 60217; the same plan is reused at both load levels. No policy is selected using these new outcomes. Deadline misses are counted separately from oracle mismatches. The simulated cooling demand is not connected to hardware. Arbitrary topology, third-party binary protocol adaptation and live Studio control are not implemented.

## Native run (Windows + QNX 8 x86-64)

1. Extract as `SentinelRT-v06` in Downloads; from Windows CMD:
   ```bat
   call "%USERPROFILE%\qnx800\qnxsdp-env.bat"
   cd /d "%USERPROFILE%\Downloads\SentinelRT-v06"
   scripts\build_integration_windows.cmd
   ```
   Both compiler exit codes must be 0. The external service executable intentionally uses a separately compiled callback in `examples/thermal.c`.
2. QNX terminal:
   ```sh
   mkdir -p /tmp/sentinelrt-v06
   cp /tmp/sentinelrt-v05/sentinel-load-qnx /tmp/sentinelrt-v06/
   ```
   If absent, transfer the preserved copy from `evidence/qnx-policy-v05/sentinel-load-qnx` instead. Do not rebuild this verified load wrapper.
3. Transfer exactly four files with Momentics to `/tmp/sentinelrt-v06/`: `build/sentinel-integration-qnx`, `build/sentinel-service`, `configs/scenarios.srt6`, `scripts/run_integration_target.sh`. Leave filenames intact.
4. In QNX terminal:
   ```sh
   cd /tmp/sentinelrt-v06
   sh run_integration_target.sh
   ```
   Expect 384 records at each of two load levels and exit 0. Each suite is bounded by 120 s. Preserve all failures.
5. Copy the complete `qnx-integration-v06` folder back into the Windows project's `evidence` folder. In fresh Windows CMD:
   ```bat
   cd /d "%USERPROFILE%\Downloads\SentinelRT-v06"
   py -3 scripts\audit_integration_native.py
   powershell -NoProfile -Command "Compress-Archive -Path evidence\qnx-integration-v06,evidence\qnx-build-v06.txt,evidence\qcc-variants-v06.txt -DestinationPath SentinelRT_v06_Native_Integration_Evidence.zip -Force"
   ```
   Send the ZIP even on audit failure. The native auditor binds the transferred plan and both executables to the Windows originals. Expected 48 runs, 384 records and 2 observed seeded application defects per load level. Timeout preemption is separately counted; it is not a policy correctness failure, but a preempted defect is not evidence of detection.

## Developer integration

Implement `int32_t srt_application(uint32_t role, uint32_t seq, int32_t input)` in a separate C translation unit; compile it with `src/service.c` to produce `sentinel-service`. Role 0 produces a simulated sensor measurement; role 1 receives the last validated upstream measurement. Each role runs in its own process; the supervisor launches the executable with an inherited transport descriptor, and QNX uses its native channel handshake. The SDK owns request metadata, transport and deliberate injected faults. The current supervisor validates sequence, generation, and a [0,100] numeric range; the independent example-specific auditor also checks values 42 and 84. A custom application's expected values require a corresponding independent oracle. No arbitrary shell commands are accepted in scenario plans. Only run trusted compiled applications inside the isolated development VM.

`examples/thermal.c` intentionally returns 999 for the controller's fourth request in defect mode. The scenario requests no protocol fault at that tick, so the invalid value originates from application code. Clean mode performs the intended calculation. This is a seeded example, not a discovered defect in a third-party product.

Generate another bounded plan using `py -3 scripts\generate_scenarios.py --seed 60218 --pairs 24`; retain the new plan, mapping JSON, evidence and seed separately. Plan rows contain run ID, healthy requirement (3), restart budget (1 or 2), example defect mode (0 or 1), and eight sensor-fault/controller-fault/arm triples. Fault codes 0 normal, 1 stall, 2 crash, 3 stale, 4 range, 5 generation. The supplied holdout file is the default for this release; do not overwrite it before the baseline native run. Replaying the same input does not guarantee identical scheduling timing.

Linux: `make integration-test`. Existing v0.5 engine and v0.4 load source are retained unchanged. Native compilation of v0.6 is pending. The existing Studio is retained as a viewer of earlier evidence, not a live integration controller.
