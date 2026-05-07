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
                ├── app/ui/          (PyQt5 pages/dialogs/charts)
                └── app/api_server.py (REST API on 127.0.0.1:8712)
```

Data flow: `Page → Service → Repository → SQLite → model objects → UI`

## Key structure

| Path | Purpose |
|---|---|
| `main.py` | Entry point — do not move/rename |
| `app/api_server.py` | REST API: `POST /api/transaction`, `GET /api/accounts`, `GET /api/balance` |
| `app/database/connection.py` | Singleton `DatabaseConnection` |
| `app/database/schema.py` | DDL + seed data (categories) |
| `app/database/repository.py` | All SQL queries |
| `app/models/` | Dataclasses: `Ledger`, `Account`, `Category`, `Transaction`, `RecurringTransaction`, `Budget`, `BudgetTracking` |
| `app/services/` | `TransactionService`, `RecurringService`, `BudgetService`, `StatsService` |
| `app/ui/` | 6 pages in `QStackedWidget`, 7 dialogs, 6 chart types |
| `app/resources/styles/main.qss` | Global stylesheet (Chinese font stack) |
| `data/` | Runtime SQLite DB (`.gitignore`d) |

## Important facts

- **No build/package config** (`setup.py`/`pyproject.toml`). No tests. No lint/format/CI.
- **All UI text is Chinese (Simplified)**. English strings in code are implementation details, not user-facing.
- **DB auto-creates** on first run with a default category hierarchy. Work happens against `data/money_manager.db`.
- **Ledger management removed** — all transactions use a single default ledger internally.
- **Account types**: `demand_deposit` / `time_deposit` / `ewallet` / `cash`
- **Transaction types**: `income` / `expense` / `transfer` (default: expense)
- **Recurring frequencies**: `daily` / `weekly` / `monthly` / `quarterly` / `yearly` (with interval multiplier)
- **Budget periods**: `daily` / `weekly` / `monthly` / `yearly` (with period-to-period carry-over)
- **Categories** are hierarchical (parent/child via `parent_id`), typed as `income` or `expense`.
- **Services dict**: pages receive a shared `services` dict with keys `transaction`, `recurring`, `budget`, `stats`, `repo`, `ledger_id`.
- **`StatsService.total_assets()`**: can return `None` if no accounts exist — callers handle gracefully.
- **`RecurringService.check_due()`**: generates `Transaction` rows from due recurring templates. Called on a 1-hour timer.

## Dialog behaviors

| Dialog | Key behaviors |
|---|---|
| `TransactionDialog` | Type dropdown (income/expense/transfer). Category auto-switches with type. Transfer hides category, shows "to account". Amount starts at 0. Tags are checkable. |
| `RecurringDialog` | Type dropdown (no transfer). Date field labeled "下一次交易时间". Amount starts at 0. Category reloads on type change. |
| `AccountDialog` | Initial balance starts at 0 (not 0.01). |
| `BudgetDialog` | Category combo includes both expense and income categories. |

## Chart features

- **All charts** support 按月/按周/按日 granularity via a `period` dropdown.
- **Date alignment buttons** (今日/本周/本月) auto-set the date range.
- **Auto-refresh**: chart re-renders on any filter change (date, period, account, tab switch).
- **Predicted transactions**: future recurring transactions are shown with dashed/transparent styling, avoiding double-count with real transactions.
- **Heatmap**: shows monthly spending intensity by day.

### Chart files

| File | Chart | Period support |
|---|---|---|
| `app/ui/charts/stacked_area_chart.py` | Stacked area (expense categories) | monthly/weekly/daily |
| `app/ui/charts/profit_loss_chart.py` | Income vs expense bar chart | monthly/weekly/daily |
| `app/ui/charts/trend_chart.py` | Net asset trend line | monthly/weekly/daily |
| `app/ui/charts/pie_chart.py` | Expense category pie | N/A (aggregate) |
| `app/ui/charts/heatmap_chart.py` | Monthly heatmap | N/A (monthly) |

## Budget carry-over

`BudgetService` supports carry-over between periods:
- **Unused amount** from a period carries forward to the next (increases effective budget).
- **Overspent amount** is deducted from the next period's budget.
- Carry-over is computed dynamically by looking at the previous period's tracking record.

## Dashboard layout

1. Title row
2. Stat cards (总资产, 本月收入, 本月支出, 净盈亏)
3. Budget card (shortest-period active budget with progress bar)
4. Account cards (grid of account balances)
5. Recent transactions table (last 10)

## Network API

The API server starts automatically on `127.0.0.1:8712` (daemon thread).

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/transaction` | Create transaction. Body: `{"account_id": int, "amount": float, "type": "income\|expense\|transfer", "transaction_date": "YYYY-MM-DD", "category_id": int?, "to_account_id": int?, "description": str?}` |
| `GET` | `/api/accounts` | List all accounts with balances |
| `GET` | `/api/balance` | Total assets + account balances. Optional `?account_id=N` filter. |

CORS headers are included for cross-origin requests.

## Stylesheet notes

- `main.qss` defines global font stack and widget-level styles.
- All table headers use `#E8ECF1` background (distinct from page background `#F5F6FA`).
- Selected table rows use `#4A90D9` background with white text (including alternating rows).
- Amount colors: expense `#E74C3C`, income `#27AE60`, transfer `#4A90D9`.

## Conventions

- Imports: standard library → third-party → local (separated by blank lines)
- SQL: lowercase keywords, uppercase SQL functions
- Model files include a `*_LABELS` dict and a `get_*_label()` helper for Chinese display strings
