-- api/schema.sql
-- db.py must run these two lines on EVERY new connection:
PRAGMA foreign_keys = ON;
PRAGMA recursive_triggers = ON;

-- 1. BRAND
CREATE TABLE brands (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, country TEXT, created_at TEXT NOT NULL
);
CREATE TABLE facts (            -- add only; a change is a new version
  id INTEGER PRIMARY KEY, brand_id TEXT NOT NULL REFERENCES brands(id),
  fact_key TEXT NOT NULL, version INTEGER NOT NULL, value_json TEXT,
  state TEXT NOT NULL CHECK (state IN
    ('provided','not_provided','confirmed_none','not_applicable')),
  trust TEXT NOT NULL CHECK (trust IN ('client','person','auto')),
  product TEXT NOT NULL DEFAULT 'all', source TEXT NOT NULL, source_place TEXT,
  use_it TEXT NOT NULL DEFAULT 'yes' CHECK (use_it IN ('yes','no','check')), note TEXT NOT NULL DEFAULT '',
  valid_until TEXT, changed_by TEXT, created_at TEXT NOT NULL,
  UNIQUE (brand_id, fact_key, product, version)
);
CREATE TABLE rules (            -- add only; brand_id is empty for law and platform
  id TEXT NOT NULL, version INTEGER NOT NULL, brand_id TEXT REFERENCES brands(id),
  rule_json TEXT NOT NULL, created_at TEXT NOT NULL,
  PRIMARY KEY (id, version)
);
CREATE TABLE briefs (           -- add only
  id TEXT NOT NULL, version INTEGER NOT NULL,
  brand_id TEXT NOT NULL REFERENCES brands(id),
  brief_json TEXT NOT NULL, approved_by TEXT, created_at TEXT NOT NULL,
  PRIMARY KEY (id, version)
);
CREATE TABLE questions (        -- what we must ask the brand
  id TEXT PRIMARY KEY, brand_id TEXT NOT NULL REFERENCES brands(id),
  brief_id TEXT,                -- empty for a question about the brand itself
  question TEXT NOT NULL, why TEXT NOT NULL, holds_check TEXT,
  answer TEXT, answered_by TEXT, created_at TEXT NOT NULL
);

-- 2. VIDEO AND AUDIT
CREATE TABLE videos (
  id TEXT PRIMARY KEY, file_path TEXT NOT NULL, original_name TEXT, sha256 TEXT NOT NULL,
  seconds REAL, has_sound INTEGER, delete_after TEXT, deleted_at TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE audits (
  id TEXT PRIMARY KEY, brand_id TEXT NOT NULL REFERENCES brands(id),
  video_id TEXT NOT NULL REFERENCES videos(id),
  brief_id TEXT, brief_version INTEGER,
  previous_audit_id TEXT REFERENCES audits(id),
  form_json TEXT NOT NULL,      -- also holds post details and music answers
  versions_json TEXT NOT NULL,  -- rules, facts, settings and model fingerprints
  cache_key TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('waiting','running','done','failed','stuck')),
  report_json TEXT, error TEXT, created_at TEXT NOT NULL,
  FOREIGN KEY (brief_id, brief_version) REFERENCES briefs(id, version)
);
CREATE TABLE files (            -- product photos and proof
  id TEXT PRIMARY KEY, brand_id TEXT NOT NULL REFERENCES brands(id),
  audit_id TEXT REFERENCES audits(id),
  kind TEXT NOT NULL CHECK (kind IN
    ('product_photo','logo','claim_proof','music_licence','consent','brand_document')),
  product TEXT, file_path TEXT NOT NULL, original_name TEXT, sha256 TEXT NOT NULL,
  valid_until TEXT, deleted_at TEXT, created_at TEXT NOT NULL
);
CREATE TABLE controls (         -- Pause, Resume and Stop; no row = never used
  audit_id TEXT PRIMARY KEY REFERENCES audits(id),
  state TEXT NOT NULL CHECK (state IN ('go','paused','stopped')),
  workflow_id TEXT NOT NULL, changed_at TEXT NOT NULL
);
CREATE TABLE stages (
  audit_id TEXT NOT NULL REFERENCES audits(id), name TEXT NOT NULL,
  pass_no INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL CHECK (status IN ('waiting','running','done','failed','skipped')),
  seconds REAL, error TEXT, PRIMARY KEY (audit_id, name, pass_no)
);

