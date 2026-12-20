.PHONY: samples test dev build sam-validate

samples:
	python3 scripts/generate_sample_audio.py

test:
	cd backend && uv run --python 3.12 pytest -v

dev:
	cd frontend && npm run dev

build:
	cd frontend && npm run typecheck && npm run build

sam-validate:
	cd backend && sam validate --template template.yaml --lint

deploy-backend:
	cd backend && sam build && sam deploy --guided
