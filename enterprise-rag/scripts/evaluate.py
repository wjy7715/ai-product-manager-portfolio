from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rag import KnowledgeBase  # noqa: E402


def main() -> None:
    cases = json.loads((ROOT / "evaluation" / "questions.json").read_text(encoding="utf-8"))
    kb = KnowledgeBase()
    details = []
    retrieval_ok = section_top1_ok = answer_ok = citation_ok = refusal_ok = 0
    answer_cases = refusal_cases = 0
    for case in cases:
        result = kb.answer(case["question"])
        retrieved_ids = [hit["doc_id"] for hit in result["retrieved"]]
        cited_ids = [c["doc_id"] for c in result["citations"]]
        if case.get("expect_refusal"):
            refusal_cases += 1
            refused = result["confidence"] == "low" and not result["citations"]
            refusal_ok += int(refused)
            row = {"id": case["id"], "question": case["question"], "refusal_pass": refused, "answer": result["answer"]}
        else:
            answer_cases += 1
            ret = case["expected_doc"] in retrieved_ids[:3]
            section_top1 = bool(result["retrieved"]) and result["retrieved"][0]["doc_id"] == case["expected_doc"] and result["retrieved"][0]["section"] == case["expected_section"]
            ans = all(k in result["answer"] for k in case["keywords"])
            cit = case["expected_doc"] in cited_ids and any(case["expected_section"] in c["label"] for c in result["citations"])
            retrieval_ok += int(ret); section_top1_ok += int(section_top1); answer_ok += int(ans); citation_ok += int(cit)
            row = {"id": case["id"], "question": case["question"], "retrieval_pass": ret,
                   "section_top1_pass": section_top1, "answer_pass": ans, "citation_pass": cit,
                   "answer": result["answer"], "top_hits": [{"doc_id": h["doc_id"], "section": h["section"]} for h in result["retrieved"]]}
        details.append(row)
    metrics = {
        "dataset_size": len(cases), "answer_cases": answer_cases, "refusal_cases": refusal_cases,
        "retrieval_recall_at_3": round(retrieval_ok / answer_cases, 4),
        "section_top1_accuracy": round(section_top1_ok / answer_cases, 4),
        "answer_keyword_accuracy": round(answer_ok / answer_cases, 4),
        "citation_accuracy": round(citation_ok / answer_cases, 4),
        "refusal_accuracy": round(refusal_ok / max(refusal_cases, 1), 4),
    }
    payload = {"method": "固定离线测试集；关键词答案判定；Top-3 文档召回；无外部模型", "metrics": metrics, "details": details}
    out = ROOT / "evaluation" / "results.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
