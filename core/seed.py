"""Default admin account and optional, clearly-labelled demo data."""
import json
import random
from datetime import datetime, timedelta

from werkzeug.security import generate_password_hash

from demo_data.adaptation_examples import EXAMPLES_BY_ID
from demo_data.quizzes import QUIZZES_BY_KEY
from services import adaptation_service as ad

DEMO_PASSWORD = "Demo123!"
DEMO_TEACHER = "teacher@inclulearn.local"
DEMO_STUDENT = "student@inclulearn.local"
ADMIN_EMAIL = "admin@inclulearn.local"


def ensure_admin(conn):
    if not conn.execute("SELECT 1 FROM users WHERE email=?", (ADMIN_EMAIL,)).fetchone():
        conn.execute("INSERT INTO users(name,email,password,role,created_at) VALUES(?,?,?,?,CURRENT_TIMESTAMP)",
                     ("Әкімші", ADMIN_EMAIL, generate_password_hash("Admin123!"), "admin"))
        conn.commit()


def _ts(days_ago, hour=10):
    d = datetime.now() - timedelta(days=days_ago)
    return d.replace(hour=hour, minute=random.randint(0, 59), second=0).strftime("%Y-%m-%d %H:%M:%S")


def _user(conn, name, email, role):
    cur = conn.execute(
        "INSERT INTO users(name,email,password,role,is_demo,created_at) VALUES(?,?,?,?,1,?)",
        (name, email, generate_password_hash(DEMO_PASSWORD), role, _ts(30)))
    return cur.lastrowid


