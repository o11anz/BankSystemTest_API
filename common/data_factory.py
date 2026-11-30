"""测试数据工厂：只负责"造输入"，不含任何请求和断言。"""

import random
import uuid
from datetime import datetime


def gen_username(prefix="stu"):
    """时间 + 6 位随机串，保证任何一次运行都不会撞用户名。

    以前用"秒级时间戳 + 3 位随机数"，跑整套用例时同一秒会建十几个客户，
    1/900 的碰撞概率被放大成"偶发红灯"——测试数据唯一性必须做到数学上不可能撞。
    """
    return f"{prefix}{datetime.now():%m%d%H%M%S}{uuid.uuid4().hex[:6]}"


def register_payload(username, password, **overrides):
    """注册表单的完整 11 个字段。

    overrides 用来构造异常用例，例如：
        缺手机号   register_payload(u, p, **{"customer.phoneNumber": ""})
        SSN 非法   register_payload(u, p, **{"customer.ssn": "not-a-ssn"})
    """
    data = {
        "customer.firstName": "Stu",
        "customer.lastName": "Tester",
        "customer.address.street": "1 Main St",
        "customer.address.city": "Beverly Hills",
        "customer.address.state": "CA",
        "customer.address.zipCode": "90210",
        "customer.phoneNumber": "13800138000",
        "customer.ssn": "123-45-6789",
        "customer.username": username,
        "customer.password": password,
        "repeatedPassword": password,
    }
    data.update(overrides)
    return data


def gen_amount(base=10, jitter=5):
    """生成一个正的小额随机金额（默认 10~15），用于不关心具体数额的用例。

    为什么随机：金额写死 10 时，多组数据在同一个账户上连续跑容易互相干扰；
    随机后每笔金额不同，回查流水时更好定位是哪一笔。
    """
    return round(base + random.uniform(0, jitter), 2)
