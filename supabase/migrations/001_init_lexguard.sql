-- LexGuard AI PostgreSQL + pgvector schema for Supabase
-- Run this migration in the Supabase SQL Editor before connecting the deployed backend.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS legal_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    regulation_code TEXT NOT NULL,
    jurisdiction TEXT NOT NULL DEFAULT 'General',
    version INTEGER NOT NULL DEFAULT 1,
    is_simulated BOOLEAN NOT NULL DEFAULT FALSE,
    is_fictional_demo BOOLEAN NOT NULL DEFAULT FALSE,
    source_filename TEXT NOT NULL,
    page_count INTEGER NOT NULL DEFAULT 1,
    raw_text TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS legal_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES legal_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    section_number TEXT NOT NULL,
    section_title TEXT NOT NULL DEFAULT '',
    page_number INTEGER NOT NULL CHECK (page_number >= 1),
    char_start INTEGER NOT NULL DEFAULT 0,
    char_end INTEGER NOT NULL DEFAULT 0,
    content TEXT NOT NULL,
    embedding VECTOR(768),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_legal_chunks_document ON legal_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_legal_chunks_section ON legal_chunks(section_number);
CREATE INDEX IF NOT EXISTS idx_legal_chunks_embedding_hnsw
    ON legal_chunks USING hnsw (embedding vector_cosine_ops);

CREATE OR REPLACE FUNCTION match_legal_chunks(
    query_embedding VECTOR(768),
    match_count INTEGER DEFAULT 10,
    filter_document_ids UUID[] DEFAULT NULL
)
RETURNS TABLE (
    id UUID,
    document_id UUID,
    chunk_index INTEGER,
    section_number TEXT,
    section_title TEXT,
    page_number INTEGER,
    char_start INTEGER,
    char_end INTEGER,
    content TEXT,
    similarity FLOAT
)
LANGUAGE SQL STABLE
AS $$
    SELECT
        c.id,
        c.document_id,
        c.chunk_index,
        c.section_number,
        c.section_title,
        c.page_number,
        c.char_start,
        c.char_end,
        c.content,
        1 - (c.embedding <=> query_embedding) AS similarity
    FROM legal_chunks c
    WHERE c.embedding IS NOT NULL
      AND (filter_document_ids IS NULL OR c.document_id = ANY(filter_document_ids))
    ORDER BY c.embedding <=> query_embedding
    LIMIT match_count;
$$;

CREATE TABLE IF NOT EXISTS analysis_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    status TEXT NOT NULL CHECK (status IN ('queued', 'running', 'completed', 'failed')),
    current_stage TEXT NOT NULL DEFAULT 'queued',
    progress_pct INTEGER NOT NULL DEFAULT 0 CHECK (progress_pct >= 0 AND progress_pct <= 100),
    system_name TEXT NOT NULL DEFAULT 'Enterprise Platform',
    scope_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    agent_logs_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    report_id UUID,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS obligations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES legal_documents(id) ON DELETE CASCADE,
    regulation_name TEXT NOT NULL,
    section_number TEXT NOT NULL,
    page_number INTEGER NOT NULL CHECK (page_number >= 1),
    exact_quotation TEXT NOT NULL,
    obligation_type TEXT NOT NULL,
    summary TEXT NOT NULL,
    mandatory_right_category TEXT NOT NULL DEFAULT 'none',
    verification_status TEXT NOT NULL CHECK (verification_status IN ('VERIFIED', 'UNVERIFIED')),
    verification_reason TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_obligations_job ON obligations(job_id);

CREATE TABLE IF NOT EXISTS conflicts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conflict_code TEXT NOT NULL,
    job_id UUID NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE,
    regulation_a TEXT NOT NULL,
    section_a TEXT NOT NULL,
    quotation_a TEXT NOT NULL,
    regulation_b TEXT NOT NULL,
    section_b TEXT NOT NULL,
    quotation_b TEXT NOT NULL,
    obligation_a TEXT NOT NULL,
    obligation_b TEXT NOT NULL,
    classification TEXT NOT NULL CHECK (
        classification IN ('direct_conflict', 'apparent_conflict', 'implementation_difficulty')
    ),
    explanation TEXT NOT NULL,
    applicability_conditions TEXT NOT NULL DEFAULT '',
    technical_workaround TEXT NOT NULL DEFAULT '',
    evidence_verification_status TEXT NOT NULL CHECK (evidence_verification_status IN ('VERIFIED', 'UNVERIFIED')),
    verification_notes TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_conflicts_job ON conflicts(job_id);

CREATE TABLE IF NOT EXISTS architecture_blueprints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE,
    version INTEGER NOT NULL DEFAULT 1,
    system_summary TEXT NOT NULL,
    components_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    approval_status TEXT NOT NULL CHECK (approval_status IN ('APPROVED', 'CONDITIONAL', 'BLOCKED')),
    blocked_reasons_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    rights_checks_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS compliance_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE,
    version INTEGER NOT NULL DEFAULT 1,
    parent_report_id UUID REFERENCES compliance_reports(id) ON DELETE SET NULL,
    is_simulated_amendment BOOLEAN NOT NULL DEFAULT FALSE,
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    verified_claims_count INTEGER NOT NULL DEFAULT 0,
    unverified_claims_count INTEGER NOT NULL DEFAULT 0,
    disclaimer TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS amendments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    base_document_id UUID NOT NULL REFERENCES legal_documents(id) ON DELETE CASCADE,
    regulation_code TEXT NOT NULL,
    section_number TEXT NOT NULL,
    previous_wording TEXT NOT NULL,
    new_wording TEXT NOT NULL,
    is_simulated BOOLEAN NOT NULL DEFAULT TRUE,
    diff_summary TEXT NOT NULL,
    modified_sections_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    new_obligations_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    removed_obligations_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    affected_conflicts_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    affected_components_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    reassessment_job_id UUID REFERENCES analysis_jobs(id) ON DELETE SET NULL,
    report_version INTEGER NOT NULL DEFAULT 2,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS agent_execution_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES analysis_jobs(id) ON DELETE CASCADE,
    agent_name TEXT NOT NULL,
    step_order INTEGER NOT NULL,
    status TEXT NOT NULL,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    input_summary TEXT NOT NULL DEFAULT '',
    output_summary TEXT NOT NULL DEFAULT '',
    error_detail TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
