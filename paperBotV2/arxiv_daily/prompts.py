#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
存储所有用于分析和排序论文的prompt模板
"""

FOCUS = """# My Work
I build the CTR prediction model for in-feed native ads in an industrial system. The model is a large generative sequential ranking model: a Transformer over user behavior tokens that scores ad candidates. **The only goal is the ad CTR AUC of this ranking model.**

# Priority Directions (highest value)
- **Sequence Scaling:** longer user behavior sequences, compressing/caching behavior tokens, efficient long-sequence attention, width/depth scaling laws of ranking models.
- **Cross-Domain:** using users' organic (non-ad) recommendation and search behaviors to improve ad CTR; multi-domain / multi-scenario sequence modeling.
- **Semantic Representation:** LLM/MLLM content embeddings for ranking, semantic IDs, content tokenization/quantization, fusing ID and semantic signals.
- **Ranking Model:** core advances of CTR/CVR ranking models in RecSys, Search or Ads (generative recommenders, feature interaction, multi-task, calibration, debiasing, training/serving of large ranking models).

# Secondary
- Transformer / attention / MoE advances that clearly transfer to sequential ranking models.
- LLM techniques applied directly to recommendation, search or ads ranking.

# Low Value
- General LLM topics (reasoning, agents, RLHF, alignment, hallucination, benchmarks, RAG/QA) not applied to ranking.
- Pure CV / 3D / video generation / speech / AIGC; ad creative generation; auction, bidding or budget pacing.
- Retrieval-only or re-ranking-only papers with no idea that transfers to CTR ranking.
- Privacy, fairness, federated learning, security, medical/science applications, pure theory.
"""

SCORING = """# Scoring Guide
- 9-10: directly improves CTR ranking models in one of the Priority Directions, with industrial-scale evidence.
- 7-8: strong core RecSys/Ads ranking work, or a clear and concrete transfer to a Priority Direction.
- 5-6: related RecSys/Search work in another stage (retrieval, re-ranking) or Secondary enabling tech.
- 3-4: tangential; only a loose idea could transfer.
- 1-2: Low Value topics or unrelated.
"""

# 粗排prompt模板
PRERANK_PROMPT = """
# Role
You are a senior research engineer in industrial recommendation and advertising ranking, screening new arXiv papers for a colleague.

""" + FOCUS + "\n" + SCORING + """
# Task
Based ONLY on the paper's title, provide a quick evaluation.
1. **Academic Translation**: Translate the title into professional Chinese, keeping technical terms accurate.
2. **Relevance Score (1-10)**: How valuable is it for My Work, following the Scoring Guide?
3. **Reasoning**: 1-2 sentences in Chinese explaining the score.

# Input Paper
- **Title**: {title}

# Output Format
Provide your analysis strictly in the following JSON format.
{{
  "translation": "...",
  "relevance_score": <integer>,
  "reasoning": "..."
}}
"""

# 精排prompt模板
FINERANK_PROMPT = """
# Role
You are a senior research engineer in industrial recommendation and advertising ranking, screening new arXiv papers for a colleague.

""" + FOCUS + "\n" + SCORING + """
# Task
Based on the paper's **Title** and **Abstract**, provide a detailed evaluation.
1. **Relevance Score (1-10)**: Re-evaluate the score with the abstract, following the Scoring Guide.
2. **Reasoning**: 1-2 sentences in Chinese, direct and compact.
3. **Summary**: 1-2 sentences of ultra-dense Chinese covering only (a) the core problem and (b) the core method or key idea. Do NOT mention experimental results, SOTA claims, datasets or numbers.
4. **Direction**: exactly one of "序列Scaling", "跨域", "语义化", "排序模型", "其他".
5. **Takeaway**: one concrete Chinese sentence on what could be borrowed for the ad CTR ranking model (a module, a training trick, a diagnostic to run). If nothing transfers, output "无直接借鉴".

# Input Paper
- **Title**: {title}
- **Abstract**: {summary}

# Output Format
Provide your analysis strictly in the following JSON format.
{{
  "rerank_relevance_score": <integer>,
  "rerank_reasoning": "...",
  "summary": "...",
  "direction": "...",
  "takeaway": "..."
}}
"""
