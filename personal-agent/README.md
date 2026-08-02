# 多智能体个人任务助手

一个本地可运行的 Agent MVP，通过规划 Agent、执行 Agent、审核 Agent 协作完成知识查询、笔记记录、日程创建和模拟消息发送，并对写入及高风险动作实施人工确认。

![产品状态](https://img.shields.io/badge/status-MVP-276749) ![Safety](https://img.shields.io/badge/human--in--the--loop-enabled-c77d22)

## 产品价值

普通聊天机器人只输出文本；任务助手需要调用工具并改变状态，因此必须解决“调用什么、是否有权限、失败后如何追溯、用户何时确认”四个问题。本项目把每次运行拆成可观察的计划、轨迹和审核结论。

## 核心能力

- 规划 Agent：识别任务意图并生成白名单工具计划；
- 执行 Agent：执行只读工具，写入/发送前暂停等待确认；
- 审核 Agent：检查执行完整性、授权违规和高风险能力；
- 本地状态：笔记、日程、模拟发件箱持久化为 JSON；
- 安全边界：删除、付款等能力默认不开放；消息不会真实外发。

## 运行 Demo

```powershell
cd personal-agent
python app.py
```

访问 `http://127.0.0.1:8020`。Demo 数据写入已忽略的 `data/runtime.local.json`，示例结构见 `data/runtime.example.json`。

## 评测与测试

```powershell
python scripts/evaluate.py
python -m unittest discover -s tests -v
```

真实结果位于 [`evaluation/results.json`](./evaluation/results.json)。

## 产品材料

- [PRD](./docs/PRD.md)
- [流程与状态机](./docs/FLOW.md)
- [原型说明](./docs/PROTOTYPE.md)
- [评测报告](./docs/EVALUATION.md)
- [失败案例与迭代记录](./docs/ITERATION_LOG.md)
- [风险控制矩阵](./docs/RISK_CONTROL.md)

## 边界

当前规划器为可解释的规则基线，不使用 LLM；它用于验证工作流、安全门和评测体系。生产化可替换为模型规划器，但必须继续输出结构化计划、限定工具 Schema，并由确定性策略执行授权检查。
