"""pytest 公共夹具：只放前后置，不写业务代码。


    service       会话级：确认被测系统活着，没起就直接退出（对应 driver）
    customer      用例级：注册并登录一个新客户（对应 user）
    account_pair  用例级：备好转出/转入两个账户（对应 two_accounts）
    two_customers 用例级：备好受害者和攻击者，专供越权用例

业务动作全部在 api/bank.py，这里不出现 URL、请求头、断言。
"""

import logging

import pytest
import requests

from api.bank import Bank
from config import BASE_URL

logger = logging.getLogger(__name__)


def _service_alive():
    """探一下首页：200 说明 Tomcat 和 war 都起来了。"""
    try:
        return requests.get(f"{BASE_URL}/index.htm", timeout=5).status_code == 200
    except requests.RequestException:
        return False


@pytest.fixture(scope="session", autouse=True)
def service():
    """前置：确认 ParaBank 活着。

    以前没这一步时，服务停着跑全量要白等 154 秒、报 36 个 failed，
    最后才发现是服务没启动。现在一秒就说清楚原因。

    后置：整个会话结束打一行日志（API 项目没有浏览器要关）。
    """
    if not _service_alive():
        pytest.exit(
            "ParaBank 没启动：先双击 start-parabank.bat，"
            "等浏览器能打开 http://localhost:8080/parabank/ 再跑测试",
            returncode=1,
        )
    yield
    logger.info("测试会话结束")


@pytest.fixture
def bank():
    """每条用例一个独立 Bank（独立 Session），用例结束后关闭连接。"""
    b = Bank()
    yield b
    b.close()


@pytest.fixture
def customer(bank):
    """前置：注册并登录一个全新客户（自带一个 515.50 的 CHECKING 账户）。

    为什么每条用例造新客户而不是复用 john：
    ParaBank 没有删除客户的接口，只能靠"每次都是新数据"来隔离，
    否则前一条用例改了余额，后一条的断言就会莫名其妙地红。
    """
    return bank.new_customer()


@pytest.fixture
def account_pair(bank, customer):
    """前置：准备 (转出账户, 转入账户)。

    转出 = 注册自带账户（515.50 扣掉 100 后为 415.50）
    转入 = 新开户的 SAVINGS（100.00）
    """
    to_acc = bank.account.create_account(customer.customer_id, customer.account_id)
    yield customer.account_id, to_acc


@pytest.fixture
def two_customers(bank):
    """前置：两个互不相干的客户 (受害者, 攻击者)，用于越权（IDOR）用例。"""
    victim = bank.new_customer()
    attacker = bank.new_customer()
    return victim, attacker
