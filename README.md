# ParaBank 接口自动化测试项目

> 对 Parasoft ParaBank（开源银行演示系统）的 6 个核心接口做接口自动化测试：**46 条用例 / 49 个测试函数 / 65 个执行项**，覆盖登录、注册、开户、转账、账户查询、交易流水，含越权（IDOR）、金额校验、数据一致性等安全与业务规则验证。

---

## 一、这个项目是什么

| 是 | 不是 |
|---|---|
| 一套**分层的接口自动化框架**（配置 / 接口 / 工具 / 用例四层） | 不是录制回放的脚本集合 |
| **先设计后编码**：需求分析表 → 接口契约表 → 测试点 → 用例表 → 代码 | 不是"照着接口写断言" |
| 断言分三层：协议层 / 业务层回查 / 数据一致性 | 不是只断 `status_code == 200` |
| 已知缺陷用 `xfail(strict=True)` 记账，修复后自动报错提醒 | 不是把缺陷固化成"预期" |

**项目产出物**（除代码外的交付文档）：

```
需求分析表 → 接口契约表 → 测试点（XMind）→ 用例表（Excel）→ 自动化代码 → 用例索引 → 缺陷清单
```

---

## 二、快速开始

### 1. 启动被测系统

```bat
D:\parabank-env\start-parabank.bat      :: 启动（冷启动约 135 秒）
D:\parabank-env\stop-parabank.bat       :: 停止
```

> 启动后弹出的最小化黑窗口（标题 `ParaBank Tomcat`）不能关，关掉等于停服。
> 浏览器访问 http://localhost:8080/parabank/ ，内置账号 `john` / `demo`。

**首次部署或数据错乱时**，重建数据库：

```bash
curl -X POST "http://localhost:8080/parabank/services/bank/cleanDB"
curl -X POST "http://localhost:8080/parabank/services/bank/initializeDB"
```

### 2. 安装依赖

```bash
E:\AAAstudy\python\python.exe -m pip install -r requirements.txt
```

### 3. 运行

```bash
cd E:\AAAstudy\BankSystemTest_API
E:\AAAstudy\python\python.exe -m pytest
```

预期结果：

```
39 passed, 26 xfailed in 4.64s
```

---

## 三、目录结构

```
BankSystemTest_API/
├── config.py              配置层：地址 / 超时 / 业务常量（换环境只改这里）
├── conftest.py            fixture：服务探活、造客户、造双账户、bank 会话
├── pytest.ini             运行配置：标记、testpaths、关闭 cacheprovider（见 FAQ）
├── requirements.txt       依赖
│
├── api/                   接口层：一个文件一个业务域，只负责"怎么调"，不含断言
│   ├── api_customer.py      注册 / 登录 / 客户详情 / 名下账户
│   ├── api_account.py       开户 / 账户详情 / 查余额
│   ├── api_transaction.py   转账 / 流水 / 流水筛选
│   └── bank.py              业务编排：把多个接口组合成"开客户""开户""转账"
│
├── common/                通用层：与业务无关，换被测系统也能复用
│   ├── http_client.py       HttpClient：URL 拼接、统一 Accept 头、超时、日志
│   ├── data_factory.py      造数据：随机用户名、注册表单（支持字段覆盖）
│   ├── assertions.py        断言封装：状态码 / Content-Type / JSON / 金额浮点比较
│   └── para_html.py         解析注册页 HTML 里的错误文案
│
├── scripts/               用例层：一个文件一个模块，一个函数一条用例
│   ├── test_e2e_main_flow.py   主链路（1）
│   ├── test_login.py           登录（8）
│   ├── test_register.py        注册（9，10 个函数）
│   ├── test_account.py         开户（9，11 个函数）
│   ├── test_transfer.py        转账（11）
│   ├── test_query.py           查询（6）
│   └── test_common.py          接口通用规范（2）
│
├── data/                  测试数据文件（预留）
├── report/                Allure 原始结果：pytest 每跑一次重写
├── allure-report/         生成的静态 HTML 报告（可压缩分发）
└── docs/
    └── 用例索引.md          49 个函数的一页索引（按 TC 编号 / 关键字检索）
```

---

## 四、运行命令

| 目的 | 命令 |
|---|---|
| 全量（默认） | `python -m pytest` |
| 只跑主链路 | `python -m pytest -m e2e` |
| 只跑某模块 | `python -m pytest tests/test_transfer.py -v` |
| 按关键字挑 | `python -m pytest -k idor` |
| 只跑 P0 | `python -m pytest -m p0` |
| 只跑待确认项 | `python -m pytest -m pending` |
| 看详细失败原因 | `python -m pytest --tb=long` |
| 生成 HTML 报告 | `python -m pytest --html=report/report.html --self-contained-html` |

> 在 PyCharm 里直接点运行也可以，但**必须先 `cd` 到项目根**，否则读不到 `pytest.ini`。

---

## 五、结果怎么读

```
39 passed, 26 xfailed
```

