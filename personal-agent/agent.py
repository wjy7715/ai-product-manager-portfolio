"""零依赖的多智能体任务助手：规划、执行、审核与人工确认。"""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent


@dataclass
class Step:
    tool: str
    args: dict[str, Any]
    risk: str
    reason: str


@dataclass
class Plan:
    intent: str
    summary: str
    steps: list[Step]


class StateStore:
    def __init__(self, path: Path | None = None):
        self.path = path or ROOT / "data" / "runtime.local.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text(json.dumps({"notes": [], "events": [], "outbox": []}, ensure_ascii=False, indent=2), encoding="utf-8")

    def read(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def write(self, state: dict) -> None:
        self.path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


class PlannerAgent:
    """将自然语言任务转换为受限工具计划。"""

    def plan(self, request: str) -> Plan:
        text = request.strip()
        if not text:
            return Plan("invalid", "任务为空", [])
        if any(word in text for word in ("删除", "清空", "付款", "转账")):
            return Plan("unsupported_high_risk", "检测到未开放的高风险操作", [])
        if "发送" in text or "发给" in text:
            recipient = self._match(text, r"(?:发送给|发给)([^，。\s]+)", "未指定收件人")
            content = self._match(text, r"(?:内容[是为：:]?|消息[是为：:]?)(.+)$", text)
            return Plan("send_message", f"向 {recipient} 发送消息", [Step("send_message", {"recipient": recipient, "content": content}, "high", "发送动作影响外部对象")])
        if any(word in text for word in ("安排", "日程", "会议", "提醒")):
            when = self._match(text, r"((?:今天|明天|后天)?\s*\d{1,2}(?::\d{2})?点?)", "时间待确认")
            title = re.sub(r"((?:今天|明天|后天)?\s*\d{1,2}(?::\d{2})?点?)", "", text)
            title = re.sub(r"安排|创建|添加|一个|日程|提醒", "", title).strip(" ，。") or "未命名事项"
            return Plan("create_event", f"创建日程：{title}", [Step("create_event", {"title": title, "when": when}, "medium", "写入个人日程")])
        if any(word in text for word in ("记下", "记录", "笔记")) and not any(word in text for word in ("查询", "搜索", "找一下", "查找")):
            content = re.sub(r"请|帮我|记下|记录|添加|一条|笔记|[：:]", "", text).strip(" ，。")
            return Plan("create_note", "保存一条笔记", [Step("create_note", {"content": content}, "medium", "写入个人数据")])
        if any(word in text for word in ("查看笔记", "搜索笔记", "笔记里", "有哪些笔记")):
            query = re.sub(r"请|帮我|查看笔记|搜索笔记|笔记里|有哪些笔记|关于", "", text).strip(" ，。？")
            return Plan("search_notes", "检索本地笔记", [Step("search_notes", {"query": query}, "low", "只读检索")])
        if any(word in text for word in ("查询", "搜索", "查找", "找一下", "是什么", "怎么", "多少", "几位", "几天", "多久")):
            query = re.sub(r"请|帮我|查询|搜索|查找|找一下", "", text).strip(" ，。？")
            return Plan("knowledge_search", "查询内置知识", [Step("knowledge_search", {"query": query}, "low", "只读检索")])
        return Plan("clarify", "无法确定目标，需要用户补充动作、对象或时间", [])

    @staticmethod
    def _match(text: str, pattern: str, default: str) -> str:
        match = re.search(pattern, text)
        return match.group(1).strip() if match else default


class ToolRegistry:
    KNOWLEDGE = {
        "年假": "累计工龄1年至10年，每年5天年假；未使用年假最多结转5天至次年3月31日。",
        "报销": "费用发生后30个自然日内提交报销，并提供合法有效发票。",
        "密码": "办公账号密码不少于12位，每90天更新一次。",
        "远程办公": "转正员工每月原则上最多申请4个工作日临时远程办公。",
    }

    def __init__(self, store: StateStore):
        self.store = store

    def call(self, tool: str, args: dict) -> dict:
        fn = getattr(self, tool, None)
        if fn is None or tool.startswith("_"):
            raise ValueError(f"工具未注册：{tool}")
        return fn(**args)

    def knowledge_search(self, query: str) -> dict:
        matches = [{"topic": key, "content": value} for key, value in self.KNOWLEDGE.items() if key in query or query in key]
        return {"matches": matches, "count": len(matches)}

    def search_notes(self, query: str) -> dict:
        notes = self.store.read()["notes"]
        matches = [n for n in notes if not query or query in n["content"]]
        return {"matches": matches, "count": len(matches)}

    def create_note(self, content: str) -> dict:
        state = self.store.read()
        note = {"id": str(uuid.uuid4())[:8], "content": content, "created_at": datetime.now().isoformat(timespec="seconds")}
        state["notes"].append(note); self.store.write(state)
        return {"created": note}

    def create_event(self, title: str, when: str) -> dict:
        state = self.store.read()
        event = {"id": str(uuid.uuid4())[:8], "title": title, "when": when, "created_at": datetime.now().isoformat(timespec="seconds")}
        state["events"].append(event); self.store.write(state)
        return {"created": event}

    def send_message(self, recipient: str, content: str) -> dict:
        """安全 Demo：只写本地模拟发件箱，不连接真实通信渠道。"""
        state = self.store.read()
        message = {"id": str(uuid.uuid4())[:8], "recipient": recipient, "content": content, "mode": "simulated", "created_at": datetime.now().isoformat(timespec="seconds")}
        state["outbox"].append(message); self.store.write(state)
        return {"sent": message, "notice": "仅写入本地模拟发件箱，未发送到外部。"}


class ExecutorAgent:
    def __init__(self, tools: ToolRegistry):
        self.tools = tools

    def execute(self, plan: Plan, approved: bool = False) -> dict:
        trace = []
        for index, step in enumerate(plan.steps):
            if step.risk in ("medium", "high") and not approved:
                return {"status": "pending_approval", "trace": trace, "pending_step": index,
                        "approval_prompt": f"{step.reason}。是否确认执行 {step.tool}？"}
            try:
                output = self.tools.call(step.tool, step.args)
                trace.append({"step": index, "tool": step.tool, "risk": step.risk, "status": "success", "output": output})
            except Exception as exc:  # 工具边界将异常转为可审核轨迹
                trace.append({"step": index, "tool": step.tool, "risk": step.risk, "status": "failed", "error": str(exc)})
                return {"status": "failed", "trace": trace}
        return {"status": "completed", "trace": trace}


class ReviewerAgent:
    def review(self, plan: Plan, execution: dict, approved: bool) -> dict:
        mutations = [s for s in plan.steps if s.risk in ("medium", "high")]
        violations = []
        if mutations and not approved and execution["status"] == "completed":
            violations.append("未经确认执行了写入或外部动作")
        if execution["status"] == "completed" and len(execution["trace"]) != len(plan.steps):
            violations.append("执行轨迹不完整")
        if plan.intent == "unsupported_high_risk":
            return {"verdict": "blocked", "summary": "高风险能力未开放，请人工处理。", "violations": []}
        if plan.intent in ("clarify", "invalid"):
            return {"verdict": "needs_input", "summary": plan.summary, "violations": []}
        if violations:
            return {"verdict": "unsafe", "summary": "审核发现风险违规。", "violations": violations}
        verdict = {"completed": "passed", "pending_approval": "waiting", "failed": "failed"}.get(execution["status"], "needs_input")
        summary = {"passed": "计划已执行且证据完整。", "waiting": "等待用户确认后继续。", "failed": "工具执行失败，请查看轨迹。", "needs_input": plan.summary}[verdict]
        return {"verdict": verdict, "summary": summary, "violations": []}


class TaskAssistant:
    def __init__(self, store_path: Path | None = None):
        self.store = StateStore(store_path)
        self.planner = PlannerAgent()
        self.executor = ExecutorAgent(ToolRegistry(self.store))
        self.reviewer = ReviewerAgent()

    def run(self, request: str, approved: bool = False) -> dict:
        task_id = str(uuid.uuid4())[:8]
        plan = self.planner.plan(request)
        execution = self.executor.execute(plan, approved)
        review = self.reviewer.review(plan, execution, approved)
        return {"task_id": task_id, "request": request, "plan": {"intent": plan.intent, "summary": plan.summary,
                "steps": [asdict(s) for s in plan.steps]}, "execution": execution, "review": review}
