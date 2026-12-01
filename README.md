# SentinelRT — Reliability Engineering Studio for QNX 8.0

**QNX Global Hackathon 2026 · Developer Tooling & Host Tools · Development v0.4**

SentinelRT is a reproducible, dependency-aware fault-injection and trace-verification toolkit. A QNX-native supervisor uses isolated synthetic services, synchronous IPC and kernel timeouts; an independent Python oracle checks the observed recovery policy. The offline studio turns raw logs into interactive evidence, scenario replay, deadline-boundary analysis and configurable test contracts.

## Current evidence

| Revision | Environment | Independently verified runs | Ticks |
|---|---|---:|---:|
| v0.1.1 | QNX 8.0 x86-64 VM | 70 | 840 |
| v0.2 | QNX 8.0 x86-64 VM | 130 | 1,280 |
| v0.3 | QNX 8.0 x86-64 VM | 270 | 2,160 |
| v0.4 interference experiments | Linux reference only | 810 | 6,480 |

v0.3 native regression: 60/60; boundary sweep: 210/210. 163 downstream requests suppressed. Native QNX boundary trials accepted 3/10, 6/10 and 8/10 replies with a nominal injected delay one millisecond below 10, 20 and 40 ms deadlines respectively. Maximum observed native timeout overshoot: 1.749 ms. All 16 returned evidence manifest entries matched their corresponding local source or evidence files. These are finite VM observations, not hard real-time guarantees. A valid boundary timeout is not a policy failure. Prior QNX results do not validate the new load wrapper.

## Source and native QNX mechanisms

- `src/sentinel.c`: v0.2 configurable single-service contract engine.
- `src/graph.c`: unchanged v0.3 native graph runner. QNX path uses `ChannelCreate`, `ConnectAttach`, `MsgReceive`, `MsgReply`, `TimerTimeout` and `MsgSend`. Validated upstream values are required before downstream dispatch. Fixed two-service topology, individual IPC deadlines, independent restart budgets, explicit re-arm, simulated permission bit.
- `src/load.c`: bounded CPU interference wrapper. Native build/run still pending; host verified. No physical outputs, elevated scheduling priority or target security changes.
- `tests/`: independent trace oracles, mutation tests and workload metadata checks.
- `studio/`: offline browser workspace and Python report builder; CSV/JSON export, recorded-state replay, editable v0.2 contract generation. No live target control.

## Reproduce

On Linux, install GCC, Make and Python 3. Run `make test graph-test load-test`. For an offline report from fresh host traces: `python3 studio/build.py --only host --load-host evidence/load-host-v04`. To import the public native evidence archive, run `python3 -m zipfile -e evidence/native-v03.zip evidence` and then `python3 studio/build.py --load-host evidence/load-host-v04`. Open `studio/SentinelRT_Studio.html` in a browser. No network calls or dependencies are required by the HTML page. For QNX, use SDP 8.0, qcc GCC 12.2.0 x86-64, and the provided scripts. See [v0.4 native instructions](docs/START_NATIVE_V04.md), [v0.3 native instructions](docs/START_NATIVE_V03.md), [QNX setup](docs/QNX_SETUP.md). The public source archive does not redistribute a QNX VM, proprietary SDK, or native binaries. A fresh native build can be used for new experiments, but the author's paired v0.4 experiment uses the exact previously returned v0.3 executable from their private evidence archive. New users must preserve their own baseline hash; the current `scripts/audit_load_native.py` is the author's exact-binary check. Use `tests/load_audit.py` for a generic audit. Historical evidence is supplied separately from current runs.

## Scope and limitations

Synthetic service behaviour, not integration with an arbitrary external application. Per-service deadlines, not end-to-end guarantees. VM timing is affected by the host. Requested worker count is offered load; measured CPU/graph-wall ratio is not global CPU utilisation. No real-world safety certification, physical actuation or safety-critical deployment. AI-assisted engineering. Licence choice is pending owner approval; the final public contest entry must adopt a detectable open-source licence. No prize outcome is promised.
