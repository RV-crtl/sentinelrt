> Historical v0.1.1 draft: use `START_NATIVE_V04.md` for the current paired load experiment and `START_NATIVE_V02.md` / `START_NATIVE_V03.md` for the actual v0.2 / v0.3 engines. The v0.1.1 source is in `baseline/sentinel-v011.c`.

# Demo recording plan (target 2 min 40 s)
Record only after the native target run passes. Use actual captured results, no synthetic footage presented as target execution. No third-party music or unauthorised logos.

00:00–00:20 — Problem: a stalled or corrupted service can leave callers waiting or cause stale commands. Show the SentinelRT architecture in the README/source.
00:20–00:45 — Show QNX 8.0 VM terminal, `uname -a`, native binary and the actual `--trials 10` run. Point to native message passing and TimerTimeout code.
00:45–01:20 — Open the generated QNX trace report. Show normal, stall, crash and invalid response outcomes; explain measured IPC latency versus the configured deadline. Avoid WCET claims.
01:20–01:50 — Show restart, early ARM rejected, healthy streak, deliberate re-arm, restart storm lockout. Clarify output is simulated.
01:50–02:15 — Show independent auditor rejecting a deliberately altered copy, and public build/run instructions.
02:15–02:40 — Explain use by QNX developers, limitations and tutorial link. Include author and disclose AI assistance. End with real native verification counts.
