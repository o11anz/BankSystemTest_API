"""TC-TRF-* 转账模块用例（对应测试点 4.1 / 4.2）。

资金类接口必须做三层断言：
1) 接口级：状态码 + 提示文案（契约表能给）；
2) 业务级：回查两个账户余额，A 减多少 B 就加多少（契约表给不了）；
3) 记账级：两个账户的流水各新增一条 Debit / Credit（只有回查能证明）。
只断言第 1 层，负数转账这类缺陷是抓不到的。

前置数据：account_pair 给 (转出, 转入)，转出 415.50、转入 100.00。
"""

import pytest

from common.assertions import assert_amount_equal, assert_contains, assert_status

TRANSFER = "/services/bank/transfer"


def test_tc_trf_001_normal(bank, account_pair):
    """TC-TRF-001 正常转账 10 → 双方余额与流水都对。"""
    acc_from, acc_to = account_pair
    before_from = bank.balance(acc_from)
    before_to = bank.balance(acc_to)

    resp = bank.transfer(acc_from, acc_to, 10)
    assert_status(resp, 200, "转账")
    assert_contains(resp, "Successfully transferred")

    assert_amount_equal(bank.balance(acc_from), before_from - 10, "转出方")
    assert_amount_equal(bank.balance(acc_to), before_to + 10, "转入方")

    sent = bank.find_transaction(acc_from, type_="Debit", amount=10,
                                description="Funds Transfer Sent")
    received = bank.find_transaction(acc_to, type_="Credit", amount=10,
                                    description="Funds Transfer Received")
    assert sent, "转出方没有 Debit 流水"
    assert received, "转入方没有 Credit 流水"


def test_tc_trf_002_amount_equals_balance(bank, account_pair):
    """TC-TRF-002 金额恰好等于余额 → 200 且余额归零。"""
    acc_from, acc_to = account_pair          # 转入账户余额正好 100.00
    assert_amount_equal(bank.balance(acc_to), 100, "开户后余额")

    resp = bank.transfer(acc_to, acc_from, 100)
    assert_status(resp, 200, "花光余额")
    assert_amount_equal(bank.balance(acc_to), 0, "转出后余额")


def test_tc_trf_003_min_amount(bank, account_pair):
    """TC-TRF-003 最小金额 0.01 → 200 且差额精确。"""
    acc_from, acc_to = account_pair
    before_from = bank.balance(acc_from)
    before_to = bank.balance(acc_to)

    resp = bank.transfer(acc_from, acc_to, 0.01)
    assert_status(resp, 200, "转账 0.01")

    assert_amount_equal(bank.balance(acc_from), before_from - 0.01, "转出方")
    assert_amount_equal(bank.balance(acc_to), before_to + 0.01, "转入方")


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-004：金额 0 / 负数被放行，负数还会反转资金方向", strict=True)
@pytest.mark.parametrize("amount", [0, -5], ids=["金额0", "金额负数"])
def test_tc_trf_004_amount_not_positive(bank, account_pair, amount):
    """TC-TRF-004 金额 ≤ 0 → 400，双方余额不变。"""
    acc_from, acc_to = account_pair
    before_from = bank.balance(acc_from)
    before_to = bank.balance(acc_to)

    resp = bank.transfer(acc_from, acc_to, amount)

    assert_status(resp, 400, f"金额 {amount}")
    assert_amount_equal(bank.balance(acc_from), before_from, "转出方不应变化")
    assert_amount_equal(bank.balance(acc_to), before_to, "转入方不应变化")


@pytest.mark.pending
def test_tc_trf_006_amount_decimal(bank, account_pair):
    """TC-TRF-006 金额 0.5 → 是否允许两位小数，待产品确认。"""
    acc_from, acc_to = account_pair
    resp = bank.transfer(acc_from, acc_to, 0.5)
    print(f"\n[实测] 转账 0.5 返回 {resp.status_code}：{resp.text[:60]!r}")
    pytest.xfail("待产品确认：金额是否允许小数（是否按两位小数处理）")


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-004：金额超过余额仍能转账成功，可把账户刷成负数", strict=True)
def test_tc_trf_008_over_balance(bank, account_pair):
    """TC-TRF-008 金额 = 余额 + 0.01 → 400，余额不足。"""
    acc_from, acc_to = account_pair
    before = bank.balance(acc_from)

    resp = bank.transfer(acc_from, acc_to, before + 0.01)

    assert_status(resp, 400, "超额转账")
    assert_amount_equal(bank.balance(acc_from), before, "超额被拒后余额不变")


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-006：不传 amount 返回 500 HTML，应返回 400 并提示金额不能为空", strict=True)
def test_tc_trf_009_missing_amount(bank, account_pair):
    """TC-TRF-009 不传金额 → 400 + 可读提示。"""
    acc_from, acc_to = account_pair
    resp = bank.txn.post(TRANSFER, params={"fromAccountId": acc_from, "toAccountId": acc_to})

    assert_status(resp, 400, "缺 amount")
    assert resp.text.strip(), "不能是空响应"


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-006：amount=abc 返回 404 空响应，应返回 400 并提示格式错误", strict=True)
def test_tc_trf_010_amount_not_number(bank, account_pair):
    """TC-TRF-010 金额非数字 → 400 + 可读提示。"""
    acc_from, acc_to = account_pair
    resp = bank.txn.post(TRANSFER,
                        params={"fromAccountId": acc_from, "toAccountId": acc_to,
                                "amount": "abc"})

    assert_status(resp, 400, "金额非数字")
    assert resp.text.strip(), "不能是空响应"


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-005：同一账户互转被放行，应禁止", strict=True)
def test_tc_trf_011_same_account(bank, account_pair):
    """TC-TRF-011 转出 = 转入 → 400，余额不变。"""
    acc_from, _ = account_pair
    before = bank.balance(acc_from)

    resp = bank.transfer(acc_from, acc_from, 10)

    assert_status(resp, 400, "同账户互转")
    assert_amount_equal(bank.balance(acc_from), before, "同账户互转后余额")


@pytest.mark.negative
@pytest.mark.parametrize("missing_side", ["from", "to"], ids=["转出账户不存在", "转入账户不存在"])
def test_tc_trf_012_account_not_exist(bank, account_pair, missing_side):
    """TC-TRF-012 转出/转入账户不存在 → 400 且回显账号。"""
    acc_from, acc_to = account_pair

    from_acc = 888888 if missing_side == "from" else acc_from
    to = 888888 if missing_side == "to" else acc_to

    resp = bank.transfer(from_acc, to, 10)

    assert_status(resp, 400, f"{missing_side} 不存在")
    assert_contains(resp, "Could not find account number")


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-003：可用他人账户作转出方转账（IDOR 越权）", strict=True)
def test_tc_trf_015_idor_from_account(bank, two_customers):
    """TC-TRF-015 用他人账户作转出方 → 应拒绝，对方余额不变。"""
    victim, attacker = two_customers
    before = bank.balance(victim.account_id)

    resp = bank.transfer(victim.account_id, attacker.account_id, 10)

    assert resp.status_code in (400, 403), f"越权转账未被拒绝：{resp.status_code}"
    assert_amount_equal(bank.balance(victim.account_id), before, "受害者余额")
