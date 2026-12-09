-- 0002: IncluLearn AI 5.0 schema.
-- ALTER TABLE ... ADD COLUMN lines are skipped automatically when the column already exists.

-- Users
ALTER TABLE users ADD COLUMN created_at TEXT;
ALTER TABLE users ADD COLUMN last_login TEXT;
ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 1;
ALTER TABLE users ADD COLUMN is_demo INTEGER DEFAULT 0;
ALTER TABLE users ADD COLUMN language TEXT DEFAULT 'kk';
ALTER TABLE users ADD COLUMN school TEXT DEFAULT '';
ALTER TABLE users ADD COLUMN bio TEXT DEFAULT '';
UPDATE users SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL;

-- Classes
CREATE TABLE IF NOT EXISTS classes(
  id INTEGER PRIMARY KEY,
  teacher_id INTEGER NOT NULL REFERENCES users(id),
  name TEXT NOT NULL,
  grade INTEGER,
  subject TEXT,
  description TEXT DEFAULT '',
  join_code TEXT UNIQUE NOT NULL,
  is_demo INTEGER DEFAULT 0,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS class_members(
  id INTEGER PRIMARY KEY,
  class_id INTEGER NOT NULL REFERENCES classes(id) ON DELETE CASCADE,
  student_id INTEGER NOT NULL REFERENCES users(id),
  joined_at TEXT DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(class_id, student_id)
);

-- Materials (teacher uploads + adapted materials)
ALTER TABLE materials ADD COLUMN description TEXT DEFAULT '';
ALTER TABLE materials ADD COLUMN objective TEXT DEFAULT '';
ALTER TABLE materials ADD COLUMN kind TEXT DEFAULT 'adapted';
ALTER TABLE materials ADD COLUMN file_name TEXT;
ALTER TABLE materials ADD COLUMN file_path TEXT;
ALTER TABLE materials ADD COLUMN file_type TEXT;
ALTER TABLE materials ADD COLUMN mode TEXT DEFAULT 'demo';
ALTER TABLE materials ADD COLUMN source TEXT DEFAULT '';
ALTER TABLE materials ADD COLUMN updated_at TEXT;
ALTER TABLE materials ADD COLUMN is_demo INTEGER DEFAULT 0;
CREATE TABLE IF NOT EXISTS material_versions(
  id INTEGER PRIMARY KEY,
  material_id INTEGER NOT NULL REFERENCES materials(id) ON DELETE CASCADE,
  content TEXT NOT NULL,
  note TEXT DEFAULT '',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Quizzes
CREATE TABLE IF NOT EXISTS quizzes(
  id INTEGER PRIMARY KEY,
  teacher_id INTEGER NOT NULL REFERENCES users(id),
  title TEXT NOT NULL,
  subject TEXT, grade INTEGER, topic TEXT,
  difficulty TEXT DEFAULT 'medium',
  source TEXT DEFAULT 'demo',
  demo_key TEXT,
  is_demo INTEGER DEFAULT 0,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS quiz_questions(
  id INTEGER PRIMARY KEY,
  quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
  position INTEGER DEFAULT 0,
  qtype TEXT NOT NULL,            -- mc | tf | short
  question TEXT NOT NULL,
  options TEXT DEFAULT '[]',      -- JSON list for mc
  answer TEXT NOT NULL,           -- mc: option text, tf: true/false, short: answers separated by |
  explanation TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS quiz_attempts(
  id INTEGER PRIMARY KEY,
  quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
  assignment_id INTEGER,
  student_id INTEGER NOT NULL REFERENCES users(id),
  score INTEGER, total INTEGER, percent REAL,
  answers TEXT DEFAULT '{}',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Assignments
ALTER TABLE assignments ADD COLUMN title TEXT;
ALTER TABLE assignments ADD COLUMN instructions TEXT DEFAULT '';
ALTER TABLE assignments ADD COLUMN kind TEXT DEFAULT 'material';
ALTER TABLE assignments ADD COLUMN class_id INTEGER;
ALTER TABLE assignments ADD COLUMN student_id INTEGER;
ALTER TABLE assignments ADD COLUMN quiz_id INTEGER;
ALTER TABLE assignments ADD COLUMN due_date TEXT;
ALTER TABLE assignments ADD COLUMN max_score INTEGER DEFAULT 100;
ALTER TABLE assignments ADD COLUMN is_demo INTEGER DEFAULT 0;

-- Submissions
ALTER TABLE submissions ADD COLUMN teacher_feedback TEXT DEFAULT '';
ALTER TABLE submissions ADD COLUMN updated_at TEXT;
ALTER TABLE submissions ADD COLUMN reviewed_at TEXT;

-- Lesson plans
CREATE TABLE IF NOT EXISTS lesson_plans(
  id INTEGER PRIMARY KEY,
  teacher_id INTEGER NOT NULL REFERENCES users(id),
  title TEXT NOT NULL,
  subject TEXT, grade INTEGER, topic TEXT,
  duration INTEGER DEFAULT 45,
  language TEXT DEFAULT 'en',
  objectives TEXT DEFAULT '', introduction TEXT DEFAULT '', explanation TEXT DEFAULT '',
  teacher_activities TEXT DEFAULT '', student_activities TEXT DEFAULT '',
  assessment TEXT DEFAULT '', differentiation TEXT DEFAULT '', homework TEXT DEFAULT '',
  source TEXT DEFAULT 'demo',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT
);

-- Ayla AI chat history
CREATE TABLE IF NOT EXISTS ayla_conversations(
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  title TEXT DEFAULT 'New conversation',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS ayla_messages(
  id INTEGER PRIMARY KEY,
  conversation_id INTEGER NOT NULL REFERENCES ayla_conversations(id) ON DELETE CASCADE,
  role TEXT NOT NULL,             -- user | assistant
  content TEXT NOT NULL,
  mode TEXT DEFAULT 'demo',
  meta TEXT DEFAULT '{}',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Activity log (recent activity + platform usage analytics)
CREATE TABLE IF NOT EXISTS activity_log(
  id INTEGER PRIMARY KEY,
  user_id INTEGER,
  action TEXT NOT NULL,
  detail TEXT DEFAULT '',
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Feedback management
ALTER TABLE feedback ADD COLUMN status TEXT DEFAULT 'new';

-- Ready-made textbook catalogue is removed in 5.0 (teacher uploads are kept in `materials`).
DROP TABLE IF EXISTS textbooks;

CREATE INDEX IF NOT EXISTS idx_members_student ON class_members(student_id);
CREATE INDEX IF NOT EXISTS idx_assign_class ON assignments(class_id);
CREATE INDEX IF NOT EXISTS idx_sub_assign ON submissions(assignment_id);
CREATE INDEX IF NOT EXISTS idx_attempt_student ON quiz_attempts(student_id);
CREATE INDEX IF NOT EXISTS idx_activity_time ON activity_log(created_at);
