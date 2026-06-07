# Orbilo — Optimal Architecture

The definitive, research-backed design for Orbilo. Every decision is justified.

---

## Design Philosophy

Three principles drive every choice below:

1. **One database** — Supabase (Postgres + pgvector) handles relational data, vector search, and auth. No extra infra.
2. **Flow-first orchestration** — CrewAI Flows wrap Crews in deterministic, stateful pipelines. Agents handle intelligence; Flows handle control.
3. **Memory as a first-class citizen** — Mem0 for automatic memory extraction, Postgres for pinned contexts and conversation history. Agents never start from zero.

---

## 1. Technology Stack (Final Decisions)

| Layer | Choice | Why |
|---|---|---|
| **Orchestration** | CrewAI (Flows + Crews) | Flow-first architecture gives deterministic control. Crews handle collaborative agent tasks within Flow steps |
| **Agent Memory** | Mem0 (self-hosted) | Native CrewAI integration. Auto-extracts facts, preferences, entities. Open source (Apache 2.0) |
| **Pinned Memory** | Custom Postgres layer | "Keep this in memory until I drop it" — Mem0 doesn't support pinning. Thin custom layer on Supabase |
| **Database** | Supabase (Postgres + pgvector) | Relational data + vector embeddings + auth + REST API. One platform |
| **LLM (Primary)** | Groq — `llama-3.1-70b-versatile` | Blazing fast inference (LPU). Strong tool-calling, free tier generous, open-source model |
| **LLM (Fast)** | Groq — `llama-3.1-8b-instant` | Ultra-fast, near-free. Route simple classification and summaries here |
| **MCP** | GitHub MCP Server | Read-only, tool-filtered. Repos, issues, commits, READMEs |
| **UI** | Chainlit | Python-native chat UI. Mounts on FastAPI. Streaming, tool-call display, zero JS required |
| **API** | FastAPI | Chainlit mounts as sub-app. Custom endpoints for `/projects`, `/tasks`, webhooks |
| **Project Management** | uv | Already initialized. Fast, modern Python package manager |

---

## 2. System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CHAINLIT UI                                  │
│                   (Chat interface, streaming,                       │
│                    tool-call visualization)                          │
│                        mounted at /chat                             │
└────────────────────────────┬────────────────────────────────────────┘
                             │ WebSocket
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       FASTAPI SERVER                                │
│                                                                     │
│  /chat (Chainlit)    /api/projects    /api/tasks    /api/health     │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     ORBILO FLOW (CrewAI)                            │
│                                                                     │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐     │
│  │ ASSEMBLE │    │ CLASSIFY │    │ EXECUTE  │    │  UPDATE  │     │
│  │ MEMORY   │───▶│ INTENT   │───▶│ CREW     │───▶│ MEMORY   │     │
│  │          │    │          │    │          │    │          │     │
│  │ Load:    │    │ Route to:│    │ One of:  │    │ Store:   │     │
│  │ • Pinned │    │ • Q&A    │    │ • Q&A    │    │ • Mem0   │     │
│  │   ctx    │    │ • Record │    │   Crew   │    │ • Conv   │     │
│  │ • Mem0   │    │ • Rsrch  │    │ • Record │    │   log    │     │
│  │ • Conv   │    │ • Memory │    │   Crew   │    │ • Entity │     │
│  │   hist   │    │   mgmt   │    │ • Rsrch  │    │   facts  │     │
│  │          │    │          │    │   Crew   │    │          │     │
│  └──────────┘    └──────────┘    └──────────┘    └──────────┘     │
│                                                                     │
│                     Pydantic State (AppState)                       │
│                     shared across all steps                         │
└────────────┬───────────────┬───────────────┬────────────────────────┘
             │               │               │
             ▼               ▼               ▼
