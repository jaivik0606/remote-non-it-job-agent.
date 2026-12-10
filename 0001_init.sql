CREATE TABLE IF NOT EXISTS profile (
  id INTEGER PRIMARY KEY CHECK (id=1), resume_text TEXT NOT NULL DEFAULT '', filename TEXT NOT NULL DEFAULT '',
  target_roles TEXT NOT NULL DEFAULT '', preferences TEXT NOT NULL DEFAULT ''
);
INSERT OR IGNORE INTO profile(id) VALUES(1);
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY, title TEXT NOT NULL, company TEXT NOT NULL, location TEXT DEFAULT '', url TEXT DEFAULT '',
  source TEXT DEFAULT '', description TEXT DEFAULT '', employment TEXT DEFAULT '', workplace TEXT DEFAULT '', posted TEXT DEFAULT '',
  discovered TEXT DEFAULT '', score INTEGER DEFAULT 0, verdict TEXT DEFAULT 'review', matched TEXT DEFAULT '',
  status TEXT DEFAULT 'saved', reference TEXT DEFAULT '', notes TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_jobs_score ON jobs(score DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_company ON jobs(company);
CREATE TABLE IF NOT EXISTS applications (
  id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL, contact_name TEXT DEFAULT '', contact_email TEXT DEFAULT '',
  contact_role TEXT DEFAULT '', contact_source TEXT DEFAULT '', followup_due TEXT DEFAULT '', notes TEXT DEFAULT '',
  FOREIGN KEY(job_id) REFERENCES jobs(id)
);
CREATE INDEX IF NOT EXISTS idx_app_followup ON applications(followup_due);
