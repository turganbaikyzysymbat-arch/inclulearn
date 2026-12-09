import difflib
import os
import secrets

from flask import (Blueprint, render_template, request, redirect, url_for, flash, abort, send_file, current_app,
                   Response, session)
from markupsafe import Markup, escape
from werkzeug.utils import secure_filename

from core.db import query, execute, get_db, log_activity
from core.helpers import uid, material_access, export_pdf
from core.i18n import t
from core.security import login_required, role_required, allowed_file, validate_file_signature
from services.extraction_service import extract_text, ExtractionError

bp = Blueprint("materials", __name__)

SUBJECT_KEYS = ["math", "informatics", "biology", "history", "geography", "physics", "chemistry", "english",
                "science", "kazakh", "russian", "literature", "other"]


def material_or_404(mid, edit=False):
    m = query("SELECT * FROM materials WHERE id=?", (mid,), one=True)
    if not m:
        abort(404)
    if edit:
        if session.get("role") != "admin" and m["teacher_id"] != uid():
            abort(403)
    elif not material_access(m):
        abort(403)
    return m


def save_upload(fileobj):
    """Validate and store an uploaded file. Returns (path, ext, original_name) or raises ValueError(msg)."""
    if not fileobj or not fileobj.filename:
        raise ValueError(t("err_no_file"))
    name = fileobj.filename
    if not allowed_file(name, current_app.config["ALLOWED_EXTENSIONS"]):
        raise ValueError(t("err_file_type"))
    ext = name.rsplit(".", 1)[1].lower()
    safe = secure_filename(name) or f"file.{ext}"
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], secrets.token_hex(8) + "_" + safe)
    fileobj.save(path)
    if not validate_file_signature(path, ext):
        os.remove(path)
        raise ValueError(t("err_file_signature"))
    return path, ext, name


@bp.route("/materials")
@role_required("teacher", "admin")
def index():
    kind = request.args.get("kind", "all")
    sql = "SELECT * FROM materials WHERE teacher_id=?"
    args = [uid()]
    if kind in ("upload", "adapted"):
        sql += " AND kind=?"
        args.append(kind)
    q = request.args.get("q", "").strip()
    if q:
        sql += " AND (title LIKE ? OR topic LIKE ? OR subject LIKE ?)"
        args += [f"%{q}%"] * 3
    rows = query(sql + " ORDER BY id DESC", args)
    return render_template("teacher/materials.html", materials=rows, kind=kind, q=q, subjects=SUBJECT_KEYS)


@bp.route("/materials/upload", methods=["GET", "POST"])
@role_required("teacher")
def upload():
    if request.method == "POST":
        title = request.form.get("title", "").strip()[:120]
        if not title:
            flash(t("err_title"), "error")
            return redirect(url_for("materials.upload"))
        try:
            path, ext, original_name = save_upload(request.files.get("file"))
        except ValueError as e:
            flash(str(e), "error")
            return redirect(url_for("materials.upload"))
        text, extracted = "", False
        try:
            text, info = extract_text(path, ext)
            extracted = True
        except ExtractionError as e:
            flash(t("err_extract_" + str(e)), "error")
        mid = execute("""INSERT INTO materials(teacher_id,title,description,subject,grade,topic,original,adapted,support,kind,
                         file_name,file_path,file_type,mode,source,updated_at) VALUES(?,?,?,?,?,?,?,?,?, 'upload',?,?,?, 'local', 'upload', CURRENT_TIMESTAMP)""",
                      (uid(), title, request.form.get("description", "")[:500], request.form.get("subject", ""),
                       request.form.get("grade") or None, request.form.get("topic", "")[:120], text, "", "",
                       original_name, os.path.basename(path), ext))
        log_activity(uid(), "upload_material", title)
        if extracted:
            flash(t("ok_uploaded_extracted", n=len(text.split())), "success")
        else:
            flash(t("ok_uploaded_no_text"), "warning")
        return redirect(url_for("materials.detail", mid=mid))
    return render_template("teacher/material_upload.html", subjects=SUBJECT_KEYS)


@bp.route("/materials/<int:mid>")
@login_required
def detail(mid):
    m = material_or_404(mid)
    versions = query("SELECT * FROM material_versions WHERE material_id=? ORDER BY id DESC", (mid,))
    classes = query("SELECT * FROM classes WHERE teacher_id=? ORDER BY name", (uid(),)) if session.get("role") == "teacher" else []
    if session.get("role") == "student":
        return render_template("student/material.html", m=m)
    return render_template("teacher/material_detail.html", m=m, versions=versions, classes=classes, subjects=SUBJECT_KEYS)


