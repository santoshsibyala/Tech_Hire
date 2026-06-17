.DEFAULT_GOAL := help
VENV = .venv/bin

.PHONY: help install pipeline scrape clean-data embed api frontend dev

help:
	@echo ""
	@echo "TechHire Intel"
	@echo ""
	@echo "  make install     Set up Python venv + install npm packages"
	@echo "  make pipeline    Run full data pipeline: scrape → clean → embed"
	@echo "  make scrape      Fetch job postings from RemoteOK API"
	@echo "  make clean-data  Strip HTML, infer categories, normalize"
	@echo "  make embed       Embed jobs into ChromaDB (re-embeds from scratch)"
	@echo "  make api         Start FastAPI server on port 8000"
	@echo "  make frontend    Start React dev server on port 5173"
	@echo "  make dev         Start both API and frontend together"
	@echo ""

install:
	python3.12 -m venv .venv
	$(VENV)/pip install --upgrade pip -q
	$(VENV)/pip install -r requirements.txt
	cd frontend && npm install

scrape:
	$(VENV)/python scraper/scrape_jobs.py

clean-data:
	$(VENV)/python pipeline/clean.py

embed:
	rm -rf chroma_db/
	$(VENV)/python pipeline/embed.py

pipeline: scrape clean-data embed
	@echo ""
	@echo "Pipeline complete. Run 'make dev' to start the app."

api:
	$(VENV)/uvicorn api.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

dev:
	@echo "Starting API on :8000 and frontend on :5173 ..."
	@$(VENV)/uvicorn api.main:app --port 8000 & \
	 cd frontend && npm run dev
