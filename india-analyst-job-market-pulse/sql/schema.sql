-- ============================================================
-- India Data/Business/Product Analyst Job Market Pulse
-- SQLite schema
-- ============================================================
-- Design note: job_postings is an APPEND-ONLY snapshot log, not a
-- dedupe-on-write table. The same live posting can appear across many
-- scraped_date snapshots -- that repetition is exactly what lets us compute
-- "how long has this posting been live" and "net new postings this week"
-- later in sql/analysis_queries.sql. Don't be tempted to UPSERT this away.

CREATE TABLE IF NOT EXISTS job_postings (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    source              TEXT    NOT NULL DEFAULT 'adzuna',
    source_id           TEXT    NOT NULL,          -- provider's job ad id
    search_role         TEXT    NOT NULL,           -- 'Data Analyst' | 'Business Analyst' | 'Product Analyst'
    search_city         TEXT    NOT NULL,           -- the city query used to find it
    title               TEXT,
    company             TEXT,
    location_display    TEXT,
    salary_min          REAL,
    salary_max          REAL,
    salary_is_predicted INTEGER,                    -- 1 if provider estimated it, 0 if employer-stated
    contract_type       TEXT,                       -- permanent / contract / NULL
    description         TEXT,
    posting_created_at  TEXT,                       -- when the ad was first created (provider timestamp)
    scraped_date        TEXT    NOT NULL,            -- ISO date this row was pulled (the "live" part)
    redirect_url         TEXT,
    UNIQUE (source_id, scraped_date)
);

CREATE INDEX IF NOT EXISTS idx_jobs_scraped_date ON job_postings (scraped_date);
CREATE INDEX IF NOT EXISTS idx_jobs_city          ON job_postings (search_city);
CREATE INDEX IF NOT EXISTS idx_jobs_role          ON job_postings (search_role);
CREATE INDEX IF NOT EXISTS idx_jobs_company       ON job_postings (company);

-- Many-to-many: one posting can require many skills. Computed once at
-- ingestion time via keyword extraction over the description (see
-- src/skills.py) rather than re-parsed on every dashboard load.
CREATE TABLE IF NOT EXISTS job_skills (
    job_posting_id  INTEGER NOT NULL REFERENCES job_postings(id) ON DELETE CASCADE,
    skill           TEXT    NOT NULL,
    PRIMARY KEY (job_posting_id, skill)
);

CREATE INDEX IF NOT EXISTS idx_job_skills_skill ON job_skills (skill);
