import os

from flask import Blueprint, render_template, request, jsonify, url_for, current_app, Response, session
from werkzeug.utils import secure_filename

from core.db import query, execute, get_db, log_activity
from core.helpers import uid, export_pdf
from core.i18n import t, tr
from core.security import role_required, rate_limited
from demo_data.adaptation_examples import EXAMPLES, EXAMPLES_BY_ID
from services import adaptation_service as ad
from services.ai_service import get_ai, LiveAIError
from services.extraction_service import extract_text, ExtractionError
from blueprints.materials import save_upload, SUBJECT_KEYS

bp = Blueprint("studio", __name__)
MAX_TEXT = 20000


def example_payload(ex):
    return {
        "id": ex["id"], "icon": ex["icon"], "subject": tr(ex["subject"]), "subject_key": ex["subject_key"],
        "grade": ex["grade"], "topic": tr(ex["topic"]), "lang": ex.get("lang", "en"), "objective": tr(ex["objective"]),
        "original": ex["original"], "recommended": ex["recommended"], "explanation": tr(ex["explanation"]),
    }


@bp.route("/studio")
@role_required("teacher", "admin")
def index():
    me = uid()
    classes = query("SELECT * FROM classes WHERE teacher_id=? ORDER BY name", (me,))
    members = query("""SELECT m.class_id, u.id, u.name FROM class_members m JOIN users u ON u.id=m.student_id
                       JOIN classes c ON c.id=m.class_id WHERE c.teacher_id=? ORDER BY u.name""", (me,))
    uploads = query("""SELECT id, title, subject, grade, topic, file_type, length(original) AS n FROM materials
                       WHERE teacher_id=? AND kind='upload' AND original<>'' ORDER BY id DESC""", (me,))
    preload = None
    mid = request.args.get("material", type=int)
    if mid:
        m = query("SELECT * FROM materials WHERE id=? AND teacher_id=?", (mid, me), one=True)
        if m:
            preload = {"material_id": m["id"], "kind": m["kind"], "title": m["title"], "subject": m["subject"] or "",
                       "grade": m["grade"] or "", "topic": m["topic"] or "", "objective": m["objective"] or "",
                       "text": m["original"] or ""}
    ex_id = request.args.get("example")
    return render_template("teacher/studio.html", examples=[example_payload(e) for e in EXAMPLES],
                           options=ad.SUPPORT_OPTIONS, classes=classes,
                           members=[dict(r) for r in members], uploads=uploads, preload=preload,
                           preload_example=ex_id if ex_id in EXAMPLES_BY_ID else None, subjects=SUBJECT_KEYS)


@bp.route("/api/examples/<ex_id>")
@role_required("teacher", "admin")
def api_example(ex_id):
    ex = EXAMPLES_BY_ID.get(ex_id)
    if not ex:
        return jsonify(ok=False, error=t("err404_m")), 404
    return jsonify(ok=True, example=example_payload(ex))


@bp.route("/api/materials/<int:mid>/text")
@role_required("teacher", "admin")
def api_material_text(mid):
    m = query("SELECT * FROM materials WHERE id=? AND teacher_id=?", (mid, uid()), one=True)
    if not m:
        return jsonify(ok=False, error=t("err404_m")), 404
    return jsonify(ok=True, material={"id": m["id"], "title": m["title"], "subject": m["subject"] or "",
                                      "grade": m["grade"] or "", "topic": m["topic"] or "", "text": m["original"] or ""})


@bp.route("/api/extract", methods=["POST"])
@role_required("teacher", "admin")
def api_extract():
    """Extract text locally. In DEMO MODE nothing is sent to external services."""
    try:
        path, ext, name = save_upload(request.files.get("file"))
    except ValueError as e:
        return jsonify(ok=False, error=str(e)), 400
    try:
        text, info = extract_text(path, ext)
    except ExtractionError as e:
        os.remove(path)
        return jsonify(ok=False, error=t("err_extract_" + str(e))), 422
    keep = request.form.get("keep") == "1"
    material_id = None
    if keep:
        title = os.path.splitext(name)[0][:120]
        material_id = execute("""INSERT INTO materials(teacher_id,title,original,adapted,support,kind,file_name,file_path,
                                 file_type,mode,source,updated_at) VALUES(?,?,?, '', '', 'upload',?,?,?, 'local','upload',CURRENT_TIMESTAMP)""",
                              (uid(), title, text, name, os.path.basename(path), ext))
        log_activity(uid(), "upload_material", title)
    else:
        os.remove(path)
    return jsonify(ok=True, text=text, info=info, name=name, material_id=material_id)


