"""资金相关接口：转账 / 查交易流水。"""

from common.http_client import HttpClient


class ApiTransaction(HttpClient):
    def transfer(self, from_account_id, to_account_id, amount):
        """转账。响应体是纯文本（Successfully transferred ...），不要用 response.json()。"""
        return self.post(
            "/services/bank/transfer"
            f"?fromAccountId={from_account_id}"
            f"&toAccountId={to_account_id}"
            f"&amount={amount}"
        )

    def history(self, account_id):
        """查流水，返回数组；字段 date 是毫秒时间戳，type 只有 Debit / Credit。"""
        return self.get(f"/services/bank/accounts/{account_id}/transactions").json()

    def find(self, account_id, type_=None, amount=None, description=None):
        """按条件筛选流水。不按索引取，避免依赖"新记录在前/在后"这种未定义顺序。"""
        result = []
        for t in self.history(account_id):
            if type_ is not None and t["type"] != type_:
                continue
            if amount is not None and abs(float(t["amount"]) - float(amount)) > 0.001:
                continue
            if description is not None and t["description"] != description:
                continue
            result.append(t)
        return result
