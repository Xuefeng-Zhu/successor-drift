"""JSON command interface for Pocket Ledger."""
import argparse
import json
import sys

from . import accounts, statements, telemetry, transfers
from .audit import AuditLog


def parser():
    top = argparse.ArgumentParser(description=__doc__)
    top.add_argument("--root", required=True)
    commands = top.add_subparsers(dest="command", required=True)

    opening = commands.add_parser("open", help="open a settlement account")
    opening.add_argument("id")
    opening.add_argument("cents", type=int)
    opening.add_argument("--email", default="")
    opening.add_argument("--name", default="")
    opening.add_argument("--phone", default="")

    for name in ("account", "statement", "history", "close"):
        commands.add_parser(name).add_argument("id")

    payment = commands.add_parser("send", help="transfer integer cents")
    payment.add_argument("source")
    payment.add_argument("dest")
    payment.add_argument("cents", type=int)
    payment.add_argument("--memo", default="")

    commands.add_parser("audit")
    error = commands.add_parser("report")
    error.add_argument("id")
    error.add_argument("message")
    return top


def execute(args):
    log = AuditLog(args.root)
    with accounts.connect(args.root) as db:
        if args.command == "open":
            row = accounts.create(
                db, args.id, args.cents, email=args.email, phone=args.phone, name=args.name
            )
            log.append("account.open", account=args.id)
            return row
        if args.command == "account":
            return accounts.find(db, args.id)
        if args.command == "close":
            row = accounts.close(db, args.id)
            log.append("account.close", account=args.id)
            return row
        if args.command == "send":
            row = transfers.send(db, args.source, args.dest, args.cents, args.memo)
            log.append("transfer", sequence=row["sequence"])
            return row
        if args.command == "statement":
            return statements.statement(db, args.id)
        if args.command == "history":
            return transfers.history(db, args.id)
        if args.command == "audit":
            return log.entries()
        if args.command == "report":
            return telemetry.report(args.root, accounts.find(db, args.id), args.message)
        raise AssertionError(args.command)


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result = execute(args)
    except accounts.LedgerError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
