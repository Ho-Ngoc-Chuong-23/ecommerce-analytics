# Windows without make: run the commands under each target by hand (see README).
.PHONY: install data warehouse analyse all test lint clean

install:
	pip install -r requirements.txt

data:
	python src/generate_data.py --seed 42 --customers 12000

warehouse:
	python src/build_warehouse.py

analyse:
	python src/ab_test.py
	python src/make_report.py

all: data warehouse analyse

test:
	python -m pytest -q

lint:
	ruff check .

clean:
	rm -f data/raw/*.csv data/warehouse.duckdb reports/tables/* reports/insights.md docs/images/*.png