┌────────────────┐  ┌────────────────┐  ┌────────────────┐
│   SUPABASE     │  │   MEM0         │  │   GITHUB MCP   │
│   (Postgres +  │  │   (Self-hosted │  │   (Read-only)  │
│    pgvector)   │  │    Memory)     │  │                │
│                │  │                │  │  Tool-filtered: │
│  • projects    │  │  • Facts       │  │  • read_file   │
│  • tasks       │  │  • Preferences │  │  • search_code │
│  • logs        │  │  • Entities    │  │  • list_issues │
│  • convos      │  │  • History     │  │  • get_readme  │
│  • contexts    │  │                │  │                │
│  • decisions   │  │                │  │                │
└────────────────┘  └────────────────┘  └────────────────┘
```

---

## 3. The Flow — Step by Step

The core of Orbilo is a **CrewAI Flow** with 4 sequential steps. This is deterministic — no agent decides which step runs next.

### Step 1: Assemble Memory

**Not an agent.** A Python function that gathers context before any agent runs.

```python
@start()
def assemble_memory(self):
    # 1. Load all pinned active_contexts from Supabase
    pinned = db.get_active_contexts(pinned=True)

    # 2. Search Mem0 for relevant memories
    relevant = mem0.search(self.state.user_message, user_id="vishnu")

    # 3. Load last N messages from conversation history
    history = db.get_recent_messages(conversation_id=self.state.conv_id, limit=15)

    # 4. Pack into state for agents to use
    self.state.context = {
        "pinned_plans": pinned,
        "memories": relevant,
        "conversation": history
    }
```

### Step 2: Classify Intent

**Not an agent.** A single LLM call (cheap model — Gemini Flash) that classifies the user's intent:

```python
@listen(assemble_memory)
def classify_intent(self):
    # Single cheap LLM call — NOT an agent
    intent = classify(
        message=self.state.user_message,
        categories=["query", "record", "research", "memory_management"]
    )
    self.state.intent = intent
```

| Intent | Description | Routes To |
|---|---|---|
| `query` | "What's the status of X?" "What did I work on?" | Q&A Crew |
| `record` | "I finished the auth module" "Add a task to X" | Recorder Crew |
| `research` | "Research auth libraries for FastAPI" | Research Crew |
| `memory_management` | "Remember this plan" "Forget about X" "What do you remember?" | Memory Manager (function) |

### Step 3: Execute Crew

**Conditional branching.** Runs the appropriate Crew based on classified intent:

```python
@listen(classify_intent)
def execute_crew(self):
    if self.state.intent == "query":
        result = qa_crew.kickoff(inputs=self.state.context)
    elif self.state.intent == "record":
        result = recorder_crew.kickoff(inputs=self.state.context)
    elif self.state.intent == "research":
        result = research_crew.kickoff(inputs=self.state.context)
    elif self.state.intent == "memory_management":
        result = handle_memory_command(self.state)  # Not a crew — direct function
    self.state.result = result
```

### Step 4: Update Memory

**Not an agent.** Post-response bookkeeping:

```python
@listen(execute_crew)
def update_memory(self):
    # 1. Store conversation turn
    db.add_message(self.state.conv_id, "user", self.state.user_message)
    db.add_message(self.state.conv_id, "assistant", self.state.result)

    # 2. Let Mem0 extract and store new facts
    mem0.add(
        messages=[
            {"role": "user", "content": self.state.user_message},
            {"role": "assistant", "content": self.state.result}
        ],
        user_id="vishnu"
    )
