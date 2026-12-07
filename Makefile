.PHONY: install run test all

install:
	pip install -r requirements.txt

run:
	python -m src.pipeline

test:
	pytest -q

all: install run test
