"""
业务线性代码
"""


import requests
import time

BASE_URL = "http://localhost:8080/parabank"
PASSWORD = "Pwd@123"
USERNAME = f"stu{int(time.time())}"


print("\n===== 1. 注册 =====")
# 注册

    # 1.准备请求
url_register = f"{BASE_URL}/register.htm"
data = {
    "customer.firstName": "Stu",
    "customer.lastName": "Tester",
    "customer.address.street": "1 Main St",
    "customer.address.city": "Beverly Hills",
    "customer.address.state": "CA",
    "customer.address.zipCode": "90210",
    "customer.phoneNumber": "13800138000",
    "customer.ssn": "123-45-6789",
    "customer.username": USERNAME,
    "customer.password": PASSWORD,
    "repeatedPassword": PASSWORD,
}

    # 2.发起请求
session = requests.Session()
session.get(url_register)
response = session.post(url=url_register, data=data)

    # 3.断言
print("status    :", response.status_code)
print("cookies   :", session.cookies.get_dict())
print("注册成功  :", "successfully" in response.text)
assert response.status_code == 200
assert "successfully" in response.text
print("用户名    :", USERNAME)



print("\n===== 2. 登录 =====")
# 登录

url_login = f"{BASE_URL}/services/bank/login/{USERNAME}/{PASSWORD}"
headers={"Accept": "application/json"}
response = session.get(url_login, headers=headers)

print("status    :", response.status_code)
print("body      :", response.text[:150])
assert response.status_code == 200
assert "application/json" in response.headers.get("Content-Type", "")
id = response.json().get("id")



print("\n===== 3. 查询客户列表 =====")
# 查询客户列表

customerId = id
url_customer_list = f"{BASE_URL}/services/bank/customers/{customerId}/accounts"
headers = {"Accept": "application/json"}
response = session.get(url_customer_list, headers=headers)

print("status    :", response.status_code)
print("body      :", response.text[:200])
assert response.status_code == 200
assert "application/json" in response.headers.get("Content-Type", "")
    # 取account_id，其他接口用
accounts = response.json()
account = accounts[0]
account_id = account["id"]
#account_id = response.json()[0].get("id")
print("账户 id   :", account_id)
print("账户类型  :", account["type"])
print("账户余额  :", account["balance"])



print("\n===== 4. 开户 =====")
# 开户

url_open_account = f"{BASE_URL}/services/bank/createAccount?customerId={customerId}&newAccountType=1&fromAccountId={account_id}"
headers = {"Accept": "application/json"}
response = session.post(url_open_account, headers=headers)

print("status    :", response.status_code)
print("body      :", response.text[:200])
assert response.status_code == 200
assert "application/json" in response.headers.get("Content-Type", "")

new_account = response.json()
new_account_id = new_account["id"]
print("新账户 id :", new_account_id)
print("返回的余额:", new_account["balance"])



print("\n===== 5. 转账 =====")
# 转账
TRANSFER_AMOUNT = 10
    # 转账前先记一次余额（后面要对比）
before_from = session.get(f"{BASE_URL}/services/bank/accounts/{account_id}", headers=headers).json()["balance"]
before_to = session.get(f"{BASE_URL}/services/bank/accounts/{new_account_id}", headers=headers).json()["balance"]
print("转账前  A:", before_from, " B:", before_to)

url_transfer = f"{BASE_URL}/services/bank/transfer?fromAccountId={account_id}&toAccountId={new_account_id}&amount={TRANSFER_AMOUNT}"
headers = {"Accept": "application/json"}
response = session.post(url_transfer, headers=headers)
print("status    :", response.status_code)
print("body      :", response.text[:200])
assert response.status_code == 200
assert "application/json" in response.headers.get("Content-Type", "")
assert "Successfully transferred" in response.text

    # ---- 回查两个账户----
after_from = session.get(f"{BASE_URL}/services/bank/accounts/{account_id}", headers=headers).json()["balance"]
after_to = session.get(f"{BASE_URL}/services/bank/accounts/{new_account_id}", headers=headers).json()["balance"]
print("转账后  A:", after_from, " B:", after_to)



print("\n===== 6. 查流水 =====")
# 查流水

url_tx = f"{BASE_URL}/services/bank/accounts/{account_id}/transactions"
response = session.get(url_tx, headers=headers)

print("status:", response.status_code)
print("body  :", response.text[:300])

assert response.status_code == 200
txs = response.json()
assert isinstance(txs, list), f"应返回数组，实际：{type(txs)}"
assert len(txs) > 0, "流水为空，转账没有记账"

# 找出刚才那笔转账（转出方）
sent = [t for t in txs
        if t["type"] == "Debit"
        and abs(t["amount"] - TRANSFER_AMOUNT) < 0.001
        and t["description"] == "Funds Transfer Sent"]
assert sent, f"没找到金额 {TRANSFER_AMOUNT} 的支出流水，实际：{txs}"
print("转出方流水:", sent[0])

# 转入方也应该有一条 Credit
url_tx_to = f"{BASE_URL}/services/bank/accounts/{new_account_id}/transactions"
txs_to = session.get(url_tx_to, headers=headers).json()
received = [t for t in txs_to
            if t["type"] == "Credit"
            and abs(t["amount"] - TRANSFER_AMOUNT) < 0.001
            and t["description"] == "Funds Transfer Received"]
assert received, f"转入方没找到收入流水，实际：{txs_to}"
print("转入方流水:", received[0])