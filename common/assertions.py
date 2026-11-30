"""通用断言：只回答"怎么比"，不回答"比什么"。

每条断言都带失败信息，保证红的时候能直接看出实际值。
"""


def assert_status(resp, expected, msg=""):
    """校验 HTTP 状态码；失败时把实际码和响应前 200 字一起打出来，方便直接定位。"""
    assert resp.status_code == expected, (
        f"{msg} 期望状态码 {expected}，实际 {resp.status_code}；"
        f"响应：{resp.text[:200]}"
    )


def assert_content_type(resp, expected="application/json", msg=""):
    """校验响应头 Content-Type 是否包含期望类型（默认 application/json）。

    为什么单独断言它：服务端不带 Accept 时会偷偷返回 XML，此时 .json() 才报错，
    错误信息会指向"解析失败"而不是"格式不对"，绕远路。
    """
    ct = resp.headers.get("Content-Type", "")
    assert expected in ct, f"{msg} 期望 Content-Type 含 {expected}，实际 {ct}；响应：{resp.text[:120]}"


def assert_json(resp, msg=""):
    """先验格式再解析：避免 JSONDecodeError 冒充测试结果。"""
    assert_content_type(resp, "application/json", msg)
    return resp.json()


def assert_contains(resp, text, msg=""):
    """校验响应正文包含某段文字——纯文本接口（转账）唯一能用的断言。
    例：assert_contains(resp, "Successfully transferred")
    """
    assert text in resp.text, f"{msg} 响应中未找到「{text}」；实际：{resp.text[:200]}"


def assert_amount_equal(actual, expected, msg=""):
    """金额比较：容忍浮点误差，避免 0.1+0.2 这类假失败。"""
    assert abs(float(actual) - float(expected)) < 0.001, (
        f"{msg} 金额不符：期望 {expected}，实际 {actual}"
    )
