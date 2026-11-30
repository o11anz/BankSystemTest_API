"""客户相关接口：注册 / 登录 / 查客户 / 查客户账户列表。"""

from common.http_client import HttpClient


class ApiCustomer(HttpClient):
    def register(self, data):
        """注册是表单提交，且必须先 GET 一次拿到 JSESSIONID，否则服务端返回 500。"""
        self.get("/register.htm")
        return self.post("/register.htm", data=data)

    def login(self, username, password):
        """登录：用户名密码都是路径参数，且大小写敏感。"""
        return self.get(f"/services/bank/login/{username}/{password}")

    def detail(self, customer_id):
        """查客户资料，返回原始 Response；要看字段请自己 .json()。"""
        return self.get(f"/services/bank/customers/{customer_id}")

    def accounts(self, customer_id):
        """返回账户列表（JSON 数组），元素含 id / type / balance。"""
        return self.get(f"/services/bank/customers/{customer_id}/accounts").json()
