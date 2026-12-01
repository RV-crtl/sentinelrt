# SentinelRT — 2:40 demonstration recording script

Record your own actual QNX VM and browser. Crop unrelated windows and personal details; use English on-screen captions; no personal voice, face, music or unauthorised media, logos or trademarks. The project is not QNX-endorsed. Do not simulate footage of a successful run. Record clips and edit to under 3 minutes.

| Time | Show | Caption text / optional narration |
|---|---|---|
| 0:00–0:20 | Workbench, sensor/controller graph | A service may reply late, crash, or produce an invalid value. A developer needs to know whether that failure propagates, whether recovery is correct, and whether the recovery is fast enough. SentinelRT is a reliability engineering workbench for QNX 8.0. |
| 0:20–0:45 | Scenario designer, four-run demo, export | Here I design a clean run, a seeded application defect, and two recovery policies for a stalled and crashed sensor. The exported plan executes directly on our QNX test target. |
| 0:45–1:15 | QNX terminal `uname -a`, actual `sh run_workbench_target.sh` in a fresh directory, 32 records each | This is QNX 8.0, running native message passing between separate services. TimerTimeout bounds the send and reply wait. The supervisor validates the response and inhibits logical output before recovery. |
| 1:15–1:40 | Windows audit output, import actual bundle, select defect / Tick 4 | An independent Python oracle replays the recovery state and checks the returned binaries and plan. Here a deliberately defective controller returns an invalid value even though no IPC fault was requested. The command permission is inhibited. |
| 1:40–2:05 | Native v0.7 final demo, 0 and 4 workers, timing REVIEW | Correct recovery is not the same as adequate timing. In our measured VM, four load workers pushed the lifecycle interval from a maximum of 4.041 milliseconds to 153.054. The policy passes, while the provisional 150 millisecond timing limit does not. |
| 2:05–2:25 | Export single-run reproduction, open source and codelab | A developer can export exactly the failure sequence, rerun it, and integrate their own C callback. The repository documents native QNX builds and independent checks. |
| 2:25–2:40 | Final title and project URL | Across development we recorded 2,464 native QNX scenario runs. SentinelRT makes observed reliability failures reproducible and separates recovery correctness from timing acceptance. It is an experimental developer tool, not safety-certified control software. |

If the fresh demo yields different timing, describe the new run accurately; the archived 153.054 ms result can be shown separately as recorded evidence. Public YouTube visibility is mandatory. Use your actual video URL on Devpost. See https://qnx.devpost.com/rules .

## Silent recording option
Capture the VM terminal region only with Windows Snipping Tool video recording (Win+Shift+R). In a fresh directory execute `uname -a` and `sh run_workbench_target.sh` with the existing verified files. Keep the actual output visible. Use the supplied Workbench walkthrough and insert 20–30 seconds of genuine target footage, removing unrelated UI and personal information. English text captions carry the explanation; no microphone or webcam needed. Export MP4 under 180 seconds and publish it as Public on YouTube. Do not represent archived evidence as a live target execution.

## Prepared 97-second walkthrough
The offline walkthrough uses actual browser captures from the working Workbench and labels archived QNX evidence as recorded host replay. Insert the entrant's 20–30 second native VM terminal recording at 00:30 (after plan export and before audit replay). No audio track is needed. Keep all clips inside the three-minute limit. The walkthrough alone is not a live VM recording. A 97-second walkthrough plus 25 seconds of native footage yields an approximately 2:02 demo. Upload the resulting MP4 publicly on YouTube.
