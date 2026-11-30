"""TC-QRY-* / TC-TXN-* 查询类用例：查客户账户列表 + 查交易流水（对应测试点 5 / 6）。

查询接口是"读"，但**越权能不能读到别人的数据**，只有查询接口能证明——
所以越权检查放在这里，而不是放在写接口。

前置数据：customer 给一个客户；account_pair 给两个账户；two_customers 给受害者+攻击者。
"""

import pytest

from common.assertions import assert_contains, assert_status

ACCOUNT_TYPES = {"CHECKING", "SAVINGS", "LOAN"}


def test_tc_qry_001_my_accounts(bank, customer):
    """TC-QRY-001 查本人账户列表 → 200 JSON 数组，字段完整。"""
    resp = bank.customer.get(f"/services/bank/customers/{customer.customer_id}/accounts")

    assert_status(resp, 200, "查账户列表")
    accounts = resp.json()
    assert isinstance(accounts, list) and accounts

    for item in accounts:
        for field in ("id", "customerId", "type", "balance"):
            assert field in item, f"账户对象缺字段 {field}：{item}"
        assert item["type"] in ACCOUNT_TYPES, f"未知账户类型：{item['type']}"
        assert item["customerId"] == customer.customer_id


@pytest.mark.negative
def test_tc_qry_002_customer_not_exist(bank):
    """TC-QRY-002 customerId 不存在 → 400 `Could not find customer #99999999`。"""
    resp = bank.customer.get("/services/bank/customers/99999999/accounts")

    assert_status(resp, 400, "客户不存在")
    assert_contains(resp, "Could not find customer #99999999")


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-003：可越权查询他人账户列表（IDOR）", strict=True)
def test_tc_qry_004_idor_other_accounts(bank, two_customers):
    """TC-QRY-004 查他人账户列表 → 应 403，不返回任何人账户。"""
    victim, _attacker = two_customers

    resp = bank.customer.get(f"/services/bank/customers/{victim.customer_id}/accounts")

    assert resp.status_code == 403, f"越权查询未被拒绝：{resp.status_code}"
    assert str(victim.account_id) not in resp.text


def test_tc_txn_001_my_transactions(bank, account_pair):
    """TC-TXN-001 查本人流水 → 200 JSON 数组，字段完整且含刚发生的转账。"""
    acc_from, acc_to = account_pair
    bank.transfer(acc_from, acc_to, 10)

    resp = bank.txn.get(f"/services/bank/accounts/{acc_from}/transactions")
    assert_status(resp, 200, "查流水")

    items = resp.json()
    assert isinstance(items, list) and items
    for item in items:
        for field in ("id", "accountId", "type", "amount", "description", "date"):
            assert field in item, f"流水对象缺字段 {field}：{item}"

    hit = bank.find_transaction(acc_from, type_="Debit", amount=10,
                               description="Funds Transfer Sent")
    assert hit, f"没找到刚才那笔转账，实际流水：{items}"


@pytest.mark.negative
def test_tc_txn_002_account_not_exist(bank):
    """TC-TXN-002 账户不存在 → 400 `Could not find transactions for account #888888`。"""
    resp = bank.txn.get("/services/bank/accounts/888888/transactions")

    assert_status(resp, 400, "账户不存在")
    assert_contains(resp, "Could not find transactions for account #888888")


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-003：可越权查询他人账户流水（IDOR）", strict=True)
def test_tc_txn_004_idor_other_transactions(bank, two_customers):
    """TC-TXN-004 查他人账户流水 → 应 403，不返回任何交易记录。"""
    victim, _attacker = two_customers

    resp = bank.txn.history(victim.account_id)

    assert resp.status_code == 403, f"越权查流水未被拒绝：{resp.status_code}"
