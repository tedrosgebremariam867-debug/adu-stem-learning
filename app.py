import os, sqlite3, uuid, sys
from datetime import datetime
from functools import wraps
from flask import Flask, g, render_template, request, redirect, url_for, session, flash, send_from_directory, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE = os.path.dirname(os.path.abspath(__file__))
if getattr(sys, "frozen", False):
    DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "ADU_EDU_ET")
else:
    DATA_DIR = BASE
os.makedirs(DATA_DIR, exist_ok=True)
DB = os.path.join(DATA_DIR, "adu_edu.db")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__, template_folder=os.path.join(BASE, "templates"), static_folder=os.path.join(BASE, "static"))
app.secret_key = os.environ.get("ADU_SECRET_KEY", "change-this-before-deployment")
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024
ALLOWED = {"pdf", "doc", "docx", "ppt", "pptx", "mp4", "webm", "mov", "jpg", "jpeg", "png"}

GRADES = ["Grade 9", "Grade 10", "Grade 11", "Grade 12"]
SUBJECTS = ["Mathematics", "Physics", "Chemistry", "Biology", "English", "ICT", "Amharic", "History", "Geography", "Civics", "Economics"]

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(exc):
    conn = g.pop("db", None)
    if conn:
        conn.close()

def init_db():
    conn = sqlite3.connect(DB)
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
      password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'student',
      created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS materials(
      id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT,
      grade TEXT NOT NULL, subject TEXT NOT NULL, unit TEXT,
      kind TEXT NOT NULL, filename TEXT NOT NULL, original_name TEXT NOT NULL,
      uploaded_by INTEGER NOT NULL, created_at TEXT NOT NULL,
      FOREIGN KEY(uploaded_by) REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS quizzes(
      id INTEGER PRIMARY KEY, title TEXT NOT NULL, grade TEXT NOT NULL,
      subject TEXT NOT NULL, description TEXT, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS questions(
      id INTEGER PRIMARY KEY, quiz_id INTEGER NOT NULL, question TEXT NOT NULL,
      a TEXT NOT NULL, b TEXT NOT NULL, c TEXT NOT NULL, d TEXT NOT NULL,
      answer TEXT NOT NULL, explanation TEXT,
      FOREIGN KEY(quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS attempts(
      id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, quiz_id INTEGER NOT NULL,
      score INTEGER NOT NULL, total INTEGER NOT NULL, created_at TEXT NOT NULL,
      FOREIGN KEY(user_id) REFERENCES users(id), FOREIGN KEY(quiz_id) REFERENCES quizzes(id)
    );
    """)
    # A development starter admin; change password after first login.
    row = conn.execute("SELECT id FROM users WHERE email=?", ("admin@adu.edu.et",)).fetchone()
    if not row:
        conn.execute("INSERT INTO users(name,email,password,role,created_at) VALUES(?,?,?,?,?)",
          ("ADU Administrator", "admin@adu.edu.et", generate_password_hash("ChangeMe123!"), "admin", datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()

@app.before_request
def load_user():
    g.user = None
    if session.get("user_id"):
        g.user = db().execute("SELECT id,name,email,role FROM users WHERE id=?", (session["user_id"],)).fetchone()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not g.user:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def roles(*allowed):
    def deco(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if g.user["role"] not in allowed:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return deco

@app.context_processor
def inject_globals():
    return {"grades": GRADES, "subjects": SUBJECTS}

@app.route("/")
def index():
    counts = {}
    with app.app_context():
        counts["materials"] = db().execute("SELECT COUNT(*) n FROM materials").fetchone()["n"]
        counts["videos"] = db().execute("SELECT COUNT(*) n FROM materials WHERE kind='video'").fetchone()["n"]
        counts["notes"] = db().execute("SELECT COUNT(*) n FROM materials WHERE kind='note'").fetchone()["n"]
    recent = db().execute("SELECT m.*,u.name uploader FROM materials m JOIN users u ON u.id=m.uploaded_by ORDER BY m.id DESC LIMIT 6").fetchall()
    return render_template("index.html", counts=counts, recent=recent)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name, email, password = request.form.get("name","").strip(), request.form.get("email","").strip().lower(), request.form.get("password","")
        if not name or not email or len(password) < 8:
            flash("Enter your name and email, and use a password with at least 8 characters.", "danger")
        else:
            try:
                cur = db().execute("INSERT INTO users(name,email,password,role,created_at) VALUES(?,?,?,?,?)",
                    (name,email,generate_password_hash(password),"student",datetime.utcnow().isoformat()))
                db().commit()
                session["user_id"] = cur.lastrowid
                flash("Your student account is ready.", "success")
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                flash("That email address is already registered.", "danger")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        user = db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], request.form.get("password","")):
            session.clear()
            session["user_id"] = user["id"]
            flash("Welcome back.", "success")
            return redirect(url_for("index"))
        flash("Email or password is incorrect.", "danger")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))

@app.route("/library")
def library():
    grade = request.args.get("grade","")
    subject = request.args.get("subject","")
    kind = request.args.get("kind","")
    q = request.args.get("q","").strip()
    sql = "SELECT m.*,u.name uploader FROM materials m JOIN users u ON u.id=m.uploaded_by WHERE 1=1"
    params = []
    for field, value in [("grade",grade),("subject",subject),("kind",kind)]:
        if value:
            sql += f" AND m.{field}=?"; params.append(value)
    if q:
        sql += " AND (m.title LIKE ? OR m.description LIKE ? OR m.unit LIKE ?)"
        params += [f"%{q}%"]*3
    sql += " ORDER BY m.created_at DESC"
    items = db().execute(sql, params).fetchall()
    return render_template("library.html", items=items, selected={"grade":grade,"subject":subject,"kind":kind,"q":q})

@app.route("/upload", methods=["GET","POST"])
@roles("admin","teacher")
def upload():
    if request.method == "POST":
        f = request.files.get("file")
        title = request.form.get("title","").strip()
        grade, subject = request.form.get("grade",""), request.form.get("subject","")
        kind = request.form.get("kind","note")
        if not f or not f.filename or not title or grade not in GRADES or subject not in SUBJECTS or kind not in ("note","book","video"):
            flash("Complete all required fields and choose a supported file.", "danger")
            return redirect(url_for("upload"))
        ext = f.filename.rsplit(".",1)[-1].lower() if "." in f.filename else ""
        if ext not in ALLOWED:
            flash("Unsupported file type.", "danger")
            return redirect(url_for("upload"))
        if kind == "video" and ext not in {"mp4","webm","mov"}:
            flash("Video lessons must be MP4, WebM or MOV files.", "danger")
            return redirect(url_for("upload"))
        if kind != "video" and ext in {"mp4","webm","mov"}:
            flash("Choose Video Lesson for a video file.", "danger")
            return redirect(url_for("upload"))
        original = secure_filename(f.filename)
        stored = uuid.uuid4().hex + "." + ext
        f.save(os.path.join(UPLOAD_DIR, stored))
        db().execute("""INSERT INTO materials(title,description,grade,subject,unit,kind,filename,original_name,uploaded_by,created_at)
          VALUES(?,?,?,?,?,?,?,?,?,?)""",
          (title,request.form.get("description","").strip(),grade,subject,request.form.get("unit","").strip(),kind,stored,original,g.user["id"],datetime.utcnow().isoformat()))
        db().commit()
        flash("Learning material uploaded successfully.", "success")
        return redirect(url_for("library"))
    return render_template("upload.html")

@app.route("/material/<int:material_id>")
def material(material_id):
    item = db().execute("SELECT m.*,u.name uploader FROM materials m JOIN users u ON u.id=m.uploaded_by WHERE m.id=?", (material_id,)).fetchone()
    if not item: abort(404)
    return render_template("material.html", item=item)

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    # Files are public learning resources; only known database filenames are served.
    row = db().execute("SELECT id FROM materials WHERE filename=?", (filename,)).fetchone()
    if not row: abort(404)
    return send_from_directory(UPLOAD_DIR, filename, as_attachment=False)

@app.route("/admin/users", methods=["GET","POST"])
@roles("admin")
def manage_users():
    if request.method == "POST":
        uid = request.form.get("user_id")
        role = request.form.get("role")
        if role in ("student","teacher","admin") and uid:
            db().execute("UPDATE users SET role=? WHERE id=?", (role,uid)); db().commit()
            flash("User role updated.", "success")
    users = db().execute("SELECT id,name,email,role,created_at FROM users ORDER BY id DESC").fetchall()
    return render_template("users.html", users=users)

@app.route("/admin/material/<int:material_id>/delete", methods=["POST"])
@roles("admin","teacher")
def delete_material(material_id):
    item = db().execute("SELECT * FROM materials WHERE id=?", (material_id,)).fetchone()
    if not item: abort(404)
    if g.user["role"] != "admin" and item["uploaded_by"] != g.user["id"]:
        abort(403)
    db().execute("DELETE FROM materials WHERE id=?", (material_id,)); db().commit()
    try: os.remove(os.path.join(UPLOAD_DIR,item["filename"]))
    except OSError: pass
    flash("Material deleted.", "success")
    return redirect(url_for("library"))

@app.route("/health")
def health():
    return {"status":"ok","service":"ADU.EDU.ET"}

@app.errorhandler(403)
def forbidden(e):
    return render_template("message.html", title="Access denied", message="Your account does not have permission to open this page."), 403

@app.errorhandler(404)
def missing(e):
    return render_template("message.html", title="Not found", message="The requested page or learning resource could not be found."), 404

if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