跑完 `pytest` 后用 `allure serve report` 看可视化报告，总览如下（65 个执行项、0 failed）：

![Allure 报告总览](docs/screenshots/allure-overview.png)

| 状态 | 数量 | 含义 |
|---|---|---|
| `passed` | 39 | 系统行为符合预期 |
| `xfailed` | 26 | **用例执行了，系统没通过**；其中 19 项已确认缺陷，7 项规则待产品确认 |
| `failed` | 0 | 没有"预期不明"的结果 |

**"全绿"不等于"系统没问题"**。正确读法是：65 个执行项全部拿到了确定结论——符合预期的 39 项，暴露出问题的 26 项。

关于 `xfail(strict=True)`：

- 现在 → 记为 `xfailed`，不污染流水线
- 缺陷修复后 → 自动变成 `XPASS` 并**报错**，提醒你把标记摘掉

数量关系：

```
46 条用例（Excel 用例表）
  └─ 49 个函数（3 处因前置条件不同拆成 a/b）
       └─ 65 个执行项（parametrize 展开：10 个必填字段、2 个大小写、2 个越界……）
```

---

## 六、分层设计

```
用例层 tests/      表达"验证什么"     ← 只有业务动作 + 断言，看不到 URL 和 headers
接口层 api/        表达"怎么调"       ← 一个方法一个接口，返回 response，不判断对错
工具层 utils/      表达"怎么造/怎么比" ← 与业务无关，可被任何项目复用
配置层 config.py   表达"在哪跑"       ← 唯一的硬编码出口
```

**判断分层是否漏了，只看一句**：用例里出现 `url` 或 `headers`，就是漏了。

### 一条用例的完整数据流

以 `TC-TRF-001`（正常转账）为例：

```python
cust = bank.new_customer()                    # 造客户（注册 → 自动登录 → 拿到 customerId）
acc1 = cust.create_account()                 # 开户 → 拿到 accountId，余额 100.00
acc2 = cust.create_account()                 # 第二个账户，作为转入方

before1 = bank.balance(acc1)                  # Arrange：记下前值
before2 = bank.balance(acc2)

resp = bank.transfer(acc1, acc2, 10)          # Act：转账

assert resp.status_code == 200               # Assert 第一层：协议
assert "Successfully transferred" in resp.text
assert bank.balance(acc1) == before1 - 10     # Assert 第二层：数据真的变了
assert bank.balance(acc2) == before2 + 10
assert (before1 - bank.balance(acc1)) == (bank.balance(acc2) - before2)   # 第三层：守恒
```

三个关键设计：

1. **不写死余额**（不写 `assert balance == 405.50`）——用例要能重复执行，第二次跑余额就变了；用"前值 ± 变化量"才是可重复的断言。
2. **必须回查**——接口返回 `balance` 是创建前的快照（开户恒为 0），只信响应体必然误判。
3. **守恒校验**——A 减少量必须等于 B 增加量，能抓住"钱凭空消失/多出来"这类最严重的账务 bug。

---

## 七、测试范围

| 模块 | 接口 | 重点 |
|---|---|---|
| 登录 | `GET /services/bank/login/{u}/{p}` | 大小写敏感、错误文案防枚举 |
| 注册 | `POST /parabank/register.htm` | 10 个必填、格式校验、用户名唯一 |
| 开户 | `POST /services/bank/createAccount` | 类型枚举、缺参、越权、余额扣减 |
| 转账 | `POST /services/bank/transfer` | 金额边界、同账户、越权、守恒 |
| 账户查询 | `GET /services/bank/customers/{id}/accounts` | 越权、非法 id |
| 交易流水 | `GET /services/bank/accounts/{id}/transactions` | 越权、字段完整性 |

### 明确不测（写进测试方案）

- 账单支付（`/billpay`）、贷款申请（`/requestLoan`）——并列业务分支，不进主链路，时间紧时砍
- 证券买卖（`buyPosition` / `sellPosition`）——依赖行情数据，规则不可推导
- 性能、兼容性、易用性——不属于接口自动化范畴
- 破坏性接口（`cleanDB` / `shutdownJmsListener`）——执行会污染环境

---

## 八、已知缺陷（9 类 / 19 项）

| 编号 | 等级 | 问题 | 影响 |
|---|---|---|---|
| BUG-001 | 中 | 注册对 SSN / 邮编 / 电话无格式校验，传 `not-a-ssn`、`XYZ`、`abc` 仍注册成功 | 脏数据入库 |
| BUG-002 | 低 | 开户类型越界（999 / -1）返回 **500 HTML** | 错误码不专业，前端无法识别 |
| BUG-003 | **高** | **越权（IDOR）**：可用他人账户作为开户资金来源；可查他人账户列表与流水；可从他人账户转账 | 资金可被任意划转 |
| BUG-004 | **高** | 转账金额 0 / 负数 / 超余额全部放行；**负数会反转资金方向**（转出方变多、转入方变少） | 账户可被刷成负数 |
| BUG-005 | 中 | 转出账户 = 转入账户被放行 | 无意义的资金空转 |
| BUG-006 | 中 | 错误响应格式不统一：404 空响应 / 500 HTML / 400 纯文本 / 200 JSON 混用 | 客户端无法统一处理 |
| BUG-008 | 低 | 登录用户名或密码为空返回 **404 空响应** | 调用方拿不到任何提示 |
| BUG-009 | 中 | 开户不传 `newAccountType` 被当成 0，直接开成 CHECKING | 参数校验缺失 |

