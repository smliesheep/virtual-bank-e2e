# M5 测试方案 —— 用项目一测 Virtual-Bank

| 项 | 内容 |
|---|---|
| 阶段 | M5（**待用户许可**，本文只做方案与物料准备，尚未部署、未执行） |
| 被测系统 | [GoldenThrust/Virtual-Bank](https://github.com/GoldenThrust/Virtual-Bank)（Django + DRF + PostgreSQL + Redis，MIT） |
| 测试依据 | 简历项目二「Virtual-Bank 金融银行自动化测试」的 8 条 E2E |
| 产出 | `plans/vb_*.json`、`artifacts/<run_id>/`、Allure 报告、`docs/05-M5-对比报告.md` |

## 0. 准备状态（本轮已完成，尚未部署）

| 物料 | 路径 | 状态 |
|---|---|---|
| 8 条 E2E 自然语言需求 | `sut/virtual_bank/e2e-requirements.md` | ✅ 已写，可直接喂 `aiui plan` |
| 测试数据基线 | `sut/virtual_bank/testdata.yaml` | ✅ 已写（账号待部署后回填） |
| 端口冲突解决方案 | `sut/deploy/compose.override.yml` | ✅ 已用 `docker compose config` 验证：db→55432、redis→56379、api→8030、client→8040 |
| 部署后探活脚本 | `sut/virtual_bank/smoke.ps1` | ✅ 已写（只读 GET，未执行） |
| SUT 运行环境 | `sut/virtual_bank/docker-compose.yml` | ✅ 已启动（api 8030 / client 8040 / db 55432） |

> 2026-11-27 已部署成功并跑通 4 条计划（44 步全过），执行记录见 `docs/05-M5-执行记录.md`。

---

## 1. 环境现状（2026-11-27 检查）

| 项 | 状态 | 影响 |
|---|---|---|
| Docker CLI | ✅ 29.4.3 | 可用 |
| Docker Compose | ✅ v5.1.3 | 可用 |
| Docker Desktop | ✅ 已安装（`C:\Program Files\Docker\Docker\Docker Desktop.exe`） | **守护进程未启动**（`docker info` 无输出）→ 部署前需先启动并等托盘变绿 |
| 本机 5432 | ⚠️ 已被占用（本机 PostgreSQL 在监听） | 必须把容器 Postgres 映射到 **55432**，否则启动即冲突 |
| 8030 / 8040 | ✅ 空闲 | 可直接用（API / 前端） |
| 网络 | ⚠️ 访问 Docker Hub / Google 存储不稳定（此前 chromedriver 下载已失败过） | 镜像拉取需备好国内加速地址；失败则走方案 C |
| Git | ✅ 2.49.0 | 可克隆仓库 |

---

## 2. 方案 A：部署 GoldenThrust/Virtual-Bank（首选）

### 2.1 启动步骤

```powershell
# 0) 先启动 Docker Desktop，等到 `docker info` 有输出
Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
docker info --format '{{.ServerVersion}}'      # 必须能打印版本号

# 1) 取代码
cd E:\实战项目\测试\sut
git clone --depth 1 https://github.com/GoldenThrust/Virtual-Bank.git

# 2) 配置
cd Virtual-Bank
copy .env.example .env
# 关键项：DB_HOST=db  DB_PORT=5432  REDIS_URL=redis://redis:6379/0  DEV=TRUE

# 3) 拉镜像（失败时换加速地址，见 2.2）
docker pull goldenthrust/virtual-bank

# 4) 起服务（override 文件把宿主机 5432 让开）
docker compose -f docker-compose.yml -f ..\deploy\compose.override.yml up -d

# 5) 健康检查
curl http://localhost:8030/api/          # API
curl http://localhost:8040/              # 前端（返回 HTML 即 OK）
```

### 2.2 镜像拉取失败的备选

| 手段 | 命令 |
|---|---|
| 配置镜像加速 | Docker Desktop → Settings → Docker Engine，加入 `registry-mirrors`（如 `https://docker.m.daocloud.io`），Apply & Restart |
| 直接改写镜像地址 | `docker pull docker.m.daocloud.io/goldenthrust/virtual-bank` 后 `docker tag` 回原名 |
| 本地构建 | 用仓库自带 Dockerfile：`docker build -t goldenthrust/virtual-bank .`（需能拉基础镜像 python:3.12-slim） |

### 2.3 造数与验收

1. 打开 `http://localhost:8040/`，手写注册两个用户 `vb_alice` / `vb_bob`（密码 `Passw0rd!`）；
2. 各开 USD、CNY 账户，记录账号（写进 `sut/virtual_bank/testdata.yaml`）；
3. 手工跑一次「USD→USD 转账 100」与「绑定借记卡」，确认业务可用；
4. 手工通过后，才允许进入自动化（避免把环境问题当成脚本问题）。

> 页面结构未知时，用 `aiui sniff http://localhost:8040/` 先拿页面地图，再生成计划。

---

## 3. 方案 C：自建轻量 Mock 银行（降级）

**触发条件**（任一满足即切换，切前会先向你确认）：

- Docker 守护进程无法启动 / 无权限；
- 镜像拉取连续失败且本地构建也不可行；
- GoldenThrust 前端需要真实邮件、外部依赖导致起不来。

**范围**：FastAPI + 原生 HTML/JS，复刻项目二页面结构：注册/登录、账户列表（多币种）、转账（同/跨币种）、借记卡绑定与支付、流水查询、权限与错误提示。
**代价**：约 0.5-1 天；**收益**：可造数、可注入缺陷、稳定离线，能完整覆盖 E1-E8。

---

## 4. 测试设计

### 4.1 八条 E2E 的自然语言需求

完整需求文本见 `sut/virtual_bank/e2e-requirements.md`（可直接喂给 `aiui plan`），这里只列断言重点：

| # | 场景 | 关键断言 | 预判高风险步骤 |
|---|---|---|---|
| E1 | 注册 + 登录 | 注册成功提示、登录后出现用户名/欢迎语 | 提交注册、点击登录（L2） |
| E2 | 开立多币种账户 | 账户列表新增 USD/CNY 两条，币种正确 | 创建账户（L3：账户类写操作） |
| E3 | 同币种转账 100 USD | 成功提示、付款方余额 -100、流水新增 | 输入金额 + 确认转账（L3） |
| E4 | 跨币种转账 50 USD→CNY | 汇率展示、到账金额 = 50×汇率、双方余额变化 | 同上（L3） |
| E5 | 借记卡支付 20 USD | 支付成功、卡余额/账户余额扣减 | 确认支付（L3） |
| E6 | 绑定借记卡 | 卡列表新增、卡号脱敏显示 | 提交绑卡（L3） |
| E7 | 流水查询（近 7 天 USD） | 条数与合计金额正确、分页可用 | 无（只读） |
| E8 | 异常与权限 | 未登录访问转账页 → 跳登录；余额不足 → 报错且余额不变 | 无（应被业务规则挡住） |

### 4.2 执行流程

```
aiui doctor                                   # ① 环境自检（驱动/key/allure/目录）
aiui sniff http://localhost:8040/             # ② 页面地图
aiui plan "<E1 需求>" --base-url http://localhost:8040 --sniff --yes -o plans/vb_e1.json
aiui lint plans/vb_e1.json                    # ③ 静态体检（hints/断言/签核）
aiui approve plans/vb_e1.json                 # ④ 人工看高风险清单
aiui approve plans/vb_e1.json s7 s9           # ⑤ 签核
aiui bench plans/vb_e1.json --rounds 2 --allow-high-risk all   # ⑥ 冷/暖两轮（自动出对比表）
aiui suite "plans/vb_*.json" --allow-high-risk all            # ⑦ 8 条一起跑 + 汇总
aiui report                                   # ⑧ Allure HTML
```

`bench` 会直接输出每轮的 cache / rule / ai 命中与 AI 占比，M5 的“两轮统计”不用手工抄数；
`suite` 输出 8 条计划的通过率、总步骤数与加权 AI 占比，并落盘 `artifacts/suite-*.json`。

**两轮口径**：第一轮允许走 AI（冷启动），第二轮统计“AI 调用占比 / 缓存命中率”，避免冷启动数据污染指标。

### 4.3 数据与隔离

- 每个场景用独立账号（`vb_alice` / `vb_bob` / `vb_carol`），避免用例间耦合；
- 金额固定（100 / 50 / 20），便于断言；
- 跨币种断言用「页面展示的汇率」反算，避免写死汇率；
- 执行顺序：E1 → E2 → E6 → E3/E4 → E5 → E7 → E8（E8 放最后，避免影响数据）。

---

## 5. 对比实验（交付重点）

同一批 8 条场景，两条路径各做一遍：

| 维度 | 手写脚本（项目二口径） | 自然语言驱动（项目一） |
|---|---|---|
| 编写耗时 | 记录每条从动手到跑通的分钟数 | 记录每条从写需求到计划落盘的分钟数 |
| 代码量 | 脚本行数 + 选择器数量 | 需求字数 + 计划 JSON 步数 |
| 稳定性 | 连续 3 轮通过率 | 连续 3 轮通过率（同口径） |
| AI 开销 | 0 | 调用次数、token、金额估算 |
| 失败定位 | 平均排查分钟 | 打开报告即定位的次数/耗时 |

产出 `docs/05-M5-对比报告.md`，包含：指标表、典型失败案例的证据截图、结论（哪些场景适合 AI 驱动、哪些仍应手写）。

---

## 6. 验收标准（M5）

1. E1-E8 **8/8** 以自然语言计划驱动跑通，连续 3 轮一致；
2. 暖缓存轮 AI 定位占比 **≤ 10%**、缓存命中率 **≥ 60%**；
3. 每条失败/拦截用例的 Allure 报告含 **6 类证据**，能直接指出失败步骤与原因；
4. 高风险步骤在未签核时 **100% BLOCKED**（至少演示 1 条）；
5. 产出对比报告，结论可写进简历/面试讲述。

---

## 7. 风险与应对

| 风险 | 应对 |
|---|---|
| Docker 守护进程起不来 / 需要管理员权限 | 先试启动 Docker Desktop；失败则切方案 C，并回报 |
| 镜像拉不下来 | 加速器 → 换镜像源 → 本地构建；全失败切方案 C |
| 5432 被本机 Postgres 占用 | 用 `sut/deploy/compose.override.yml` 把**宿主机**映射改到 55432（容器内仍是 5432，api 连 `db:5432` 不变，`.env` 的 `DB_PORT` 不用改） |
| GoldenThrust 前端依赖外部服务（邮件/Redis） | 关掉非核心功能（DEV=TRUE），只保留注册/登录/账户/转账/卡 |
| 页面结构与项目二描述不一致 | 以实际页面为准，用 `aiui sniff` 采图后重写 hints |
| 真实 API Key 消耗 | 计划生成每场景 1 次；定位只在规则失败时调用；两轮统计用暖缓存 |
| 测试数据被多轮执行污染 | 每轮用新账号（时间戳后缀），或重置数据库卷 |

---

## 8. 需要你确认的 4 件事（确认后我才动手）

1. **允许启动 Docker Desktop 并拉取镜像**（会占用磁盘，首次约 1-2GB）；
2. **允许修改容器端口映射**（Postgres 5432 → 55432），不动你本机已有的 Postgres；
3. 如果镜像拉取连续失败，是否**同意切方案 C**（自建 Mock，约多花 0.5-1 天）；
4. 对比实验里「手写脚本」那条基线：用项目二的数据**复述**即可，还是要我**真的再手写一遍** 8 条脚本做对照（约多 0.5 天）。
