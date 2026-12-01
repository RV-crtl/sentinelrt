# Devpost submission draft

**Name:** SentinelRT — Reliability Engineering Studio for QNX

**Tagline:** Design faults, verify recovery and discover real timing limits on QNX 8.0.

**Category:** Developer Tooling & Host Tools

**Inspiration:** Embedded developers need to know not only whether a service recovers after a failure, but whether its recovery remains timely under interference. A valid reply can still arrive too late, and successful process restart alone does not justify re-enabling a dependent command.

**What it does:** SentinelRT combines native QNX message passing, process supervision, dependency-aware fault containment, configurable reliability experiments and independent trace verification. Its offline Workbench creates executable fault plans, compares restart policies, imports audited target evidence and exports reproducible failure sequences. A separately linked C callback demonstrates application-level fault detection in a simulated thermal controller.

**How it was built:** C11 and QNX SDP 8.0 (qcc GCC 12.2.0) target x86-64; Python 3 independent audit; offline HTML/CSS/JavaScript Workbench. Native APIs include ChannelCreate, ConnectAttach, MsgReceive, MsgReply, TimerTimeout and MsgSend. See src/integration.c, src/service.c and src/load.c; the host tool consumes native QNX traces. Linux POSIX tests are separately labelled.

**Challenges:** Measuring correct supervision independently from scheduling behaviour; preserving original plans and executable identity; avoiding accidental re-arm; handling failures near the IPC deadline. In a four-vCPU QNX VM, a loaded final demo recorded a 153.054 ms maximum worker lifecycle interval versus 4.041 ms unloaded. The independent policy audit passed while the provisional 150 ms timing gate flagged REVIEW.

**Accomplishments:** 2,464 native scenario runs and 20,232 trace records across development (repeated configurations included). The final workflow passed all eight native trials and detected both intentionally seeded defects. The repository contains selected re-auditable traces, source, build/run instructions and a tutorial. AI-assisted engineering; native target testing was performed by the entrant.

**What's next:** Generalised dependency graphs, application-specific declarative validation, longer paired workload tests, physical target benchmarks and secure target integration. Current version is a fixed two-service experimental tool with simulated permission; no safety certification, physical actuation, guaranteed worst-case timing or arbitrary binary support.

**Repository:** https://github.com/RV-crtl/sentinelrt

**Codelab:** https://github.com/RV-crtl/sentinelrt/blob/main/docs/CODELAB.md

**Video:** supply actual publicly visible YouTube URL after recording. Do not submit until the repository has an approved detectable open-source licence and final CI is checked.
