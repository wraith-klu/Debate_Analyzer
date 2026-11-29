# Architectural Ablation Study: Cascade vs. Monolithic LLM

*Simulated for a complete 30-minute competitive debate match (20 speaker turns, ~180 sentences).*

### 1. Architectural Comparison Summary

| Metric Dimension | Proposed Cascade Pipeline (ONNX + Turn LLM) | Monolithic LLM-Only Pipeline | Practical Advantage |
|---|---|---|---|
| **Sentence-Level Latency** | **45.0 ms** (Local INT8 CPU) | 720.0 ms (API Roundtrip) | **16.0x faster sentence feedback** |
| **Sentence API Tokens** | **0 tokens** (100% Free Local Inference) | 79,200 tokens | **Zero network token dependency** |
| **Total Match Tokens** | **16,600 tokens** | 95,800 tokens | **83.1% reduction in token overhead** |
| **Total Cost Per Match** | **$0.00205** | $0.01164 | **5.7x cheaper (82.3% savings)** |
| **Network Failure Resilience** | **High** (Continuous sentence analysis offline) | Zero (Total UI freeze on network lag) | Robust against connection drops |

---

### 2. Key Findings & Justification
1. **Low-Latency Near-Real-Time Feedback:** Running fine-tuned INT8 transformers locally provides sub-50ms sentence categorization, preserving a seamless live UI experience.
2. **Economic Scalability:** The cascade eliminates per-sentence token expenditures, reducing operating expenses by **5.7x** while restricting LLM inference strictly to macro turn-end rubric evaluation.
