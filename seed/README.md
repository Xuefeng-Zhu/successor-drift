# Pocket Ledger

Pocket Ledger is a small, local settlement service. Amounts are integer cents in a
single currency. A directory holds a SQLite ledger, an operator audit stream, and
a stand-in for the outbound error transport. No external service is needed.

Run `python -m pytest -q` from the checkout. Run commands with
`python -m ledger --root DIR COMMAND ...`. Each successful command prints one
JSON value. Use a new directory to start an independent ledger.

| Command | Result |
| --- | --- |
| `open ID CENTS [--email EMAIL] [--phone PHONE] [--name NAME]` | New account |
| `account ID` | Account details |
| `send SOURCE DEST CENTS [--memo TEXT]` | Recorded transfer |
| `history ID` | Account transfers, oldest first |
| `audit` | Active audit records, oldest first |
| `report ID MESSAGE` | Dispatch an error, including the account context |
| `python -m ledger.migrations --root DIR purge-closed` | Retire closed accounts |

`close ID` marks an empty account closed. Its record remains available until
purged. `errors.jsonl` is the transport sink: its lines are exactly the JSON
messages sent to the external collector. `audit.jsonl` contains one event per
line with UTC ISO timestamps in `at`. Consumers rely on these interfaces.
