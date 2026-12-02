.PHONY: validate stats test build-web serve

PYTHON ?= python3

validate:
	$(PYTHON) tools/guokao_cli.py validate

stats:
	$(PYTHON) tools/guokao_cli.py stats

build-web:
	$(PYTHON) tools/build_quiz_app.py

serve: build-web
	$(PYTHON) -m http.server 8088 --directory web

test:
	PYTHONPATH=. $(PYTHON) -m pytest -q
