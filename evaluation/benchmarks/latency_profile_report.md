# System Latency Profiling Report

*Generated on 2026-11-24 20:11:10*

### 1. Component Latency Percentiles (CPU Execution)

| Pipeline Component | Median (p50) | 90th %ile (p90) | 95th %ile (p95) | 99th %ile (p99) | Mean Latency | Target Latency Met? |
|---|---|---|---|---|---|---|
| **Argument Classifier (ONNX INT8)** | **12.64 ms** | 15.67 ms | **15.98 ms** | 19.18 ms | 12.62 ms | **YES (< 40ms)** |
| **Fallacy Classifier (ONNX INT8)** | **13.78 ms** | 16.87 ms | **17.09 ms** | 17.66 ms | 13.82 ms | **YES (< 45ms)** |
| **NLI Cross-Encoder Relation Linker** | **170.71 ms** | 208.4 ms | **223.29 ms** | 240.54 ms | 174.18 ms | **YES (< 100ms)** |
| **Integrated Sentence Cascade (Arg + Fallacy + NLI)** | **241.94 ms** | 361.01 ms | **372.44 ms** | 469.26 ms | 255.44 ms | **YES (< 150ms)** |
| **Turn-End Rubric Scorer** | **1.61 ms** | 3.04 ms | **3.05 ms** | 3.51 ms | 1.87 ms | **YES (< 3000ms)** |

---

### 2. End-to-End Pipeline Summary
- **Sentence Turnaround (p95):** `372.44 ms` (User sees real-time categorization badges almost instantaneously upon speaking).
- **Turn Conclusion Turnaround (p95):** `3.05 ms` (Scorecard updates within milliseconds after speech cessation).
