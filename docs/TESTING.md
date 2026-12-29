# Testing Guide

WealthTrack uses **Pytest**, **pytest-django**, and **Coverage.py**.

## Running the Test Suite
```bash
python -m pytest
```

## Running With Coverage
```bash
python -m pytest --cov=. --cov-report=term-missing
```

## Test Markers
- `unit`: Pure unit tests (validators, math, calculators, forecasting)
- `integration`: Database, service, and Django view tests
- `api`: DRF REST API endpoint tests
- `security`: Authentication, RBAC, IDOR isolation, and CSV injection tests
