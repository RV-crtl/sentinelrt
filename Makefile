CC ?= cc
CFLAGS := -O2 -std=c11 -Wall -Wextra -Werror
QCC ?= qcc
QNX_VARIANT ?= gcc_ntox86_64
.PHONY: all host qnx test clean
all: host
host: build/sentinel-host
build/sentinel-host: src/sentinel.c
	mkdir -p build
	$(CC) $(CFLAGS) $< -o $@
qnx:
	mkdir -p build
	$(QCC) -V$(QNX_VARIANT) $(CFLAGS) src/sentinel.c -o build/sentinel-qnx-v02
test: host
	mkdir -p evidence
	set -e; for p in balanced fast strict; do ./build/sentinel-host --contract configs/$$p.srt > evidence/$$p-host.jsonl; python3 tests/contract_audit.py configs/$$p.srt evidence/$$p-host.jsonl --backend posix-socketpair --out evidence/$$p-host-summary.json; done
	python3 tests/test_contracts.py
	python3 tests/contract_report.py evidence -host evidence/v02-host-report.html
clean:
	rm -rf build

.PHONY: graph-host graph-qnx graph-test
graph-host: build/graph-host
build/graph-host: src/graph.c
	mkdir -p build
	$(CC) $(CFLAGS) $< -o $@
graph-qnx:
	mkdir -p build
	$(QCC) -V$(QNX_VARIANT) $(CFLAGS) src/graph.c -o build/sentinel-graph-qnx
graph-test: graph-host
	mkdir -p evidence
	set -e; for s in regression boundary; do ./build/graph-host --$$s > evidence/graph-$$s-host.jsonl; python3 tests/graph_audit.py $$s evidence/graph-$$s-host.jsonl --backend posix-socketpair --out evidence/graph-$$s-host-summary.json; done
	python3 tests/test_graph_audit.py
	python3 tests/graph_report.py evidence/graph-host-report.html evidence/graph-regression-host-summary.json evidence/graph-boundary-host-summary.json

.PHONY: load-host load-test
load-host: build/load-host
build/load-host: src/load.c
	mkdir -p build
	$(CC) $(CFLAGS) $< -o $@
load-test: graph-host load-host
	mkdir -p evidence/load-host-v04
	set -e; for n in 0 2 4; do d=evidence/load-host-v04/workers-$$n; mkdir -p $$d; for s in regression boundary; do ./build/load-host $$n 120 ./build/graph-host $$s $$d/$$s-load.json > $$d/$$s.jsonl 2> $$d/$$s-stderr.txt; echo 0 > $$d/$$s-exit.txt; done; done
	python3 tests/test_load_audit.py
	PYTHONPATH=tests python3 -c 'import json,pathlib; from load_audit import audit_level; p=pathlib.Path("evidence/load-host-v04"); r={n:audit_level(p/f"workers-{n}",n,"posix-socketpair") for n in (0,2,4)}; (p/"load-summary.json").write_text(json.dumps(r,indent=2)+"\n"); print({n:{s:v["audit"]["result"] for s,v in a.items()} for n,a in r.items()}); raise SystemExit(any(v["audit"]["result"]!="PASS" for a in r.values() for v in a.values()))'

.PHONY: policy-host policy-test
policy-host: build/policy-host
build/policy-host: src/policy.c
	mkdir -p build
	$(CC) $(CFLAGS) $< -o $@
policy-test: policy-host load-host
	mkdir -p evidence/policy-host-v05
	set -e; for n in 0 4; do d=evidence/policy-host-v05/workers-$$n; mkdir -p $$d; ./build/load-host $$n 120 ./build/policy-host regression $$d/policy-load.json > $$d/policy.jsonl 2> $$d/policy-stderr.txt; echo 0 > $$d/policy-exit.txt; done
	python3 tests/policy_audit.py evidence/policy-host-v05 --backend posix-socketpair
	python3 tests/test_policy_audit.py

.PHONY: integration-host integration-test
integration-host: build/integration-host build/sentinel-service
build/integration-host: src/integration.c src/service.h
	mkdir -p build
	$(CC) $(CFLAGS) src/integration.c -o $@
build/sentinel-service: src/service.c src/service.h examples/thermal.c
	mkdir -p build
	$(CC) $(CFLAGS) src/service.c examples/thermal.c -o $@
integration-test: integration-host load-host
	mkdir -p evidence/integration-host-v06
	cp configs/scenarios.srt6 evidence/integration-host-v06/
	cp build/integration-host build/sentinel-service build/load-host evidence/integration-host-v06/
	set -e; cd evidence/integration-host-v06; for n in 0 4; do d=workers-$$n; mkdir -p $$d; ./load-host $$n 120 ./integration-host regression $$d/integration-load.json > $$d/integration.jsonl 2> $$d/integration-stderr.txt; echo 0 > $$d/integration-exit.txt; done
	python3 tests/integration_audit.py evidence/integration-host-v06 --backend posix-socketpair
	python3 tests/test_integration.py
