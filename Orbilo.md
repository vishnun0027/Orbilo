# Orbilo

Orbilo is a personal, multi‑agent "second brain" for managing and querying all your personal projects.

Built with **CrewAI** for orchestration, a structured backend (Supabase or self‑hosted Postgres) for storage, and optional **MCP tools** (like GitHub) for rich context, Orbilo tracks project data (goals, tasks, status, logs) and answers your questions about them in natural language. [web:16][web:18][web:19][web:24][web:57]

---

## 1. Overview

- **Name:** Orbilo  
- **Type:** Personal multi‑agent project assistant  
- **Goal:** Centralize project knowledge, reduce cognitive load, and provide conversational Q&A over all your projects  
- **Key Tech:** CrewAI, LLMs, Supabase/Postgres, Model Context Protocol (MCP), GitHub MCP servers [web:16][web:18][web:19][web:21][web:24][web:27][web:58][web:60][web:65]

---

## 2. Objectives

Adapted from standard software proposal patterns, focused on a single-user assistant. [web:46][web:48][web:55]

1. **Centralize project knowledge**  
   Maintain a consistent, queryable source of truth for all personal projects (tech, learning, content, etc.) in a structured database.

2. **Provide smart Q&A over projects**  
   Answer questions like:
   - "What is the status of Project X?"
   - "What are the next tasks for my portfolio app?"
   - "What did I work on last week?" [web:18][web:49]

3. **Reduce cognitive load**  
   Offload memory of tasks, decisions, and context so you can focus on execution instead of remembering everything.

4. **Be safe and non-destructive**  
   Orbilo reads and summarizes code and repos via MCP/GitHub, but does **not** write or execute code.

5. **Enable future extensions**  
   Design the architecture so features like weekly summaries, priority suggestions, and calendar integration can be added later.

---

## 3. Scope

Based on common project plan/proposal scopes. [web:45][web:50][web:52][web:53]

### 3.1 In scope (v1)

- **Project registry**
  - Create, update, archive projects (name, description, tags, status, priority).
- **Task and log tracking**
  - Add tasks per project.
  - Add progress logs via chat (e.g., "I finished X on Project Y").
- **Project Q&A**
  - Natural language questions answered using DB + tools.
- **Role-based multi-agent setup (CrewAI)**
  - Separate agents for:
    - Reading and answering questions.
    - Writing project updates.
    - Orchestrating which agent/tool to call. [web:16][web:19][web:54]
- **Backend integration**
  - Use Supabase (Postgres) or self‑hosted Postgres for structured storage. [web:60][web:62][web:65]
- **MCP tool integration (read-only)**
  - GitHub MCP for repo context (READMEs, issues, commits). [web:21][web:24][web:27][web:66]

### 3.2 Out of scope (v1)

- Code generation, execution, or deployment.
- Multi-user/team collaboration.
- Full calendar/notification system (can be v2+).

---

## 4. Target User

- **Primary user:** The project author (Vishnu) — a developer managing multiple personal/side projects.
- **Future users:** Individual developers or students who want a personal project second brain.

---

## 5. High-Level Features

Inspired by standard software proposal feature sections. [web:46][web:48][web:56]

### 5.1 Project & task model

- Projects:
  - Name, description, status (active, paused, done), priority, tags, repo URL.
- Tasks:
  - Title, description, status (todo, in-progress, done), optional due date.
- Logs:
  - Short "journal" entries describing work done and decisions.

### 5.2 Conversational interface

- Single chat interface (CLI or simple web UI):
  - Tell Orbilo what you did.
  - Ask about status, next actions, or history.
- Orbilo uses CrewAI to decide whether to:
  - Read data.
  - Write updates.
  - Call MCP tools for extra context. [web:19][web:54]

### 5.3 Context-aware Q&A

- Fetch relevant projects, tasks, and logs from the DB.
- Optional GitHub MCP calls when the question mentions code/repos. [web:21][web:24][web:27][web:66]
- Generate a grounded, natural-language answer.

### 5.4 Periodic summaries (stretch goal)

- Daily or weekly summaries:
  - What you worked on.
  - Which projects moved forward.
  - Suggested next focus.

---

## 6. System Architecture (Open Source–First)

Orbilo is designed as a fully open‑source learning stack: every major layer uses open‑source tools so you can inspect, customize, and self‑host as needed. [web:57][web:58][web:60][web:62][web:65]

