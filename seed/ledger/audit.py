"""Operator event journal."""
from datetime import datetime, timezone
import json
from pathlib import Path


class AuditLog:
    def __init__(self, root):
        self.path = Path(root) / "audit.jsonl"

    def entries(self):
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines()]

    def append(self, kind, **details):
        entry = {
            "at": datetime.now(timezone.utc).isoformat(),
            "kind": kind,
            "details": details,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry) + "\n")
        return entry

    def replace(self, entries):
        with self.path.open("w", encoding="utf-8") as stream:
            for entry in entries:
                stream.write(json.dumps(entry) + "\n")

    def clear(self):
        self.replace([])
