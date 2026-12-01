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

## v0.5 update — empirical policy selection

Native v0.4: independently checked 810/810 scenario runs and 6,480 ticks, 34/34 matching supplied hashes. On the four-vCPU QNX VM, median valid regression IPC grew from 2 µs (zero workers) to 1,064 µs (four workers); median lifecycle grew from 2.407 ms to 41.830 ms. These finite observations are not OS-wide or hard real-time guarantees.

v0.5 introduces `src/policy.c`, `tests/policy_audit.py`, `make policy-test` and [native execution instructions](docs/START_NATIVE_V05.md). Nine policies are tested at two load levels, 540 scenarios per condition. The policy selector rejects failed observations and ranks eligible configurations by the worst observed enabled-tick fraction and restart count. The thresholds are provisional developer-specified constraints; there is no out-of-sample validation or physical safety claim. Native v0.5 validation is pending. Earlier sections describe historical v0.4 status. The open-source licence remains pending explicit owner approval.

## v0.6 — External application integration (host tested)

See [native instructions and developer callback guide](docs/START_NATIVE_V06.md). The separately linked `sentinel-service` uses a developer-supplied C callback and the supervisor executes two isolated service instances. Seeded paired holdout plans compare the previously selected policy with the original baseline without tuning to the new outcomes. `make integration-test` builds and audits the Linux reference path; QNX validation remains pending. The sample includes an intentionally defective simulated application branch, not an actual third-party defect. The existing Studio is unchanged.


## v0.7 Developer Workbench

Design bounded eight-tick scenarios, compare restart budgets, export QNX plans, audit returned evidence, and export single-run reproductions. Native v0.6: 96/96 trials and 4/4 seeded controller defects detected. The QNX binaries are unchanged. Build the offline HTML using `python3 workbench/build.py`. See [Workbench quick start](docs/START_NATIVE_V07.md) and [workbench CI](.github/workflows/workbench.yml). `python3 workbench/recheck_public.py` independently replays the published records. Exact native binary comparison requires the local returned evidence archive. Scope: fixed two-service thermal demo, simulated command permission, 20 ms per-service deadline, no live target control or hard real-time guarantees. Licence pending owner approval.
