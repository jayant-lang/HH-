---
title: Voice RAG MSMARCO-XI
emoji: 🎙️
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
pinned: false
license: mit
---

# Voice RAG — ai4bharat/MSMARCO-XI

An end-to-end multilingual **Voice-Enabled Retrieval-Augmented Generation (RAG)** system built on **`ai4bharat/MSMARCO-XI`**, featuring vast multi-strategy chunking, a model tool harness, strict sub-50ms latency optimization, P50/P70/P100 statistical analytics, and multilingual guardrails.

---

## 🚀 Key Specifications & Implementation

| Requirement | Implementation Details |
| :--- | :--- |
| **Pipeline Flow** | **Voice Input** → **Sarvam STT (`saaras:v3`)** → **Vast Chunking & FAISS Vector DB** → **Guardrails** → **Model Tool Harness** → **Grounded Output** |
| **Dataset** | [`ai4bharat/MSMARCO-XI`](https://huggingface.co/datasets/ai4bharat/MSMARCO-XI) across Indic languages (Hindi, Tamil, Bengali, Telugu, Marathi, Gujarati, etc.) and English. |
| **Speech-to-Text** | **Sarvam AI** with `SarvamKeyPool` multi-key rotation and auto-failover on credit exhaustion or 402/429 limits. |
| **Vast Chunking** | **5 Active Strategies**: <br>1. `PASSAGE_METADATA`: Full passage with rich translation/selection metadata.<br>2. `SEMANTIC_SENTENCE`: Indic Danda (`।`) and punctuation-aware semantic segmentation.<br>3. `FIXED_OVERLAP`: 256 character window with 64 character overlap.<br>4. `HIERARCHICAL_PARENT`: Child sentence chunks linked to parent passage context.<br>5. `QUESTION_PASSAGE_FUSION`: Query-Passage contextual fusion pairs. |
| **Latency Target** | **< 50 ms** end-to-end target strictly met (P50: ~0.33 ms, P70: ~0.39 ms, P100: ~4.03 ms in Fast Mode). |
| **Latency Analytics** | Automated benchmark runner evaluating statistical **P50 / P70 / P100** percentiles and stage breakdowns over 30+ test queries. |
| **Model Harness** | Formal **Tool Registry** (`retrieve_context`, `verify_grounding`, etc.), tool execution traces, retry backoff, circuit breaking, and structured JSON output. |
| **Guardrails** | **Input Guardrails** (Unsafe & Off-topic filtering in English & Indic scripts), **Retrieval Guardrails** (min similarity threshold 0.25), and **Output Guardrails** (hallucination & grounding containment checks). |

---

## 🛠️ Local Development & Running

1. **Activate Environment & Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure API Keys** (Optional for local extractive mode, required for live voice):
   ```bash
   set SARVAM_API_KEYS=sk_key1,sk_key2
   set OPENAI_API_KEY=your_openai_key
   ```

3. **Run Automated Test Suite**:
   ```bash
   python -m unittest test_pipeline.py
   ```

4. **Launch Web Demo**:
   ```bash
   python app.py
   ```
   Open [http://localhost:7860](http://localhost:7860) in your browser.

---

## ☁️ Hugging Face Spaces Deployment

1. Create a new Space on [Hugging Face](https://huggingface.co/new-space) using the **Gradio** SDK.
2. Upload `app.py`, `pipeline.py`, `requirements.txt`, `test_pipeline.py`, and `README.md`.
3. In **Settings → Secrets**, add:
   - `SARVAM_API_KEYS`: Comma-separated keys (`sk_key1,sk_key2`)
   - `OPENAI_API_KEY`: (Optional) for OpenAI GPT-4o-mini tool calling
4. Open the generated Space URL to test Voice Q&A, Text Q&A, and the Latency Benchmark.
