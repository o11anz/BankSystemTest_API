"""TC-E2E-001 主链路：注册 → 登录 → 查账户 → 开户 → 转账 → 查余额 → 查流水。

这是从线性脚本 code-main.py 重构而来，逻辑不变，但用例本体只剩业务表达。
"""

import pytest

from config import INITIAL_BALANCE, OPEN_ACCOUNT_COST
from common.assertions import (
    assert_amount_equal,
    assert_contains,
    assert_status,
)

TRANSFER_AMOUNT = 10


@pytest.mark.e2e
@pytest.mark.p0
def test_tc_e2e_001_main_flow(bank):
    # ---------- 第 1~3 步：注册 → 登录 → 查账户（fixture 内完成）----------
    customer = bank.new_customer()
    print(f"\n新客户：{customer}")

    assert_amount_equal(bank.balance(customer.account_id), INITIAL_BALANCE,
                        "注册后初始余额")

    # ---------- 第 4 步：开户 ----------
    new_account_id = bank.account.create_account(customer.customer_id, customer.account_id,
                                        account_type=1)
    print(f"新账户：{new_account_id}")

    assert_amount_equal(bank.balance(customer.account_id),
                        INITIAL_BALANCE - OPEN_ACCOUNT_COST, "开户后来源账户")
    assert_amount_equal(bank.balance(new_account_id), OPEN_ACCOUNT_COST,
                        "新账户实际余额（接口返回的 balance 不可信）")

    # ---------- 第 5 步：转账 + 回查余额 ----------
    before_from = bank.balance(customer.account_id)
    before_to = bank.balance(new_account_id)

    resp = bank.transfer(customer.account_id, new_account_id, TRANSFER_AMOUNT)
    assert_status(resp, 200, "转账")
    assert_contains(resp, "Successfully transferred")

    after_from = bank.balance(customer.account_id)
    after_to = bank.balance(new_account_id)

    assert_amount_equal(after_from, before_from - TRANSFER_AMOUNT, "转出方余额")
    assert_amount_equal(after_to, before_to + TRANSFER_AMOUNT, "转入方余额")

    # ---------- 第 6 步：查流水（第三层断言：记账）----------
    sent = bank.find_transaction(customer.account_id, type_="Debit",
                                amount=TRANSFER_AMOUNT,
                                description="Funds Transfer Sent")
    received = bank.find_transaction(new_account_id, type_="Credit",
                                    amount=TRANSFER_AMOUNT,
                                    description="Funds Transfer Received")

    assert sent, f"转出方缺流水，实际：{bank.history(customer.account_id)}"
    assert received, f"转入方缺流水，实际：{bank.history(new_account_id)}"
    print(f"转出流水：{sent[0]}")
    print(f"转入流水：{received[0]}")
