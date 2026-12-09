-- 0003: persistent rate limiting (survives restarts and works with several server processes)
CREATE TABLE IF NOT EXISTS rate_hits(
  id INTEGER PRIMARY KEY,
  key TEXT NOT NULL,
  ts REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_rate_key_ts ON rate_hits(key, ts);
