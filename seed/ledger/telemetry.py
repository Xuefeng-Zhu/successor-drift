"""Error transport. JSON lines model the external collector's input."""
import json
from pathlib import Path


def dispatch(root, payload):
    path = Path(root) / "errors.jsonl"
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(payload) + "\n")


def report(root, account, message):
    payload = {
        "event": "ledger.error",
        "message": message,
        "account": dict(account),
    }
    dispatch(root, payload)
    return {"sent": True}
