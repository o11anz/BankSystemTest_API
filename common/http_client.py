"""统一请求基类：只管"请求怎么发出去"，不管业务，也不管断言。"""

import logging

import requests

logger = logging.getLogger(__name__)


class HttpClient:
    """所有接口类的父类：持有 Session、base_url、超时时间，统一加 Accept 头。"""

    def __init__(self, base_url, session=None, timeout=10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session or requests.Session()
        # 全局只配一次：Accept 头漏一次就会拿到 XML，导致 .json() 抛异常。
        # 注意 requests 默认就带 `Accept: */*`，所以不能用"为空才设置"来判断，
        # 必须无条件覆盖成 application/json（这是本项目第 6 次踩同一个坑）。
        self.session.headers["Accept"] = "application/json"

    def request(self, method, path, **kwargs):
        """发一次请求：拼完整 URL、补默认超时、打一行日志，返回原始 Response。

        为什么统一在这里拼 URL：path 只写 /services/bank/xxx，base_url 只在 config 改一处。
        为什么返回原始 Response 而不是 json：有的接口返回纯文本（转账），有的返回 HTML（注册）。
        """
        url = f"{self.base_url}{path}"
        kwargs.setdefault("timeout", self.timeout)
        resp = self.session.request(method, url, **kwargs)
        logger.info("%-4s %s -> %s (%s bytes)", method, url, resp.status_code, len(resp.content))
        return resp

    def get(self, path, **kwargs):
        """GET 简写，等价于 request("GET", path, **kwargs)。"""
        return self.request("GET", path, **kwargs)

    def post(self, path, **kwargs):
        """POST 简写，等价于 request("POST", path, **kwargs)。"""
        return self.request("POST", path, **kwargs)
