# Operations & Troubleshooting Runbook — WealthTrack

## 1. Local Startup
```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## 2. Management Commands
- **Process Recurring Transactions**:
  ```bash
  python manage.py process_recurring
  ```
- **Sync Budget & Goal Alerts**:
  ```bash
  python manage.py sync_alerts
  ```

## 3. Backup & Restore
- **Export Full JSON Backup**: Navigate to **Reports -> Full JSON Backup** or `GET /reports/export/backup/`.
- **Restore Backup**: Upload the exported `.json` file via **Reports -> Restore JSON Backup**.

## 4. Running Tests & Quality Checks
- **Full Test Suite**:
  ```bash
  python -m pytest -q
  ```
- **Coverage Report**:
  ```bash
  python -m pytest --cov=. --cov-report=term-missing
  ```
- **Linting (Ruff)**:
  ```bash
  python -m ruff check .
  ```

## 5. Common Troubleshooting
- **Missing Migrations**: Run `python manage.py makemigrations --check --dry-run` and `python manage.py migrate`.
- **Static Files in Production**: Run `python manage.py collectstatic --noinput` before starting Gunicorn/Waitress.
- **SQLite Lock Under Concurrent Writes**: For multi-user production deployments, configure `DATABASE_URL` to use PostgreSQL.
