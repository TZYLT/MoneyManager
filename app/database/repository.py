import sqlite3
from typing import Optional, List
from datetime import datetime, date

from ..models import (
    Ledger, Account, Category, Transaction,
    RecurringTransaction, Budget, BudgetTracking
)


def _row_to_ledger(row: sqlite3.Row) -> Ledger:
    return Ledger(
        id=row['id'], name=row['name'], currency=row['currency'],
        description=row['description'], created_at=row['created_at'],
        updated_at=row['updated_at']
    )


def _row_to_account(row: sqlite3.Row) -> Account:
    return Account(
        id=row['id'], ledger_id=row['ledger_id'], name=row['name'],
        type=row['type'], initial_balance=row['initial_balance'],
        current_balance=row['current_balance'], icon=row['icon'],
        color=row['color'], sort_order=row['sort_order'],
        is_archived=bool(row['is_archived']), created_at=row['created_at']
    )


def _row_to_category(row: sqlite3.Row) -> Category:
    return Category(
        id=row['id'], ledger_id=row['ledger_id'], parent_id=row['parent_id'],
        name=row['name'], type=row['type'], icon=row['icon'],
        color=row['color'], sort_order=row['sort_order']
    )


def _safe_row_has(cols, name):
    return name in cols


def _row_to_transaction(row: sqlite3.Row) -> Transaction:
    cols = row.keys() if hasattr(row, 'keys') else []
    return Transaction(
        id=row['id'], ledger_id=row['ledger_id'],
        account_id=row['account_id'], to_account_id=row['to_account_id'],
        category_id=row['category_id'], type=row['type'],
        amount=row['amount'], transaction_date=row['transaction_date'],
        description=row['description'],
        tags=row['tags'] if _safe_row_has(cols, 'tags') else '[]',
        attachment_path=row['attachment_path'] if _safe_row_has(cols, 'attachment_path') else '',
        created_at=row['created_at'], updated_at=row['updated_at'],
        account_name=row['account_name'] if _safe_row_has(cols, 'account_name') else '',
        to_account_name=row['to_account_name'] if _safe_row_has(cols, 'to_account_name') else '',
        category_name=row['category_name'] if _safe_row_has(cols, 'category_name') else ''
    )


def _row_to_recurring(row: sqlite3.Row) -> RecurringTransaction:
    cols = row.keys() if hasattr(row, 'keys') else []
    return RecurringTransaction(
        id=row['id'], ledger_id=row['ledger_id'],
        account_id=row['account_id'], category_id=row['category_id'],
        type=row['type'], amount=row['amount'],
        frequency=row['frequency'], interval_value=row['interval_value'],
        start_date=row['start_date'], end_date=row['end_date'],
        next_date=row['next_date'], description=row['description'],
        is_active=bool(row['is_active']), created_at=row['created_at'],
        account_name=row['account_name'] if _safe_row_has(cols, 'account_name') else '',
        category_name=row['category_name'] if _safe_row_has(cols, 'category_name') else ''
    )


def _row_to_budget(row: sqlite3.Row) -> Budget:
    return Budget(
        id=row['id'], ledger_id=row['ledger_id'],
        category_id=row['category_id'], period=row['period'],
        amount=row['amount'], start_date=row['start_date'],
        end_date=row['end_date'], note=row['note'],
        is_active=bool(row['is_active']), created_at=row['created_at']
    )


def _row_to_budget_tracking(row: sqlite3.Row) -> BudgetTracking:
    return BudgetTracking(
        id=row['id'], budget_id=row['budget_id'],
        period_start=row['period_start'], period_end=row['period_end'],
        actual_amount=row['actual_amount']
    )


