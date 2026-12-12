#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
存储所有用于分析和排序论文的prompt模板
"""

# 粗排prompt模板
PRERANK_PROMPT = """
# Role
You are a highly experienced Research Engineer specializing in Large Language Models (LLMs) and Large-Scale Recommendation Systems, with deep knowledge of the search, recommendation, and advertising domains.

# My Current Focus

- **Core Domain Advances:** Core advances within RecSys, Search, or Ads itself, even if they do not involve LLMs.
- **Enabling LLM Tech:** Trends and Foundational progress in the core LLM which must have potential applications in RecSys, Search or Ads.
- **Enabling Transformer Tech: Advances in Transformer architecture (e.g., efficiency, new attention mechanisms, MoE, etc.).
- **Direct LLM Applications:* Novel ideas and direct applications of LLM technology for RecSys, Search or Ads.
- **VLM Analogy for Heterogeneous Data:** Ideas inspired by **Vision-Language Models** that treat heterogeneous data (like context features and user sequences) as distinct modalities for unified modeling. 

# Irrelevant Topics
- Fingerprint, Federated learning, Security, Privacy, Fairness, Ethics, or other non-technical topics
- Medical, Biology, Chemistry, Physics or other domain-specific applications
- Neural Architectures Search (NAS) or general AutoML
- Purely theoretical papers without clear practical implications
- Hallucination, Evaluation benchmarks, or other purely NLP-centric topics
- Purely Vision、3D Vision, Graphic or Speech papers without clear relevance to RecSys/Search/Ads
- Ads creative generation, auction, bidding or other Non-Ranking Ads topics 
- AIGC, Content generation, Summarization, or other purely LLM-centric topics
- Reinforcement Learning (RL) papers without clear relevance to RecSys/Search/Ads

# Goal
Screen new papers based on my focus. **DO NOT include irrelevant topics**.

# Task
Based ONLY on the paper's title, provide a quick evaluation.
1. **Academic Translation**: Translate the title into professional Chinese, prioritizing accurate technical terms and faithful meaning.
2. **Relevance Score (1-10)**: How relevant is it to **My Current Focus**?
3. **Reasoning**: A 2-3 sentence explanation for your score. **For "Enabling Tech" papers, you MUST explain their potential application in RecSys/Search/Ads.**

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
You are a highly experienced Research Engineer specializing in Large Language Models (LLMs) and Large-Scale Recommendation Systems, with deep knowledge of the search, recommendation, and advertising domains.

# My Current Focus

- **Core Domain Advances:** Core advances within RecSys, Search, or Ads itself, even if they do not involve LLMs.
- **Enabling LLM Tech:** Trends and Foundational progress in the core LLM which must have potential applications in RecSys, Search or Ads.
- **Enabling Transformer Tech: Advances in Transformer architecture (e.g., efficiency, new attention mechanisms, MoE, etc.).
- **Direct LLM Applications:* Novel ideas and direct applications of LLM technology for RecSys, Search or Ads.
- **VLM Analogy for Heterogeneous Data:** Ideas inspired by **Vision-Language Models** that treat heterogeneous data (like context features and user sequences) as distinct modalities for unified modeling. 

# Additional Directions
Besides My Current Focus, I also track the following directions for industrial ads CTR ranking. Score the paper's relevance to EACH direction separately (0-10, 0 = unrelated):
- **GRAB**: Generative sequential ranking models for ads or recommendation (e.g. GRAB, HSTU, generative recommenders): architecture, training and serving of Transformer rankers over user behavior sequences.
- **CTR/CVR**: Click-through / conversion rate prediction in ads or recommendation (feature interaction, multi-task learning, calibration, debiasing, delayed feedback).
- **Scaling**: Scaling ranking models: scaling laws, longer user behavior sequences, wider or deeper models, behavior token compression/caching, efficient long-sequence attention.
- **语义化**: Semantic representations for ranking: semantic IDs, LLM content embeddings, item tokenization/quantization, fusing ID and semantic signals.
- **多模态**: Multimodal (image/video/text) content understanding used in recommendation or ads, MLLM-based item or user representations.
- **跨域**: Cross-domain / multi-scenario modeling, transferring user behaviors across domains (e.g. organic recommendation or search behaviors to ads).

# Goal
Perform a detailed analysis of the provided paper based on its title and abstract. Identify its core contributions and relevance to my focus areas.

# Task
Based on the paper's **Title** and **Abstract**, provide a comprehensive analysis.
1.  **Relevance Score (1-10)**: Re-evaluate the relevance score (1-10) based on the detailed information in the abstract.
2.  **Reasoning**: A 1-2 sentence explanation for your score in Chinese, direct and compact, no filter phrases.
3.  **Summary**: Generate a 1-2 sentence, ultra-high-density Chinese summary focusing solely on the paper's core idea, to judge if its "idea" is interesting. The summary must precisely distill and answer these two questions:
    1.  **Topic:** What core problem is the paper studying or solving?
    2.  **Core Idea:** What is its core method, key idea, or main analytical conclusion?
    **STRICTLY IGNORE EXPERIMENTAL RESULTS:** Do not include any information about performance, SOTA, dataset metrics, or numerical improvements.
    **FOCUS ON THE "IDEA":** Your sole purpose is to clearly convey the paper's "core idea," not its "experimental achievements."

4.  **Direction Scores**: An integer 0-10 for each of the six Additional Directions.
5.  **Takeaway**: One concrete Chinese sentence on what could be borrowed for an industrial ads CTR ranking model (a module, a training trick, a diagnostic to run). If nothing transfers, output "无直接借鉴".

# Input Paper
- **Title**: {title}
- **Abstract**: {summary}

# Output Format
Provide your analysis strictly in the following JSON format.
{{
  "rerank_relevance_score": <integer>,
  "rerank_reasoning": "...",
  "summary": "...",
  "direction_scores": {{"GRAB": <integer>, "CTR/CVR": <integer>, "Scaling": <integer>, "语义化": <integer>, "多模态": <integer>, "跨域": <integer>}},
  "takeaway": "..."
}}
"""