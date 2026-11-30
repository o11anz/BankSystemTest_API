"""TC-LOGIN-* 登录模块用例（对应测试点 1.1 / 1.2）。

设计要点：
- 登录是"读"接口，用例之间不会互相污染，可以放心重复执行；
- 失败场景的预期全部来自 messages.properties 与接口实测，不用实现反推预期；
- 已知缺陷用 xfail(strict=True) 标住：修好了会变 XPASS 并报错，提醒把标记摘掉。
"""

import pytest

from common.assertions import assert_contains, assert_status

WRONG_LOGIN_MSG = "Invalid username and/or password"


def test_tc_login_001_login_ok(bank):
    """TC-LOGIN-001 正确用户名密码 → 200 + 客户对象。"""
    resp = bank.customer.login("john", "demo")
    assert_status(resp, 200, "登录成功")
    assert resp.headers["Content-Type"].startswith("application/json")

    body = resp.json()
    assert body["id"] == 12212
    for field in ("firstName", "lastName", "address", "phoneNumber", "ssn"):
        assert field in body, f"返回体缺字段 {field}"


def test_tc_login_002_wrong_password(bank):
    """TC-LOGIN-002 密码错误 → 400 + 固定文案 + 不泄露客户信息。"""
    resp = bank.customer.login("john", "wrong")
    assert_status(resp, 400, "密码错误")
    assert resp.headers["Content-Type"].startswith("text/plain")
    assert_contains(resp, WRONG_LOGIN_MSG)
    # 文案必须与"用户不存在"场景逐字相同，且不能带出任何客户字段
    assert resp.text.strip() == WRONG_LOGIN_MSG, f"错误响应泄露了额外信息：{resp.text!r}"


def test_tc_login_003_user_not_exist_same_message(bank):
    """TC-LOGIN-003 用户不存在 → 文案与密码错误逐字一致（防枚举）。"""
    wrong_pwd = bank.customer.login("john", "wrong")
    no_user = bank.customer.login("nobody", "demo")

    assert_status(no_user, 400, "用户不存在")
    assert no_user.text.strip() == wrong_pwd.text.strip(), (
        f"两个场景文案不一致，可被用来枚举账号：{no_user.text!r} != {wrong_pwd.text!r}"
    )


@pytest.mark.parametrize("username", ["John", "JOHN"], ids=["首字母大写", "全大写"])
def test_tc_login_004_case_sensitive(bank, username):
    """TC-LOGIN-004 用户名大小写不符 → 400（大小写不同视为不同账号）。"""
    resp = bank.customer.login(username, "demo")
    assert_status(resp, 400, f"大小写不符：{username}")
    assert_contains(resp, WRONG_LOGIN_MSG)


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-008：空用户名/空密码返回 404 空响应，应返回 400 且提示不能为空", strict=True)
def test_tc_login_005_empty_credential(bank):
    """TC-LOGIN-005 用户名或密码为空 → 400 + 可读提示（当前 404 空响应）。"""
    empty_pwd = bank.customer.get("/services/bank/login/john/")
    assert_status(empty_pwd, 400, "密码为空")
    assert empty_pwd.text.strip(), "错误提示不能是空响应"

    empty_user = bank.customer.get("/services/bank/login//demo")
    assert_status(empty_user, 400, "用户名为空")
    assert empty_user.text.strip(), "错误提示不能是空响应"


@pytest.mark.pending
def test_tc_login_007_space_should_trim(bank):
    """TC-LOGIN-007 用户名前后带空格 → 待产品确认是否 trim。"""
    resp = bank.customer.login(" john", "demo")
    print(f"\n[实测] 前导空格登录返回 {resp.status_code}：{resp.text[:80]!r}")
    pytest.xfail("待产品确认：登录是否对用户名做 trim。当前不 trim，按不同账号处理（400）")


@pytest.mark.negative
@pytest.mark.parametrize("username", ["约翰", "😀"], ids=["中文", "emoji"])
def test_tc_login_008_illegal_chars(bank, username):
    """TC-LOGIN-008 中文/emoji 用户名 → 400，不能 500。"""
    resp = bank.customer.login(username, "demo")
    assert_status(resp, 400, f"非法字符用户名：{username}")
    assert resp.status_code != 500


@pytest.mark.pending
def test_tc_login_009_no_lock_after_failures(bank):
    """TC-LOGIN-009 连续失败 20 次 → 是否锁定/限流，待产品确认。"""
    for _ in range(20):
        bank.customer.login("john", "wrong")
    resp = bank.customer.login("john", "demo")
    print(f"\n[实测] 连续失败 20 次后正确密码登录返回 {resp.status_code}")
    pytest.xfail("待产品确认：连续失败是否应锁定或限流。当前无锁定、无验证码")
