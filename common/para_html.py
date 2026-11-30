"""ParaBank 页面级响应解析：注册/登录用的是 HTML 页面，不是 JSON。

单独放一个文件，是因为"从 HTML 里抠错误提示"属于通用解析工具，
既不属于接口层（不碰网络），也不属于断言层（不判对错）。
"""

import re

_ERROR_RE = re.compile(r'class="error"[^>]*>(.*?)<', re.S)
_TAG_RE = re.compile(r"<[^>]+>")


def errors(html: str) -> list:
    """取出页面里所有 class="error" 的提示文案，按出现顺序返回。"""
    items = []
    for raw in _ERROR_RE.findall(html):
        text = re.sub(r"\s+", " ", _TAG_RE.sub("", raw)).strip()
        if text:
            items.append(text)
    return items


def has_success(html: str) -> bool:
    """注册成功的唯一可靠标志（该接口成功失败都返回 200，只能看正文）。"""
    return "created successfully" in html.lower()
