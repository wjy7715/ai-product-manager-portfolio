"""可解释、零依赖的企业知识库 RAG 核心。"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass, asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SYNONYMS = {
    "休假": ["年假", "请假"], "请假": ["休假", "年假"], "报销": ["费用", "发票"],
    "离职": ["离岗", "交接"], "在家办公": ["远程办公"], "居家办公": ["远程办公"],
    "密码": ["口令", "账号"], "加班": ["调休", "工时"], "采购": ["供应商", "审批"],
}

GENERIC_BIGRAMS = {"公司", "员工", "多少", "什么", "怎么", "需要", "可以", "多久", "规则", "制度", "是否"}


def tokenize(text: str) -> list[str]:
    text = text.lower()
    latin = re.findall(r"[a-z0-9]+", text)
    blocks = re.findall(r"[\u4e00-\u9fff]+", text)
    tokens: list[str] = latin[:]
    for block in blocks:
        tokens.extend(block)
        tokens.extend(block[i:i + 2] for i in range(len(block) - 1))
    return tokens


def expanded_tokens(query: str) -> list[str]:
    expanded = query
    for key, values in SYNONYMS.items():
        if key in query:
            expanded += " " + " ".join(values)
    return tokenize(expanded)


@dataclass
class Hit:
    doc_id: str
    title: str
    section: str
    source: str
    text: str
    score: float


class KnowledgeBase:
    def __init__(self, docs_path: Path | None = None):
        docs_path = docs_path or ROOT / "data" / "docs.json"
        raw = json.loads(docs_path.read_text(encoding="utf-8"))
        self.sections = []
        for doc in raw:
            for section in doc["sections"]:
                self.sections.append({
                    "doc_id": doc["id"], "title": doc["title"], "source": doc["source"],
                    "section": section["heading"], "text": section["text"],
                })
        self._tokens = [tokenize(s["title"] + " " + s["section"] + " " + s["text"]) for s in self.sections]
        self._doc_freq = Counter()
        for tokens in self._tokens:
            self._doc_freq.update(set(tokens))

    def search(self, query: str, top_k: int = 3) -> list[Hit]:
        q_tokens = expanded_tokens(query)
        if not q_tokens:
            return []
        q_count = Counter(q_tokens)
        scored: list[Hit] = []
        avg_len = sum(map(len, self._tokens)) / max(len(self._tokens), 1)
        for item, tokens in zip(self.sections, self._tokens):
            counts = Counter(tokens)
            score = 0.0
            for token, qf in q_count.items():
                if token not in counts:
                    continue
                df = self._doc_freq[token]
                idf = math.log(1 + (len(self.sections) - df + 0.5) / (df + 0.5))
                tf = counts[token]
                norm = tf + 1.2 * (0.25 + 0.75 * len(tokens) / avg_len)
                score += idf * (tf * 2.2 / norm) * min(qf, 2)
            title_text = item["title"] + item["section"]
            score += sum(1.4 for token in set(q_tokens) if len(token) > 1 and token in title_text)
            # 金额审批问题优先匹配包含额度阈值的规则，避免被一般报销段落中的“审批”干扰。
            if re.search(r"\d+\s*元", query) and "报销" in query and "额度" in item["section"]:
                score += 12.0
            if score > 0:
                scored.append(Hit(**item, score=round(score, 4)))
        return sorted(scored, key=lambda hit: hit.score, reverse=True)[:top_k]

    def answer(self, query: str, top_k: int = 3) -> dict:
        hits = self.search(query, top_k)
        query_bigrams = {token for token in tokenize(query) if len(token) == 2 and token not in GENERIC_BIGRAMS}
        top_text = "" if not hits else hits[0].title + hits[0].section + hits[0].text
        evidence_terms = {token for token in query_bigrams if token in top_text}
        if not hits or hits[0].score < 2.0 or not evidence_terms:
            return {
                "answer": "知识库中没有足够依据回答该问题，请补充信息或转人工确认。",
                "citations": [], "confidence": "low", "retrieved": [asdict(h) for h in hits],
            }
        # MVP 返回最高相关章节的完整文本，避免条件规则被截断后改变含义。
        best = hits[0]
        answer = best.text
        citations = [{"doc_id": best.doc_id, "label": f"{best.title} / {best.section}", "source": best.source}]
        return {
            "answer": answer, "citations": citations,
            "confidence": "high" if hits[0].score >= 5.0 else "medium",
            "retrieved": [asdict(h) for h in hits],
        }