@bp.route("/api/adapt", methods=["POST"])
@role_required("teacher", "admin")
def api_adapt():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    supports = [s for s in data.get("supports", []) if s in ad.OPTION_KEYS]
    if not text:
        return jsonify(ok=False, error=t("err_adapt_text")), 400
    if len(text) > MAX_TEXT:
        return jsonify(ok=False, error=t("err_adapt_long", n=MAX_TEXT)), 400
    if not supports:
        return jsonify(ok=False, error=t("err_adapt_support")), 400
    if rate_limited(f"ai:{uid()}", current_app.config["AI_RATE_LIMIT_PER_MIN"]):
        return jsonify(ok=False, error=t("err_rate")), 429
    meta = {k: str(data.get(k) or "")[:200] for k in ("title", "subject", "grade", "topic", "objective")}
    try:
        result = get_ai(force_demo=bool(data.get("force_demo"))).adapt(text, supports, meta, example_id=data.get("example_id"))
    except LiveAIError as e:
        return jsonify(ok=False, error=str(e), live_error=True), 502
    log_activity(uid(), "adapt_material", meta.get("topic") or meta.get("title"))
    return jsonify(result)


@bp.route("/api/studio/save", methods=["POST"])
@role_required("teacher", "admin")
def api_save():
    d = request.get_json(silent=True) or {}
    adapted = (d.get("adapted") or "").strip()
    if not adapted:
        return jsonify(ok=False, error=t("err_nothing_to_save")), 400
    title = (d.get("title") or d.get("topic") or t("adapted_material")).strip()[:120]
    supports = ",".join(s for s in d.get("supports", []) if s in ad.OPTION_KEYS)
    grade = d.get("grade") or None
    conn = get_db()
    mid = d.get("material_id")
    m = query("SELECT * FROM materials WHERE id=? AND teacher_id=? AND kind='adapted'", (mid, uid()), one=True) if mid else None
    if m:
        conn.execute("""UPDATE materials SET title=?, subject=?, grade=?, topic=?, objective=?, original=?, adapted=?, support=?,
                        mode=?, source=?, updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                     (title, d.get("subject", ""), grade, d.get("topic", ""), d.get("objective", ""), d.get("original", ""),
                      adapted, supports, d.get("mode", "demo"), d.get("method", ""), m["id"]))
        mid = m["id"]
    else:
        mid = conn.execute("""INSERT INTO materials(teacher_id,title,subject,grade,topic,objective,original,adapted,support,
                              kind,mode,source,description,updated_at) VALUES(?,?,?,?,?,?,?,?,?, 'adapted',?,?,?,CURRENT_TIMESTAMP)""",
                           (uid(), title, d.get("subject", ""), grade, d.get("topic", ""), d.get("objective", ""),
                            d.get("original", ""), adapted, supports, d.get("mode", "demo"), d.get("method", ""),
                            t("desc_from_studio"))).lastrowid
    conn.execute("INSERT INTO material_versions(material_id,content,note) VALUES(?,?,?)",
                 (mid, adapted, t("version_" + (d.get("method") or "edited")) if d.get("method") else t("version_edited")))
    conn.commit()
    log_activity(uid(), "save_material", title)
    return jsonify(ok=True, material_id=mid, url=url_for("materials.detail", mid=mid), message=t("ok_material_saved"))


@bp.route("/api/studio/assign", methods=["POST"])
@role_required("teacher", "admin")
def api_assign():
    d = request.get_json(silent=True) or {}
    mid, cid = d.get("material_id"), d.get("class_id")
    m = query("SELECT * FROM materials WHERE id=? AND teacher_id=?", (mid, uid()), one=True)
    c = query("SELECT * FROM classes WHERE id=? AND teacher_id=?", (cid, uid()), one=True)
    if not m:
        return jsonify(ok=False, error=t("err_save_first")), 400
    if not c:
        return jsonify(ok=False, error=t("err_choose_class")), 400
    sid = d.get("student_id") or None
    if sid and not query("SELECT 1 FROM class_members WHERE class_id=? AND student_id=?", (cid, sid), one=True):
        return jsonify(ok=False, error=t("err_student_not_in_class")), 400
    title = (d.get("title") or m["title"])[:120]
    due = (d.get("due_date") or "")[:10] or None
    aid = execute("""INSERT INTO assignments(material_id,teacher_id,class_name,criteria,title,instructions,kind,class_id,
                     student_id,due_date,max_score) VALUES(?,?,?,?,?,?, 'material',?,?,?,100)""",
                  (m["id"], uid(), c["name"], d.get("criteria", "")[:500], title, d.get("instructions", "")[:1000],
                   c["id"], sid, due))
    log_activity(uid(), "assign", title)
    return jsonify(ok=True, assignment_id=aid, url=url_for("assignments.detail", aid=aid), message=t("ok_assigned"))


@bp.route("/export/pdf", methods=["POST"])
@role_required("teacher", "admin")
def export_text_pdf():
    title = request.form.get("title", "IncluLearn AI")[:120]
    text = request.form.get("text", "")[:60000]
    pdf = export_pdf(title, text, request.form.get("subtitle", "IncluLearn AI"))
    name = secure_filename(title) or "material"
    return Response(pdf, mimetype="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}.pdf"'})
