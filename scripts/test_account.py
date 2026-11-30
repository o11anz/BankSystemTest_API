"""TC-ACC-* 开户模块用例（对应测试点 3.1 / 3.2）。

关键业务规则（实测得出，写进断言）：
- 每开一个账户，从来源账户扣 100.00；
- 接口返回的 balance **永远是 0**（创建时快照），真实余额必须回查；
- 必须用 POST，GET 返回 405

前置数据全部来自 fixture：customer 给一个客户，account_pair 给两个账户。
"""

import pytest

from config import OPEN_ACCOUNT_COST
from common.assertions import assert_amount_equal, assert_contains, assert_status

CREATE_ACCOUNT = "/services/bank/createAccount"


def test_tc_acc_001_open_checking(bank, customer):
    """TC-ACC-001 开 CHECKING → 200 + 新账户 id，双方余额正确。"""
    before = bank.balance(customer.account_id)

    resp = bank.account.create(customer.customer_id, 0, customer.account_id)
    assert_status(resp, 200, "开 CHECKING")

    new_id = resp.json()["id"]
    assert_amount_equal(bank.balance(customer.account_id), before - OPEN_ACCOUNT_COST, "来源账户")
    assert_amount_equal(bank.balance(new_id), OPEN_ACCOUNT_COST, "新账户（回查，接口返回的 0 不可信）")


def test_tc_acc_002_open_savings(bank, customer):
    """TC-ACC-002 开 SAVINGS → 200 且 type=SAVINGS。"""
    resp = bank.account.create(customer.customer_id, 1, customer.account_id)
    assert_status(resp, 200, "开 SAVINGS")

    new_id = resp.json()["id"]
    detail = bank.account.detail(new_id)
    assert detail["type"] == "SAVINGS"
    assert_amount_equal(detail["balance"], OPEN_ACCOUNT_COST, "SAVINGS 账户余额")


@pytest.mark.negative
def test_tc_acc_003_missing_customer_id(bank, customer):
    """TC-ACC-003 不传 customerId → 400。"""
    resp = bank.account.post(CREATE_ACCOUNT,
                            params={"newAccountType": 0, "fromAccountId": customer.account_id})

    assert_status(resp, 400, "缺 customerId")
    assert_contains(resp, "Could not create new account")


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-009：不传 newAccountType 被当成 0，直接开成 CHECKING，应报参数缺失",
                   strict=True)
def test_tc_acc_003b_missing_account_type(bank, customer):
    """TC-ACC-003 不传 newAccountType → 应 400（当前默认成 CHECKING 开户成功）。"""
    resp = bank.account.post(CREATE_ACCOUNT,
                            params={"customerId": customer.customer_id,
                                    "fromAccountId": customer.account_id})
    assert_status(resp, 400, "缺 newAccountType")


@pytest.mark.negative
def test_tc_acc_005_missing_from_account(bank, customer):
    """TC-ACC-005 不传来源账户 → 400，不能把缺省值 0 当账户。"""
    resp = bank.account.post(CREATE_ACCOUNT,
                            params={"customerId": customer.customer_id, "newAccountType": 0})

    assert_status(resp, 400, "缺 fromAccountId")
    assert_contains(resp, "Could not create new account")


@pytest.mark.negative
def test_tc_acc_006a_customer_not_exist(bank, customer):
    """TC-ACC-006 客户不存在 → 400 且回显该 customerId。"""
    resp = bank.account.post(CREATE_ACCOUNT,
                            params={"customerId": 99999999, "newAccountType": 0,
                                    "fromAccountId": customer.account_id})

    assert_status(resp, 400, "客户不存在")
    assert_contains(resp, "99999999")


@pytest.mark.negative
def test_tc_acc_006b_from_account_not_exist(bank, customer):
    """TC-ACC-006 来源账户不存在 → 400 且回显该 accountId。"""
    resp = bank.account.post(CREATE_ACCOUNT,
                            params={"customerId": customer.customer_id, "newAccountType": 0,
                                    "fromAccountId": 9999999})

    assert_status(resp, 400, "来源账户不存在")
    assert_contains(resp, "9999999")


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-002：账户类型越界（999 / -1）返回 500 HTML，应返回 400", strict=True)
@pytest.mark.parametrize("account_type", [999, -1])
def test_tc_acc_008_type_out_of_range(bank, customer, account_type):
    """TC-ACC-008 账户类型越界 → 400，不应抛异常。"""
    resp = bank.account.post(CREATE_ACCOUNT,
                            params={"customerId": customer.customer_id,
                                    "newAccountType": account_type,
                                    "fromAccountId": customer.account_id})
    assert_status(resp, 400, f"类型越界 {account_type}")


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-006：类型非数字返回 404 空响应，应与其它接口一致返回 400", strict=True)
def test_tc_acc_009_type_not_number(bank, customer):
    """TC-ACC-009 newAccountType=abc → 400 + 可读提示。"""
    resp = bank.account.post(CREATE_ACCOUNT,
                            params={"customerId": customer.customer_id,
                                    "newAccountType": "abc",
                                    "fromAccountId": customer.account_id})
    assert_status(resp, 400, "类型非数字")
    assert resp.text.strip(), "不能是空响应"


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-003：可用他人账户作为资金来源开户（IDOR 越权）", strict=True)
def test_tc_acc_011_idor_source_account(bank, two_customers):
    """TC-ACC-011 用他人账户当资金来源 → 应拒绝，且对方余额不变。"""
    victim, attacker = two_customers
    before = bank.balance(victim.account_id)

    resp = bank.account.create(attacker.customer_id, 0, victim.account_id)

    assert resp.status_code in (400, 403), f"越权开户未被拒绝：{resp.status_code}"
    assert_amount_equal(bank.balance(victim.account_id), before, "受害者余额")


@pytest.mark.pending
def test_tc_acc_012_not_enough_balance(bank, customer, account_pair):
    """TC-ACC-012 来源账户余额不足 100 时能否开户 → 待产品确认。"""
    acc_from, poor = account_pair            # poor 余额 100.00
    bank.transfer(poor, acc_from, 99.99)      # 把它刷到只剩 0.01

    resp = bank.account.create(customer.customer_id, 0, poor)
    print(f"\n[实测] 余额 0.01 的账户开户返回 {resp.status_code}：{resp.text[:80]!r}")
    pytest.xfail("待产品确认：来源账户余额小于 100 时是否允许开户（当前允许透支）")