def seed_demo(conn):
    """Create demo accounts and sample classroom data once. All rows are marked is_demo=1."""
    if conn.execute("SELECT 1 FROM users WHERE email=?", (DEMO_TEACHER,)).fetchone():
        return False
    random.seed(42)
    teacher = _user(conn, "Айгерім Сейітқызы", DEMO_TEACHER, "teacher")
    conn.execute("UPDATE users SET school=?, bio=? WHERE id=?",
                 ("№1 мектеп-лицей", "Информатика пәнінің мұғалімі", teacher))
    students = [_user(conn, "Дана Ерланқызы", DEMO_STUDENT, "student")]
    for i, n in enumerate(["Арман Бекұлы", "Аружан Сәкенқызы", "Темірлан Асқарұлы", "Мадина Нұрболқызы", "Нұрлан Маратұлы"], 2):
        students.append(_user(conn, n, f"student{i}@inclulearn.local", "student"))

    c1 = conn.execute("INSERT INTO classes(teacher_id,name,grade,subject,description,join_code,is_demo,created_at) VALUES(?,?,?,?,?,?,1,?)",
                      (teacher, "7A Информатика", 7, "Информатика", "Информатика сабағы", "INF7A1", _ts(28))).lastrowid
    c2 = conn.execute("INSERT INTO classes(teacher_id,name,grade,subject,description,join_code,is_demo,created_at) VALUES(?,?,?,?,?,?,1,?)",
                      (teacher, "6B Математика", 6, "Математика", "Математика сабағы", "MAT6B1", _ts(27))).lastrowid
    for s in students:
        conn.execute("INSERT INTO class_members(class_id,student_id,joined_at) VALUES(?,?,?)", (c1, s, _ts(26)))
    for s in students[:4]:
        conn.execute("INSERT INTO class_members(class_id,student_id,joined_at) VALUES(?,?,?)", (c2, s, _ts(26)))

    # Adapted materials from the gallery
    def material(example_id, supports, days):
        ex = EXAMPLES_BY_ID[example_id]
        sections, applied = ad.compose_predefined(ex, supports)
        title = ex["topic"]["en"]
        text = ad.sections_to_text(title, sections)
        mid = conn.execute(
            """INSERT INTO materials(teacher_id,title,grade,subject,topic,original,adapted,support,description,objective,
               kind,mode,source,created_at,updated_at,is_demo) VALUES(?,?,?,?,?,?,?,?,?,?, 'adapted','demo','predefined',?,?,1)""",
            (teacher, title, ex["grade"], ex["subject"]["en"], ex["topic"]["en"], ex["original"], text,
             ",".join(applied), "AI бейімдеу студиясында бейімделген", ex["objective"]["en"],
             _ts(days), _ts(days))).lastrowid
        conn.execute("INSERT INTO material_versions(material_id,content,note,created_at) VALUES(?,?,?,?)",
                     (mid, text, "Бейімделген нұсқа", _ts(days)))
        return mid

    m1 = material("inf-algorithms", ["simplified", "steps", "visual", "examples"], 20)
    m2 = material("math-fractions", ["simplified", "visual", "focus"], 15)

    # Quiz from the bank
    qz = QUIZZES_BY_KEY["inf-algorithms"]
    quiz_id = conn.execute("INSERT INTO quizzes(teacher_id,title,subject,grade,topic,difficulty,source,demo_key,is_demo,created_at) VALUES(?,?,?,?,?,?, 'demo',?,1,?)",
                           (teacher, qz["title"], qz["subject"], qz["grade"], qz["topic"], qz["difficulty"], qz["key"], _ts(18))).lastrowid
    for i, q in enumerate(qz["questions"]):
        conn.execute("INSERT INTO quiz_questions(quiz_id,position,qtype,question,options,answer,explanation) VALUES(?,?,?,?,?,?,?)",
                     (quiz_id, i, q["type"], q["q"], json.dumps(q["options"], ensure_ascii=False), q["answer"], q["explanation"]))
    questions = conn.execute("SELECT * FROM quiz_questions WHERE quiz_id=? ORDER BY position", (quiz_id,)).fetchall()

    today = datetime.now().date()

    def assignment(title, kind, cls, days_ago, due_in, material_id=None, quiz=None, instructions=""):
        return conn.execute(
            """INSERT INTO assignments(material_id,teacher_id,class_name,criteria,status,created_at,title,instructions,kind,
               class_id,quiz_id,due_date,max_score,is_demo) VALUES(?,?,?,?, 'assigned',?,?,?,?,?,?,?,100,1)""",
            (material_id, teacher, "", "Clear explanation; correct example; own words.", _ts(days_ago), title,
             instructions, kind, cls, quiz, (today + timedelta(days=due_in)).isoformat())).lastrowid

    a1 = assignment("Read: What is an algorithm?", "material", c1, 19, -5, m1,
                    instructions="Read the adapted material and write your own algorithm for making tea (5+ steps).")
    a2 = assignment("Quiz: Algorithms", "quiz", c1, 17, -2, quiz=quiz_id, instructions="Complete the quiz. You will see explanations after you finish.")
    a3 = assignment("Homework: algorithm at home", "homework", c1, 3, 4,
                    instructions="Write an algorithm for a task at home and test it with a family member.")
    a4 = assignment("Read: Fractions", "material", c2, 14, 6, m2,
                    instructions="Read the material. Draw 3/4 and 2/8 and explain the parts.")

    answers = [
        "1. Boil water. 2. Put tea in the cup. 3. Pour water. 4. Wait 3 minutes. 5. Add sugar if you like.",
        "First boil the water, then add tea, pour, wait and drink.",
        "Take a cup, put a tea bag, pour hot water, wait, remove the bag.",
        "Boil water → tea bag → pour → wait 3 min → remove bag → done.",
        "I boil water and make tea.",
        "1) Fill the kettle 2) Boil 3) Put tea 4) Pour 5) Wait 6) Enjoy",
    ]
    scores = [92, 78, 85, 88, 55, 95]
    for i, s in enumerate(students):
        created = _ts(12 - i)
        reviewed = i < 4
        conn.execute("""INSERT INTO submissions(assignment_id,student_id,answer,ai_feedback,teacher_score,status,
                        teacher_feedback,created_at,updated_at,reviewed_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                     (a1, s, answers[i], "", scores[i] if reviewed else None, "reviewed" if reviewed else "pending",
                      "Good structure. Add one more precise step." if reviewed else "", created, created,
                      _ts(10 - i) if reviewed else None))

    # Quiz attempts spread over days (for streaks and charts)
    for i, s in enumerate(students[:5]):
        correct = [5, 7, 6, 8, 4][i]
        total = len(questions)
        pct = round(correct * 100 / total, 1)
        given = {str(q["id"]): (q["answer"] if j < correct else "") for j, q in enumerate(questions)}
        created = _ts(i + 1 if i else 0, 9 + i)
        conn.execute("INSERT INTO quiz_attempts(quiz_id,assignment_id,student_id,score,total,percent,answers,created_at) VALUES(?,?,?,?,?,?,?,?)",
                     (quiz_id, a2, s, correct, total, pct, json.dumps(given), created))
        conn.execute("""INSERT INTO submissions(assignment_id,student_id,answer,teacher_score,status,teacher_feedback,created_at,updated_at)
                        VALUES(?,?,?,?, 'auto', '', ?, ?)""", (a2, s, f"Quiz: {correct}/{total}", pct, created, created))
    # Dana: a 3-day streak and a fractions submission
    conn.execute("""INSERT INTO submissions(assignment_id,student_id,answer,status,created_at,updated_at)
                    VALUES(?,?,?, 'pending', ?, ?)""", (a4, students[0],
                 "3/4: the bar has 4 equal parts, I coloured 3. 2/8: 8 parts, 2 coloured.", _ts(1, 16), _ts(1, 16)))
    conn.execute("""INSERT INTO submissions(assignment_id,student_id,answer,status,created_at,updated_at)
                    VALUES(?,?,?, 'pending', ?, ?)""", (a3, students[1],
                 "Algorithm for feeding the cat: 1. Take the bowl. 2. Wash it. 3. Add food. 4. Add water in another bowl.", _ts(2, 18), _ts(2, 18)))

    for d in range(14):
        for _ in range(random.randint(1, 5)):
            who = random.choice([teacher] + students)
            act = random.choice(["login", "login", "view_assignment", "ayla_message", "submission"])
            conn.execute("INSERT INTO activity_log(user_id,action,detail,created_at) VALUES(?,?,?,?)", (who, act, "", _ts(d, random.randint(8, 19))))
    conn.execute("INSERT INTO activity_log(user_id,action,detail,created_at) VALUES(?,?,?,?)", (teacher, "create_class", "7A Информатика", _ts(28)))
    conn.execute("INSERT INTO activity_log(user_id,action,detail,created_at) VALUES(?,?,?,?)", (teacher, "adapt_material", "Algorithms", _ts(20)))
    conn.execute("INSERT INTO activity_log(user_id,action,detail,created_at) VALUES(?,?,?,?)", (teacher, "create_quiz", "Algorithms", _ts(18)))
    conn.commit()
    return True


def remove_demo_data(conn):
    demo_users = [r[0] for r in conn.execute("SELECT id FROM users WHERE is_demo=1")]
    if not demo_users:
        return 0
    marks = ",".join("?" * len(demo_users))
    conn.execute(f"DELETE FROM quiz_attempts WHERE student_id IN ({marks})", demo_users)
    conn.execute(f"DELETE FROM submissions WHERE student_id IN ({marks})", demo_users)
    conn.execute(f"DELETE FROM class_members WHERE student_id IN ({marks})", demo_users)
    conn.execute("DELETE FROM assignments WHERE is_demo=1")
    conn.execute("DELETE FROM quiz_questions WHERE quiz_id IN (SELECT id FROM quizzes WHERE is_demo=1)")
    conn.execute("DELETE FROM quizzes WHERE is_demo=1")
    conn.execute("DELETE FROM material_versions WHERE material_id IN (SELECT id FROM materials WHERE is_demo=1)")
    conn.execute("DELETE FROM materials WHERE is_demo=1")
    conn.execute("DELETE FROM class_members WHERE class_id IN (SELECT id FROM classes WHERE is_demo=1)")
    conn.execute("DELETE FROM classes WHERE is_demo=1")
    conn.execute(f"DELETE FROM ayla_messages WHERE conversation_id IN (SELECT id FROM ayla_conversations WHERE user_id IN ({marks}))", demo_users)
    conn.execute(f"DELETE FROM ayla_conversations WHERE user_id IN ({marks})", demo_users)
    conn.execute(f"DELETE FROM lesson_plans WHERE teacher_id IN ({marks})", demo_users)
    conn.execute(f"DELETE FROM activity_log WHERE user_id IN ({marks})", demo_users)
    conn.execute(f"DELETE FROM users WHERE id IN ({marks})", demo_users)
    conn.commit()
    return len(demo_users)