```

> [!IMPORTANT]
> **Why a Flow and not just Crews?** A Flow gives you a **deterministic pipeline**: memory always loads first, intent always classifies before execution, memory always updates after. Without a Flow, you'd need a Supervisor agent making these decisions — adding an LLM call on every request and risking unpredictable behavior.

---

## 4. Agent Crews

### 4.1 Q&A Crew (Read-Only)

**1 agent, focused task.** Answers questions using DB data + optional MCP context.

| Agent | Role | Tools | Model |
|---|---|---|---|
| **Analyst** | Read data, synthesize answers, cite sources | `get_projects`, `get_tasks`, `get_logs`, `search_logs`, GitHub MCP (filtered) | Groq `llama-3.1-70b-versatile` |

**Guardrails:**
- No write tools available — enforced at tool-binding level
- Must cite which projects/tasks/logs it used to form the answer
- If data is insufficient, responds "I don't have enough information" instead of hallucinating

---

### 4.2 Recorder Crew (Write Operations)

**1 agent, structured outputs.** Parses user updates and writes to DB.

| Agent | Role | Tools | Model |
|---|---|---|---|
| **Recorder** | Parse user intent, extract structured data, write to DB | `create_project`, `update_project`, `add_task`, `update_task`, `add_log`, `add_decision` | Groq `llama-3.1-70b-versatile` |

**Guardrails:**
- All write tools use parameterized queries (Supabase client handles this)
- Agent confirms what it wrote back to the user: "I added task 'Set up auth' to Project Orbilo"
- Validation before writes (e.g., project must exist before adding a task)

---

### 4.3 Research Crew (Multi-Agent)

**3 agents, sequential process.** The most complex crew.

| Agent | Role | Tools | Model |
|---|---|---|---|
| **Searcher** | Gather raw information from web + GitHub | Web search tool, GitHub MCP (read_file, search_code, list_issues) | Groq `llama-3.1-70b-versatile` |
| **Analyzer** | Compare options, identify trade-offs, recommend | LLM reasoning (no tools) | Groq `llama-3.1-70b-versatile` |
| **Writer** | Summarize findings, store in DB + memory | `add_log`, `add_decision`, Mem0 add | Groq `llama-3.1-8b-instant` |

**Process:** Sequential — Searcher → Analyzer → Writer

**Output:** A structured research report stored as:
1. A `log` entry on the relevant project
2. A `decision` record if a recommendation was made
3. Entity facts in Mem0 for future retrieval

---

## 5. Memory Architecture (Complete)

### 5.1 Three Memory Systems Working Together

```
┌─────────────────────────────────────────────────────────┐
│                   MEMORY ASSEMBLY                        │
│              (runs before every request)                 │
│                                                          │
│   ┌─────────────────┐                                   │
│   │  PINNED CONTEXTS │  ← Postgres: active_contexts     │
│   │  (Always loaded) │     table, pinned=true            │
│   │                  │                                   │
│   │  • Active plans  │  Lifetime: Until user drops them  │
│   │  • Goals         │  Size: Usually 1-5 items          │
│   │  • Preferences   │  Injected: Into system prompt     │
│   └─────────────────┘                                   │
│                                                          │
│   ┌─────────────────┐                                   │
│   │  SEMANTIC MEMORY │  ← Mem0: auto-extracted facts    │
│   │  (Query-matched) │                                   │
│   │                  │                                   │
│   │  • Past facts    │  Lifetime: Persistent, decays     │
│   │  • Preferences   │  Size: Top 10 by relevance       │
│   │  • Entity data   │  Injected: Into context block     │
│   └─────────────────┘                                   │
│                                                          │
│   ┌─────────────────┐                                   │
│   │  CONVERSATION    │  ← Postgres: messages table      │
│   │  HISTORY         │                                   │
│   │                  │                                   │
│   │  • Last 15 turns │  Lifetime: Full session           │
│   │  • Current conv  │  Size: Fixed window               │
│   │                  │  Injected: As chat history         │
│   └─────────────────┘                                   │
│                                                          │
│   Combined token budget: ~4000 tokens max               │
│   Priority: Pinned > Conversation > Semantic            │
└─────────────────────────────────────────────────────────┘
```

### 5.2 Pinned Context Lifecycle

```
User: "Remember this plan: [Orbilo backend design...]"
  → Flow classifies intent as "memory_management"
  → Memory Manager creates active_context:
      { type: "plan", title: "Orbilo Backend Design",
        content: "...", pinned: true, status: "active" }

[Every future request]:
  → Step 1 loads this context into the agent's system prompt
  → Agent always aware of the plan

User: "Drop the backend plan" OR "Update the plan to [new version]"
  → Memory Manager sets status="dropped" or updates content

User: "What plans do I have pinned?"
  → Memory Manager lists all active pinned contexts
