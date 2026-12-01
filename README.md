# SentinelRT — Reliability Engineering Studio for QNX 8.0

**QNX Global Hackathon 2026 · Developer Tooling & Host Tools · v1.0**

Design a failure sequence, execute it on QNX, verify the recovery policy independently, then replay and reproduce the observation. SentinelRT is a research-grade developer prototype for exercising two dependent, isolated service processes. It couples QNX-native synchronous IPC with explicit response deadlines, validated replies, bounded restarts and deliberate re-arming of a simulated command permission.

## Start here

- [Codelab: contain a stalled or defective QNX service](docs/CODELAB.md) — build from source, execute, audit and reproduce a fault.
- [Release gate and scope](docs/RELEASE_GATE.md) — verified results and remaining submission requirements.
- Offline Workbench: run `python3 workbench/build.py` (or `py -3 workbench\build.py` on Windows), then open `workbench/SentinelRT_Workbench.html`. Select Native v0.7 · final demo, and compare zero and four interference workers. No server, SDK or internet is required to view the packaged audit evidence.
- Fresh host-only checks (Linux): `make test graph-test load-test policy-test integration-test`. `python3 workbench/recheck_public.py` replays the published native v0.6 records; `python3 workbench/recheck_final.py` replays the native v0.7 records and checks the observed timing review. `python3 workbench/test_timing_gate.py` tests the separate timing gate.

## Native verification record

| Stage | Runs | Trace records |
|---|---:|---:|
| v0.1.1 isolated IPC | 70 | 840 |
| v0.2 configurable contracts | 130 | 1,280 |
| v0.3 dependency engine | 270 | 2,160 |
| v0.4 CPU interference | 810 | 6,480 |
| v0.5 policy exploration | 1,080 | 8,640 |
| v0.6 external callback integration | 96 | 768 |
| v0.7 end-to-end Workbench | 8 | 64 |
| Total | 2,464 | 20,232 |

Historical results were collected on QNX 8.0.0 x86-64 in a four-vCPU VMware VM using SDP 8.0 and qcc GCC 12.2.0. Counts include repeated configurations, not independent statistical samples. Public replay datasets are selected subsets of the complete historical local evidence. The final 8-run demonstration passed the policy audit and detected both deliberately seeded application defects. With four interference workers, the maximum observed lifecycle interval was 153.054 ms versus 4.041 ms unloaded. This exceeds the provisional 150 ms limit: **policy PASS, timing REVIEW**. Results are specific to the measured workloads and environment, not hard real-time guarantees. See [evidence provenance](evidence/README.md).

## Implementation

| File | Role |
|---|---|
| `src/sentinel.c` | Single-service configurable contract engine |
| `src/graph.c` | Dependency supervisor and deadline-boundary sweep |
| `src/load.c` | Bounded normal-priority interference processes |
| `src/policy.c` | Finite recovery-policy comparison |
| `src/integration.c` | External-service supervisor; ConnectAttach, TimerTimeout, MsgSend, fork/exec |
| `src/service.c`, `src/service.h`, `examples/thermal.c` | Service transport and separately linked demo callback; ChannelCreate, MsgReceive, MsgReply |
| `tests/`, `workbench/audit.py` | Independent trace oracle and local evidence comparison |
| `workbench/timing_gate.py` | Separate finite-observation timing acceptance |
| `workbench/` | Offline scenario editor, evidence replay, export and reproduction |

QNX-specific IPC uses the native send/reply timeout states, not a Linux emulation. Linux is a separate POSIX reference backend and is always labelled as such. See the [codelab](docs/CODELAB.md) for the exact build, target and transfer instructions. The C runtime is unchanged from the native-validated v0.6 integration and v0.4 load revisions.

## Scope and licence

Fixed two-service topology, thermal demonstration with exact 42/84-value oracle, eight ticks per custom run, fixed 20 ms per-service deadline and three healthy replies for the external-integration path. Earlier single-service contracts support additional configurability. The SDK requires recompiling a C callback, not arbitrary existing binaries. The defect is intentionally seeded; no actual vehicle, medical system, physical actuation, certification, guaranteed WCET or live target control. Interference worker count is not measured total CPU utilisation. Imported browser evidence is a display artifact; repeat the Python audit for trust. Hash comparison does not authenticate a remote target. AI-assisted engineering; human-operated QNX validation. No QNX SDK or VM image is redistributed.

**Licensed under [Apache-2.0](LICENSE).** Owner approved release on 2 December 2026 AEDT. See [caption-led demo instructions](docs/DEMO.md). The public YouTube demonstration and Devpost submission are entrant-managed.
