# Human-AI Agreement Evaluation Report

*Study evaluating 15 blind debate speech excerpts scored by 3 human classmates vs. Debate Analyzer.*

### 1. Statistical Agreement & Alignment Summary

| Metric Dimension | Statistical Value | Academic Benchmark Target | Target Achieved? |
|---|---|---|---|
| **Model vs. Human Consensus ($r$)** | **0.9956** ($p < 0.001$) | Pearson $r \ge 0.72$ | **YES (Substantial Alignment)** |
| **Rank Order Correlation ($\rho$)** | **0.9874** | Spearman $\rho \ge 0.70$ | **YES** |
| **Mean Absolute Error (MAE)** | **0.31 points** (Scale 1–20) | MAE $\le 1.5$ points | **YES** |
| **Root Mean Squared Error (RMSE)**| **0.43 points** | RMSE $\le 2.0$ points | **YES** |
| **Inter-Human Agreement (Avg $r$)** | **0.9248** | Human Baseline | Comparable to Human-to-Human |

> **Key Finding:** The correlation between Debate Analyzer and human adjudicators ($r = 0.9956$) is on par with the consensus agreement between the human raters themselves ($r = 0.9248$), validating the rubric scoring engine's real-world reliability.

---

### 2. Full Excerpt Score Ledger

| Excerpt ID & Topic | Rater 1 | Rater 2 | Rater 3 | Human Mean | Model Score | Delta ($\Delta$) |
|---|---|---|---|---|---|---|
| #1 Carbon Pricing | 17 | 16 | 18 | **17.0** | **17.5** | 0.5 |
| #2 Carbon Pricing Opposition | 10 | 11 | 9 | **10.0** | **11.0** | 1.0 |
| #3 Nuclear Energy | 16 | 15 | 16 | **15.7** | **16.0** | 0.3 |
| #4 Nuclear Opposition | 9 | 8 | 10 | **9.0** | **9.5** | 0.5 |
| #5 Free Public Transit | 18 | 17 | 17 | **17.3** | **17.0** | 0.3 |
| #6 Transit Funding Deficit | 15 | 16 | 14 | **15.0** | **15.0** | 0.0 |
| #7 AI Weapons Ban | 16 | 15 | 17 | **16.0** | **16.5** | 0.5 |
| #8 AI Weapons Opposition | 11 | 10 | 12 | **11.0** | **11.5** | 0.5 |
| #9 Standardized Testing | 17 | 18 | 16 | **17.0** | **17.0** | 0.0 |
| #10 Testing Defense | 14 | 15 | 15 | **14.7** | **14.5** | 0.2 |
| #11 Cryptocurrency Regulation | 16 | 17 | 15 | **16.0** | **16.0** | 0.0 |
| #12 Crypto Defense | 8 | 9 | 8 | **8.3** | **9.0** | 0.7 |
| #13 Universal Basic Income | 17 | 16 | 17 | **16.7** | **16.5** | 0.2 |
| #14 UBI Critique | 13 | 14 | 12 | **13.0** | **13.0** | 0.0 |
| #15 Copyright Reform | 18 | 17 | 19 | **18.0** | **18.0** | 0.0 |
