# MoneyManager — Agent Guide

## Quick start

```powershell
pip install -r requirements.txt
python main.py
```

## Architecture

```
main.py  →  app/main_window.py
                ├── app/database/    (SQLite, singleton connection, WAL mode)
                ├── app/models/      (dataclasses)
                ├── app/services/    (business logic layer)
                └── app/ui/          (PyQt5 pages/dialogs/charts)
```

Data flow: `Page → Service → Repository → SQLite → model objects → UI`

## Key structure

| Path | Purpose |
|---|---|
| `main.py` | Entry point — do not move/rename |
| `app/database/connection.py` | Singleton `DatabaseConnection` |
| `app/database/schema.py` | DDL + seed data (default ledger, categories) |
| `app/database/repository.py` | All SQL queries |
| `app/models/` | Dataclasses: `Ledger`, `Account`, `Category`, `Transaction`, `RecurringTransaction`, `Budget`, `BudgetTracking` |
| `app/services/` | `TransactionService`, `RecurringService`, `BudgetService`, `StatsService` |
| `app/ui/` | 6 pages in `QStackedWidget`, 7 dialogs, 6 chart types |
| `app/resources/styles/main.qss` | Global stylesheet (Chinese font stack) |
| `data/` | Runtime SQLite DB (`.gitignore`d) |

## Important facts

- **No build/package config** (`setup.py`/`pyproject.toml`). No tests. No lint/format/CI.
- **All UI text is Chinese (Simplified)**. English strings in code are implementation details, not user-facing.
- **DB auto-creates** on first run with a default ledger and category hierarchy. Work happens against `data/money_manager.db`.
- **Account types**: `demand_deposit` / `time_deposit` / `ewallet` / `cash`
- **Transaction types**: `income` / `expense` / `transfer`
- **Recurring frequencies**: `daily` / `weekly` / `monthly` / `quarterly` / `yearly` (with interval multiplier)
- **Budget periods**: `daily` / `weekly` / `monthly` / `yearly`
- **Categories** are hierarchical (parent/child via `parent_id`), typed as `income` or `expense`.
- **Services dict**: pages receive a shared `services` dict with keys `transaction`, `recurring`, `budget`, `stats`.
- **`StatsService.total_assets()`**: can return `None` if no accounts exist — callers handle gracefully.
- **`RecurringService.check_due()`**: generates `Transaction` rows from due recurring templates. Called on a 1-hour timer.

## Conventions

- Imports: standard library → third-party → local (separated by blank lines)
- SQL: lowercase keywords, uppercase SQL functions
- Model files include a `*_LABELS` dict and a `get_*_label()` helper for Chinese display strings
