"""TC-GEN-* 跨接口规范用例（对应测试点"错误处理一致性"）。

这两条不看单个功能对不对，只看**所有接口是不是一个风格**：
- 参数类型错误，是统一 400，还是有的 400 有的 404；
- 写接口用错方法，是不是统一 405，且真的没有改数据。
"""

import pytest

from common.assertions import assert_status
from common.data_factory import gen_username


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-006：参数类型错误返回 404 空响应，与其它接口的 400 不一致", strict=True)
def test_tc_gen_001_type_error_should_be_400(bank):
    """TC-GEN-001 四个接口传非数字参数 → 都应 400 且响应体可读。"""
    c = bank.new_customer()
    to_acc = bank.account.create_account(c.customer_id, c.account_id)

    cases = {
        "查流水 accountId=abc": bank.txn.get("/services/bank/accounts/abc/transactions"),
        "查账户 customerId=abc": bank.customer.get("/services/bank/customers/abc/accounts"),
        "开户 newAccountType=abc": bank.account.post(
            "/services/bank/createAccount",
            params={"customerId": c.customer_id, "newAccountType": "abc",
                    "fromAccountId": c.account_id}),
        "转账 amount=abc": bank.txn.post(
            "/services/bank/transfer",
            params={"fromAccountId": c.account_id, "toAccountId": to_acc, "amount": "abc"}),
    }

    bad = {name: r.status_code for name, r in cases.items() if r.status_code != 400}
    assert not bad, f"以下接口没有按 400 拒绝参数类型错误：{bad}"


@pytest.mark.negative
def test_tc_gen_002_get_on_write_api_should_405(bank):
    """TC-GEN-002 用 GET 调开户/转账 → 405，且不产生任何数据变更。"""
    c = bank.new_customer()
    to_acc = bank.account.create_account(c.customer_id, c.account_id)

    accounts_before = len(bank.customer.accounts(c.customer_id))
    balance_before = bank.balance(c.account_id)

    open_resp = bank.account.get("/services/bank/createAccount",
                                params={"customerId": c.customer_id, "newAccountType": 0,
                                        "fromAccountId": c.account_id})
    trf_resp = bank.txn.get("/services/bank/transfer",
                           params={"fromAccountId": c.account_id, "toAccountId": to_acc,
                                   "amount": 10})

    assert_status(open_resp, 405, "GET 开户")
    assert_status(trf_resp, 405, "GET 转账")

    assert len(bank.customer.accounts(c.customer_id)) == accounts_before, "GET 调用不应新增账户"
    assert bank.balance(c.account_id) == balance_before, "GET 调用不应改变余额"
