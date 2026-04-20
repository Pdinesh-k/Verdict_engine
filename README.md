# Adversarial Decision Engine

A production-grade universal AI decision engine powered by **Google Gemini**. 

## The Problem It Solves
Standard AI chatbots are inherently "people-pleasers." When asked about life-altering decisions—like quitting a stable tech job to bootstrap a startup, or buying property vs renting—they tend to hedge with "it depends," provide generic pros-and-cons lists, and hallucinate false optimism.

**The Adversarial Decision Engine forces humans to confront the hard mathematical and logical reality of their decisions.** It abandons conversational advice in favor of a brutally disciplined, mathematical, and adversarial courtroom.

## The Approach & Workflow
This engine evaluates every decision through a strict 4-phase LangGraph orchestration pipeline:

1. **Intake (The Oracle):** Evaluates the user's plain-text decision and dynamically generates 7-9 laser-targeted numeric questions to gauge readiness, burn-rates, and risk tolerance. 
2. **Mathematical Grounding (The Simulation):** A Coder AI transforms those data points into an isolated, self-healing Python math script. It executes a 10-year projection forecasting Optimistic (P90), Most Likely (Base), and Pessimistic (P10) trajectories.
3. **Adversarial Friction (The War Room):** Two opposing Agents (Alex the Optimist vs. Morgan the Pessimist) conduct a live debate. They do not talk to the user. They attack each other, weaponizing live web search data and the math simulation to expose flaws in the user's plan.
4. **The Unappealable Verdict (The Judge):** A high-reasoning instance of Gemini synthesizes the math and the debate into a definitive JSON verdict: `GO`, `NO-GO`, or `CONDITIONAL`, complete with a concrete 30-day action plan.

## Architecture Pipeline

```text
User Query
    │
    ▼
[Intent Agent] ──Gemini Flash──► Dynamic Form Fields (JSON)
    │ (user enters strict numeric constraints)
    ▼
[Coder Agent] ──Gemini Flash──► Python Simulation Code
    │
    ▼
[Code Executor] ──Sandboxed subprocess──► P10 / Base / P90 numeric results
    │
    ▼
[Debate Loop × 3 rounds]
  ├── [Optimist Agent] ──Flash + Web Search──► Cites upside & data streams
  └── [Pessimist Agent] ──Flash + Web Search──► Attacks risk & exposes flaws
    │
    ▼
[Judge Agent] ──Gemini Pro──► Final Verdict JSON (GO / NO-GO)
    │
    ▼
Next.js Frontend (WebSocket stream)
```

## Quick Start

### 1. Copy and fill the env file
```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### 2. Run with Docker Compose
```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Qdrant Dashboard: http://localhost:6333/dashboard

### 3. Local development (no Docker)

**Backend:**
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env   # fill GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

**Qdrant** (via Docker):
```bash
docker run -p 6333:6333 qdrant/qdrant
```

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GEMINI_API_KEY` | ✅ | Google Gemini API key |
| `TAVILY_API_KEY` | Optional | Web search (falls back to DuckDuckGo) |

## WebSocket Protocol

| Direction | Type | Payload |
|---|---|---|
| Client → Server | `query` | `{ query: string }` |
| Client → Server | `form_submit` | `{ inputs: Record<string, unknown> }` |
| Client → Server | `reset` | `{}` |
| Server → Client | `intent_result` | `{ domain, summary, fields[] }` |
| Server → Client | `simulation_result` | `{ p10, base, p90, chart_data[] }` |
| Server → Client | `debate_optimist_token` | `{ round, token, done }` |
| Server → Client | `debate_pessimist_token` | `{ round, token, done }` |
| Server → Client | `verdict` | Full verdict object |
| Server → Client | `step` | `{ step, message }` |
| Server → Client | `error` | `{ message }` |