每条缺陷对应的用例与函数：见 [`docs/用例索引.md`](docs/用例索引.md) 第四章「xfail 速查」。

---

## 九、怎么加一条新用例

1. 在 `tests/` 对应模块文件末尾加函数，命名 `test_tc_<模块>_<编号>_<英文短语>`；
2. 函数体三行：发请求 → 断言状态码 → 断言业务结果（断言统一用 `utils/assertions.py`）；
3. 单独跑通，再跑全量确认没污染别人的数据。

**两条硬规矩**：

- **数据一律现造**：用 `bank.new_customer()`，不要用固定账号 `john`（存量数据会被别的用例改掉）。
- **预期不能从实现反推**：断言依据来自需求分析表或契约表。把"系统现在这样"当成"应该这样"，等于把缺陷写进预期。

---

## 十、FAQ

**Q1：为什么每个请求都要带 `Accept: application/json`？**
ParaBank 的 REST 接口不带这个头会返回 **XML**，`response.json()` 直接抛 `JSONDecodeError`。已在 `HttpClient.__init__` 里统一设置。
注意：`requests.Session` 默认自带 `Accept: */*`，所以**不能用"头为空才设置"来判断**，必须无条件覆盖。

**Q2：`pytest.ini` 里为什么关掉 `cacheprovider`？**
本机（E: 盘）跑完用例后进程不退出，就是卡在写 `.pytest_cache`。`-p no:cacheprovider` 解决。
代价：用不了 `--lf`（只跑上次失败）和 `--ff`，对本项目无影响。

**Q3：注册成功了，怎么断言？**
`register.htm` **成功和失败都返回 HTTP 200**，状态码不可信。必须解析页面：
成功看 `Your account was created successfully`，失败看 `class="error"` 的文案（`utils/para_html.py`）。

**Q4：跑多次会不会互相污染？**
不会。主链路和绝大多数用例都**现造客户**，用户名带时间戳 + uuid 后缀。只有越权类用例用存量账号（`config.py` 里的 `JOHN_ID`），且只读不写。

**Q5：为什么有几条用例一直 xfail，不修掉吗？**
xfail 的对象是**被测系统的缺陷**，不是用例写错了。修的是 ParaBank 的代码，不是测试代码。等它修好，`strict=True` 会让这些用例自动变红提醒摘标记。

**Q6：换个环境怎么跑？**
只改 `config.py` 的 `BASE_URL`。接口路径、业务常量（初始余额、开户成本）都在这个文件里。

**Q7：为什么跑起来很慢、像卡住了？**
先确认被测服务在不在：浏览器打开 http://localhost:8080/parabank/ ，打不开就是服务没启动。
服务不通时每个请求要等 `TIMEOUT = 10` 秒，65 个执行项拖到 2 分钟以上很正常（实测服务关闭时：`36 failed, 10 passed, 19 xfailed in 154.94s`；服务正常时：`39 passed, 26 xfailed in 4.64s`）。
**排查顺序永远是：先看服务，再看代码。**

**Q8：数据库被自己跑乱了怎么办？**
跑接口重建：先 `POST /services/bank/cleanDB`，再 `POST /services/bank/initializeDB`（返回 204）。
主链路用例不依赖存量数据，但越权类用例依赖 `john`（`JOHN_ID = 12212`），数据库清空后这两条会失败。

---

## 十一、相关文档

| 文档 | 内容 |
|---|---|
| `docs/用例索引.md` | 49 个函数的一页索引：TC 编号 / 测什么 / 数据组 / 缺陷标记 |
| 需求分析表.xlsx | 6 个模块的操作、输入项、必填、限制、系统提示语、业务规则 |
| 接口契约表.docx | 6 个接口的请求头 / 参数位置 / 成功与失败响应 / 前置依赖 / 副作用 |
| 测试点.xmind | 6 模块约 50 个测试点，含断言备注与"待确认"标记 |
| 接口测试用例表.xlsx | 46 条用例（八大要素 + 接口信息 + 是否自动化） |

---

## 十二、环境说明

| 项 | 值 |
|---|---|
| 被测系统 | ParaBank 6.0.0-SNAPSHOT（Apache-2.0 开源） |
| 部署方式 | 本地 Tomcat 11 + 内置 HyperSQL（无 WAF、数据可重置） |
| Python | 3.13.9 |
| pytest | 9.1.1（+ allure-pytest 2.16.2 / pytest-html 4.2.0） |
| requests | 2.33.1 |

> 被测系统是**公开的测试靶场**，不是生产环境；所有测试数据都是造出来的，不涉及真实客户信息。
