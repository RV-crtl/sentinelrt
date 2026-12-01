# SentinelRT v0.5 — recovery policy experiment

Use the existing QNX 8.0 x86-64 VMware target. No SDK or VM changes required. v0.5 tests nine fixed policy combinations (2, 3 or 4 healthy replies; 0, 1 or 2 restarts per service) using the v0.3 six synthetic scenarios, 10 trials each, at a 20 ms per-service deadline. Run under 0 and 4 load workers. All scenarios start with fresh workers and independent policy state. Policy order is fixed, so workload drift is a possible confounder. A healthy requirement of 4 does not enable output in these specific scenarios because the explicit arm-request pattern and 8-tick horizon prevent it; do not interpret this as universal availability. No physical actuator or safety claim.

1. Extract as `SentinelRT-v05` under Downloads. Open Windows CMD:
   ```bat
   call "%USERPROFILE%\qnx800\qnxsdp-env.bat"
   cd /d "%USERPROFILE%\Downloads\SentinelRT-v05"
   scripts\build_policy_windows.cmd
   ```
2. In QNX terminal: `mkdir -p /tmp/sentinelrt-v05; cp /tmp/sentinelrt-v04/sentinel-load-qnx /tmp/sentinelrt-v05/`. If missing, transfer the preserved executable from `evidence/qnx-load-v04/sentinel-load-qnx` in this package. Its SHA-256 is verified by the native auditor.
3. In Momentics transfer `build/sentinel-policy-qnx` and `scripts/run_policy_target.sh` to `/tmp/sentinelrt-v05/`.
4. On QNX: `cd /tmp/sentinelrt-v05; sh run_policy_target.sh`. Expected: 0 exit, 4320 lines per condition. Preserve any failures; don't repeatedly run to obtain favorable timing.
5. Transfer the complete `qnx-policy-v05` folder back to the Windows project's `evidence` folder.
6. In fresh Windows CMD from the project directory:
   ```bat
   py -3 scripts\audit_policy_native.py
   powershell -NoProfile -Command "Compress-Archive -Path evidence\qnx-policy-v05,evidence\qnx-build-v05.txt,evidence\qcc-variants-v05.txt -DestinationPath SentinelRT_v05_Native_Policy_Evidence.zip -Force"
   ```
   Return the ZIP even if audit fails. The selector's provisional defaults are minimum 3 healthy replies, maximum 2 restarts per service, observed maximum lifecycle 150 ms, observed maximum inhibition 30 ms. These are adjustable via the auditor's CLI, and are not safety limits established by physical validation. The availability metric is the fraction of observed ticks with simulated permission, not time-weighted availability. The default ranking maximises the worst observed fraction across load levels, then minimises worst restart count. No eligible candidate is a valid result. No guarantee for new scenarios or independently deployed services.

Linux reference reproduction: `make policy-test`. Public source does not include proprietary QNX SDK or VM image. Keep v0.3 graph source and v0.4 load source unchanged. The new policy runner is a derivative of the graph runner, with configurable experimental policy grid; it does not generalize to arbitrary service graphs.
