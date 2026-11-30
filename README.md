# Autonomous IT Helpdesk Agent

An enterprise-grade, policy-enforced AI agent built with **LangGraph**, **FastAPI**, **PostgreSQL**, and **Pydantic** that automates Tier-1 IT helpdesk workflows while gating high-risk mutations behind deterministic **Human-in-the-Loop (HITL)** approvals and security guardrails.

---

## Request Lifecycle & Architecture

```text
Employee Request (POST /chat)
  │
  ▼
[1. Pre-LLM Input Guardrails] ──► Blocked if empty, >2000 chars, or prompt injection
  │
  ▼
[2. LangGraph StateGraph + PostgresSaver]
  ├──► Safe Tools (Read-Only): get_employee_records, get_security_logs
  └──► Risky Tools (Mutations): unlock_account, provision_license
         │
         ▼
[3. Post-Planning Tool Guardrails] ──► Enforces @risk-trust.com domain & software catalog
  │
  ▼
[4. Human-in-the-Loop Pause] ──► interrupt_before=["risky_tools"] persisted in PostgreSQL
  │
  ▼
IT Admin Sign-Off (POST /tickets/{thread_id}/approve)
  ├──► Approved: Executes risky tool + writes immutable AuditLog record
  └──► Rejected: Injects rejection ToolMessage so agent notifies employee cleanly
```

---

## Core Engineering Capabilities

- **Cyclic Agentic Control Flow (`LangGraph`):** Separates read-only diagnostic tools (`get_employee_records`, `get_security_logs`) from state-mutating operations (`unlock_account`, `provision_license`).
- **Durable State & Human-in-the-Loop (`PostgresSaver`):** Uses `interrupt_before=["risky_tools"]` backed by PostgreSQL checkpointing so paused tickets survive container restarts and wait safely for IT Administrator sign-off.
- **Defense-in-Depth Security Guardrails (`app/agent/guardrails.py`):**
  - *Pre-LLM Input Circuit Breakers:* Blocks empty inputs, oversized payloads, and prompt-injection/jailbreak patterns before spending LLM tokens.
  - *Post-Planning Tool Validation:* Enforces `@risk-trust.com` domain boundaries and approved software catalog constraints before queueing any action for human review.
- **Compliance & Audit Trail (`SQLAlchemy 2.0`):** Every approved account unlock or license provisioning writes an immutable record to `audit_logs` capturing the ticket ID, target employee, action, and approving administrator.
- **Provider-Agnostic LLM Factory (`app/agent/llm.py`):** Configurable via `.env` (`pydantic-settings`) across OpenAI-compatible endpoints (Moonshot Kimi), OpenAI, Anthropic, and Google Gemini.
- **Automated Verification (`pytest`):** Two-tier evaluation suite covering fast deterministic unit tests (`tests/`) and data-driven end-to-end agent trajectory evaluations (`evals/`).

---

## Project Structure

```text
it-helpdesk-agent/
├── app/
│   ├── main.py                # FastAPI endpoints (/chat, /tickets/{id}/approve, /tickets/{id})
│   ├── config.py              # Validated Pydantic BaseSettings configuration
│   ├── schemas.py             # Request/Response DTOs
│   ├── db/
│   │   ├── database.py        # SQLAlchemy engine & session management
│   │   ├── models.py          # Employee, SecurityLog, Ticket, and AuditLog models
│   │   └── seed.py            # Idempotent database seeder
│   └── agent/
│       ├── state.py           # LangGraph AgentState definition
│       ├── prompts.py         # Enterprise IT policy system prompt
│       ├── llm.py             # Provider-agnostic LLM factory
│       ├── guardrails.py      # Deterministic input & tool-call guardrails
│       ├── tools.py           # Tiered safe & risky LangChain tools
│       └── graph.py           # StateGraph compilation with PostgresSaver
├── tests/
│   └── test_guardrails.py     # Offline unit tests for input & tool guardrails
├── evals/
│   ├── dataset.json           # Parameterized evaluation scenarios
│   └── test_trajectory.py     # End-to-end LangGraph trajectory assertions
├── docker-compose.yml         # Multi-container FastAPI + PostgreSQL stack
├── Dockerfile                 # Multi-stage Python 3.13 + uv container build
└── pyproject.toml             # Project dependencies & pytest/formatter settings
```

---

## Quickstart

### 1. Configure Environment Variables
Copy `.env.example` to `.env` and add your LLM API key:

```bash
cp .env.example .env
```

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/helpdesk_db
LLM_PROVIDER=moonshot
LLM_MODEL=kimi-k2.6
MOONSHOT_API_KEY=your_api_key_here
```

### 2. Start the Stack with Docker Compose
```bash
docker compose up --build -d
```
Once healthy, open the interactive Swagger UI at **`http://localhost:8000/docs`**.

### 3. Example Workflow

1. **Submit a Ticket (`POST /chat`):**
   ```json
   {
     "thread_id": "ticket-101",
     "message": "Hi, I'm david.kim@risk-trust.com. I need a JetBrains license for backend development."
   }
   ```
   The agent verifies David's Engineering role, pauses before `risky_tools`, and returns `"status": "pending_approval"`.

2. **Approve or Reject as IT Admin (`POST /tickets/ticket-101/approve`):**
   ```json
   {
     "approved": true,
     "approved_by": "admin@risk-trust.com"
   }
   ```
   Resumes the PostgreSQL checkpoint, provisions the license, writes an `AuditLog` entry, and returns the final confirmation.

---

## Running Tests & Evaluations

```bash
docker compose exec api .venv/bin/pytest -v
```
