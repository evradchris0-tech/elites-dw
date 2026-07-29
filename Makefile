# Raccourcis du projet. `make` n'est pas installé sur la machine de dev (Windows) :
# ces cibles documentent les commandes et servent en CI / sur une machine avec make.
# En local, lancer directement la commande de droite (ou la CLI Typer une fois M7 fait).
.PHONY: install lint format test test-unit test-integration etl db-init hooks

install:
	python -m pip install -r requirements.txt

# Reconstruit tout l'entrepôt de zéro (M7) : init-db -> ingest -> transform -> load -> quality.
etl:
	python -m src.cli all

lint:
	ruff check .

format:
	ruff format .

test:
	pytest

test-unit:
	pytest tests/unit

test-integration:
	pytest tests/integration

db-init:
	psql -U postgres -c "CREATE DATABASE elites_dw;" || true
	psql -U postgres -d elites_dw -f sql/01_tables.sql

hooks:
	pre-commit install
