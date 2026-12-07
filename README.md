# Shelly AI 🐚

**A reusable AI application shell — guardrails, tracing, evals, and LLM abstraction — that intelligent agents plug into.**

Shelly AI is the infrastructure layer for building production-ready AI agents. Business logic apps (personal agents, task agents, assistants) plug into the shell and inherit safety, observability, and quality checks out of the box.

🌐 **Live demo:** [Travel Planner](https://travel-planner-a2a-front-end.vercel.app)

---

## Architecture

```
┌─────────────────────────────────────────────┐
│              Interface Layer                │
│   Next.js UI  +  Typer CLI (Python)         │
│   Vercel AI SDK (streaming)                 │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│               Shell Layer  ← you are here   │
│  Input Guardrails (Guardrails AI)           │
│  LLM Abstraction (LiteLLM)                  │
│  Structured Output (Instructor + Pydantic)  │
│  Auth + Rate Limiting (Clerk + Redis)       │
│  Tracing (Langfuse)                         │
│  Logging (structlog + trace_id)             │
│  Prompt Evals (Promptfoo)                   │
│  CI/CD (GitHub Actions)                     │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│           Business Logic Layer              │
│  🧳 Travel Planner  (A2A, 4 sub-agents)     │
│  🖥️  DeskMate        (workspace agent)      │
│  💬  Talk to My Resume (RAG chatbot)        │
│  🛍️  Shopping Agent                         │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│              Data Layer                     │
│  NeonDB (Postgres) · Redis · Pinecone       │
└─────────────────────────────────────────────┘
```

---

## Apps

| App | Type | Status | Stack |
|-----|------|--------|-------|
| [Travel Planner](https://github.com/cherylfernandes07/travel-planner-a2a) | Task agent | ✅ Live | FastAPI, Next.js, Groq, A2A |
| DeskMate | Personal agent | 🔧 In progress | FastAPI, Next.js |
| Talk to My Resume | RAG chatbot | 🔧 In progress | Pinecone, Gemini Flash |
| Shopping Agent | Task agent | 📋 Planned | TBD |

---

## Shell Components

| Component | Tool | Purpose |
|-----------|------|---------|
| LLM Abstraction | [LiteLLM](https://github.com/BerriAI/litellm) | Swap providers (Groq, OpenAI, Gemini) via env variable |
| Input Guardrails | [Guardrails AI](https://github.com/guardrails-ai/guardrails) | Block prompt injection, PII, off-topic inputs |
| Tracing | [Langfuse](https://langfuse.com) | Full visibility into every agent call |
| Structured Output | [Instructor](https://github.com/jxnl/instructor) + Pydantic | Type-safe LLM responses |
| Auth | [Clerk](https://clerk.com) | Per-user identity and session management |
| Rate Limiting | Redis | Prevent abuse |
| Prompt Evals | [Promptfoo](https://promptfoo.dev) | Test agent quality with golden datasets |
| CI/CD | GitHub Actions | Run evals and lint on every push |
| Logging | structlog + trace_id | Structured logs tied to every request |

---

## For Co-Founders

If you're evaluating Shelly AI as a technical foundation for a company, here's what matters:

**What this is:** Shelly AI is a platform, not a product. It is the shared infrastructure that powers multiple AI-native applications without rebuilding auth, safety, observability, or quality checks from scratch for each one.

**Why it's defensible:** The shell accumulates production learnings across every app — eval datasets, guardrail rules, tracing patterns — making each new app faster and safer to ship than the last.

**Current traction:**
- Travel Planner is live and uses the Google A2A protocol (multi-agent coordination)
- Shell components are actively being extracted from production apps
- Architecture follows patterns used by Loopy Agent, Ragbits, and OpenAI's Agentic Governance Cookbook

**The vision:** A personal agent platform where each user's agent knows their preferences, history, and context — and answers differently than a generic assistant would. Shelly AI is the infrastructure that makes that possible across multiple domains (travel, work, health, shopping).

**Looking for:** A co-founder who can own go-to-market, partnerships, or infrastructure (DevOps/cloud). Technical co-founders welcome if you want to own a specific domain app.

📩 Reach out: [github.com/cherylfernandes07](https://github.com/cherylfernandes07)

---

## For Developers

### Setting up a virtual environment (venv)

A virtual environment keeps your project's Python dependencies isolated from your system Python and other projects. Always use one — it prevents version conflicts and keeps your environment reproducible.

```bash
# Step 1: Create a virtual environment in a folder called .venv
python3 -m venv .venv

# Step 2: Activate it
# On Mac/Linux:
source .venv/bin/activate
# On Windows:
.venv\Scripts\activate

# Your terminal prompt will change to show (.venv) — that means it's active.

# Step 3: Install dependencies into the venv (not your global Python)
pip install -r requirements.txt

# Step 4: When you're done working, deactivate it
deactivate
```

> **Tip:** Add `.venv/` to your `.gitignore` so you never accidentally commit it. It belongs on your machine, not in the repo.

```bash
echo ".venv/" >> .gitignore
```

---

**Getting started (Travel Planner):**

```bash
git clone https://github.com/cherylfernandes07/travel-planner-a2a
cd travel-planner-a2a
python3 -m venv .venv
source .venv/bin/activate        # activate your venv first
cp .env.example .env.local
# Add your GROQ_API_KEY, CLERK keys, NEON_DATABASE_URL, REDIS_URL
pip install -r requirements.txt
uvicorn main:app --reload
```

**Shell layer (coming soon):**

The `shell/` package will be installable as a standalone module:

```bash
pip install shelly-ai  # planned
```

Each app will import from it:

```python
from shell.tracing import init_tracer
from shell.guardrails import validate_input
from shell.llm import llm_client  # LiteLLM wrapper
```

**Running evals:**

```bash
# Install promptfoo
npm install -g promptfoo

# Run the travel planner eval suite
cd evals/
promptfoo eval
```

**Tech stack:**
- Backend: Python, FastAPI, LiteLLM, Langfuse, Guardrails AI, Instructor
- Frontend: Next.js 14, Vercel AI SDK, Clerk
- Data: NeonDB (Postgres), Redis, Pinecone
- Protocols: Google A2A (agent-to-agent coordination)
- Evals: Promptfoo, RAGAS (RAG apps)

**Contributing:**
This is an active personal project. If you're building something similar and want to compare notes, open an issue or reach out directly.

---

## Roadmap

- [ ] Extract shell layer into standalone `shell/` package
- [ ] Add Langfuse tracing to Travel Planner
- [ ] Write golden eval dataset (20 test cases)
- [ ] Add GitHub Actions CI
- [ ] Swap Groq calls to LiteLLM
- [ ] Add personalization layer to Travel Planner (PALE-ready)
- [ ] Launch DeskMate on the shell
- [ ] Publish `pip install shelly-ai`

---

## Related

- [travel-planner-a2a](https://github.com/cherylfernandes07/travel-planner-a2a) — the first app running on this shell
- [MatrAIx PALE Framework](https://github.com/MatrAIx-ai/Personal-Agents-Last-Exam) — personal agent evaluation benchmark

---

*Built by [Cheryl Fernandes](https://github.com/cherylfernandes07) · Nirvaan Labs*