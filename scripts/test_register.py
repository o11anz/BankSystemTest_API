"""TC-REG-* 注册模块用例（对应测试点 2.1 / 2.2）。

这一块最大的坑：注册接口成功和失败**都返回 HTTP 200**，
所以状态码完全不能用来判对错，只能解析页面里的错误节点 / 成功文案。
"""

import pytest

from config import INITIAL_BALANCE
from common.assertions import assert_amount_equal, assert_status
from common.data_factory import gen_username, register_payload
from common.para_html import errors, has_success

REQUIRED_FIELDS = [
    ("customer.firstName", "First name is required."),
    ("customer.lastName", "Last name is required."),
    ("customer.address.street", "Address is required."),
    ("customer.address.city", "City is required."),
    ("customer.address.state", "State is required."),
    ("customer.address.zipCode", "Zip Code is required."),
    ("customer.ssn", "Social Security Number is required."),
    ("customer.username", "Username is required."),
    ("customer.password", "Password is required."),
    ("repeatedPassword", "Password confirmation is required."),
]


def test_tc_reg_001_register_ok(bank):
    """TC-REG-001 全部字段合法 → 注册成功 + 自动登录 + 自动开 CHECKING 账户。"""
    username = gen_username()
    resp = bank.customer.register(register_payload(username, "Pwd@123"))

    assert_status(resp, 200, "注册")
    assert has_success(resp.text), f"页面没有成功提示：{errors(resp.text)}"

    customer_id = bank.customer.login(username, "Pwd@123").json()["id"]
    accounts = bank.customer.accounts(customer_id)

    assert len(accounts) >= 1, "注册后应自动开一个账户"
    assert accounts[0]["type"] == "CHECKING"
    assert_amount_equal(accounts[0]["balance"], INITIAL_BALANCE, "注册后初始余额")


@pytest.mark.negative
def test_tc_reg_002_all_empty(bank):
    """TC-REG-002 全部留空 → 一次性返回 10 条必填提示（电话非必填）。"""
    resp = bank.customer.register({})

    assert_status(resp, 200, "全空提交")
    assert not has_success(resp.text), "全空提交不应注册成功"

    got = errors(resp.text)
    expected = [msg for _, msg in REQUIRED_FIELDS]
    assert got == expected, f"必填提示不符\n实际：{got}\n预期：{expected}"


@pytest.mark.negative
@pytest.mark.parametrize("field,expected_msg", REQUIRED_FIELDS,
                         ids=[f.split(".")[-1] for f, _ in REQUIRED_FIELDS])
def test_tc_reg_003_missing_one_required(bank, field, expected_msg):
    """TC-REG-003 只缺一个必填字段 → 只报这一条。"""
    resp = bank.customer.register(register_payload(gen_username(), "Pwd@123", **{field: ""}))

    assert not has_success(resp.text), f"{field} 为空却注册成功"
    assert expected_msg in errors(resp.text), f"没报出 {expected_msg}，实际：{errors(resp.text)}"


@pytest.mark.negative
def test_tc_reg_003b_phone_is_optional(bank):
    """TC-REG-003 第 11 组：电话留空 → 注册成功（证明 phoneNumber 非必填）。"""
    resp = bank.customer.register(
        register_payload(gen_username(), "Pwd@123", **{"customer.phoneNumber": ""})
    )
    assert has_success(resp.text), f"电话留空应能注册成功，实际错误：{errors(resp.text)}"


@pytest.mark.negative
def test_tc_reg_004_password_mismatch(bank):
    """TC-REG-004 两次密码不一致 → 拒绝注册，提示 Passwords did not match.。"""
    username = gen_username()
    resp = bank.customer.register(
        register_payload(username, "Pwd@123", repeatedPassword="Another@123")
    )

    assert_status(resp, 200, "密码不一致提交")
    assert "Passwords did not match." in errors(resp.text)
    assert not has_success(resp.text)

    # 账号不应该被创建
    assert_status(bank.customer.login(username, "Pwd@123"), 400, "密码不一致时不该建号")


@pytest.mark.negative
def test_tc_reg_005_username_exists(bank):
    """TC-REG-005 用户名已存在 → This username already exists.。"""
    resp = bank.customer.register(register_payload("john", "Pwd@123"))

    assert_status(resp, 200, "重复用户名提交")
    assert "This username already exists." in errors(resp.text)
    assert not has_success(resp.text)


@pytest.mark.pending
def test_tc_reg_007_username_case_sensitive(bank):
    """TC-REG-007 用户名大小写不同是否算重复 → 待产品确认。"""
    resp = bank.customer.register(register_payload("John", "Pwd@123"))
    print(f"\n[实测] 用 John 注册：成功={has_success(resp.text)} 错误={errors(resp.text)}")
    pytest.xfail("待产品确认：用户名唯一性是否区分大小写（john 已存在时能否注册 John）")


@pytest.mark.negative
@pytest.mark.xfail(reason="BUG-001：SSN/邮编/电话无格式校验，非法格式仍能注册成功", strict=True)
@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("customer.ssn", "not-a-ssn"),
        ("customer.address.zipCode", "XYZ"),
        ("customer.phoneNumber", "abc"),
    ],
    ids=["ssn", "zipCode", "phone"],
)
def test_tc_reg_008_illegal_format(bank, field, bad_value):
    """TC-REG-008 SSN / 邮编 / 电话格式非法 → 拒绝注册并提示格式错误。"""
    username = gen_username()
    resp = bank.customer.register(register_payload(username, "Pwd@123", **{field: bad_value}))

    assert not has_success(resp.text), (
        f"{field}={bad_value} 居然注册成功，说明服务端没有格式校验"
    )
    assert errors(resp.text), "应给出字段格式错误提示"


@pytest.mark.pending
def test_tc_reg_011_too_long(bank):
    """TC-REG-011 各字段 500 字符 → 长度上限规则待确认。"""
    long_text = "A" * 500
    resp = bank.customer.register(
        register_payload(gen_username(), "Pwd@123", **{"customer.firstName": long_text})
    )
    print(f"\n[实测] 500 字符名字注册：success={has_success(resp.text)} "
          f"errors={errors(resp.text)} status={resp.status_code}")
    pytest.xfail("待产品确认：各字段长度上限。当前无长度限制，超长可入库")


@pytest.mark.pending
def test_tc_reg_012_single_space(bank):
    """TC-REG-012 只填一个空格 → 是否算已填，待产品确认。"""
    resp = bank.customer.register(
        register_payload(gen_username(), "Pwd@123", **{"customer.firstName": " "})
    )
    print(f"\n[实测] 名字为单个空格：success={has_success(resp.text)} errors={errors(resp.text)}")
    pytest.xfail("待产品确认：空白字符是否应视为未填（服务端应 trim 后判空）")
