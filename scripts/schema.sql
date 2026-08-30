-- AXISBRIDGE MEDICAL STAFFING — AGENT WORKSPACE SCHEMA
-- SQLite. Deploy: sqlite3 db/axisbridge.db < scripts/schema.sql

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------
-- practices : the prospect registry. One row per practice, ever.
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS practices (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    npi                 TEXT UNIQUE,
    domain              TEXT,
    name                TEXT NOT NULL,
    state               TEXT,
    city                TEXT,
    clinician_count     INTEGER,
    ehr                 TEXT,
    owner_name          TEXT,
    owner_credentials   TEXT,
    phone               TEXT,
    email               TEXT,
    takes_insurance     INTEGER DEFAULT 0,   -- 0/1 boolean
    cash_pay_only       INTEGER DEFAULT 0,   -- 0/1 boolean — HARD DISQUALIFIER
    accepts_medicaid    INTEGER DEFAULT 0,   -- 0/1 boolean
    practice_age_months INTEGER,             -- drives cold email sequence choice
    score               INTEGER,
    tier                TEXT CHECK (tier IN ('IGNORE','WATCH','PROSPECT','HOT')),
    disqualified_reason TEXT,
    confidence          REAL,                -- 0.0-1.0, <0.60 = manual review
    sequence_assigned   INTEGER,             -- 1-6, maps to the Script Book
    created_at          TEXT DEFAULT (datetime('now')),
    updated_at          TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_practices_tier   ON practices(tier);
CREATE INDEX IF NOT EXISTS idx_practices_domain ON practices(domain);
CREATE INDEX IF NOT EXISTS idx_practices_conf   ON practices(confidence);

-- ---------------------------------------------------------------
-- signals : evidence. Every row must carry a source_url.
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS signals (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    practice_id   INTEGER NOT NULL REFERENCES practices(id) ON DELETE CASCADE,
    agent         TEXT NOT NULL,
    signal_type   TEXT NOT NULL,
    signal_level  TEXT CHECK (signal_level IN ('LOW','HIGH','CRITICAL')),
    source_url    TEXT NOT NULL,             -- NOT NULL by design: no URL, no signal
    raw_text      TEXT,
    detected_at   TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_signals_practice ON signals(practice_id);
CREATE INDEX IF NOT EXISTS idx_signals_type     ON signals(signal_type);

-- ---------------------------------------------------------------
-- outreach : one row per touch. draft_path proves the file exists.
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS outreach (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    practice_id  INTEGER NOT NULL REFERENCES practices(id) ON DELETE CASCADE,
    sequence_id  INTEGER,                    -- 1-6 from the Script Book
    channel      TEXT CHECK (channel IN ('email','linkedin','phone')),
    touch_day    INTEGER,
    status       TEXT CHECK (status IN ('drafted','approved','sent','replied','stopped')),
    draft_path   TEXT,
    approved_at  TEXT,
    sent_at      TEXT,
    replied      INTEGER DEFAULT 0,
    created_at   TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_outreach_practice ON outreach(practice_id);
CREATE INDEX IF NOT EXISTS idx_outreach_status   ON outreach(status);

-- ---------------------------------------------------------------
-- objections : the sales library, built from real replies.
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS objections (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    objection_text TEXT NOT NULL,
    frequency      INTEGER DEFAULT 1,
    stage          TEXT,
    best_response  TEXT,
    proof_asset    TEXT,
    updated_at     TEXT DEFAULT (datetime('now'))
);

-- ---------------------------------------------------------------
-- audits : workflow + SLA tracking ONLY. No claims data, ever.
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audits (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    practice_id        INTEGER NOT NULL REFERENCES practices(id) ON DELETE CASCADE,
    baa_sent_at        TEXT,
    baa_signed_at      TEXT,
    requested_at       TEXT,
    claims_received_at TEXT,                 -- timestamp only — never the claims
    delivered_at       TEXT,
    status             TEXT CHECK (status IN
                        ('requested','baa_sent','baa_signed','claims_received',
                         'in_progress','delivered','cancelled')),
    recoverable_total  REAL,                 -- entered by Abdikarim after HIS analysis
    created_at         TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_audits_status ON audits(status);

-- ---------------------------------------------------------------
-- seo : rank tracking
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS seo (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    keyword    TEXT NOT NULL,
    position   INTEGER,
    url        TEXT,
    checked_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_seo_keyword ON seo(keyword);

-- ---------------------------------------------------------------
-- runs : did the job actually fire, and did it produce anything?
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS runs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    bot_name        TEXT NOT NULL,
    started_at      TEXT DEFAULT (datetime('now')),
    ended_at        TEXT,
    status          TEXT CHECK (status IN ('running','success','failed','empty')),
    records_written INTEGER DEFAULT 0,
    error           TEXT,
    cost_tokens     INTEGER
);

CREATE INDEX IF NOT EXISTS idx_runs_bot    ON runs(bot_name);
CREATE INDEX IF NOT EXISTS idx_runs_status ON runs(status);

-- ---------------------------------------------------------------
-- suppression : never contact again. Never overridden.
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suppression (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    email        TEXT,
    domain       TEXT,
    reason       TEXT,
    suppressed_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_suppression_email  ON suppression(email);
CREATE INDEX IF NOT EXISTS idx_suppression_domain ON suppression(domain);

-- REVENUE ENGINE EXTENSIONS (AGENT 8 & 9 DEPENDENCIES)
CREATE TABLE IF NOT EXISTS pipeline_stages (
  lead_id INTEGER PRIMARY KEY REFERENCES practices(id) ON DELETE CASCADE,
  stage TEXT NOT NULL DEFAULT 'contacted',
  entered_at TEXT DEFAULT (datetime('now')),
  next_action_at TEXT,
  touch_count INTEGER DEFAULT 0,
  lost_reason TEXT,
  reengagement_after TEXT
);

CREATE TABLE IF NOT EXISTS replies (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  message_id TEXT UNIQUE,
  lead_id INTEGER REFERENCES practices(id) ON DELETE CASCADE,
  from_addr TEXT,
  received_at TEXT,
  subject TEXT,
  body_text TEXT,
  contains_phi INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS reply_classifications (
  reply_id INTEGER PRIMARY KEY REFERENCES replies(id) ON DELETE CASCADE,
  klass TEXT NOT NULL,
  confidence REAL,
  drafted_at TEXT
);

CREATE TABLE IF NOT EXISTS contracts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_name TEXT,
  lead_id INTEGER REFERENCES practices(id),
  fee_cents INTEGER,
  billing_day INTEGER,
  start_date TEXT,
  sow_signed INTEGER DEFAULT 0,
  baa_signed INTEGER DEFAULT 0,
  status TEXT
);

CREATE TABLE IF NOT EXISTS invoices (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  number TEXT UNIQUE,
  contract_id INTEGER REFERENCES contracts(id),
  kind TEXT,
  amount_cents INTEGER,
  issued_at TEXT,
  due_at TEXT,
  status TEXT
);

CREATE TABLE IF NOT EXISTS payments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  invoice_id INTEGER REFERENCES invoices(id),
  amount_cents INTEGER,
  paid_at TEXT,
  method TEXT,
  entered_by TEXT
);

CREATE TABLE IF NOT EXISTS source_health (
  source TEXT PRIMARY KEY,
  last_success_at TEXT,
  last_error TEXT
);
cat << 'EOF' >> ~/axisbridge/scripts/schema.sql

-- REVENUE ENGINE EXTENSIONS (AGENT 8 & 9 DEPENDENCIES)
CREATE TABLE IF NOT EXISTS pipeline_stages (
  lead_id INTEGER PRIMARY KEY REFERENCES practices(id) ON DELETE CASCADE,
  stage TEXT NOT NULL DEFAULT 'contacted',
  entered_at TEXT DEFAULT (datetime('now')),
  next_action_at TEXT,
  touch_count INTEGER DEFAULT 0,
  lost_reason TEXT,
  reengagement_after TEXT
);

CREATE TABLE IF NOT EXISTS replies (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  message_id TEXT UNIQUE,
  lead_id INTEGER REFERENCES practices(id) ON DELETE CASCADE,
  from_addr TEXT,
  received_at TEXT,
  subject TEXT,
  body_text TEXT,
  contains_phi INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS reply_classifications (
  reply_id INTEGER PRIMARY KEY REFERENCES replies(id) ON DELETE CASCADE,
  klass TEXT NOT NULL,
  confidence REAL,
  drafted_at TEXT
);

CREATE TABLE IF NOT EXISTS contracts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_name TEXT,
  lead_id INTEGER REFERENCES practices(id),
  fee_cents INTEGER,
  billing_day INTEGER,
  start_date TEXT,
  sow_signed INTEGER DEFAULT 0,
  baa_signed INTEGER DEFAULT 0,
  status TEXT
);

CREATE TABLE IF NOT EXISTS invoices (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  number TEXT UNIQUE,
  contract_id INTEGER REFERENCES contracts(id),
  kind TEXT,
  amount_cents INTEGER,
  issued_at TEXT,
  due_at TEXT,
  status TEXT
);

CREATE TABLE IF NOT EXISTS payments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  invoice_id INTEGER REFERENCES invoices(id),
  amount_cents INTEGER,
  paid_at TEXT,
  method TEXT,
  entered_by TEXT
);

CREATE TABLE IF NOT EXISTS source_health (
  source TEXT PRIMARY KEY,
  last_success_at TEXT,
  last_error TEXT
);

-- REVENUE ENGINE EXTENSIONS (AGENT 8 & 9 DEPENDENCIES)
CREATE TABLE IF NOT EXISTS pipeline_stages (
  lead_id INTEGER PRIMARY KEY REFERENCES practices(id) ON DELETE CASCADE,
  stage TEXT NOT NULL DEFAULT 'contacted',
  entered_at TEXT DEFAULT (datetime('now')),
  next_action_at TEXT,
  touch_count INTEGER DEFAULT 0,
  lost_reason TEXT,
  reengagement_after TEXT
);

CREATE TABLE IF NOT EXISTS replies (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  message_id TEXT UNIQUE,
  lead_id INTEGER REFERENCES practices(id) ON DELETE CASCADE,
  from_addr TEXT,
  received_at TEXT,
  subject TEXT,
  body_text TEXT,
  contains_phi INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS reply_classifications (
  reply_id INTEGER PRIMARY KEY REFERENCES replies(id) ON DELETE CASCADE,
  klass TEXT NOT NULL,
  confidence REAL,
  drafted_at TEXT
);

CREATE TABLE IF NOT EXISTS contracts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_name TEXT,
  lead_id INTEGER REFERENCES practices(id),
  fee_cents INTEGER,
  billing_day INTEGER,
  start_date TEXT,
  sow_signed INTEGER DEFAULT 0,
  baa_signed INTEGER DEFAULT 0,
  status TEXT
);

CREATE TABLE IF NOT EXISTS invoices (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  number TEXT UNIQUE,
  contract_id INTEGER REFERENCES contracts(id),
  kind TEXT,
  amount_cents INTEGER,
  issued_at TEXT,
  due_at TEXT,
  status TEXT
);

CREATE TABLE IF NOT EXISTS payments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  invoice_id INTEGER REFERENCES invoices(id),
  amount_cents INTEGER,
  paid_at TEXT,
  method TEXT,
  entered_by TEXT
);

CREATE TABLE IF NOT EXISTS source_health (
  source TEXT PRIMARY KEY,
  last_success_at TEXT,
  last_error TEXT
);
