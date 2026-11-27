"""生成 Virtual-Bank 的 E2E 计划（plans/vb/*.json）。

这些计划是「人工按真实 DOM 校准过的自然语言计划」：
- target 只写描述 + 语义 hints（label/placeholder/text/name），不写选择器；
- 高风险步骤（转账提交）由护栏判定并在计划里显式签核；
- 断言优先用「整页文本」（target=null），避免脆弱的选择器绑定。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from aiui.planning.models import (  # noqa: E402
    ActionType,
    Assertion,
    PlanStep,
    RiskLevel,
    TargetHints,
    TargetSpec,
    TestPlan,
)

BASE = "http://localhost:8040"
OUT = ROOT / "plans" / "vb"
ALICE_USD = "2704510827"
ALICE_EUR = "596891753237"
BOB_USD = "520244328110"
AVATAR = str(ROOT / "sut" / "virtual_bank" / "assets" / "avatar.png")


def step(sid, action, desc=None, hints=None, value=None, assertion=None,
         risk=RiskLevel.L0, intent="") -> PlanStep:
    target = TargetSpec(description=desc, hints=TargetHints(**(hints or {}))) if desc else None
    return PlanStep(id=sid, action=action, target=target, value=value,
                    assertion=assertion, risk=risk, intent=intent)


def nav(sid, path, intent="打开页面") -> PlanStep:
    return step(sid, ActionType.NAVIGATE, value=path, intent=intent)


def text_assert(sid, expected, kind="contains", intent="断言页面文本") -> PlanStep:
    return step(sid, ActionType.ASSERT_TEXT, assertion=Assertion(kind=kind, expected=expected),
                intent=intent)


def login(sid_start: int = 1, user: str = "vb_alice", pwd: str = "Passw0rd!", expect: str = "Quick Transfer"):
    return [
        nav(f"s{sid_start}", "/login/", "打开登录页"),
        step(f"s{sid_start + 1}", ActionType.INPUT, "用户名输入框",
             {"label": "Username", "name": "username"}, user, risk=RiskLevel.L1, intent="输入用户名"),
        step(f"s{sid_start + 2}", ActionType.INPUT, "密码输入框",
             {"label": "Password", "name": "password"}, pwd, risk=RiskLevel.L1, intent="输入密码"),
        step(f"s{sid_start + 3}", ActionType.CLICK, "登录按钮", {"text": "Sign In"},
             risk=RiskLevel.L2, intent="点击登录"),
        text_assert(f"s{sid_start + 4}", expect, intent="确认登录成功"),
    ]


# --------------------------------------------------------------------- E1
E1 = TestPlan(
    plan_id="vb_e1_register_login", title="E1 注册并登录", base_url=BASE,
    requirement="打开注册页，用 vb_dave 完成注册（含头像上传与出生日期），注册成功后用同一账号登录，断言进入仪表盘",
    tags=["vb", "e1", "auth"], steps=[
        nav("s1", "/register/", "打开注册页"),
        step("s2", ActionType.INPUT, "用户名输入框", {"label": "Username", "name": "username"},
             "vb_dave", risk=RiskLevel.L1, intent="输入用户名"),
        step("s3", ActionType.INPUT, "名输入框", {"label": "First name", "name": "first_name"},
             "Dave", risk=RiskLevel.L1, intent="输入名"),
        step("s4", ActionType.INPUT, "姓输入框", {"label": "Last name", "name": "last_name"},
             "Test", risk=RiskLevel.L1, intent="输入姓"),
        step("s5", ActionType.INPUT, "手机号输入框", {"label": "Phone number", "name": "phone_number"},
             "13900000009", risk=RiskLevel.L1, intent="输入手机号"),
        step("s6", ActionType.INPUT, "出生日期输入框", {"label": "Date of birth", "name": "date_of_birth"},
             "1995-01-01", risk=RiskLevel.L1, intent="输入出生日期"),
        step("s7", ActionType.INPUT, "头像上传控件", {"label": "Profile picture", "name": "profile_picture"},
             AVATAR, risk=RiskLevel.L1, intent="上传头像"),
        step("s8", ActionType.INPUT, "邮箱输入框", {"label": "Email", "name": "email"},
             "vb_dave@example.com", risk=RiskLevel.L1, intent="输入邮箱"),
        step("s9", ActionType.INPUT, "密码输入框", {"label": "Password", "name": "password1"},
             "Str0ngPass!x", risk=RiskLevel.L1, intent="输入密码"),
        step("s10", ActionType.INPUT, "确认密码输入框", {"label": "Password confirmation", "name": "password2"},
             "Str0ngPass!x", risk=RiskLevel.L1, intent="确认密码"),
        step("s11", ActionType.CLICK, "注册提交按钮", {"text": "Sign Up"}, risk=RiskLevel.L2, intent="提交注册"),
        text_assert("s12", "Need An Account", intent="断言注册成功后跳转到登录页"),
        *login(13, "vb_dave", "Str0ngPass!x", expect="Welcome"),
    ],
)

# --------------------------------------------------------------------- E2
E2 = TestPlan(
    plan_id="vb_e2_create_account", title="E2 开立多币种账户", base_url=BASE,
    requirement="登录 vb_alice 后，通过账户菜单新增一个 JPY 账户（名称 Alice JPY），断言账户列表出现该账户",
    tags=["vb", "e2", "accounts"], steps=[
        *login(1),
        step("s6", ActionType.CLICK, "账户菜单图标", {"text": "account"}, risk=RiskLevel.L2,
             intent="打开账户菜单"),
        step("s6w", ActionType.WAIT, value="800", intent="等待账户面板展开"),
        step("s7", ActionType.INPUT, "新增账户名称输入框", {"placeholder": "+"}, "Alice JPY",
             risk=RiskLevel.L1, intent="输入新账户名"),
        step("s7w", ActionType.WAIT, value="500", intent="等待 change 事件处理"),
        step("s8", ActionType.CLICK, "余额展示区", {"text": "Available balance"}, risk=RiskLevel.L0,
             intent="点击空白处触发 change 事件"),
        step("s9", ActionType.SELECT, "币种下拉框", {"name": "currency", "label": "Currency"}, "JPY",
             risk=RiskLevel.L1, intent="选择币种"),
        step("s10", ActionType.SELECT, "账户类型下拉框", {"name": "account_type", "label": "Account type"},
             "SAVINGS", risk=RiskLevel.L1, intent="选择账户类型"),
        step("s11", ActionType.CLICK, "创建账户按钮", {"text": "Create"}, risk=RiskLevel.L3,
             intent="提交创建账户"),
        nav("s12", "/dashboard/", "刷新仪表盘"),
        step("s13", ActionType.CLICK, "账户菜单图标", {"text": "account"}, risk=RiskLevel.L2,
             intent="再次打开账户菜单"),
        text_assert("s14", "Alice JPY", intent="断言新账户出现在列表"),
    ],
    approved_high_risk=["s11"],
)

# --------------------------------------------------------------------- E3
E3 = TestPlan(
    plan_id="vb_e3_transfer", title="E3 同币种转账 + 流水", base_url=BASE,
    requirement="登录 vb_alice，通过 Quick Transfer 向 Bob 的 USD 账户转账 100，"
                "刷新仪表盘后断言出现 Recent Transactions 且包含 Bob Li 与 -$100.00",
    tags=["vb", "e3", "transfer"], steps=[
        *login(1),
        step("s6", ActionType.CLICK, "快捷转账按钮", {"text": "Quick Transfer"}, risk=RiskLevel.L2,
             intent="打开转账表单"),
        step("s7", ActionType.INPUT, "收款账号输入框", {"label": "Account Number"},
             BOB_USD, risk=RiskLevel.L1, intent="输入收款账号"),
        step("s8", ActionType.INPUT, "转账金额输入框", {"label": "Amount"}, "100",
             risk=RiskLevel.L3, intent="输入转账金额"),
        step("s9", ActionType.CLICK, "发送按钮", {"text": "Send"}, risk=RiskLevel.L3, intent="提交转账"),
        nav("s10", "/dashboard/", "刷新仪表盘"),
        text_assert("s11", "Recent Transactions", intent="断言流水区出现"),
        text_assert("s12", "Bob Li", intent="断言收款人出现在流水"),
        text_assert("s13", "-$100.00", intent="断言出现 100 美元转出记录"),
    ],
    approved_high_risk=["s8", "s9"],
)

# --------------------------------------------------------------------- E8
E8 = TestPlan(
    plan_id="vb_e8_permission", title="E8 未登录访问受保护页面", base_url=BASE,
    requirement="未登录直接访问 /dashboard/，断言被重定向到登录页（出现 Sign In 与用户名输入框）",
    tags=["vb", "e8", "negative"], steps=[
        nav("s1", "/dashboard/", "未登录访问仪表盘"),
        text_assert("s2", "Sign In", intent="断言跳转到登录页"),
        step("s3", ActionType.ASSERT_ELEMENT, "用户名输入框", {"name": "username"},
             assertion=Assertion(kind="visible"), intent="断言登录表单可见"),
    ],
)


# --------------------------------------------------------------------- E4
E4 = TestPlan(
    plan_id="vb_e4_cross_currency", title="E4 跨币种转账", base_url=BASE,
    requirement="登录 vb_alice，从 USD 账户向自己的 EUR 账户转账 37 USD（跨币种），"
                "断言仪表盘流水出现该笔跨币种转出记录",
    tags=["vb", "e4", "transfer"], steps=[
        *login(1),
        step("s6", ActionType.CLICK, "快捷转账按钮", {"text": "Quick Transfer"}, risk=RiskLevel.L2,
             intent="打开转账表单"),
        step("s7", ActionType.INPUT, "收款账号输入框", {"label": "Account Number"},
             ALICE_EUR, risk=RiskLevel.L1, intent="输入 EUR 账户号"),
        step("s8", ActionType.INPUT, "转账金额输入框", {"label": "Amount"}, "37",
             risk=RiskLevel.L3, intent="输入跨币种金额"),
        step("s9", ActionType.CLICK, "发送按钮", {"text": "Send"}, risk=RiskLevel.L3, intent="提交转账"),
        step("s10", ActionType.WAIT, value="1500", intent="等待转账请求完成"),
        nav("s11", "/dashboard/", "刷新仪表盘"),
        text_assert("s12", "Recent Transactions", intent="断言流水区出现"),
        text_assert("s13", "-$37.00", intent="断言跨币种转出记录出现"),
    ],
    approved_high_risk=["s8", "s9"],
)
def dump(plan: TestPlan) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    plan.plan_hash = plan.compute_hash()
    p = OUT / f"{plan.plan_id}.json"
    p.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    return p


if __name__ == "__main__":
    for plan in (E1, E2, E3, E4, E8):
        print("wrote", dump(plan))
