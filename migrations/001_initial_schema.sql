-- Orbilo Initial Schema
-- Run this in your Supabase SQL Editor

-- ============================================================
-- Core Data
-- ============================================================

CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    description TEXT,
    status TEXT CHECK (status IN ('active', 'paused', 'done', 'archived')) DEFAULT 'active',
    priority INTEGER CHECK (priority BETWEEN 1 AND 5) DEFAULT 3,
    tags TEXT[] DEFAULT '{}',
    repo_url TEXT,
    github_owner TEXT,
    github_repo TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);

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

CREATE TABLE logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    task_id UUID REFERENCES tasks(id) ON DELETE SET NULL,
    message TEXT NOT NULL,
    source TEXT CHECK (source IN ('user', 'agent', 'research')) DEFAULT 'user',
    created_at TIMESTAMPTZ DEFAULT now()
);

-- ============================================================
-- Memory & Conversations
-- ============================================================

CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    started_at TIMESTAMPTZ DEFAULT now(),
    summary TEXT
);

CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT CHECK (role IN ('user', 'assistant', 'system', 'tool')) NOT NULL,
    content TEXT NOT NULL,
    tool_calls JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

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

CREATE TABLE decisions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    decision TEXT NOT NULL,
    reasoning TEXT,
    alternatives JSONB DEFAULT '[]',
    status TEXT CHECK (status IN ('active', 'reversed', 'superseded')) DEFAULT 'active',
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE project_links (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    target_project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    link_type TEXT CHECK (link_type IN ('depends_on', 'related_to', 'blocked_by', 'inspired_by')),
    note TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- ============================================================
-- Indexes
-- ============================================================

CREATE INDEX idx_tasks_project_id ON tasks(project_id);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_logs_project_id ON logs(project_id);
CREATE INDEX idx_logs_created_at ON logs(created_at DESC);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_created_at ON messages(created_at DESC);
CREATE INDEX idx_active_contexts_status ON active_contexts(status);
CREATE INDEX idx_active_contexts_pinned ON active_contexts(pinned) WHERE pinned = true;
CREATE INDEX idx_decisions_project_id ON decisions(project_id);
CREATE INDEX idx_project_links_source ON project_links(source_project_id);
CREATE INDEX idx_project_links_target ON project_links(target_project_id);

-- ============================================================
-- Auto-update updated_at trigger
-- ============================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_projects_updated_at
    BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_tasks_updated_at
    BEFORE UPDATE ON tasks
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_active_contexts_updated_at
    BEFORE UPDATE ON active_contexts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
