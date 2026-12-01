# virtual-bank-e2e · 用自然语言驱动测试一个金融系统

![Scenarios](https://img.shields.io/badge/E2E-6%2F8-blue)
![Steps](https://img.shields.io/badge/steps-60-brightgreen)
![AI](https://img.shields.io/badge/AI%20calls-0%25-success)
![License](https://img.shields.io/badge/license-MIT-green)

> 用 **aiui**（配套测试框架）对开源项目 [GoldenThrust/Virtual-Bank](https://github.com/GoldenThrust/Virtual-Bank)
> 做端到端测试：5 条自然语言计划、60 个步骤、全部通过。

这个仓库不是框架，而是**框架在真实系统上的落地案例**：
计划怎么写的、断言为什么这么定、哪些场景这个 SUT 根本测不了，都在这里。

![Virtual-Bank Dashboard](docs/images/dashboard.png)

---

## 🎯 测试结果

| 指标 | 数值 |
|---|---|
| 计划 / 步骤 | **5 / 60** |
| 通过率 | **5 passed（37.7s）** |
| 定位分布（暖缓存） | cache 为主，rule 少量，**AI 0 次** |
| 冷缓存 AI 调用 | 1 次（开户页 `placeholder="+"` 输入框，conf 0.70） |
| 执行方式 | `pytest tests/test_plans.py`（每计划独立浏览器） |

## 📋 场景覆盖

| # | 场景 | 计划 | 结果 |
|---|---|---|---|
| E1 | 注册 + 登录（头像上传、出生日期） | `vb_e1_register_login` | ✅ 17 步 |
| E2 | 开立多币种账户（JPY） | `vb_e2_create_account` | ✅ 14 步 |
| E3 | 同币种转账 100 USD + 流水 | `vb_e3_transfer` | ✅ 13 步 |
| E4 | 跨币种转账 37 USD → EUR | `vb_e4_cross_currency` | ✅ 13 步 |
| E7 | 交易流水断言 | 并入 E3 / E4 | ✅ |
| E8 | 未登录访问受保护页（负向） | `vb_e8_permission` | ✅ 3 步 |

> E5/E6 不是没写：`DebitCardList` 权限是 `IsAdminUser`，用户端只有 list/retrieve，
> `debit_cards/urls.py` 为空，卡是开 CURRENT 账户时后端自动创建的。详见 [执行记录](docs/05-M5-执行记录.md)。

## 🚀 如何复现

### 1. 起被测系统

```bash
docker compose -f sut/virtual_bank/docker-compose.yml up -d
# api :8030  client :8040  postgres :55432  redis :56379
```

两个必要的环境适配（不改业务代码）：

- **端口**：本机 5432 被占用，Postgres 映射到 55432；
- **浏览器侧 API 地址**：镜像默认 `API_URL=http://api:8030`，浏览器解析不了容器主机名，
  用只读挂载把 `window.API_BASE_URL` 固定为 `http://localhost:8030`（`sut/virtual_bank/overrides/base.html`）。

### 2. 跑计划

```bash
# 先装框架（或用同级目录的 aiui 源码）
# 方式一：同级目录安装源码（推荐）
pip install -e ../aiui

# 方式二：从 GitHub 安装
pip install git+https://github.com/<your-name>/aiui.git

# 把本仓库的计划放进框架的 plans/ 目录，或直接指定
export AIUI_PLANS_GLOB='vb/*.json'
pytest tests/test_plans.py --alluredir=artifacts/allure-results
allure generate artifacts/allure-results -o allure-report --clean
```

### 3. 计划长什么样

```json
{
  "id": "s8",
  "action": "input",
  "risk": "L3",
  "intent": "输入转账金额",
  "target": { "description": "转账金额输入框", "hints": { "label": "Amount" } },
  "value": "100"
}
```

目标只写「描述 + 语义线索」，不写选择器；`risk` 最终由执行层重新判定，
L3 步骤需要 `aiui approve` 签核 + 运行时 `--allow-high-risk` 才放行。

## 🐞 测试发现的 SUT 问题

| # | 问题 | 现象 |
|---|---|---|
| 1 | 浏览器侧 `API_BASE_URL` 指向容器主机名 | 转账/开户点了没反应，后端**连请求都收不到** |
| 2 | `chart.js` 空引用 | 每页 console 报 `Cannot read properties of undefined (reading 'user')` |
| 3 | Postgres 端口冲突 | 5432 与本机 PostgreSQL 冲突，容器起不来 |
| 4 | 注册表单 HTML5 静默拦截 | `date_of_birth` 必填但无显式提示，提交被浏览器拦住且无网络请求 |

前两条属于被测系统的真实缺陷，后两条是部署/交互层面的坑，都记录在 [执行记录](docs/05-M5-执行记录.md)。

## 📁 仓库结构

```text
virtual-bank-e2e/
├─ plans/vb/                    5 条自然语言计划（可直接跑）
├─ sut/virtual_bank/
│  ├─ docker-compose.yml        端口让开的部署文件
│  ├─ e2e-requirements.md       8 条场景的中文需求原文
│  ├─ testdata.yaml             账号 / 卡 / 金额基线
│  ├─ smoke.ps1                 部署后探活（只读 GET）
│  └─ overrides/base.html       唯一的 SUT 环境适配（API 地址）
├─ tools/make_vb_plans.py       计划生成器（可读性更好）
├─ docs/                        测试方案 / 执行记录 / 对比报告
└─ docs/images/                 Dashboard 截图
```

## 📚 文档

- [测试方案](docs/04-M5-VirtualBank测试方案.md)：部署、镜像备选、8 场景设计、验收标准
- [执行记录](docs/05-M5-执行记录.md)：实测数据、SUT 适配、能力边界验证
- [对比报告](docs/06-M5-对比报告.md)：手写脚本 vs 自然语言驱动的成本对比

## 🤝 相关仓库

- **aiui** —— 本仓库使用的测试框架（3 级定位 / 护栏 / 6 类证据）

## 🔐 安全与密钥

- 本仓库**没有任何真实 API key**：`docker-compose.yml` 里的 `POSTGRES_PASSWORD` / `SECRET_KEY` / `JWT_KEY`
  都是本地一次性测试环境的默认值，可用 `sut/virtual_bank/.env`（已忽略）覆盖；
- `testdata.yaml` 与计划里的账号密码（`Passw0rd!` 等）是本地 SUT 的测试数据，不对应任何线上系统；
- 被测系统只监听 `localhost`，不要把这个 compose 暴露到公网。

## 📄 License

[MIT](LICENSE)。被测系统 [GoldenThrust/Virtual-Bank](https://github.com/GoldenThrust/Virtual-Bank) 亦为 MIT。
