"""业务动作门面：把接口类组合成"开客户""开户""转账"这类业务动作。

分层（从下往上）：
    common/http_client.py      请求怎么发（URL 拼接、Accept 头、超时、日志）
    api/*_api.py       单个接口怎么调（一个方法对一个接口）
    api/bank.py         本文件：多个接口组合成一个业务动作
    scripts/           只调 bank 的方法，不碰 URL / Session / 请求头
"""

from api.api_account import ApiAccount
from api.api_customer import ApiCustomer
from api.api_transaction import ApiTransaction
from config import BASE_URL, DEFAULT_PASSWORD
from common.data_factory import gen_username, register_payload


class Customer:
    """一个刚注册好的客户：自带一个 CHECKING 账户（初始余额 515.50）。"""

    def __init__(self, customer_id, username, password, account_id):
        self.customer_id = customer_id
        self.username = username
        self.password = password
        self.account_id = account_id

    def __repr__(self):
        return f"<Customer {self.username} id={self.customer_id} account={self.account_id}>"


class Bank:
    """用例只调这里的方法：不关心 URL、请求头、Session 怎么来的。"""

    def __init__(self):
        self.customer = ApiCustomer(BASE_URL)
        # 三个 API 共用一个 Session：Cookie 和请求头自动携带
        self.account = ApiAccount(BASE_URL, session=self.customer.session)
        self.txn = ApiTransaction(BASE_URL, session=self.customer.session)

    def close(self):
        """归还连接（对应 Web 项目里的 driver.quit()）。"""
        self.customer.session.close()

    # ---------- 造数据 ----------
    def new_customer(self, password=DEFAULT_PASSWORD):
        """注册一个新客户并登录，返回 Customer（含 customer_id 和 account_id）。"""
        username = gen_username()
        resp = self.customer.register(register_payload(username, password))
        assert "successfully" in resp.text, f"注册失败：{resp.text[:200]}"

        login_resp = self.customer.login(username, password)
        assert login_resp.status_code == 200, f"新客户登录失败：{login_resp.text[:200]}"
        customer_id = login_resp.json()["id"]

        accounts = self.customer.accounts(customer_id)
        assert accounts, f"新客户 {username} 没有账户"
        return Customer(customer_id, username, password, accounts[0]["id"])

    # ---------- 动作 ----------
    def balance(self, account_id):
        """读账户当前余额。每次都真实请求，不缓存——余额是会变的。"""
        return self.account.balance(account_id)

    def transfer(self, from_account_id, to_account_id, amount):
        """发起转账，返回原始 Response；"成功没有"由用例自己判（响应是纯文本）。"""
        return self.txn.transfer(from_account_id, to_account_id, amount)

    def history(self, account_id):
        """列出账户全部流水，返回列表（元素含 type / amount / date / description）。"""
        return self.txn.history(account_id)

    def find_transaction(self, account_id, type_=None, amount=None, description=None):
        """按条件筛流水，返回列表；断言"这笔转账被记账了"时用它。

        为什么不取 history[0]：接口没有承诺新记录排在前面，靠索引等于依赖未定义行为。
        """
        return self.txn.find(account_id, type_=type_, amount=amount, description=description)
