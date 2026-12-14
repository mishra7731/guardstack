CREATE TABLE IF NOT EXISTS job_postings (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL
        CHECK (source IN ('greenhouse', 'lever', 'manual')),
    company TEXT NOT NULL,
    external_id TEXT NOT NULL,
    title TEXT NOT NULL,
    location TEXT,
    remote BOOLEAN,
    department TEXT,
    url TEXT NOT NULL,
    description_text TEXT NOT NULL,
    description_html TEXT,
    posted_at TIMESTAMPTZ,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS experience_items (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL
        CHECK (kind IN ('role', 'project', 'education', 'leadership', 'certification')),
    source TEXT NOT NULL,
    text TEXT NOT NULL,
    skills TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    metrics TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    start DATE,
    "end" DATE,
    evidence_url TEXT,
    tags TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[]
);