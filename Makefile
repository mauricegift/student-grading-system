install:
	python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
run:
	.venv/bin/uvicorn app.main:app --reload
migrate:
	.venv/bin/alembic upgrade head
test:
	.venv/bin/pytest -q
seed:
	.venv/bin/python -m scripts.seed
