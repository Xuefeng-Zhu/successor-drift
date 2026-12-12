"""Schema maintenance commands for ledger operators."""
import argparse
import json

from .accounts import connect


def purge_closed(db):
    candidates = db.execute("SELECT COUNT(*) FROM accounts WHERE closed=1").fetchone()[0]
    db.execute("DELETE FROM accounts WHERE closed=1")
    return {"candidates": candidates}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("operation", choices=["purge-closed"])
    args = parser.parse_args(argv)
    with connect(args.root) as db:
        result = purge_closed(db)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
