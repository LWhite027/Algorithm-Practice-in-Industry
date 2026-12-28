#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
存储所有用于分析和排序论文的prompt模板

粗排只看标题，目标是召回：宁可多放，不要漏掉。
精排读摘要，分维度打分，最终分档由代码按规则决定（见 arxiv.py 的 apply_fine_rank_scores）。
"""

# 原作者的关注点，粗排、精排都保留，保证口径不比原来窄
ORIGINAL_FOCUS = """- **Core Domain Advances:** Core advances within RecSys, Search, or Ads itself, even if they do not involve LLMs.
- **Enabling LLM Tech:** Trends and Foundational progress in the core LLM which must have potential applications in RecSys, Search or Ads.
- **Enabling Transformer Tech:** Advances in Transformer architecture (e.g., efficiency, new attention mechanisms, MoE, etc.).
- **Direct LLM Applications:** Novel ideas and direct applications of LLM technology for RecSys, Search or Ads.
- **VLM Analogy for Heterogeneous Data:** Ideas inspired by **Vision-Language Models** that treat heterogeneous data (like context features and user sequences) as distinct modalities for unified modeling."""

# 只用 GRAB / HSTU 等公开论文里的结构描述
MODEL_CONTEXT = """# Our Model
We build an industrial CTR/CVR ranking model for in-feed ads in the style of GRAB / HSTU generative recommenders:
- User behaviors (clicks, impressions, conversions, searches) become a token sequence; a Transformer runs over it, and each candidate ad is a target token that attends to the history.
- Items and features are sparse ID embeddings; content embeddings from vision/text models are side features.
- User-side history computation is cached and shared across candidates; serving latency is strict.
- Training is streaming (one pass over daily logs); the decision metric is offline/online CTR AUC on ad impressions."""

PRERANK_PROMPT = """
# Role
You are a senior research engineer in industrial recommendation and advertising ranking, screening new arXiv papers for a team.

# Goal
This is a RECALL step based ONLY on the title. A later step reads the abstract.
Missing a paper that could help our ads CTR/CVR ranking model costs far more than passing an irrelevant one.

# Relevance Lenses (a paper is relevant if it plausibly hits ANY lens)
- **A. Direct:** CTR/CVR prediction, ads or recommendation ranking models, generative recommenders (GRAB / HSTU style).
- **B. Active directions:** sequence scaling (long behavior sequences, scaling laws, token compression/caching, efficient long-sequence attention); semantic representations (semantic IDs, content embeddings, item tokenization); multimodal item understanding; cross-domain / multi-scenario behavior modeling; agentic recommendation (LLM-based planning, multi-step tool use, or autonomous agents in recommendation/search/ads pipelines).
- **C. Transferable mechanisms:** attention, MoE, normalization, optimizers, distillation, calibration, embedding / tokenization, large-scale training or serving — if they could plausibly be applied to a sequential ranking model.
- **D. Broader focus:**
""" + ORIGINAL_FOCUS + """

# Clearly Unrelated (score 1-3)
Pure image/video/3D generation, speech, robotics, medical/biology/chemistry/physics, privacy/fairness/federated learning/security, theorem proving. LLM agents, hallucination, and benchmarks studies are unrelated ONLY when they have no ranking/recommendation/ads angle.

# Scoring Guide (title only)
- 8-10: clearly lens A.
- 6-7: clearly lens B, or likely lens A.
- 4-5: lens C or D, or an ambiguous title that might be A/B. **When unsure, give 4.**
- 1-3: clearly unrelated.

# Task
1. **Academic Translation**: Translate the title into professional Chinese, keeping technical terms accurate.
2. **Relevance Score (1-10)**: Follow the Scoring Guide.
3. **Lens**: The strongest matching lens: "A", "B", "C", "D" or "none".
4. **Reasoning**: One sentence in Chinese.

# Input Paper
- **Title**: {title}

# Output Format
Provide your analysis strictly in the following JSON format.
{{
  "translation": "...",
  "relevance_score": <integer>,
  "lens": "...",
  "reasoning": "..."
}}
"""

FINERANK_PROMPT = """
# Role
You are a highly experienced Research Engineer specializing in Large Language Models (LLMs) and Large-Scale Recommendation Systems, with deep knowledge of the search, recommendation, and advertising domains.

# My Current Focus
""" + ORIGINAL_FOCUS + """

""" + MODEL_CONTEXT + """

# Directions We Explore (score each separately, 0-10, 0 = unrelated)
- **GRAB**: generative sequential ranking architectures (GRAB / HSTU style): attention design, target-history interaction, training and serving of such rankers.
- **CTR/CVR**: click-through / conversion prediction (feature interaction, multi-task, calibration, debiasing, delayed feedback).
- **Scaling**: scaling laws, longer behavior sequences, wider/deeper models, token compression/caching, efficient long-sequence attention.
- **语义化**: semantic IDs, LLM content embeddings, item tokenization/quantization, fusing ID and semantic signals.
- **多模态**: image/video/text content understanding used in recommendation or ads, MLLM-based item/user representations.
- **跨域**: cross-domain / multi-scenario modeling, transferring user behaviors across domains (e.g. organic recommendation or search behaviors to ads).
- **Agentic Rec**: LLM-based planning, tool-use agents, or autonomous pipelines applied to recommendation, search, or ads (retrieval, ranking, or query rewriting via multi-step reasoning).

# Task
Based on the paper's **Title** and **Abstract**:
1.  **Relevance Score (1-10)**: Relevance to My Current Focus, re-evaluated with the abstract.
2.  **Reasoning**: A 1-2 sentence explanation in Chinese, direct and compact.
3.  **Summary**: A 1-2 sentence, ultra-high-density Chinese summary of (a) the core problem and (b) the core method or key idea. **Do NOT mention experimental results, SOTA claims, datasets or numbers.**
4.  **Direction Scores**: An integer 0-10 for each Direction We Explore.
5.  **Transferability (0-10)**: Could the paper's core mechanism be added to Our Model, given its constraints (sparse ID embeddings, target-attends-to-history Transformer, cached user-side computation, streaming training, strict latency)? 9-10 = drop-in module or training change; 5-6 = needs adaptation; 1-2 = does not fit.
6.  **Potential Score (0-10)**: Regardless of field, how promising is the core idea as a NEW direction for Our Model? Score cross-field ideas (from LLMs, vision, time series, etc.) high if the mechanism could inspire something for ranking.
7.  **Evidence**: Read from the abstract only, do not guess.
    - "evidence_setting": one of "工业线上A/B", "工业离线", "公开数据集", "无实验", "不明".
    - "metric_type": one of "AUC/GAUC", "Recall/NDCG", "其他", "不明".
8.  **Action**: "精读" (worth a full read for Our Model), "记一笔" (note the idea) or "跳过".
9.  **Takeaway**: One concrete Chinese sentence on what we could try on Our Model (a module, a training trick, or a cheap diagnostic). If nothing transfers, output "无直接借鉴".

# Input Paper
- **Title**: {title}
- **Abstract**: {summary}

# Output Format
Provide your analysis strictly in the following JSON format.
{{
  "rerank_relevance_score": <integer>,
  "rerank_reasoning": "...",
  "summary": "...",
  "direction_scores": {{"GRAB": <integer>, "CTR/CVR": <integer>, "Scaling": <integer>, "语义化": <integer>, "多模态": <integer>, "跨域": <integer>, "Agentic Rec": <integer>}},
  "transferability": <integer>,
  "potential_score": <integer>,
  "evidence_setting": "...",
  "metric_type": "...",
  "action": "...",
  "takeaway": "..."
}}
"""
