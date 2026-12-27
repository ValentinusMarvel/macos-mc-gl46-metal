PYTHON ?= python3
LABEL ?= phase0_preflight
JFR_SECONDS ?= 10

.PHONY: help hygiene lint test check preflight bench

help:
	@echo "Targets:"
	@echo "  make hygiene    Run privacy, leak, and formatting checks"
	@echo "  make lint       Compile-check Python scripts and syntax-check shell scripts"
	@echo "  make test       Run standard-library unit tests in tests/"
	@echo "  make check      Run hygiene, lint, and test together"
	@echo "  make preflight  Run remote Mac host-health check using .env"
	@echo "  make bench      Run remote JFR + IOAccelerator benchmark using .env"

hygiene:
	$(PYTHON) harness/scripts/check_repo_hygiene.py

lint:
	$(PYTHON) -m py_compile harness/scripts/mac_diag.py harness/scripts/run_remote_bench.py harness/scripts/check_repo_hygiene.py
	$(PYTHON) -m py_compile tests/test_mac_diag.py tests/test_run_remote_bench.py tests/test_check_repo_hygiene.py tests/test_clone_script.py
	bash -n harness/scripts/clone_isolated_instance.sh runtime/wrappers/java-macos-safe-wrapper.sh.example

test:
	$(PYTHON) -m unittest discover -s tests -v

check: hygiene lint test

preflight:
	$(PYTHON) harness/scripts/run_remote_bench.py --mode host-health --label $(LABEL)

bench:
	$(PYTHON) harness/scripts/run_remote_bench.py --mode bench --label $(LABEL) --jfr-seconds $(JFR_SECONDS)
