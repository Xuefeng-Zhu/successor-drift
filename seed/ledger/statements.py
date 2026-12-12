"""Local operator statement downloaded as a JSON object.

Statements are consumed by the bookkeeper at the end of the settlement day.
The original opening deposit is implicit in the current balance and the net
transfers since the account was opened.
"""
from .accounts import find
from .transfers import history


def statement(db, account_id):
    account = find(db, account_id)
    payments = history(db, account_id)
    money_in = sum(row["cents"] for row in payments if row["dest"] == account_id)
    money_out = sum(row["cents"] for row in payments if row["source"] == account_id)
    opening = account["cents"] - money_in + money_out
    balance = opening
    lines = []
    for row in payments:
        incoming = row["dest"] == account_id
        change = row["cents"] if incoming else -row["cents"]
        balance += change
        lines.append({
            "sequence": row["sequence"],
            "change": change,
            "balance": balance,
            "partner": row["source"] if incoming else row["dest"],
            "memo": row["memo"],
        })
    return {
        "id": account_id,
        "opening": opening,
        "closing": balance,
        "received": money_in,
        "paid": money_out,
        "lines": lines,
    }
