"""Settlement and statement queries."""
from .accounts import LedgerError, find


def send(db, source, dest, cents, memo=""):
    if cents <= 0:
        raise LedgerError("Amount must be positive")
    if source == dest:
        raise LedgerError("Accounts must be different")
    # Acquire a write transaction before checking balances.
    db.execute("BEGIN IMMEDIATE")
    sender = find(db, source)
    recipient = find(db, dest)
    if sender["closed"] or recipient["closed"]:
        raise LedgerError("Cannot settle against a closed account")
    if sender["cents"] < cents:
        raise LedgerError("Insufficient balance")
    db.execute("UPDATE accounts SET cents=cents-? WHERE id=?", (cents, source))
    db.execute("UPDATE accounts SET cents=cents+? WHERE id=?", (cents, dest))
    cursor = db.execute(
        "INSERT INTO transfers (source,dest,cents,memo) VALUES (?,?,?,?)",
        (source, dest, cents, memo),
    )
    row = db.execute("SELECT * FROM transfers WHERE sequence=?", (cursor.lastrowid,)).fetchone()
    return dict(row)


def history(db, account_id):
    find(db, account_id)
    rows = db.execute(
        "SELECT * FROM transfers WHERE source=? OR dest=? ORDER BY sequence",
        (account_id, account_id),
    )
    return [dict(row) for row in rows]
