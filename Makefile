.RECIPEPREFIX := >
.PHONY: install test lint run

install:
> pip install -r requirements.txt
> pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

test:
> pytest -q

lint:
> ruff check src tests
> bandit -q -r src

run:
> uvicorn src.api.main:app --reload
