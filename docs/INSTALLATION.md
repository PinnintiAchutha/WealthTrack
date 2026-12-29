# Installation Guide

## Prerequisites
- Python 3.12+
- Git
- (Optional) Docker & Docker Compose for PostgreSQL production setup

## Local Development Setup
```bash
git clone https://github.com/PinnintiAchutha/WealthTrack.git
cd WealthTrack
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_categories
# Optional: seed 6 months of demo data (demo@wealthtrack.local / WealthTrack@2026)
python manage.py seed_demo_data
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser. Zero external API keys are required.
