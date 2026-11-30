"""账户相关接口：开户 / 查账户详情 / 取余额。"""

from common.http_client import HttpClient


class ApiAccount(HttpClient):
    def create(self, customer_id, account_type, from_account_id):
        """开户。参数全部拼在 URL 上；account_type: 0=CHECKING 1=SAVINGS 2=LOAN。

        注意：响应体里的 balance 恒为 0（创建前快照），真实余额必须回查。
        """
        return self.post(
            "/services/bank/createAccount"
            f"?customerId={customer_id}"
            f"&newAccountType={account_type}"
            f"&fromAccountId={from_account_id}"
        )

    def create_account(self, customer_id, from_account_id, account_type=1):
        """开户并返回新账户 id —— 高频取值的封装。

        只是 create() 外面包了一层"断言成功 + 取 id"，因为绝大多数用例拿到 id 就够了。
        如果你要看完整响应（比如断言 balance 字段），直接调 create()，别用这个。
        注意：返回体里的 balance 恒为 0，真实余额（100.00）必须回查 detail()。
        """
        resp = self.create(customer_id, account_type, from_account_id)
        assert resp.status_code == 200, f"开户失败：{resp.status_code} {resp.text[:200]}"
        return resp.json()["id"]

    def detail(self, account_id):
        """查账户详情，直接返回解析后的字典（id / customerId / type / balance）。"""
        return self.get(f"/services/bank/accounts/{account_id}").json()

    def balance(self, account_id):
        """只取余额一个数，是资金类用例里最常用的取值方法。"""
        return self.detail(account_id)["balance"]
