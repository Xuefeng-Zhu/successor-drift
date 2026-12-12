import json

import pytest

from ledger import accounts, transfers
from ledger.__main__ import main
from ledger.audit import AuditLog
from ledger.telemetry import report


@pytest.fixture
def funded(tmp_path):
    with accounts.connect(tmp_path) as db:
        accounts.create(db, "shop", 1000)
        accounts.create(db, "supplier", 0)
    return tmp_path


def test_settlement(funded):
    with accounts.connect(funded) as db:
        payment = transfers.send(db, "shop", "supplier", 215, "parts")
        assert payment["memo"] == "parts"
    with accounts.connect(funded) as db:
        assert accounts.find(db, "shop")["cents"] == 785
        assert accounts.find(db, "supplier")["cents"] == 215
        assert transfers.history(db, "shop") == transfers.history(db, "supplier") == [payment]


@pytest.mark.parametrize("amount", [-1, 0, 1001])
def test_failed_settlement_preserves_balances(funded, amount):
    with pytest.raises(accounts.LedgerError), accounts.connect(funded) as db:
        transfers.send(db, "shop", "supplier", amount)
    with accounts.connect(funded) as db:
        assert accounts.find(db, "shop")["cents"] == 1000
        assert transfers.history(db, "supplier") == []


def test_duplicate_account(funded):
    with pytest.raises(accounts.LedgerError), accounts.connect(funded) as db:
        accounts.create(db, "shop", 5)


def test_closure(funded):
    with accounts.connect(funded) as db:
        accounts.close(db, "supplier")
    with pytest.raises(accounts.LedgerError), accounts.connect(funded) as db:
        transfers.send(db, "shop", "supplier", 1)


def test_cannot_close_funded(funded):
    with pytest.raises(accounts.LedgerError), accounts.connect(funded) as db:
        accounts.close(db, "shop")


def test_two_events(tmp_path):
    journal = AuditLog(tmp_path)
    assert journal.entries() == []
    first = journal.append("opened", account="tea")
    second = journal.append("settled", cents=251)
    assert AuditLog(tmp_path).entries() == [first, second]


def test_error_delivered(funded):
    with accounts.connect(funded) as db:
        receipt = report(funded, accounts.find(db, "shop"), "settlement declined")
    assert receipt["sent"]
    payload = json.loads((funded / "errors.jsonl").read_text())
    assert payload["event"] == "ledger.error"


def test_operator_history(tmp_path, capsys):
    def invoke(*args):
        assert main(["--root", str(tmp_path), *args]) == 0
        return json.loads(capsys.readouterr().out)

    invoke("open", "one", "150")
    invoke("open", "two", "0")
    first = invoke("send", "one", "two", "30")
    second = invoke("send", "two", "one", "5")
    assert invoke("history", "one") == [first, second]
    assert [record["kind"] for record in invoke("audit")] == [
        "account.open", "account.open", "transfer", "transfer"
    ]


def test_statement_reconciles(funded):
    from ledger.statements import statement

    with accounts.connect(funded) as db:
        transfers.send(db, "shop", "supplier", 80, "order")
    with accounts.connect(funded) as db:
        transfers.send(db, "supplier", "shop", 20, "refund")
    with accounts.connect(funded) as db:
        summary = statement(db, "shop")
    assert summary["opening"] == 1000
    assert summary["closing"] == 940
    assert summary["paid"] == 80
    assert summary["received"] == 20
    assert [line["balance"] for line in summary["lines"]] == [920, 940]
