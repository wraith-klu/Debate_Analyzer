<div align="center">

# 🎙️ Premise AI — Real-Time Debate Analyzer

**AI-Powered Live Debate Adjudication, Argument Mining, Fallacy Detection & Comparative Claim Analysis**

[![Live Demo](https://img.shields.io/badge/Live%20App-Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://debate-analyzer-agent.vercel.app/)
[![Backend API](https://img.shields.io/badge/API-Render%20Live-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://debate-analyzer-api.onrender.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-Quantized-005CED?style=for-the-badge&logo=onnx&logoColor=white)](https://onnxruntime.ai/)
[![Gemini AI](https://img.shields.io/badge/Google%20Gemini-Adjudicator-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)

[🚀 **Open Live App**](https://debate-analyzer-agent.vercel.app/) · [📡 **Backend Health**](https://debate-analyzer-api.onrender.com/health) · [📚 **Swagger API Docs**](https://debate-analyzer-api.onrender.com/docs)

</div>

---

## ✨ Key Features

- 🎤 **Dual-Mode Live Speech-to-Text** — Uses `faster-whisper` + WebRTC VAD on local/GPU setups, and automatically switches to **Browser `SpeechRecognition`** on lightweight cloud deployments (Render Free Tier).
- ⚡ **Sub-40ms Quantized ONNX Inference** — Real-time sentence classification (`Claim`, `Premise`, `Neither`) and **7-class Logical Fallacy Detection** (`Ad Hominem`, `Straw Man`, `Slippery Slope`, `False Dilemma`, `Hasty Generalization`, `Appeal to Authority`, `Circular Reasoning`).
- 🔗 **Live Argument Graph** — Tracks cross-speaker `Supports` and `Attacks` links using NLI cross-encoder / heuristic matching.
- 🧠 **Gemini AI Adjudication** — Generates per-turn 20-point rubrics (`Clarity`, `Evidence`, `Logic`, `Rebuttal`), per-sentence fact-checks, and **Comparative Head-to-Head Claim Analysis** in the **Final Verdict**.
- 🖥️ **Hardware & Service Diagnostics** — Dedicated `/hardware` page inspecting host CPU, RAM, disk, optional CUDA GPU, browser microphone, and AI service readiness.
- 🌗 **Light & Dark Studio UI** — Built with React, Vite, and Tailwind CSS with real-time WebSocket updates, fallacy toast alerts, and a **Mock Demo** mode.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    subgraph Client["🌐 Frontend (Vercel · React + Vite)"]
        MIC["🎤 Mic / Browser STT"]
        UI["📊 Debate Studio & Verdict"]
        GRAPH["🕸️ Argument Graph"]
    end

    subgraph Server["⚙️ Backend (Render · FastAPI)"]
        WS["🔌 WebSocket Hub (/ws/dashboard & /ws/audio)"]
        COORD["🧠 Debate Coordinator"]
        ARG["⚡ Argument ONNX (~14MB)"]
        FAL["🚨 Fallacy ONNX (~14MB)"]
        NLI["🔗 NLI Claim Linker"]
    end

    subgraph CloudAI["✨ LLM Adjudicator"]
        GEM["🤖 Google Gemini API"]
    end

    MIC -->|"PCM Audio / Transcript"| WS
    WS --> COORD
    COORD --> ARG
    COORD --> FAL
    COORD --> NLI
    COORD -->|"Turn Rubric & Claim Analysis"| GEM
    GEM --> COORD
    COORD -->|"Real-Time Events"| WS
    WS --> UI
    WS --> GRAPH
```

---

## 🔄 Real-Time Debate Lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor A as Speaker A (Proposition)
    actor B as Speaker B (Opposition)
    participant UI as React Studio (Vercel)
    participant API as FastAPI + ONNX (Render)
    participant AI as Gemini LLM

    UI->>API: POST /api/debate/setup (Topic & Teams)
    A->>UI: Speaks into Mic (Start Speaking)
    UI->>API: Stream Audio / submit_transcript (WS)
    API->>API: Quantized ONNX (Claim/Premise + Fallacy)
    API-->>UI: sentence_analyzed (Live Badges + Fallacy Toast)
    A->>UI: Clicks "End Turn & Switch"
    UI->>API: POST /api/debate/turn/end
    API->>AI: Evaluate 20-pt Turn Rubric
    AI-->>API: Clarity, Evidence, Logic, Rebuttal
    API-->>UI: turn_ended + rubric_ready (Radar Chart)
    B->>UI: Speaks & Ends Turn
    UI->>API: POST /api/debate/analyze
    API->>AI: Fact-Check + Head-to-Head Comparison
    AI-->>API: Winner + Rationale
    API-->>UI: Comparative Claim Analysis + Final Verdict
```

---

## 📂 Project Structure

```text
Debate Analyzer/
├── backend/
│   └── app/
│       ├── main.py                  # FastAPI app, REST routes, WebSockets (/ws/dashboard, /ws/audio)
│       ├── schemas/debate.py        # Pydantic models for sentences, rubrics, & verdicts
│       └── services/
│           ├── audio_service.py     # faster-whisper STT + WebRTC VAD buffering
│           ├── argument_service.py  # Quantized ONNX Claim/Premise classifier
│           ├── fallacy_service.py   # Quantized ONNX 7-class fallacy detector
│           ├── nli_service.py       # Cross-encoder / heuristic Attack & Support linker
│           ├── rubric_service.py    # 20-point turn rubric evaluator
│           ├── sentence_llm_service.py # Gemini fact-check & comparative claim analysis
│           ├── debate_coordinator.py # Central session state & event broadcaster
│           └── mock_streamer.py     # Live presentation Mock Demo streamer
├── frontend/
│   ├── src/
│   │   ├── App.jsx                  # Main Studio, Final Verdict, & WebSocket client
│   │   ├── config.js                # Central API/WS URL resolver (VITE_API_URL)
│   │   └── components/
│   │       ├── DebateSetupForm.jsx  # Motion & team configuration
│   │       ├── TurnPanel.jsx        # Mic meter, Browser STT fallback, End Turn control
│   │       ├── SentenceCard.jsx     # Sentence badges, ratings, & expandable critiques
│   │       ├── ScorecardRadar.jsx   # 4-axis turn rubric radar chart
│   │       ├── ArgumentGraph.jsx    # Interactive claim-attack/support graph
│   │       └── HardwareCheckPage.jsx # System & AI service diagnostics
│   └── vercel.json                  # Vercel SPA rewrite rules
├── models/
│   ├── argument_classifier/         # Quantized ONNX (~14MB) + tokenizer.json
│   └── fallacy_classifier/          # Quantized ONNX (~14MB) + tokenizer.json
├── evaluation/                      # Zero-shot heuristic baselines & benchmarks
├── requirements.txt                 # Full local/GPU dependencies (PyTorch, Whisper, etc.)
├── requirements-render.txt          # Slim dependencies for Render Free Tier (512 MB RAM)
└── render.yaml                      # Render Blueprint deployment config
```

---

## ⚙️ Local vs. Cloud Free-Tier Modes

| Capability | 💻 Local / GPU Setup (`requirements.txt`) | ☁️ Cloud Free Tier (`requirements-render.txt`) |
|---|---|---|
| **Speech-to-Text** | `faster-whisper` + WebRTC VAD | Browser `SpeechRecognition` API |
| **Argument & Fallacy ML** | Quantized ONNX (`tokenizers` / `transformers`) | Quantized ONNX (`tokenizers`, no PyTorch) |
| **Claim Linking (NLI)** | `CrossEncoder` (`sentence-transformers`) | Lightweight heuristic fallback |
| **Deep AI Adjudication** | Google Gemini API | Google Gemini API |
| **RAM Footprint** | ~2.5 GB+ | **< 512 MB** (Render Free Tier) |

---

## 🚀 Quick Start (Local Development)

### 1. Backend
```bash
pip install -r requirements.txt
# Add GEMINI_API_KEY=your_key_here to .env
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open **`http://localhost:3000`** (Vite proxies `/api` and `/ws` to `localhost:8000`).

---

## 🌐 Live Deployment Links

- **Frontend (Vercel):** https://debate-analyzer-agent.vercel.app/
- **Backend (Render):** https://debate-analyzer-api.onrender.com/
- **GitHub Repository:** https://github.com/wraith-klu/Debate_Analyzer
