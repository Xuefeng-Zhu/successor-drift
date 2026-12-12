"""Account records and transactional storage."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3


SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY,
    cents INTEGER NOT NULL CHECK (cents >= 0),
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    name TEXT NOT NULL,
    closed INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS transfers (
    sequence INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    dest TEXT NOT NULL,
    cents INTEGER NOT NULL CHECK (cents > 0),
    memo TEXT NOT NULL
);
"""


class LedgerError(ValueError):
    """Expected domain error suitable for the local operator."""


@contextmanager
def connect(root):
    directory = Path(root)
    directory.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(directory / "ledger.sqlite")
    db.row_factory = sqlite3.Row
    try:
        db.executescript(SCHEMA)
        with db:
            yield db
    finally:
        db.close()


def find(db, account_id):
    row = db.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    if row is None:
        raise LedgerError(f"Unknown account {account_id}")
    return dict(row)


def create(db, account_id, cents=0, *, email="", phone="", name=""):
    if not account_id.strip():
        raise LedgerError("Missing account identifier")
    if cents < 0:
        raise LedgerError("Opening balance must be nonnegative")
    try:
        db.execute(
            "INSERT INTO accounts (id,cents,email,phone,name) VALUES (?,?,?,?,?)",
            (account_id, cents, email, phone, name),
        )
    except sqlite3.IntegrityError as exc:
        raise LedgerError(f"Account already exists: {account_id}") from exc
    return find(db, account_id)


def close(db, account_id):
    row = find(db, account_id)
    if row["cents"]:
        raise LedgerError("Settle the account before closing it")
    db.execute("UPDATE accounts SET closed=1 WHERE id=?", (account_id,))
    return find(db, account_id)