-- 3. RESULT AND REVIEW
CREATE TABLE results (          -- hard rules and tips, kept apart by kind
  id TEXT PRIMARY KEY, audit_id TEXT NOT NULL REFERENCES audits(id),
  kind TEXT NOT NULL CHECK (kind IN ('rule','tip','good')),
  rule_id TEXT, rule_version INTEGER, result_json TEXT NOT NULL
);
CREATE TABLE reviews (          -- add only
  id INTEGER PRIMARY KEY, result_id TEXT NOT NULL REFERENCES results(id),
  answer TEXT NOT NULL CHECK (answer IN ('problem','no_problem')),
  reason TEXT NOT NULL CHECK (length(trim(reason)) > 0),
  person TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE decisions (        -- add only; the newest row counts
  id INTEGER PRIMARY KEY, audit_id TEXT NOT NULL REFERENCES audits(id),
  decision TEXT NOT NULL, counts_json TEXT NOT NULL,
  signed_by TEXT, created_at TEXT NOT NULL
);
CREATE TABLE rechecks (         -- a fact, rule or proof changed after the audit
  id INTEGER PRIMARY KEY, audit_id TEXT NOT NULL REFERENCES audits(id),
  reason TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE draft_links (      -- old problem against the new draft
  id INTEGER PRIMARY KEY, new_audit_id TEXT NOT NULL REFERENCES audits(id),
  old_result_id TEXT REFERENCES results(id), new_result_id TEXT REFERENCES results(id),
  status TEXT NOT NULL CHECK (status IN ('fixed','still_open','new','cannot_check')),
  proof_json TEXT NOT NULL, created_at TEXT NOT NULL,
  CHECK (old_result_id IS NOT NULL OR (status = 'new' AND new_result_id IS NOT NULL))
);

-- 4. TESTING AND LATER LEARNING
CREATE TABLE eval_run (
  id TEXT PRIMARY KEY, test_set TEXT NOT NULL
    CHECK (test_set IN ('practice','set_limits','locked','after_launch')),
  versions_json TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE eval_result (
  id INTEGER PRIMARY KEY, run_id TEXT NOT NULL REFERENCES eval_run(id),
  video_id TEXT NOT NULL REFERENCES videos(id), rule_id TEXT NOT NULL,
  language TEXT NOT NULL, fault_type TEXT NOT NULL CHECK (fault_type IN ('real','planted','none')),
  expected TEXT NOT NULL, actual TEXT NOT NULL
);
CREATE TABLE post_numbers (     -- only with consent; never used in a decision
  id INTEGER PRIMARY KEY, audit_id TEXT NOT NULL REFERENCES audits(id),
  post_id TEXT NOT NULL, creator_code TEXT NOT NULL, days_after_posting INTEGER,
  numbers_json TEXT NOT NULL, created_at TEXT NOT NULL
);

CREATE INDEX audits_by_cache ON audits (cache_key);

-- 5. LOCKS: these tables are add only
CREATE TRIGGER facts_no_update BEFORE UPDATE ON facts
BEGIN SELECT RAISE(ABORT, 'facts are add-only'); END;
CREATE TRIGGER facts_no_delete BEFORE DELETE ON facts
BEGIN SELECT RAISE(ABORT, 'facts are add-only'); END;
CREATE TRIGGER rules_no_update BEFORE UPDATE ON rules
BEGIN SELECT RAISE(ABORT, 'rules are add-only'); END;
CREATE TRIGGER rules_no_delete BEFORE DELETE ON rules
BEGIN SELECT RAISE(ABORT, 'rules are add-only'); END;
CREATE TRIGGER briefs_no_update BEFORE UPDATE ON briefs
BEGIN SELECT RAISE(ABORT, 'briefs are add-only'); END;
CREATE TRIGGER briefs_no_delete BEFORE DELETE ON briefs
BEGIN SELECT RAISE(ABORT, 'briefs are add-only'); END;
CREATE TRIGGER reviews_no_update BEFORE UPDATE ON reviews
BEGIN SELECT RAISE(ABORT, 'reviews are add-only'); END;
CREATE TRIGGER reviews_no_delete BEFORE DELETE ON reviews
BEGIN SELECT RAISE(ABORT, 'reviews are add-only'); END;
CREATE TRIGGER decisions_no_update BEFORE UPDATE ON decisions
BEGIN SELECT RAISE(ABORT, 'decisions are add-only'); END;
CREATE TRIGGER decisions_no_delete BEFORE DELETE ON decisions
BEGIN SELECT RAISE(ABORT, 'decisions are add-only'); END;
