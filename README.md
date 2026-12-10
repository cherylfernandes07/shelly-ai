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

### Building a new app with Shelly AI

Shelly AI lives entirely in your backend. Your frontend (React/Next.js) calls your FastAPI endpoints as normal — it never touches the shell directly. Here's the full picture:

```
my-app/
├── frontend/        ← your React/Next.js app (you build this)
├── backend/         ← your FastAPI app (you build this)
│   ├── main.py      ← your routes and business logic
│   ├── agents/      ← your agent functions
│   └── .env         ← your API keys
└── shelly-ai        ← installed as a package (pip install)
```

**Step 1 — Scaffold your backend**

```bash
mkdir my-app && cd my-app
mkdir backend frontend
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn python-dotenv
pip install git+https://github.com/cherylfernandes07/shelly-ai.git
```

**Step 2 — Create your `.env`**

```
LLM_MODEL=groq/llama-3.1-8b-instant
GROQ_API_KEY=your-key-here
LANGFUSE_PUBLIC_KEY=your-key-here
LANGFUSE_SECRET_KEY=your-key-here
LANGFUSE_BASE_URL=https://cloud.langfuse.com  # or https://us.cloud.langfuse.com (LANGFUSE_HOST also works)
```

**Step 3 — Create `main.py` and hook in the shell**

This is the minimal wiring. Everything inside the route handler is your business logic — the shell wraps around it.

```python
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from shell.logging import configure_logging, get_logger, set_trace_id
from shell.tracing import create_trace
from shell.guardrails import validate_input
from shell.llm import llm_call_async, build_messages

# Shell setup — one line, runs once at startup
configure_logging(app_name="my-app")
log = get_logger("main")
app = FastAPI()

@app.post("/ask")
async def ask(question: str):
    # 1. GUARDRAILS — validate before the LLM ever sees the input
    guard = validate_input(question, app_name="my-app")
    if not guard:
        return {"error": guard.reason}

    # 2. TRACING — start a trace so every step is recorded in Langfuse
    trace, trace_id = create_trace("ask", metadata={"question": question})
    set_trace_id(trace_id)
    log.info("Request received", question=question)

    # 3. YOUR BUSINESS LOGIC — this is entirely yours
    messages = build_messages(
        system_prompt="You are a helpful assistant.",
        user_message=question
    )
    response = await llm_call_async(messages)

    return {"answer": response, "trace_id": trace_id}
```

**Step 4 — Scaffold your React frontend**

```bash
cd ../frontend
npx create-next-app@latest . --typescript --tailwind
```

Then call your FastAPI endpoint from the frontend like any REST API — Shelly AI is invisible to the frontend.

**Step 5 — Start the backend and test it**

```bash
cd ../backend
uvicorn main:app --reload
curl -X POST "http://localhost:8000/ask?question=Hello"
```

---

**Where does your business logic go?**

Everything inside the route handler is yours to own:
- What system prompt to use
- What tools or agents to call
- What data to fetch from your database
- What to return to the user

Shelly AI wraps around it — before (guardrails) and during (tracing, logging). It never dictates what your app does, only how safely and observably it does it.

---

**Getting started (Travel Planner — existing app):**

```bash
git clone https://github.com/cherylfernandes07/travel-planner-a2a
cd travel-planner-a2a
python3 -m venv .venv
source .venv/bin/activate
cp .env.example .env.local
# Add your GROQ_API_KEY, CLERK keys, NEON_DATABASE_URL, REDIS_URL, LANGFUSE keys
pip install -r requirements.txt
pip install git+https://github.com/cherylfernandes07/shelly-ai.git
uvicorn main:app --reload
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

- [x] Extract shell layer into standalone installable package
- [x] Add Langfuse tracing to Travel Planner
- [ ] Write golden eval dataset (20 test cases)
- [ ] Add GitHub Actions CI
- [ ] Add personalization layer to Travel Planner (PALE-ready)
- [ ] Launch DeskMate on the shell
- [ ] Publish to PyPI (`pip install shelly-ai`)

---

## FAQ

**Can I use my own model?**
Yes. Shelly AI uses LiteLLM under the hood, which supports 100+ models — OpenAI, Anthropic, Groq, Gemini, Mistral, and self-hosted models via Ollama. You switch models by changing one environment variable in your `.env` file. No code changes required.

```
LLM_MODEL=openai/gpt-4o          # OpenAI
LLM_MODEL=anthropic/claude-3-5-sonnet  # Anthropic
LLM_MODEL=groq/llama-3.1-8b-instant   # Groq (default)
LLM_MODEL=ollama/llama3            # Self-hosted via Ollama
```

**How do I measure my prompts?**
Shelly AI integrates with Promptfoo for prompt evals. Write test cases in a YAML file — a question, an expected answer, and a pass/fail rule. Run `promptfoo eval` and get a report showing which prompts pass, which fail, and by how much. Test cases live in the `evals/` folder.

**Where do I see the tracing results?**
In the Langfuse dashboard at [langfuse.com](https://langfuse.com) — free to sign up. Every agent call, every span, and every error shows up in real time. Filter by user, by trace ID, or by time range. If a user reports a bad response, find their exact session and see every step the agent took.

**Can I use it to build a personal agent?**
Yes — that's the end goal. A personal agent is a regular app on the shell with one extra ingredient: user context. The shell handles the infrastructure. You add a user preferences table to your database and pass it into the system prompt. Same guardrails, same tracing, same logging — the agent answers differently because it knows who is asking.

**Does it work with FastAPI?**
Yes. The shell's async functions drop straight into FastAPI route handlers with no adaptation needed. See the `main.py` example in the [Building a new app](#building-a-new-app-with-shelly-ai) section above.

**What if I only want one part of the shell — just tracing, or just guardrails?**
Import only what you need. Each module is independent:

```python
from shell.tracing import create_trace    # just tracing
from shell.guardrails import validate_input  # just guardrails
from shell.llm import llm_call_async     # just LLM abstraction
```

**Is this production-ready?**
The shell is early stage (v0.1.0) and actively in development. The Travel Planner running on it is live in production. Use it for your own projects, contribute improvements, and expect the API to evolve. Not recommended for high-stakes enterprise workloads yet.

---

## Related

- [travel-planner-a2a](https://github.com/cherylfernandes07/travel-planner-a2a) — the first app running on this shell
- [MatrAIx PALE Framework](https://github.com/MatrAIx-ai/Personal-Agents-Last-Exam) — personal agent evaluation benchmark

---

*Built by [Cheryl Fernandes](https://github.com/cherylfernandes07)*