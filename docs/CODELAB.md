> Historical v0.1.1 draft: use `START_NATIVE_V04.md` for the current paired load experiment and `START_NATIVE_V02.md` / `START_NATIVE_V03.md` for the actual v0.2 / v0.3 engines. The v0.1.1 source is in `baseline/sentinel-v011.c`.

# Codelab draft: contain a stalled QNX service with kernel IPC timeouts

Learning objective: see the difference between synchronous service failure and caller-side containment. Use an isolated QNX 8.0 development VM. This tutorial is a draft until executed on QNX.

1. Follow QNX_SETUP.md to compile the provided C program and deploy it. Find `child_loop`, `exchange` and `run` in `src/sentinel.c`.
2. The worker creates a channel; its parent attaches to it. A request carries sequence and generation identifiers. A normal response returns those identifiers and a value in the permitted range. Observe a successful row from `normal` in the trace.
3. The `stall` scenario makes its own child sleep for 160 ms. Just before `MsgSend`, the parent calls `TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, NULL, &timeout, NULL)` with 40 ms expressed in nanoseconds. Both blocking states matter: the receiver might not have accepted a message yet, or might have received it and not replied. The channel deliberately omits `_NTO_CHF_UNBLOCK` for this demonstration. Read the official TimerTimeout reference linked in QNX_SETUP.md.
4. Observe step 4: expected `timeout`, `enabled:0`, one restart and new generation. This is an expected outcome, not a QNX measurement until the target is run. Note that the actual IPC duration may exceed 40 ms due to scheduling. The value does not measure physical shutdown or entire recovery latency.
5. Observe the early ARM at step 5, which must remain inhibited. After three healthy messages, a later scripted ARM can re-enable logical permission. This prevents automatic re-enabling just because a worker was restarted.
6. Compare the stale, range and generation cases: a fast response is not necessarily a correct one. Compare the restart storm, which exhausts a two-restart budget and remains locked.
7. Transfer the JSONL log back to the host and run the auditor and report generator. Inspect the seven timelines. The audit rejects incorrect scenario order, wrong backend labels, late accepted replies, stale generation state, premature enable and lockout violations. The oracle verifies a trace against finite scenarios; it is not tamper-proof attestation.
8. Optional exercise: make a **copy** of the log, flip `enabled` to 1 at a fault step, and run the auditor on that copy. It must reject the altered trace. Never use the modified log as actual device evidence.

Outcome: a reproducible small demonstration of bounded waiting and conservative recovery policy on QNX. Further work: define timing budgets, supervisor failure modes, real application contracts, process permissions, and target-side load experiments. No certification claim.
