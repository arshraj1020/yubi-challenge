PYTHON ?= python3
.PHONY: run test benchmark
run:
	$(PYTHON) -m src.main data/sample.json
test:
	$(PYTHON) -m unittest discover -s tests -v
benchmark:
	$(PYTHON) -m src.benchmark
