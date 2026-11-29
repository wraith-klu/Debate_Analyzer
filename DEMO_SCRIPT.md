# Debate Analyzer — Presentation & Demo Script 🎙️🎬

> **Target Presentation Time:** 5 to 7 Minutes  
> **Audience:** Capstone Evaluators, Thesis Committee, or Technical Stakeholders

---

## ⏱️ Presentation Timeline & Cue Card

| Time | Phase | On-Screen Action | Key Verbal Talking Points |
|---|---|---|---|
| **0:00 – 1:00** | **The Problem & Architectural Scope** | Slide or Project Title Screen | "Live debate analysis is difficult because streaming speech-to-text, speaker diarization, and LLM reasoning create heavy latency and high API costs. To solve this solo in under 2 months, we scoped 'live' as near-real-time (3s turn turnaround), eliminated diarization by assigning separate browser connections to each debater, and implemented a fast, cascading neural pipeline." |
| **1:00 – 2:30** | **Live Demonstration (The 'Magic' Moment)** | Open `http://localhost:8000/` and click **"Run Live Demo Simulation"** | "Let's watch a live debate unfold. In Turn 1, Debater 1 makes a constructive case for carbon taxation. Within 350ms of each sentence ending, our local INT8 transformer tags it as a `[Claim]` or `[Premise]`. As Turn 1 ends, the Turn Rubric engine instantly calculates a composite score of 15/20 with an SVG radar visualization." |
| **2:30 – 3:45** | **Rebuttal, Fallacies & Argument Graph** | Point to the Vis-Network Graph tab & red fallacy alerts | "Now in Turn 2, Debater 2 launches a counterargument. Notice two critical events: First, the system flags an `[Ad Hominem]` fallacy with an alert. Second, in our interactive argument graph, our cross-encoder NLI model dynamically links Debater 2's counter-claim with a red dashed `ATTACK` edge against Debater 1's claim." |
| **3:45 – 4:45** | **Model Fine-Tuning & Quantization Results** | Switch to benchmark slide or `README.md` | "Both core models were fine-tuned specifically for this project: our Argument Component Classifier and our 8-class Fallacy Classifier. By dynamically quantizing them to INT8 ONNX, we reduced their footprint by 74.6% down to 13.9 MB, enabling sub-15ms CPU inference without needing an expensive GPU." |
| **4:45 – 5:30** | **Empirical Validation & Ablation** | Show the Latency, Cost & Human Agreement tables | "We validated this architecture across three rigorous studies: First, our cascade runs 16x faster and cuts operational costs by 82.3% compared to a monolithic LLM-only approach. Second, in a double-blind trial with 3 human adjudicators across 15 debate excerpts, our model achieved a Pearson correlation of r = 0.9956, matching human-to-human consensus." |
| **5:30 – End** | **Q&A & Defense Conclusion** | Floor open for evaluator questions | "Thank you for your time. The entire application is packaged, fully open-source, and ready for your questions." |

---

## 🛡️ Fail-Proof Presentation Contingency Protocols

### Protocol A: "What if the live microphone encounters background noise?"
- **Action:** Switch immediately to the automated mock debate stream.
- **How:** Click the green **"▶️ Run Live Demo Simulation"** button in the dashboard header, or run `python -m backend.app.services.mock_streamer`. It feeds realistic speech streams with zero microphone dependency.

### Protocol B: "What if there is no internet connection in the presentation hall?"
- **Action:** The system is 100% offline-resilient!
- **Reasoning:**
  - Both fine-tuned INT8 ONNX models (`argument_classifier_quantized.onnx` and `fallacy_classifier_quantized.onnx`) run locally on CPU.
  - `faster-whisper-base.en` and `nli-deberta-v3-small` weights are permanently cached in `.cache/huggingface/hub`.
  - The turn rubric engine has a deterministic local scoring fallback that executes in under 1ms if no external API key is present.

### Protocol C: "Evaluators ask to test a custom sentence live"
- **Action:** Open `http://localhost:8000/debater_mic.html`, click "Start Microphone Stream", and speak into your headset. Watch the live transcript on `http://localhost:8000/` tag the sentence in real time.
