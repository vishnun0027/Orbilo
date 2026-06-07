# 🧠 Orbilo

**Personal multi-agent second brain for managing and querying all your projects.**

Built with CrewAI for orchestration, Groq for blazing-fast LLM inference, Mem0 for persistent agent memory, Supabase for storage, and Chainlit for the chat UI.

## Architecture

```
User → Chainlit Chat UI → FastAPI → Orbilo Flow
                                        │
                          ┌──────────────┼──────────────┐
                          │              │              │
                    Assemble Memory  Classify    Execute Crew
                    (Pinned ctx +    Intent      (Q&A / Recorder
                     Mem0 + History) (8B fast)    / Research)
                          │              │              │
                          └──────────────┼──────────────┘
                                         │
                                   Update Memory
                                   (Mem0 + DB)
```

### Agent Crews

| Crew | Purpose | Tools |
|------|---------|-------|
| **Q&A** | Answer questions about your projects | DB read tools, GitHub MCP |
| **Recorder** | Create/update projects, tasks, logs | DB write tools |
| **Research** | Research topics, compare tools | Web search, GitHub MCP |

### Memory System

- **Pinned Contexts** — Plans, goals, preferences that persist until you drop them
- **Semantic Memory** — Mem0 auto-extracts facts from conversations
- **Conversation History** — Full chat history stored in Supabase

## Quick Start

### Prerequisites

- Python 3.12+
- [Groq API key](https://console.groq.com/) (free tier)
- [Supabase project](https://supabase.com/) (free tier)
- [Mem0 API key](https://mem0.ai/) (free tier)

### Setup

```bash
# Clone the repo
git clone https://github.com/vishnun0027/Orbilo.git
cd Orbilo

# Create virtual environment
uv venv
source .venv/bin/activate

# Install dependencies
uv sync

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Run the database migration
# Copy contents of migrations/001_initial_schema.sql
# into your Supabase SQL Editor and execute

# Start Orbilo
python main.py
```

Then open http://127.0.0.1:8000/chat in your browser.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Orchestration | CrewAI (Flows + Crews) |
| LLM (Primary) | Groq — `llama-3.1-70b-versatile` |
| LLM (Fast) | Groq — `llama-3.1-8b-instant` |
| Agent Memory | Mem0 Cloud |
| Database | Supabase (Postgres + pgvector) |
| Chat UI | Chainlit |
| API | FastAPI |
| Package Manager | uv |

## Project Structure

```
Orbilo/
├── main.py                    # FastAPI + Chainlit entry point
├── src/orbilo/
│   ├── app.py                 # Chainlit chat handler
│   ├── config/                # Settings, LLM configs
│   ├── flow/                  # CrewAI Flow (4-step pipeline)
│   ├── crews/                 # Agent crew definitions
│   │   ├── qa/                # Q&A (read-only)
│   │   ├── recorder/          # Write operations
│   │   └── research/          # Research (coming soon)
│   ├── tools/                 # CrewAI tools (DB read/write, memory)
│   ├── memory/                # Memory assembly & update
│   └── db/                    # Supabase client & models
├── migrations/                # SQL schema migrations
└── tests/                     # Test suite
```

## License

TBD
