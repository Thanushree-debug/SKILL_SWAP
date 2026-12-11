PRAGMA foreign_keys = ON;
CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  pw TEXT NOT NULL,
  year TEXT DEFAULT '1st Year',
  branch TEXT DEFAULT 'CSE',
  bio TEXT DEFAULT '',
  avail TEXT DEFAULT 'Weekends',
  created TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE skills (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  kind TEXT NOT NULL CHECK(kind IN ('teach','learn')),
  UNIQUE(user_id,name,kind)
);
CREATE TABLE swaps (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  from_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  to_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  learn TEXT NOT NULL,
  teach TEXT NOT NULL,
  msg TEXT DEFAULT '',
  status TEXT NOT NULL DEFAULT 'pending'
    CHECK(status IN ('pending','accepted','rejected','cancelled','completed')),
  created TEXT DEFAULT CURRENT_TIMESTAMP,
  CHECK(from_id <> to_id)
);
CREATE TABLE messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  swap_id INTEGER NOT NULL REFERENCES swaps(id) ON DELETE CASCADE,
  sender INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  body TEXT NOT NULL CHECK(length(body) <= 500),
  created TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  swap_id INTEGER NOT NULL REFERENCES swaps(id) ON DELETE CASCADE,
  rater INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  ratee INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  stars INTEGER NOT NULL CHECK(stars BETWEEN 1 AND 5),
  comment TEXT DEFAULT '',
  UNIQUE(swap_id,rater),
  CHECK(rater <> ratee)
);
CREATE INDEX idx_skills_user_kind ON skills(user_id,kind);
CREATE INDEX idx_swaps_from ON swaps(from_id,status);
CREATE INDEX idx_swaps_to ON swaps(to_id,status);
CREATE INDEX idx_messages_swap ON messages(swap_id,id);
CREATE INDEX idx_reviews_ratee ON reviews(ratee);
