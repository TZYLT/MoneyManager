import sqlite3


class Schema:
    DDL = """
    CREATE TABLE IF NOT EXISTS ledgers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        currency TEXT DEFAULT 'CNY',
        description TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ledger_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        type TEXT CHECK(type IN ('demand_deposit','time_deposit','ewallet','cash')) NOT NULL,
        initial_balance REAL DEFAULT 0,
        current_balance REAL DEFAULT 0,
        icon TEXT DEFAULT '',
        color TEXT DEFAULT '#4A90D9',
        sort_order INTEGER DEFAULT 0,
        is_archived INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (ledger_id) REFERENCES ledgers(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ledger_id INTEGER NOT NULL,
        parent_id INTEGER,
        name TEXT NOT NULL,
        type TEXT CHECK(type IN ('income','expense')) NOT NULL,
        icon TEXT DEFAULT '',
        color TEXT DEFAULT '#999999',
        sort_order INTEGER DEFAULT 0,
        FOREIGN KEY (ledger_id) REFERENCES ledgers(id) ON DELETE CASCADE,
        FOREIGN KEY (parent_id) REFERENCES categories(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS tags (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ledger_id INTEGER NOT NULL,
        name TEXT NOT NULL UNIQUE,
        color TEXT DEFAULT '#999999',
        FOREIGN KEY (ledger_id) REFERENCES ledgers(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS transaction_tags (
        transaction_id INTEGER NOT NULL,
        tag_id INTEGER NOT NULL,
        PRIMARY KEY (transaction_id, tag_id),
        FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE,
        FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ledger_id INTEGER NOT NULL,
        account_id INTEGER NOT NULL,
        to_account_id INTEGER,
        category_id INTEGER,
        type TEXT CHECK(type IN ('income','expense','transfer')) NOT NULL,
        amount REAL NOT NULL CHECK(amount > 0),
        transaction_date DATE NOT NULL,
        description TEXT DEFAULT '',
        attachment_path TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (ledger_id) REFERENCES ledgers(id) ON DELETE CASCADE,
        FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE RESTRICT,
        FOREIGN KEY (to_account_id) REFERENCES accounts(id) ON DELETE RESTRICT,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS recurring_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ledger_id INTEGER NOT NULL,
        account_id INTEGER NOT NULL,
        category_id INTEGER,
        type TEXT CHECK(type IN ('income','expense')) NOT NULL,
        amount REAL NOT NULL CHECK(amount > 0),
        frequency TEXT CHECK(frequency IN ('daily','weekly','monthly','quarterly','yearly')) NOT NULL,
        interval_value INTEGER DEFAULT 1,
        start_date DATE NOT NULL,
        end_date DATE,
        next_date DATE,
        description TEXT DEFAULT '',
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (ledger_id) REFERENCES ledgers(id) ON DELETE CASCADE,
        FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE RESTRICT,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ledger_id INTEGER NOT NULL,
        category_id INTEGER,
        period TEXT CHECK(period IN ('daily','weekly','monthly','yearly')) NOT NULL,
        amount REAL NOT NULL CHECK(amount > 0),
        start_date DATE,
        end_date DATE,
        note TEXT DEFAULT '',
        is_active INTEGER DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (ledger_id) REFERENCES ledgers(id) ON DELETE CASCADE,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS budget_tracking (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        budget_id INTEGER NOT NULL,
        period_start DATE NOT NULL,
        period_end DATE NOT NULL,
        actual_amount REAL DEFAULT 0,
        FOREIGN KEY (budget_id) REFERENCES budgets(id) ON DELETE CASCADE
    );

    CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date);
    CREATE INDEX IF NOT EXISTS idx_transactions_account ON transactions(account_id);
    CREATE INDEX IF NOT EXISTS idx_transactions_ledger ON transactions(ledger_id);
    CREATE INDEX IF NOT EXISTS idx_categories_ledger ON categories(ledger_id);
    CREATE INDEX IF NOT EXISTS idx_accounts_ledger ON accounts(ledger_id);
    """

    DEFAULT_CATEGORIES = [
        ('income', None, '工资', 0),
        ('income', None, '奖金', 1),
        ('income', None, '兼职', 2),
        ('income', None, '投资收益', 3),
        ('income', None, '红包/礼金', 4),
        ('income', None, '其他收入', 5),
        ('expense', None, '餐饮', 0),
        ('expense', None, '交通', 1),
        ('expense', None, '购物', 2),
        ('expense', None, '住房', 3),
        ('expense', None, '娱乐', 4),
        ('expense', None, '医疗', 5),
        ('expense', None, '教育', 6),
        ('expense', None, '通讯', 7),
        ('expense', None, '人情社交', 8),
        ('expense', None, '其他支出', 9),
    ]

    DEFAULT_SUBCATEGORIES = {
        '餐饮': ['三餐', '零食', '外卖/外食'],
        '交通': ['公交地铁', '打车', '加油/充电', '停车'],
        '购物': ['日用百货', '服饰鞋包', '数码电器'],
        '住房': ['房租', '房贷', '水电气', '物业费', '网络/电视'],
        '娱乐': ['游戏', '影视/音乐', '旅游', '运动健身'],
    }

    @classmethod
    def initialize(cls, conn: sqlite3.Connection):
        conn.executescript(cls.DDL)

    @classmethod
    def seed_defaults(cls, conn: sqlite3.Connection, ledger_id: int):
        cursor = conn.cursor()
        category_id_map = {}
        for cat_type, parent_name, name, sort_order in cls.DEFAULT_CATEGORIES:
            cursor.execute(
                "INSERT INTO categories (ledger_id, parent_id, name, type, sort_order) VALUES (?, ?, ?, ?, ?)",
                (ledger_id, None, name, cat_type, sort_order)
            )
            cat_id = cursor.lastrowid
            category_id_map[name] = cat_id
            subcats = cls.DEFAULT_SUBCATEGORIES.get(name, [])
            for i, subname in enumerate(subcats):
                cursor.execute(
                    "INSERT INTO categories (ledger_id, parent_id, name, type, sort_order) VALUES (?, ?, ?, ?, ?)",
                    (ledger_id, cat_id, subname, cat_type, i)
                )
        conn.commit()
