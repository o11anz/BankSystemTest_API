"""
环境配置：换环境只动这个文件。

所有"硬编码"都集中在这里，用例和接口层不出现地址、密码、业务常量。
"""

BASE_URL = "http://localhost:8080/parabank"
TIMEOUT = 10

DEFAULT_PASSWORD = "Pwd@123"

# ---- 业务常量（来自需求分析表实测值）----
INITIAL_BALANCE = 515.50      # 新客户注册后自动到账的 CHECKING 初始余额
OPEN_ACCOUNT_COST = 100.00    # 每开一个账户，从来源账户划走的金额

# ---- 存量数据 ----
# 只有"越权""已有账户"这类用例才用；主链路一律自造客户，不依赖存量
JOHN_ID = 12212
JOHN_ACCOUNT_ID = 12345
