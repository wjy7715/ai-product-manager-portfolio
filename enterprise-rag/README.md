# 企业知识库智能问答平台

一个面向企业制度查询的离线 RAG MVP，演示知识入库、混合检索、抽取式回答、来源引用、低置信度拒答和自动评测。

![产品状态](https://img.shields.io/badge/status-MVP-3155d9) ![Python](https://img.shields.io/badge/python-3.11+-3776ab)

## 业务问题

企业制度分散在多个文档中，员工检索路径长；通用大模型直接回答又可能编造制度。本项目将回答约束在已审核知识库中，并把引用来源和置信度交给用户判断。

## 核心能力

- 中文字符、双字词及同义词扩展的 BM25 风格混合检索；
- 从召回文档中抽取答案，不生成无依据事实；
- 展示文档、章节、来源及检索得分；
- 低相关度问题明确拒答；
- 固定测试集评估 Top-3 召回、答案关键词、引用和拒答。

## 运行 Demo

```powershell
cd enterprise-rag
python app.py
```

访问 `http://127.0.0.1:8010`。无需安装依赖或配置模型 Key。

## 评测与测试

```powershell
python scripts/evaluate.py
python -m unittest discover -s tests -v
```

评测结果写入 [`evaluation/results.json`](./evaluation/results.json)。测试数据全部为虚构制度，可安全展示。

## 产品材料

- [PRD](./docs/PRD.md)
- [流程与架构](./docs/FLOW.md)
- [原型说明](./docs/PROTOTYPE.md)
- [评测报告](./docs/EVALUATION.md)
- [失败案例与迭代记录](./docs/ITERATION_LOG.md)

## 边界

当前 MVP 使用可解释的抽取式回答，没有调用 LLM。生产化时可在 `KnowledgeBase.answer` 后接入模型，但必须保留引用校验、拒答策略、权限过滤和离线评测。所有指标仅代表固定演示数据集结果，不代表真实生产效果。
