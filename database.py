"""SQLite access layer.

``DatabaseManager`` is the only class in the project that touches the
``sqlite3`` connection. The connection is stored in a *private* attribute
(name-mangled ``__connection``), so every other class must go through the
public methods below. That is the project's main use of **encapsulation**.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "cleanstock.db"

# Same nine tables / columns / relationships as the original project, so an
# existing cleanstock.db is opened as-is and no records are lost.
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT NOT NULL UNIQUE,
    full_name   TEXT NOT NULL,
    role        TEXT NOT NULL DEFAULT 'Staff'
);
CREATE TABLE IF NOT EXISTS categories (
    category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT NOT NULL UNIQUE,
    description   TEXT
);
CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_name  TEXT NOT NULL,
    contact_number TEXT, email TEXT, address TEXT
);
CREATE TABLE IF NOT EXISTS inventory (
    item_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id   INTEGER NOT NULL,
    item_name     TEXT NOT NULL UNIQUE,
    quantity      INTEGER NOT NULL DEFAULT 0 CHECK(quantity >= 0),
    unit          TEXT NOT NULL,
    reorder_level INTEGER NOT NULL DEFAULT 5 CHECK(reorder_level >= 0),
    unit_cost     REAL NOT NULL DEFAULT 0 CHECK(unit_cost >= 0),
    FOREIGN KEY(category_id) REFERENCES categories(category_id)
);
CREATE TABLE IF NOT EXISTS purchases (
    purchase_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_id   INTEGER NOT NULL,
    user_id       INTEGER NOT NULL,
    purchase_date TEXT NOT NULL,
    total_amount  REAL NOT NULL DEFAULT 0,
    remarks       TEXT,
    FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id),
    FOREIGN KEY(user_id) REFERENCES users(user_id)
);
CREATE TABLE IF NOT EXISTS purchase_details (
    purchase_detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
    purchase_id INTEGER NOT NULL,
    item_id     INTEGER NOT NULL,
    quantity    INTEGER NOT NULL CHECK(quantity > 0),
    unit_cost   REAL NOT NULL CHECK(unit_cost >= 0),
    subtotal    REAL NOT NULL,
    FOREIGN KEY(purchase_id) REFERENCES purchases(purchase_id),
    FOREIGN KEY(item_id) REFERENCES inventory(item_id)
);
CREATE TABLE IF NOT EXISTS stock_issues (
    issue_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    issue_date TEXT NOT NULL,
    purpose    TEXT NOT NULL,
    remarks    TEXT,
    FOREIGN KEY(user_id) REFERENCES users(user_id)
);
CREATE TABLE IF NOT EXISTS stock_issue_details (
    issue_detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
    issue_id INTEGER NOT NULL,
    item_id  INTEGER NOT NULL,
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    FOREIGN KEY(issue_id) REFERENCES stock_issues(issue_id),
    FOREIGN KEY(item_id) REFERENCES inventory(item_id)
);
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id          INTEGER NOT NULL,
    user_id          INTEGER NOT NULL,
    transaction_type TEXT NOT NULL
        CHECK(transaction_type IN ('STOCK IN','STOCK OUT','ADJUSTMENT')),
    quantity         INTEGER NOT NULL CHECK(quantity > 0),
    transaction_date TEXT NOT NULL,
    source_type      TEXT,
    source_id        INTEGER,
    remarks          TEXT,
    FOREIGN KEY(item_id) REFERENCES inventory(item_id),
    FOREIGN KEY(user_id) REFERENCES users(user_id)
);
CREATE INDEX IF NOT EXISTS idx_inventory_category ON inventory(category_id);
CREATE INDEX IF NOT EXISTS idx_purchases_supplier ON purchases(supplier_id);
CREATE INDEX IF NOT EXISTS idx_transactions_item  ON transactions(item_id);
CREATE INDEX IF NOT EXISTS idx_transactions_type  ON transactions(transaction_type);
"""

DEFAULT_CATEGORIES = [
    ("Laundry Detergent", "Detergents and washing agents"),
    ("Fabric Care", "Fabric conditioners and softeners"),
    ("Cleaning Supplies", "Bleach and stain removers"),
    ("Packaging", "Laundry bags and packaging materials"),
    ("Other Supplies", "Other laundry shop materials"),
]


class DatabaseManager:
    """Owns the SQLite connection and exposes a small, safe API."""

    SCHEMA_VERSION = 1

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH):
        self.__path = Path(db_path)
        self.__path.parent.mkdir(parents=True, exist_ok=True)
        # isolation_level=None -> we control BEGIN/COMMIT/ROLLBACK ourselves.
        self.__connection = sqlite3.connect(str(self.__path), isolation_level=None)
        self.__connection.row_factory = sqlite3.Row
        self.__in_transaction = False
        self.__connection.execute("PRAGMA foreign_keys = ON")
        if self.__connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise sqlite3.OperationalError("Could not enable SQLite foreign-key enforcement.")
        self.__initialise()

    # ------------------------------------------------------------------ setup
    def __initialise(self) -> None:
        """Create missing tables and seed first-run data (never overwrites data)."""
        self.__connection.executescript(SCHEMA_SQL)
        # executescript may reset connection state on some versions; re-assert.
        self.__connection.execute("PRAGMA foreign_keys = ON")
        version = self.__connection.execute("PRAGMA user_version").fetchone()[0]
        with self.transaction():
            self.execute(
                "INSERT OR IGNORE INTO users(username, full_name, role) VALUES(?,?,?)",
                ("admin", "System Administrator", "Administrator"),
            )
            if version < 1:  # default categories are only seeded once
                self.__connection.executemany(
                    "INSERT OR IGNORE INTO categories(category_name, description) VALUES(?,?)",
                    DEFAULT_CATEGORIES,
                )
        self.__connection.execute(f"PRAGMA user_version = {self.SCHEMA_VERSION}")

    # --------------------------------------------------------------- properties
    @property
    def path(self) -> Path:
        return self.__path

    @property
    def foreign_keys_enabled(self) -> bool:
        return self.__connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    # ------------------------------------------------------------------ queries
    def fetch_all(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        return self.__connection.execute(sql, params).fetchall()

    def fetch_one(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        return self.__connection.execute(sql, params).fetchone()

    def fetch_value(self, sql: str, params: tuple = ()):
        row = self.fetch_one(sql, params)
        return None if row is None else row[0]

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        """Run one parameterised statement.

        Outside ``transaction()`` SQLite auto-commits the single statement;
        inside it, the statement joins the open transaction.
        """
        return self.__connection.execute(sql, params)

    # ------------------------------------------------------------- transactions
    @contextmanager
    def transaction(self):
        """All-or-nothing block: COMMIT on success, ROLLBACK on any exception."""
        if self.__in_transaction:
            raise RuntimeError("Nested transactions are not supported.")
        self.__connection.execute("BEGIN IMMEDIATE")
        self.__in_transaction = True
        try:
            yield self
            self.__connection.execute("COMMIT")
        except BaseException:
            try:
                self.__connection.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            self.__in_transaction = False

    def close(self) -> None:
        try:
            self.__connection.close()
        except sqlite3.Error:
            pass
