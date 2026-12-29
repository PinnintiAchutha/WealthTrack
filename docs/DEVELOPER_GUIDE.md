# Developer Guide

## Coding Standards
- Follow PEP 8, SOLID, and DRY principles.
- Keep business logic inside `services.py` and out of views/templates.
- Use type hints and concise docstrings on all public classes and methods.
- Wrap multi-table financial mutations in `@transaction.atomic` and use `select_for_update()` for balance updates.
- Never introduce external API keys or paid third-party service dependencies.

## Linting & Type Checking
```bash
ruff check .
mypy .
```