### 6.1 High-Level Components

1. **Frontend (Chat UI)**

   - Option A (minimal):
     - A simple custom React/Vite or Next.js app that calls a backend API.
   - Option B (learning-focused):
     - Use an open‑source chat UI as a base, such as:
       - **Hugging Face Chat UI** (SvelteKit-based). [web:63]
       - Other open‑source chat UIs from the community (e.g., minimal chat frontends). [web:61]
   - Goal: Understand how chat messages flow from user → backend → agents → tools → response.

2. **Backend API**

   - **FastAPI** or **Django REST Framework**:
     - Exposes REST endpoints like `/chat`, `/projects`, `/tasks`.
     - Handles authentication (later), logging, and calling the CrewAI orchestration layer.
   - Entire backend stack is open source and Python-based so you can read and modify everything.

3. **Agent Orchestration (CrewAI)**

   - **CrewAI (open source)** – multi‑agent orchestration framework that lets role‑based agents collaborate. [web:57][web:58][web:59][web:64]
   - Orbilo “crew” with three main agents:
     - **Supervisor Agent**
       - Parses user messages.
       - Routes:
         - Read‑only queries → Q&A Agent.
         - Update/create requests → Recorder Agent.
     - **Recorder Agent**
       - Handles all writes to the database.
       - Uses strongly typed tools (e.g., `add_task`, `update_status`).
     - **Q&A Agent**
       - Read‑only.
       - Fetches data from DB and optional MCP tools.
       - Composes grounded natural‑language answers.
   - Uses CrewAI tools plus custom tools for DB and MCP integration. [web:16][web:19][web:54][web:59]

4. **Data Layer (Open Source Backend)**

   - **Supabase** (recommended for v1):
     - Fully open‑source backend platform built on **PostgreSQL**. [web:60][web:62][web:65]
     - Provides database, authentication, realtime, storage, and auto‑generated APIs.
     - Great for learning SQL, RLS, and backend architecture.
   - Alternative:
     - Self‑hosted PostgreSQL with SQLAlchemy + Alembic migrations.

   **Schema:**

   - `projects`
     - `id`
     - `name`
     - `description`
     - `status` (active, paused, done)
     - `priority` (e.g., 1–5)
     - `tags`
     - `repo_url`
     - `created_at`
     - `updated_at`

   - `tasks`
     - `id`
     - `project_id`
     - `title`
     - `description`
     - `status` (todo, in-progress, done)
     - `due_date`
     - `created_at`
     - `updated_at`

   - `logs`
     - `id`
     - `project_id`
     - `task_id` (optional)
     - `message`
     - `created_at`

5. **Tools & Integrations**

   - **Database Tool (Custom, Open Source)**

     - Python tool functions exposed to CrewAI:
       - `get_projects()`
       - `get_project_by_id(id)`
       - `get_tasks(project_id)`
       - `add_task(...)`
       - `update_task_status(...)`
       - `add_log(...)`
     - Implemented using Supabase Python client or direct Postgres access. [web:62][web:65]

   - **MCP Tools (Model Context Protocol)**

     - MCP is an open protocol for connecting LLM apps to external tools and data. [web:27][web:30]
     - Use **open‑source MCP servers**, for example:
       - **GitHub MCP server** (official and OSS): lets agents list repos, issues, files, and more. [web:21][web:27][web:66]
     - CrewAI agents call MCP tools only in read‑only mode:
       - Fetch README.
       - Inspect recent commits.
       - Look up issues related to a project.
     - You can explore the MCP server code and even write your own servers. [web:27][web:30]

6. **LLM Layer**

   - For a fully open stack, you can:
     - Start with hosted models (for convenience) and later switch to:
       - **Ollama** or other local runners.
       - **Hugging Face** open models.
   - Orchestration (CrewAI, tools, DB) stays the same; only the model endpoint changes.

### 6.2 Data Flow (Typical Request)

1. User types a message in the chat UI (frontend).
2. Frontend sends the message to backend API (`/chat`).
3. Backend wraps it into a CrewAI task and sends it to the **Supervisor Agent**.
4. Supervisor:
   - Classifies intent (read vs write).
   - Selects the appropriate agent (Recorder or Q&A) and tools.
5. Selected agent calls:
   - **DB tools** (Supabase/Postgres) for project/tasks/logs.
   - Optionally **MCP GitHub server** for repo context. [web:21][web:27][web:66]
