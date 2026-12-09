-- 0001: IncluLearn AI 4.1 base schema (unchanged, so old databases are recognised).
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS materials(id INTEGER PRIMARY KEY, teacher_id INTEGER, title TEXT, grade INTEGER, subject TEXT, topic TEXT, original TEXT, adapted TEXT, support TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS assignments(id INTEGER PRIMARY KEY, material_id INTEGER, teacher_id INTEGER, class_name TEXT, criteria TEXT, status TEXT DEFAULT 'assigned', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS submissions(id INTEGER PRIMARY KEY, assignment_id INTEGER, student_id INTEGER, answer TEXT, ai_feedback TEXT, proposed_score REAL, teacher_score REAL, status TEXT DEFAULT 'pending', created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY, name TEXT, email TEXT, category TEXT, message TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
