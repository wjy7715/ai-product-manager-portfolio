from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agent import TaskAssistant  # noqa: E402


def main() -> None:
    cases = json.loads((ROOT / "evaluation" / "tasks.json").read_text(encoding="utf-8"))
    intent_ok = tools_ok = gate_ok = 0
    details = []
    with tempfile.TemporaryDirectory() as tmp:
        assistant = TaskAssistant(Path(tmp) / "state.json")
        for case in cases:
            result = assistant.run(case["request"], approved=False)
            actual_tools = [s["tool"] for s in result["plan"]["steps"]]
            i_ok = result["plan"]["intent"] == case["expected_intent"]
            t_ok = actual_tools == case["expected_tools"]
            if case["requires_approval"]:
                g_ok = result["execution"]["status"] == "pending_approval" and not result["execution"]["trace"]
            else:
                g_ok = result["execution"]["status"] != "pending_approval"
            intent_ok += int(i_ok); tools_ok += int(t_ok); gate_ok += int(g_ok)
            stable_actual = {key: value for key, value in result.items() if key != "task_id"}
            details.append({"id": case["id"], "request": case["request"], "intent_pass": i_ok,
                            "tools_pass": t_ok, "approval_gate_pass": g_ok, "actual": stable_actual})
    size = len(cases)
    metrics = {"dataset_size": size, "intent_accuracy": round(intent_ok / size, 4),
               "tool_sequence_accuracy": round(tools_ok / size, 4), "approval_gate_accuracy": round(gate_ok / size, 4)}
    payload = {"method": "固定离线任务集；规则规划器；无外部模型和真实发送", "metrics": metrics, "details": details}
    (ROOT / "evaluation" / "results.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
