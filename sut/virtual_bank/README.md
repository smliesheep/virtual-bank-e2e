# Virtual-Bank 被测系统（SUT）

> 本目录只放**测试物料**（需求、数据、部署脚本），不放框架代码。
> 部署与执行步骤见 `docs/04-M5-VirtualBank测试方案.md`。

## 目录

```
sut/
├─ deploy/
│  └─ compose.override.yml     # 端口重映射（避开本机 5432）
└─ virtual_bank/
   ├─ e2e-requirements.md      # 8 条 E2E 的自然语言需求（直接喂 aiui plan）
   ├─ testdata.yaml            # 账号/卡/金额基线
   └─ smoke.ps1                # 部署后可用性探活（只读，不改数据）
```

## 顺序

1. `smoke.ps1` 确认 8030/8040 可访问；
2. 手工跑一遍注册/登录/转账（`docs/04` §2.3）；
3. 用 `aiui sniff` 采页面地图；
4. 按 `e2e-requirements.md` 逐条 `plan → approve → run`；
5. 两轮统计 → 对比报告。