@bp.route("/materials/<int:mid>/edit", methods=["POST"])
@role_required("teacher", "admin")
def edit(mid):
    m = material_or_404(mid, edit=True)
    title = request.form.get("title", "").strip()[:120] or m["title"]
    adapted = request.form.get("adapted")
    original = request.form.get("original")
    conn = get_db()
    conn.execute("""UPDATE materials SET title=?, description=?, subject=?, grade=?, topic=?, updated_at=CURRENT_TIMESTAMP
                    WHERE id=?""", (title, request.form.get("description", "")[:500], request.form.get("subject", m["subject"]),
                                    request.form.get("grade") or None, request.form.get("topic", "")[:120], mid))
    if adapted is not None and adapted.strip() and adapted.strip() != (m["adapted"] or "").strip():
        conn.execute("UPDATE materials SET adapted=? WHERE id=?", (adapted.strip(), mid))
        conn.execute("INSERT INTO material_versions(material_id,content,note) VALUES(?,?,?)", (mid, adapted.strip(), t("version_edited")))
    if original is not None and original.strip() != (m["original"] or "").strip():
        conn.execute("UPDATE materials SET original=? WHERE id=?", (original.strip(), mid))
    conn.commit()
    flash(t("ok_saved"), "success")
    return redirect(url_for("materials.detail", mid=mid))


@bp.route("/materials/<int:mid>/delete", methods=["POST"])
@role_required("teacher", "admin")
def delete(mid):
    m = material_or_404(mid, edit=True)
    conn = get_db()
    conn.execute("DELETE FROM submissions WHERE assignment_id IN (SELECT id FROM assignments WHERE material_id=?)", (mid,))
    conn.execute("DELETE FROM assignments WHERE material_id=?", (mid,))
    conn.execute("DELETE FROM material_versions WHERE material_id=?", (mid,))
    conn.execute("DELETE FROM materials WHERE id=?", (mid,))
    conn.commit()
    if m["file_path"]:
        p = os.path.join(current_app.config["UPLOAD_FOLDER"], os.path.basename(m["file_path"]))
        if os.path.exists(p):
            os.remove(p)
    flash(t("ok_deleted"), "success")
    return redirect(url_for("materials.index"))


@bp.route("/materials/<int:mid>/file")
@login_required
def file(mid):
    m = material_or_404(mid)
    if not m["file_path"]:
        abort(404)
    p = os.path.join(current_app.config["UPLOAD_FOLDER"], os.path.basename(m["file_path"]))
    if not os.path.exists(p):
        abort(404)
    inline = request.args.get("inline") == "1" and (m["file_type"] or "") == "pdf"
    return send_file(p, as_attachment=not inline, download_name=m["file_name"] or os.path.basename(p),
                     mimetype="application/pdf" if inline else None)


def _content(m):
    return m["adapted"] if m["adapted"] else (m["original"] or "")


@bp.route("/materials/<int:mid>/download.txt")
@login_required
def download_txt(mid):
    m = material_or_404(mid)
    name = secure_filename(m["title"] or "material") or "material"
    return Response(_content(m), mimetype="text/plain; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}.txt"'})


@bp.route("/materials/<int:mid>/download.pdf")
@login_required
def download_pdf(mid):
    m = material_or_404(mid)
    sub = f"{m['subject'] or ''} · {m['grade'] or ''} · IncluLearn AI"
    pdf = export_pdf(m["title"] or "Material", _content(m), sub)
    name = secure_filename(m["title"] or "material") or "material"
    return Response(pdf, mimetype="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}.pdf"'})


def diff_html(a, b):
    """Word-level diff rendered as HTML (deletions <del>, insertions <ins>)."""
    aw, bw = a.split(), b.split()
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, aw, bw, autojunk=False).get_opcodes():
        if op == "equal":
            out.append(escape(" ".join(aw[i1:i2])))
        if op in ("delete", "replace"):
            out.append(Markup("<del>") + escape(" ".join(aw[i1:i2])) + Markup("</del>"))
        if op in ("insert", "replace"):
            out.append(Markup("<ins>") + escape(" ".join(bw[j1:j2])) + Markup("</ins>"))
    return Markup(" ").join(out)


@bp.route("/materials/<int:mid>/compare")
@role_required("teacher", "admin")
def compare(mid):
    m = material_or_404(mid, edit=True)
    versions = query("SELECT * FROM material_versions WHERE material_id=? ORDER BY id", (mid,))
    left_id = request.args.get("a", "original")
    right_id = request.args.get("b", str(versions[-1]["id"]) if versions else "current")

    def pick(key):
        if key == "original":
            return t("original_material"), m["original"] or ""
        if key == "current":
            return t("current_version"), m["adapted"] or ""
        for v in versions:
            if str(v["id"]) == key:
                return f"{t('version')} #{v['id']} · {v['created_at'][:16]}", v["content"]
        return t("original_material"), m["original"] or ""

    lt, la = pick(left_id)
    rt, rb = pick(right_id)
    return render_template("teacher/material_compare.html", m=m, versions=versions, left=(left_id, lt, la),
                           right=(right_id, rt, rb), diff=diff_html(la, rb))