```

### 5.3 Mem0 Configuration (Self-Hosted)

Mem0 self-hosted runs as 3 containers:
- **Mem0 API** (FastAPI server)
- **PostgreSQL + pgvector** (can share Supabase instance)
- **Neo4j** (for entity relationships — Mem0's knowledge graph)

> [!WARNING]
> **Decision point:** Self-hosting Mem0 requires running Neo4j. An alternative is using Mem0 Cloud (free tier: 1000 memories) to avoid ops burden. Self-host when you outgrow it.
>
> **Recommendation:** Start with **Mem0 Cloud** free tier. Switch to self-hosted when you hit limits or want full control.

CrewAI integration:

```python
crew = Crew(
    agents=[analyst_agent],
    tasks=[qa_task],
    memory=True,
    memory_config={
        "provider": "mem0",
        "config": {"user_id": "vishnu"}
    }
)
```

---

## 6. Database Schema (Complete)

All tables live in Supabase (Postgres). Using Supabase client SDK — all queries are parameterized automatically (SQL injection safe).

### Core Data

```sql
-- Projects
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    description TEXT,
    status TEXT CHECK (status IN ('active', 'paused', 'done', 'archived')) DEFAULT 'active',
    priority INTEGER CHECK (priority BETWEEN 1 AND 5) DEFAULT 3,
    tags TEXT[] DEFAULT '{}',
    repo_url TEXT,
    github_owner TEXT,          -- For MCP calls (extracted from repo_url)
    github_repo TEXT,           -- For MCP calls
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Tasks
CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT CHECK (status IN ('todo', 'in_progress', 'done')) DEFAULT 'todo',
    priority INTEGER CHECK (priority BETWEEN 1 AND 5) DEFAULT 3,
    due_date DATE,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Progress Logs
CREATE TABLE logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    task_id UUID REFERENCES tasks(id) ON DELETE SET NULL,
    message TEXT NOT NULL,
    source TEXT CHECK (source IN ('user', 'agent', 'research')) DEFAULT 'user',
    created_at TIMESTAMPTZ DEFAULT now()
);
```

### Memory & Conversations

```sql
-- Conversations
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    started_at TIMESTAMPTZ DEFAULT now(),
    summary TEXT  -- Agent-generated after conversation ends
);

-- Messages
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT CHECK (role IN ('user', 'assistant', 'system', 'tool')) NOT NULL,
    content TEXT NOT NULL,
    tool_calls JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Pinned Contexts (plans, goals, preferences)
CREATE TABLE active_contexts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    context_type TEXT CHECK (context_type IN ('plan', 'goal', 'preference', 'note')) NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    pinned BOOLEAN DEFAULT true,
    status TEXT CHECK (status IN ('active', 'archived', 'dropped')) DEFAULT 'active',
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Decision Journal
CREATE TABLE decisions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    decision TEXT NOT NULL,
    reasoning TEXT,
    alternatives JSONB DEFAULT '[]',
    status TEXT CHECK (status IN ('active', 'reversed', 'superseded')) DEFAULT 'active',
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Project Links (replaces graph DB)
CREATE TABLE project_links (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    target_project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    link_type TEXT CHECK (link_type IN ('depends_on', 'related_to', 'blocked_by', 'inspired_by')),
    note TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);
```

### Vector Search (for when you need it)

```sql
-- Enable pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- Semantic search over logs (activate when log count > 500)
ALTER TABLE logs ADD COLUMN embedding VECTOR(1536);  -- OpenAI/Mem0 embedding dimension
CREATE INDEX ON logs USING hnsw (embedding vector_cosine_ops);

-- Similarity search function
CREATE FUNCTION match_logs(query_embedding VECTOR(1536), match_count INT)
RETURNS TABLE (id UUID, message TEXT, similarity FLOAT) AS $$
    SELECT id, message, 1 - (embedding <=> query_embedding) as similarity
    FROM logs
    WHERE embedding IS NOT NULL
    ORDER BY embedding <=> query_embedding
    LIMIT match_count;
$$ LANGUAGE sql;
```

---

## 7. LLM Strategy — Tiered Model Routing

Don't use the same model for everything. Route by complexity:

| Task | Model | Cost | Why |
|---|---|---|---|
| Intent classification | Groq `llama-3.1-8b-instant` | ~$0.00 | Simple classification, ultra-fast, doesn't need 70B |
| Q&A synthesis | Groq `llama-3.1-70b-versatile` | Free tier | Needs good reasoning, tool-calling, grounding |
| Recording/writing | Groq `llama-3.1-70b-versatile` | Free tier | Structured output extraction |
| Research analysis | Groq `llama-3.1-70b-versatile` | Free tier | Complex reasoning over multiple sources |
| Research writing (summaries) | Groq `llama-3.1-8b-instant` | ~$0.00 | Summarization is easy, save tokens |
| Episodic memory summaries | Groq `llama-3.1-8b-instant` | ~$0.00 | Batch job, not latency-sensitive |

**Config approach:**

```python
# config/llms.py
from crewai import LLM