class Repository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    # ─── Ledger ───────────────────────────────────────────

    def create_ledger(self, name: str, currency: str = 'CNY', description: str = '') -> Ledger:
        c = self.conn.execute(
            "INSERT INTO ledgers (name, currency, description) VALUES (?, ?, ?)",
            (name, currency, description)
        )
        self.conn.commit()
        return self.get_ledger(c.lastrowid)

    def get_ledger(self, ledger_id: int) -> Optional[Ledger]:
        row = self.conn.execute(
            "SELECT * FROM ledgers WHERE id = ?", (ledger_id,)
        ).fetchone()
        return _row_to_ledger(row) if row else None

    def get_all_ledgers(self) -> List[Ledger]:
        rows = self.conn.execute(
            "SELECT * FROM ledgers ORDER BY id"
        ).fetchall()
        return [_row_to_ledger(r) for r in rows]

    def update_ledger(self, ledger: Ledger) -> Ledger:
        self.conn.execute(
            "UPDATE ledgers SET name=?, currency=?, description=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (ledger.name, ledger.currency, ledger.description, ledger.id)
        )
        self.conn.commit()
        return self.get_ledger(ledger.id)

    def delete_ledger(self, ledger_id: int):
        self.conn.execute("DELETE FROM ledgers WHERE id = ?", (ledger_id,))
        self.conn.commit()

    # ─── Account ──────────────────────────────────────────

    def create_account(self, account: Account) -> Account:
        c = self.conn.execute(
            "INSERT INTO accounts (ledger_id, name, type, initial_balance, current_balance, icon, color, sort_order) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (account.ledger_id, account.name, account.type,
             account.initial_balance, account.initial_balance,
             account.icon, account.color, account.sort_order)
        )
        self.conn.commit()
        return self.get_account(c.lastrowid)

    def get_account(self, account_id: int) -> Optional[Account]:
        row = self.conn.execute(
            "SELECT * FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()
        return _row_to_account(row) if row else None

    def get_accounts_by_ledger(self, ledger_id: int, include_archived: bool = False) -> List[Account]:
        query = "SELECT * FROM accounts WHERE ledger_id = ?"
        params = [ledger_id]
        if not include_archived:
            query += " AND is_archived = 0"
        query += " ORDER BY sort_order, id"
        rows = self.conn.execute(query, params).fetchall()
        return [_row_to_account(r) for r in rows]

    def update_account(self, account: Account) -> Account:
        self.conn.execute(
            "UPDATE accounts SET name=?, type=?, initial_balance=?, "
            "icon=?, color=?, sort_order=?, is_archived=? WHERE id=?",
            (account.name, account.type, account.initial_balance,
             account.icon, account.color, account.sort_order,
             int(account.is_archived), account.id)
        )
        self.conn.commit()
        return self.get_account(account.id)

    def update_account_balance(self, account_id: int):
        self.conn.execute(
            """UPDATE accounts SET current_balance = initial_balance + (
                SELECT COALESCE(SUM(CASE
                    WHEN type = 'income' THEN amount
                    WHEN type = 'expense' THEN -amount
                    WHEN type = 'transfer' AND account_id = ? THEN -amount
                    ELSE 0
                END), 0) FROM transactions WHERE account_id = ?
            ) + (
                SELECT COALESCE(SUM(amount), 0) FROM transactions
                WHERE to_account_id = ? AND type = 'transfer'
            ) WHERE id = ?""",
            (account_id, account_id, account_id, account_id)
        )
        self.conn.commit()

    def delete_account(self, account_id: int):
        self.conn.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
        self.conn.commit()

    # ─── Category ─────────────────────────────────────────

    def create_category(self, category: Category) -> Category:
        c = self.conn.execute(
            "INSERT INTO categories (ledger_id, parent_id, name, type, icon, color, sort_order) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (category.ledger_id, category.parent_id, category.name,
             category.type, category.icon, category.color, category.sort_order)
        )
        self.conn.commit()
        return self.get_category(c.lastrowid)

    def get_category(self, category_id: int) -> Optional[Category]:
        row = self.conn.execute(
            "SELECT * FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        return _row_to_category(row) if row else None

    def get_categories_by_ledger(self, ledger_id: int, cat_type: str = None) -> List[Category]:
        query = "SELECT * FROM categories WHERE ledger_id = ?"
        params = [ledger_id]
        if cat_type:
            query += " AND type = ?"
            params.append(cat_type)
        query += " ORDER BY type, sort_order, id"
        rows = self.conn.execute(query, params).fetchall()
        return [_row_to_category(r) for r in rows]

    def get_root_categories(self, ledger_id: int, cat_type: str = None) -> List[Category]:
        query = "SELECT * FROM categories WHERE ledger_id = ? AND parent_id IS NULL"
        params = [ledger_id]
        if cat_type:
            query += " AND type = ?"
            params.append(cat_type)
        query += " ORDER BY sort_order, id"
        rows = self.conn.execute(query, params).fetchall()
        return [_row_to_category(r) for r in rows]

    def get_child_categories(self, parent_id: int) -> List[Category]:
        rows = self.conn.execute(
            "SELECT * FROM categories WHERE parent_id = ? ORDER BY sort_order, id",
            (parent_id,)
        ).fetchall()
        return [_row_to_category(r) for r in rows]

    def update_category(self, category: Category) -> Category:
        self.conn.execute(
            "UPDATE categories SET name=?, parent_id=?, type=?, icon=?, color=?, sort_order=? WHERE id=?",
            (category.name, category.parent_id, category.type,
             category.icon, category.color, category.sort_order, category.id)
        )
        self.conn.commit()
        return self.get_category(category.id)

    def delete_category(self, category_id: int):
        children = self.get_child_categories(category_id)
        for child in children:
            self.delete_category(child.id)
        self.conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        self.conn.commit()

    # ─── Tags ─────────────────────────────────────────────

    def create_tag(self, ledger_id: int, name: str, color: str = '#999999') -> Optional[int]:
        try:
            c = self.conn.execute(
                "INSERT OR IGNORE INTO tags (ledger_id, name, color) VALUES (?, ?, ?)",
                (ledger_id, name, color)
            )
            self.conn.commit()
            return c.lastrowid
        except sqlite3.IntegrityError:
            row = self.conn.execute(
                "SELECT id FROM tags WHERE ledger_id = ? AND name = ?", (ledger_id, name)
            ).fetchone()
            return row['id'] if row else None

    def get_tags_by_ledger(self, ledger_id: int):
        rows = self.conn.execute(
            "SELECT * FROM tags WHERE ledger_id = ? ORDER BY name", (ledger_id,)
        ).fetchall()
        return [dict(r) for r in rows]

    def delete_tag(self, tag_id: int):
        self.conn.execute("DELETE FROM tags WHERE id = ?", (tag_id,))
        self.conn.commit()

    # ─── Transaction ──────────────────────────────────────

    def create_transaction(self, t: Transaction) -> Transaction:
        c = self.conn.execute(
            """INSERT INTO transactions
               (ledger_id, account_id, to_account_id, category_id, type,
                amount, transaction_date, description, attachment_path)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (t.ledger_id, t.account_id, t.to_account_id, t.category_id,
             t.type, t.amount, t.transaction_date, t.description,
             t.attachment_path)
        )
        txn_id = c.lastrowid

        if t.type == 'transfer':
            self.update_account_balance(t.account_id)
            self.update_account_balance(t.to_account_id)
        else:
            self.update_account_balance(t.account_id)

        self.conn.commit()
        return self.get_transaction(txn_id)

    def get_transaction(self, txn_id: int) -> Optional[Transaction]:
        row = self.conn.execute(
            """SELECT t.*,
                      a.name AS account_name,
                      ta.name AS to_account_name,
                      c.name AS category_name
               FROM transactions t
               LEFT JOIN accounts a ON t.account_id = a.id
               LEFT JOIN accounts ta ON t.to_account_id = ta.id
               LEFT JOIN categories c ON t.category_id = c.id
               WHERE t.id = ?""", (txn_id,)
        ).fetchone()
        return _row_to_transaction(row) if row else None

    def get_transactions(
        self, ledger_id: int,
        start_date: str = None, end_date: str = None,
        account_id: int = None, category_id: int = None,
        txn_type: str = None,
        search: str = None,
        limit: int = 200, offset: int = 0
    ) -> List[Transaction]:
        query = """
            SELECT t.*, a.name AS account_name,
                   ta.name AS to_account_name, c.name AS category_name
            FROM transactions t
            LEFT JOIN accounts a ON t.account_id = a.id
            LEFT JOIN accounts ta ON t.to_account_id = ta.id
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.ledger_id = ?
        """
        params = [ledger_id]

        if start_date:
            query += " AND t.transaction_date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND t.transaction_date <= ?"
            params.append(end_date)
        if account_id:
            query += " AND (t.account_id = ? OR t.to_account_id = ?)"
            params.extend([account_id, account_id])
        if category_id:
            query += " AND t.category_id = ?"
            params.append(category_id)
        if txn_type:
            query += " AND t.type = ?"
            params.append(txn_type)
        if search:
            query += " AND t.description LIKE ?"
            params.append(f'%{search}%')

        query += " ORDER BY t.transaction_date DESC, t.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = self.conn.execute(query, params).fetchall()
        return [_row_to_transaction(r) for r in rows]

    def get_transaction_count(
        self, ledger_id: int,
        start_date: str = None, end_date: str = None,
        account_id: int = None, category_id: int = None,
        txn_type: str = None, search: str = None
    ) -> int:
        query = "SELECT COUNT(*) FROM transactions t WHERE t.ledger_id = ?"
        params = [ledger_id]

        if start_date:
            query += " AND t.transaction_date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND t.transaction_date <= ?"
            params.append(end_date)
        if account_id:
            query += " AND (t.account_id = ? OR t.to_account_id = ?)"
            params.extend([account_id, account_id])
        if category_id:
            query += " AND t.category_id = ?"
            params.append(category_id)
        if txn_type:
            query += " AND t.type = ?"
            params.append(txn_type)
        if search:
            query += " AND t.description LIKE ?"
            params.append(f'%{search}%')

        row = self.conn.execute(query, params).fetchone()
        return row[0] if row else 0

    def update_transaction(self, t: Transaction) -> Transaction:
        old = self.get_transaction(t.id)
        if not old:
            return None

        self.conn.execute(
            """UPDATE transactions SET account_id=?, to_account_id=?, category_id=?,
               type=?, amount=?, transaction_date=?, description=?, attachment_path=?,
               updated_at=CURRENT_TIMESTAMP WHERE id=?""",
            (t.account_id, t.to_account_id, t.category_id,
             t.type, t.amount, t.transaction_date, t.description,
             t.attachment_path, t.id)
        )

        affected = {old.account_id, old.to_account_id, t.account_id, t.to_account_id}
        for aid in affected:
            if aid:
                self.update_account_balance(aid)

        self.conn.commit()
        return self.get_transaction(t.id)

    def delete_transaction(self, txn_id: int):
        t = self.get_transaction(txn_id)
        if not t:
            return
        self.conn.execute("DELETE FROM transactions WHERE id = ?", (txn_id,))
        if t.type == 'transfer':
            self.update_account_balance(t.account_id)
            self.update_account_balance(t.to_account_id)
        else:
            self.update_account_balance(t.account_id)
        self.conn.commit()

    # ─── Recurring ────────────────────────────────────────

    def create_recurring(self, r: RecurringTransaction) -> RecurringTransaction:
        c = self.conn.execute(
            """INSERT INTO recurring_transactions
               (ledger_id, account_id, category_id, type, amount,
                frequency, interval_value, start_date, end_date, next_date, description)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (r.ledger_id, r.account_id, r.category_id, r.type, r.amount,
             r.frequency, r.interval_value, r.start_date, r.end_date,
             r.next_date, r.description)
        )
        self.conn.commit()
        return self.get_recurring(c.lastrowid)

    def get_recurring(self, recurring_id: int) -> Optional[RecurringTransaction]:
        row = self.conn.execute(
            """SELECT r.*, a.name AS account_name, c.name AS category_name
               FROM recurring_transactions r
               LEFT JOIN accounts a ON r.account_id = a.id
               LEFT JOIN categories c ON r.category_id = c.id
               WHERE r.id = ?""", (recurring_id,)
        ).fetchone()
        return _row_to_recurring(row) if row else None

    def get_recurring_by_ledger(self, ledger_id: int) -> List[RecurringTransaction]:
        rows = self.conn.execute(
            """SELECT r.*, a.name AS account_name, c.name AS category_name
               FROM recurring_transactions r
               LEFT JOIN accounts a ON r.account_id = a.id
               LEFT JOIN categories c ON r.category_id = c.id
               WHERE r.ledger_id = ? ORDER BY r.next_date""", (ledger_id,)
        ).fetchall()
        return [_row_to_recurring(r) for r in rows]

    def get_due_recurring(self, today: str) -> List[RecurringTransaction]:
        rows = self.conn.execute(
            """SELECT r.*, a.name AS account_name, c.name AS category_name
               FROM recurring_transactions r
               LEFT JOIN accounts a ON r.account_id = a.id
               LEFT JOIN categories c ON r.category_id = c.id
               WHERE r.is_active = 1 AND r.next_date <= ?
               AND (r.end_date IS NULL OR r.end_date >= ?)""",
            (today, today)
        ).fetchall()
        return [_row_to_recurring(r) for r in rows]

    def update_recurring(self, r: RecurringTransaction) -> RecurringTransaction:
        self.conn.execute(
            """UPDATE recurring_transactions SET account_id=?, category_id=?,
               type=?, amount=?, frequency=?, interval_value=?,
               start_date=?, end_date=?, next_date=?, description=?, is_active=?
               WHERE id=?""",
            (r.account_id, r.category_id, r.type, r.amount,
             r.frequency, r.interval_value, r.start_date, r.end_date,
             r.next_date, r.description, int(r.is_active), r.id)
        )
        self.conn.commit()
        return self.get_recurring(r.id)

    def delete_recurring(self, recurring_id: int):
        self.conn.execute(
            "DELETE FROM recurring_transactions WHERE id = ?", (recurring_id,)
        )
        self.conn.commit()

    # ─── Budget ───────────────────────────────────────────

    def create_budget(self, b: Budget) -> Budget:
        c = self.conn.execute(
            "INSERT INTO budgets (ledger_id, category_id, period, amount, start_date, end_date, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (b.ledger_id, b.category_id, b.period, b.amount,
             b.start_date, b.end_date, b.note)
        )
        self.conn.commit()
        return self.get_budget(c.lastrowid)

    def get_budget(self, budget_id: int) -> Optional[Budget]:
        row = self.conn.execute(
            "SELECT * FROM budgets WHERE id = ?", (budget_id,)
        ).fetchone()
        return _row_to_budget(row) if row else None

    def get_budgets_by_ledger(self, ledger_id: int) -> List[Budget]:
        rows = self.conn.execute(
            "SELECT * FROM budgets WHERE ledger_id = ? ORDER BY period, id",
            (ledger_id,)
        ).fetchall()
        return [_row_to_budget(r) for r in rows]

    def update_budget(self, b: Budget) -> Budget:
        self.conn.execute(
            "UPDATE budgets SET category_id=?, period=?, amount=?, "
            "start_date=?, end_date=?, note=?, is_active=? WHERE id=?",
            (b.category_id, b.period, b.amount, b.start_date,
             b.end_date, b.note, int(b.is_active), b.id)
        )
        self.conn.commit()
        return self.get_budget(b.id)

    def delete_budget(self, budget_id: int):
        self.conn.execute("DELETE FROM budget_tracking WHERE budget_id = ?", (budget_id,))
        self.conn.execute("DELETE FROM budgets WHERE id = ?", (budget_id,))
        self.conn.commit()

    def get_budget_tracking(self, budget_id: int, period_start: str, period_end: str) -> Optional[BudgetTracking]:
        row = self.conn.execute(
            "SELECT * FROM budget_tracking WHERE budget_id = ? AND period_start = ? AND period_end = ?",
            (budget_id, period_start, period_end)
        ).fetchone()
        return _row_to_budget_tracking(row) if row else None

    def upsert_budget_tracking(self, budget_id: int, period_start: str, period_end: str, actual_amount: float):
        existing = self.get_budget_tracking(budget_id, period_start, period_end)
        if existing:
            self.conn.execute(
                "UPDATE budget_tracking SET actual_amount = ? WHERE id = ?",
                (actual_amount, existing.id)
            )
        else:
            self.conn.execute(
                "INSERT INTO budget_tracking (budget_id, period_start, period_end, actual_amount) VALUES (?, ?, ?, ?)",
                (budget_id, period_start, period_end, actual_amount)
            )
        self.conn.commit()

    # ─── Statistics ───────────────────────────────────────

    def get_monthly_summary(self, ledger_id: int, year: int, month: int):
        start = f"{year:04d}-{month:02d}-01"
        if month == 12:
            end = f"{year+1:04d}-01-01"
        else:
            end = f"{year:04d}-{month+1:02d}-01"
        row = self.conn.execute(
            """SELECT
                   COALESCE(SUM(CASE WHEN type='income' THEN amount ELSE 0 END), 0) as total_income,
                   COALESCE(SUM(CASE WHEN type='expense' THEN amount ELSE 0 END), 0) as total_expense
               FROM transactions
               WHERE ledger_id = ? AND transaction_date >= ? AND transaction_date < ?""",
            (ledger_id, start, end)
        ).fetchone()
        return dict(row) if row else {'total_income': 0, 'total_expense': 0}

    def get_total_assets(self, ledger_id: int) -> float:
        row = self.conn.execute(
            "SELECT COALESCE(SUM(current_balance), 0) FROM accounts WHERE ledger_id = ? AND is_archived = 0",
            (ledger_id,)
        ).fetchone()
        return row[0] if row else 0.0

    def get_category_summary(self, ledger_id: int, start_date: str, end_date: str) -> List[dict]:
        rows = self.conn.execute(
            """SELECT c.id, c.name, c.parent_id, c.type,
                      COALESCE(SUM(t.amount), 0) as total
               FROM categories c
               LEFT JOIN transactions t ON t.category_id = c.id
                   AND t.transaction_date >= ? AND t.transaction_date <= ?
               WHERE c.ledger_id = ?
               GROUP BY c.id ORDER BY c.type, c.sort_order""",
            (start_date, end_date, ledger_id)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_daily_totals(self, ledger_id: int, start_date: str, end_date: str) -> List[dict]:
        rows = self.conn.execute(
            """SELECT transaction_date,
                      COALESCE(SUM(CASE WHEN type='income' THEN amount ELSE 0 END), 0) as income,
                      COALESCE(SUM(CASE WHEN type='expense' THEN amount ELSE 0 END), 0) as expense
               FROM transactions
               WHERE ledger_id = ? AND transaction_date >= ? AND transaction_date <= ?
               GROUP BY transaction_date ORDER BY transaction_date""",
            (ledger_id, start_date, end_date)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_account_balance_history(self, account_id: int, start_date: str, end_date: str) -> List[dict]:
        rows = self.conn.execute(
            """SELECT transaction_date, type, amount,
                      CASE
                          WHEN type='income' THEN amount
                          WHEN type='expense' THEN -amount
                          WHEN type='transfer' AND account_id = ? THEN -amount
                          WHEN type='transfer' AND to_account_id = ? THEN amount
                          ELSE 0
                      END as delta
               FROM transactions
               WHERE (account_id = ? OR to_account_id = ?)
               AND transaction_date >= ? AND transaction_date <= ?
               ORDER BY transaction_date, id""",
            (account_id, account_id, account_id, account_id, start_date, end_date)
        ).fetchall()
        return [dict(r) for r in rows]
