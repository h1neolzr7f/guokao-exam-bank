.PHONY: test stats validate

test:
	PYTHONPATH=. pytest -q

stats:
	python3 tools/guokao_cli.py stats

validate:
	python3 tools/guokao_cli.py validate