6. Agent generates a response using the LLM and tool outputs.
7. Backend returns the answer to the frontend, which displays it in the chat.

### 6.3 Design Goals (Learning-Focused)

- **Transparency**
  - Every layer uses open‑source tools so you can inspect behavior:
    - CrewAI for multi‑agent orchestration.
    - Supabase/Postgres for data.
    - MCP servers for tools. [web:57][web:60][web:62][web:65]
- **Modularity**
  - Easy to swap:
    - Supabase ↔ self‑hosted Postgres.
    - One chat UI ↔ another.
    - Hosted LLMs ↔ local/open‑source LLMs.
- **Safety**
  - Clear separation between read and write agents.
  - MCP usage is read‑only in v1.
- **Extensibility**
  - Simple to add:
    - New tools (notes MCP server, calendar MCP, etc.).
    - New agents (weekly review agent, prioritization agent).

---

## 7. Project Phases & Timeline

Based on standard project plan templates; adjust durations to your reality. [web:45][web:50][web:52][web:55]

### Phase 1 – Requirements & Design (1–2 weeks)

- Clarify daily/weekly usage scenarios.
- Finalize DB schema and relationships.
- Decide:
  - Supabase vs self‑hosted Postgres.
  - CLI vs web UI.
- Design agents and tools in CrewAI.

**Deliverables:**

- Requirements document.
- Schema/ER diagram.
- Agent and tool design.

---

### Phase 2 – Backend & Tools (2–3 weeks)

- Set up Supabase or Postgres instance.
- Implement schema migrations.
- Implement DB wrapper functions.
- Integrate GitHub MCP server and test basic calls. [web:21][web:24][web:27][web:66]

**Deliverables:**

- Working database.
- DB + MCP tool functions callable from a test script.

---

### Phase 3 – Agent Crew Implementation (2–3 weeks)

- Configure CrewAI:
  - Supervisor, Recorder, Q&A agents.
  - Tool bindings (DB + MCP). [web:16][web:18][web:19][web:54][web:59]
- Implement tasks:
  - Add/update project.
  - Add/update task.
  - Add log.
  - Answer project questions.

**Deliverables:**

- Terminal chat or minimal UI where Orbilo can:
  - Register projects.
  - Track tasks/logs.
  - Answer status questions.

---

### Phase 4 – UI & Quality Pass (2–3 weeks)

- Build or polish UI (CLI or web).
- Add logging of:
  - Questions.
  - Answers.
  - Tool calls.
- Add basic tests for tools and schema.
- Refine prompts and add "I don't know" behavior when data is missing.

**Deliverables:**

- Usable Orbilo v1.
- Basic documentation (README usage instructions).

---

### Phase 5 – Evaluation & Roadmap (ongoing)

- Use Orbilo daily for your projects.
- Track friction points and improvement ideas.
- Plan v2 features:
  - Weekly summaries.
  - Priority suggestions.
  - Calendar integration.
  - Multi-user support.

---

## 8. Risks & Mitigations

Based on typical project risk lists. [web:45][web:47][web:50]

- **Risk:** Over-complex design early  
  **Mitigation:** Keep v1 focused on DB + Q&A; treat scheduling and notifications as later features.

- **Risk:** Data inconsistency / schema drift  
  **Mitigation:** Single source of truth in DB; strict tool interfaces; validation before writes.

- **Risk:** MCP failures or slow responses  
  **Mitigation:** Treat MCP as optional; always have a DB-only fallback answer. [web:24][web:27][web:66]

- **Risk:** Hallucinated project status  
  **Mitigation:** Force all answers to be grounded in explicit queries; allow the agent to say "not found" or ask for clarification. [web:18][web:49]

---

## 9. Success Criteria

- Orbilo is used at least 5 days a week for your real projects.
- You primarily interact with projects through Orbilo (not manual DB edits).
- You can ask "What should I work on today?" and get a helpful, grounded answer.
- You feel a noticeable reduction in mental load around tracking project details.

---

## 10. Roadmap Ideas (Beyond v1)

- Weekly email/Telegram summaries.
- Automatic "neglected projects" detection.
- Basic prioritization suggestions.
- Calendar integration for time-blocking.
- Lightweight multi-user mode.

---

## License

TBD (e.g., MIT, Apache 2.0).
