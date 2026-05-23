# Properati Tracker

> Real-estate intelligence for Buenos Aires — scrape, store, and analyse CABA apartment listings from a single command.

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue?logo=python&logoColor=white)
![Playwright](https://img.shields.io/badge/playwright-1.44-brightgreen?logo=playwright)
![Streamlit](https://img.shields.io/badge/streamlit-1.35-FF4B4B?logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/sqlite-3-003B57?logo=sqlite&logoColor=white)
![Pandas](https://img.shields.io/badge/pandas-2.2-150458?logo=pandas)
![Tests](https://img.shields.io/badge/tests-26%20passing-success)
![License: MIT](https://img.shields.io/badge/license-MIT-yellow)

---

## What it does

Properati Tracker scrapes apartment listings from ZonaProp and Argenprop daily, stores them in a local SQLite database, and serves an interactive Streamlit dashboard with price/m² evolution by neighbourhood, new-listing alerts, and a filterable search with one-click CSV export.

---

## Screenshot

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  🏠 Properati Tracker           │  Overview                                  │
│  ─────────────────────────────  │  ┌──────────┐ ┌──────────┐ ┌───────────┐  │
│  Navigate                       │  │  1,247   │ │    23    │ │  $142,800 │  │
│  ● Overview                     │  │ Listings │ │  New/day │ │  Avg USD  │  │
│  ○ By Neighborhood              │  └──────────┘ └──────────┘ └───────────┘  │
│  ○ Price Evolution              │                                            │
│  ○ Search                       │  New Listings Today ─────────────────────  │
│  ─────────────────────────────  │  Palermo   │ 2BR 65m²  │  USD 128,000     │
│  [Refresh Data]                 │  Recoleta  │ 3BR 90m²  │  USD 245,000     │
│  Active listings: 1,247         │  Belgrano  │ 1BR 42m²  │   USD 89,500     │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Library | Purpose |
|-------|---------|---------|
| Scraping | Playwright 1.44 | JS-rendered page rendering |
| Retry | Tenacity | Exponential backoff on failures |
| Storage | SQLite + SQLAlchemy 2.0 | ORM + repository pattern |
| ETL | Pandas 2.2 | Data transforms and analysis |
| Dashboard | Streamlit 1.35 | Interactive web UI |
| Charts | Plotly 5.22 | Bar charts, time series |
| Scheduling | APScheduler 3.10 | Daily cron-style runs |
| Config | python-dotenv | `.env`-based configuration |
| Testing | pytest 8.2 | 26 unit tests |

---

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/yourname/properati-tracker.git
cd properati-tracker

# 2. Create and activate a virtual environment
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# 3. Install dependencies and the Playwright browser
make install
# or manually:
pip install -r requirements.txt
playwright install chromium

# 4. Set up your environment
cp .env.example .env
# Edit .env if you need to change defaults
```

---

## Usage

### Run the scraper once

```bash
make scrape
# or:
python scripts/run_scraper.py
```

### Launch the dashboard

```bash
make dashboard
# or:
streamlit run dashboard/app.py
```

Open [http://localhost:8501](http://localhost:8501).

### Start the daily scheduler (runs at 06:00 UTC by default)

```bash
make schedule
# or:
python scripts/scheduler.py
```

Control timing via `.env`:
```
SCRAPE_HOUR=8
SCRAPE_MINUTE=30
```

### Run tests

```bash
make test
# or:
pytest tests/ -v
```

---

## Architecture

```
properati-tracker/
│
├── scraper/               # One Playwright-based module per source
│   ├── base.py            # Abstract base: browser lifecycle, anti-bot, retry
│   ├── utils.py           # User-agent pool, delays, number parsers
│   ├── zonaprop.py        # ZonaProp — CABA departamentos en venta (USD)
│   └── argenprop.py       # Argenprop — CABA departamentos en venta
│
├── pipeline/              # ETL stages
│   ├── cleaner.py         # Validate & normalise raw dicts
│   ├── deduplicator.py    # Remove (source, source_id) duplicates
│   └── enricher.py        # Compute price_per_m2_usd
│
├── db/                    # Persistence layer
│   ├── models.py          # SQLAlchemy ORM: Listing + PriceHistory
│   ├── database.py        # Engine, session factory, context manager
│   └── repository.py      # CRUD + upsert + price history recording
│
├── dashboard/             # Streamlit application
│   ├── app.py             # Entry point, routing, caching
│   └── views/
│       ├── overview.py    # KPI cards + new-today table
│       ├── by_neighborhood.py  # Bar charts + summary table
│       ├── price_evolution.py  # Time-series for selected listing
│       └── search.py      # Filterable table + CSV export
│
├── scripts/               # CLI entry points
│   ├── run_scraper.py     # One-shot pipeline run
│   ├── run_dashboard.py   # Streamlit launcher
│   └── scheduler.py       # APScheduler daily runner
│
└── tests/                 # 26 pytest tests (no mocking of DB)
    ├── conftest.py
    ├── test_cleaner.py
    ├── test_deduplicator.py
    ├── test_repository.py
    └── test_enricher.py
```

### Data flow

```
[ZonaProp]──┐                              ┌──[listings table]
            ├──► scrape ──► clean ──► dedup ──► enrich ──► upsert ──┤
[Argenprop]─┘                              └──[price_history table]
                                                      │
                                               [Streamlit dashboard]
                                                      │
                                        Overview │ Neighborhoods │
                                        Price Evolution │ Search
```

---

## Configuration reference

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///properati.db` | SQLAlchemy connection string |
| `LOG_LEVEL` | `INFO` | Python logging level |
| `LOG_FILE` | `logs/scraper.log` | Log output file |
| `SCRAPE_DELAY_MIN` | `2` | Min seconds between page loads |
| `SCRAPE_DELAY_MAX` | `6` | Max seconds between page loads |
| `MAX_RETRIES` | `3` | Playwright retry attempts per page |
| `MAX_PAGES` | `10` | Max pagination pages per source |
| `HEADLESS` | `true` | Run Chromium headless |
| `SCRAPE_HOUR` | `6` | Scheduler UTC hour |
| `SCRAPE_MINUTE` | `0` | Scheduler UTC minute |
| `DASHBOARD_PORT` | `8501` | Streamlit server port |

---

## Roadmap

- [ ] Add Properati.com as a third source
- [ ] Telegram / email alerts for new listings matching saved filters
- [ ] Price-drop notifications (configurable threshold %)
- [ ] Neighbourhood polygon map (Folium / Mapbox GL)
- [ ] Historical average price trend chart per neighbourhood
- [ ] Docker Compose setup for zero-dependency local deployment
- [ ] PostgreSQL support for multi-user production deployments

---

## License

MIT — see [LICENSE](LICENSE).