primary = LLM(model="groq/llama-3.1-70b-versatile", temperature=0.2)
fast    = LLM(model="groq/llama-3.1-8b-instant", temperature=0.1)
```

> [!TIP]
> **Groq speed advantage.** Groq's LPU processes tokens ~10x faster than GPU-based inference. This is ideal for multi-agent loops where each agent makes sequential tool calls — latency compounds, and Groq keeps it tight.

---

## 8. Project Structure

```
Orbilo/
├── .env                          # API keys (NEVER committed)
├── .env.example                  # Template for required env vars
├── .gitignore
├── pyproject.toml                # uv project config + dependencies
├── README.md
├── Orbilo.md                     # Original plan (reference)
│
├── src/
│   └── orbilo/
│       ├── __init__.py
│       ├── main.py               # FastAPI app + Chainlit mount
│       ├── app.py                # Chainlit chat handler
│       │
│       ├── flow/
│       │   ├── __init__.py
│       │   ├── orbilo_flow.py    # Main Flow (4 steps)
│       │   └── state.py          # Pydantic AppState
│       │
│       ├── crews/
│       │   ├── __init__.py
│       │   ├── qa/
│       │   │   ├── config/
│       │   │   │   ├── agents.yaml
│       │   │   │   └── tasks.yaml
│       │   │   └── crew.py
│       │   ├── recorder/
│       │   │   ├── config/
│       │   │   │   ├── agents.yaml
│       │   │   │   └── tasks.yaml
│       │   │   └── crew.py
│       │   └── research/
│       │       ├── config/
│       │       │   ├── agents.yaml
│       │       │   └── tasks.yaml
│       │       └── crew.py
│       │
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── db_read.py        # get_projects, get_tasks, get_logs, search_logs
│       │   ├── db_write.py       # create_project, add_task, update_task, add_log
│       │   ├── memory.py         # pin_context, drop_context, list_contexts
│       │   └── search.py         # Web search wrapper
│       │
│       ├── memory/
│       │   ├── __init__.py
│       │   ├── assembler.py      # Memory assembly logic (Step 1)
│       │   ├── updater.py        # Memory update logic (Step 4)
│       │   └── manager.py        # Pinned context CRUD
│       │
│       ├── db/
│       │   ├── __init__.py
│       │   ├── client.py         # Supabase client singleton
│       │   └── models.py         # Pydantic models for DB rows
│       │
│       └── config/
│           ├── __init__.py
│           ├── llms.py           # LLM configurations
│           └── settings.py       # App settings (from env vars)
│
├── migrations/
│   └── 001_initial_schema.sql    # Full schema SQL
│
└── tests/
    ├── test_tools.py             # Unit tests for DB tools
    ├── test_flow.py              # Flow integration tests
    └── test_memory.py            # Memory assembly tests
