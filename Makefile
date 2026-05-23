.PHONY: install scrape schedule dashboard test lint clean

install:
	pip install -r requirements.txt
	playwright install chromium

scrape:
	python scripts/run_scraper.py

schedule:
	python scripts/scheduler.py

dashboard:
	streamlit run dashboard/app.py

test:
	pytest tests/ -v --tb=short

lint:
	ruff check . || true

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	rm -f *.db logs/*.log
