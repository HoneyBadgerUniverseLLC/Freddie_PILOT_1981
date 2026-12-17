PYTHON ?= .venv/bin/python
.PHONY: build test demo
build:
	$(PYTHON) build_4k.py
	cmp build/Freddie-PILOT-1981-4K-Repaired.ptp dist/Freddie-PILOT-1981-4K-Repaired.ptp
test: build
	$(PYTHON) test_4k.py
demo:
	$(PYTHON) run_4k.py --demo-only