```

---

## 9. Security Checklist

| Area | Implementation |
|---|---|
| **SQL injection** | Supabase Python client uses parameterized queries by default. No raw SQL |
| **Secrets** | `.env` file, loaded via `pydantic-settings`. `.env` in `.gitignore`. No hardcoded keys |
| **MCP read-only** | `create_static_tool_filter` whitelists only read tools. GitHub PAT has read-only scopes |
| **Input validation** | Pydantic models validate all user-facing inputs before DB writes |
| **Server binding** | FastAPI binds to `127.0.0.1` in dev. Never `0.0.0.0` |
| **CORS** | Strict origin policy. Only Chainlit frontend origin allowed |
| **Rate limiting** | FastAPI middleware, reasonable limits for single-user app |
| **Agent guardrails** | Iteration limits on all agents. Cost ceiling per request |
| **LLM output validation** | Never trust raw LLM output. Parse and validate structured responses |

---

## 10. Build Phases (Revised)

### Phase 1: Foundation (Week 1-2)

- [ ] Set up Supabase project, run schema migration
- [ ] Configure `.env` with Supabase + Gemini keys
- [ ] Install dependencies: `crewai`, `supabase`, `chainlit`, `mem0ai`
- [ ] Build `db/client.py` and `db/models.py`
- [ ] Build all DB tools (`tools/db_read.py`, `tools/db_write.py`)
- [ ] Unit test every tool function
- [ ] **Milestone:** Can CRUD projects/tasks/logs from Python

### Phase 2: Core Flow + Q&A (Week 3-4)

- [ ] Define `AppState` (Pydantic)
- [ ] Build the Flow skeleton (4 steps, no agents yet)
- [ ] Build intent classifier (Gemini Flash)
- [ ] Build Q&A Crew (1 agent, read tools)
- [ ] Build memory assembler (pinned contexts + conversation history)
- [ ] Wire up conversation logging
- [ ] Test end-to-end: question → memory load → classify → Q&A → response → memory update
- [ ] **Milestone:** Can ask "What projects am I working on?" and get a grounded answer

### Phase 3: Recorder + Memory (Week 5-6)

- [ ] Build Recorder Crew (1 agent, write tools)
- [ ] Integrate Mem0 (cloud free tier)
- [ ] Build pinned context manager (`tools/memory.py`)
- [ ] Build memory management intent handler
- [ ] Test: "I finished the login page for Project X" → log + task update
- [ ] Test: "Remember this plan: [...]" → pinned context created
- [ ] **Milestone:** Full conversational loop — tell Orbilo things, ask about them later

### Phase 4: Research Crew + MCP (Week 7-8)

- [ ] Integrate GitHub MCP server (tool-filtered, read-only)
- [ ] Build web search tool wrapper
- [ ] Build Research Crew (3 agents: Searcher → Analyzer → Writer)
- [ ] Wire research findings into logs + decisions tables
- [ ] Test: "Research the best testing frameworks for FastAPI"
- [ ] **Milestone:** Can research topics and store findings

### Phase 5: Chainlit UI + Polish (Week 9-10)

- [ ] Set up Chainlit with FastAPI mount
- [ ] Implement streaming responses
- [ ] Show tool calls in UI (which tools the agent used)
- [ ] Add conversation thread management
- [ ] Refine agent prompts based on real usage
- [ ] Add "I don't know" / "I need more info" behaviors
- [ ] **Milestone:** Polished, usable Orbilo v1

### Phase 6: Harden + Ship (Week 11-12)

- [ ] Add error handling and retry logic
- [ ] Implement agent iteration limits and cost tracking
- [ ] Write integration tests for critical paths
- [ ] Create GitHub repo, push code
- [ ] Write README with setup instructions
- [ ] **Milestone:** Orbilo v1.0 — daily driver

---

## 11. Open Decisions (Need Your Input)

| # | Question | Options | My Recommendation |
|---|---|---|---|
| 1 | **Mem0** | ✅ **DECIDED: Mem0 Cloud** (free tier, zero ops) — self-host later when limits hit |
| 2 | **LLM Provider** | ✅ **DECIDED: Groq** — blazing fast LPU inference, generous free tier, `llama-3.1-70b-versatile` primary |
| 3 | **UI** | ✅ **DECIDED: Chainlit** — Python-native, mounts on FastAPI, streaming built-in |
| 4 | **GitHub repo** | ✅ **DECIDED: Public** — portfolio piece + open source |

---

## 12. What This Architecture Enables in v2

Because the foundation is modular, these become **additive** changes:

| v2 Feature | What to Add | What Stays the Same |
|---|---|---|
| Weekly summaries | New scheduled Flow step | All existing crews + memory |
| Proactive "neglected project" alerts | New cron-triggered Flow | Same DB queries |
| Telegram/email notifications | New output adapter in Step 4 | Entire Flow pipeline |
| Voice input | Whisper transcription → same Flow | Everything after transcription |
| Multi-user | Add `user_id` FK to all tables + Supabase RLS | Architecture unchanged |
| New MCP servers (Notes, Calendar) | Add to tool bindings | No code changes to Flow |
| Self-hosted Mem0 | Swap Mem0 config endpoint | No code changes |

---

> [!IMPORTANT]
> **This plan is designed to be built incrementally.** Each phase produces a working, testable system. You never go more than 2 weeks without something you can use. Phase 2's milestone alone ("ask about your projects") is already useful.
