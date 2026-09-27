CREATE TABLE IF NOT EXISTS daily_target (
    anime_id TEXT NOT NULL,
    date TEXT NOT NULL,
    character_id TEXT NOT NULL,
    PRIMARY KEY (anime_id, date)
);

CREATE TABLE IF NOT EXISTS guess_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    anime_id TEXT NOT NULL,
    date TEXT NOT NULL,
    session_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    timestamp TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_guess_history_lookup 
ON guess_history (anime_id, date, session_id);
