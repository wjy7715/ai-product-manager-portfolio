# AI 产品经理作品集

本仓库包含两个可独立运行、可验证的 AI 产品项目。所有评测指标均由仓库内固定测试集和脚本生成，不依赖外部 API。

| 项目 | 产品能力 | Demo |
| --- | --- | --- |
| [企业知识库智能问答平台](./enterprise-rag/README.md) | RAG、混合检索、引用溯源、拒答、评测与知识治理 | `python enterprise-rag/app.py` |
| [多智能体个人任务助手](./personal-agent/README.md) | Agent 编排、工具调用、状态管理、人工确认与风险控制 | `python personal-agent/app.py` |

## 一键验收

```powershell
python enterprise-rag/scripts/evaluate.py
python -m unittest discover -s enterprise-rag/tests -v
python personal-agent/scripts/evaluate.py
python -m unittest discover -s personal-agent/tests -v
```

评测脚本会覆盖写入 `evaluation/results.json`，因此 README 中的数字应以该文件为准。

## 作品集证据

每个项目均保留：

- README 与启动方式；
- PRD、需求分析和产品原型说明；
- Mermaid 业务/系统流程图；
- 可运行 Web Demo；
- 固定测试集、自动评测脚本与结果；
- 失败案例和迭代记录。

> 说明：项目中的“星云科技”及其制度数据均为虚构演示数据，不代表真实企业经历或上线结果。
