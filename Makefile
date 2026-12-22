PYTHON ?= python3.11

.PHONY: install test extract clean

install:
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m pytest -q

extract:
	$(PYTHON) -m extractor.cli samples -o outputs

clean:
	rm -rf outputs/*.txt outputs/manifest.json .pytest_cache
