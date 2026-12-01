> Historical v0.1.1 draft: use `START_NATIVE_V04.md` for the current paired load experiment and `START_NATIVE_V02.md` / `START_NATIVE_V03.md` for the actual v0.2 / v0.3 engines. The v0.1.1 source is in `baseline/sentinel-v011.c`.

# Native verification on Windows 11 or Linux

## 1. Obtain QNX access
Register for the hackathon: https://qnx.devpost.com/ . Request, accept and deploy the free non-commercial QNX SDP 8.0 licence at https://www.qnx.com/getqnx . Install QNX Software Center, QNX SDP 8.0 and the Momentics IDE following https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html . No QNX SDK or target image is in this archive. Do not share licence credentials.

## 2. Create an isolated development target
For Windows the official Quickstart uses a generated x86-64 VM in VMware; VirtualBox is another supported Windows option with its host network configured. Follow https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/create_target_system.html and https://qnx.com/developers/docs/8.0/com.qnx.doc.ide.userguide/topic/creating_qnx_vm.html . In Momentics choose Launch Target > New Launch Target > QNX Virtual Machine and configure the installed hypervisor, architecture x86-64 and SDP 8.0. Use an isolated development network, not production. Confirm the VM boots and `uname -a` identifies QNX. On Linux with QEMU you can alternatively use the official QSTI package `com.qnx.qnx800.quickstart.qemu` and its unpack script; see https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti_qemu/getting_started.html .

## 3. Build native target (Windows Command Prompt, not PowerShell)
Change the paths to your installation and extracted archive:
```bat
call "%USERPROFILE%\qnx800\qnxsdp-env.bat"
cd /d C:\path\to\SentinelRT
qcc -V
if not exist build mkdir build
qcc -Vgcc_ntox86_64 -O2 -std=c11 -Wall -Wextra -Werror src\sentinel.c -o build\sentinel-qnx
```
On Linux source the installed `qnxsdp-env.sh`, then `make qnx`. Official compiler reference: https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/q/qcc.html . The compile is a release gate, not a claimed result.

## 4. Transfer and execute
Transfer `build/sentinel-qnx` into the target's writable filesystem via the IDE's QNX File Transfer configuration, or SCP only if already configured on your isolated VM. Use the target shell in the VM, in the directory where the binary was copied:
```sh
uname -a > qnx-uname.txt
chmod +x sentinel-qnx
./sentinel-qnx --trials 10 > qnx.jsonl
```
Check exit code `echo $?` (must be 0). Return both evidence files to the host using your file-transfer method, keeping them separate from the Linux evidence. Capture the qcc output and target version. `ChannelCreate(0)` requires `PROCMGR_AID_PUBLIC_CHANNEL`; use an authorised development-target configuration, not a system-wide security change. If setup/startup fails, preserve error output rather than editing the test thresholds. Cross-process private channels cannot be used here. The program only supervises its own child worker. It is not hardened against malicious peers and must run in isolation.

## 5. Verify and view (host Python)
```sh
python tests/audit.py evidence/qnx.jsonl --expect-backend qnx-msgsend --trials 10 --out evidence/qnx-summary.json
python tests/report.py evidence/qnx.jsonl evidence/qnx-report.html
```
Use `python3` instead of `python` where appropriate. The exact trace is a gate; do not hand-edit it. Open the generated HTML. Capture screenshots/video of real target execution plus the dashboard. If native results fail, retain failure evidence and correct the implementation before retrying. Never relabel Linux traces as QNX results.

References: https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timertimeout.html ; https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html .
