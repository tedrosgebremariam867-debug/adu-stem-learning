import os, sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, 'adu_stem.db')
UPLOADS = os.path.join(BASE, 'uploads')
os.makedirs(UPLOADS, exist_ok=True)
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-secret-before-publishing')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024
ALLOWED = {'pdf','mp4','webm','png','jpg','jpeg','docx','pptx'}

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    with db() as c:
        c.execute('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'student')''')
        c.execute('''CREATE TABLE IF NOT EXISTS resources(id INTEGER PRIMARY KEY, title TEXT NOT NULL, grade TEXT NOT NULL, subject TEXT NOT NULL, unit TEXT, kind TEXT NOT NULL, filename TEXT NOT NULL, uploaded_by INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
        if not c.execute('SELECT id FROM users WHERE email=?',('admin@adu.edu.et',)).fetchone():
            c.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',('ADU Administrator','admin@adu.edu.et',generate_password_hash('ChangeMe123!'),'admin'))

def login_required(fn):
    @wraps(fn)
    def inner(*a,**kw):
        if not session.get('uid'): return redirect(url_for('login'))
        return fn(*a,**kw)
    return inner

def allowed(name): return '.' in name and name.rsplit('.',1)[1].lower() in ALLOWED

@app.route('/')
def home():
    with db() as c:
        total=c.execute('SELECT COUNT(*) n FROM resources').fetchone()['n']
        recent=c.execute('SELECT * FROM resources ORDER BY id DESC LIMIT 6').fetchall()
    return render_template('home.html', total=total, recent=recent)

@app.route('/library')
def library():
    q=request.args.get('q','').strip(); grade=request.args.get('grade',''); subject=request.args.get('subject','')
    sql='SELECT * FROM resources WHERE 1=1'; args=[]
    if q: sql+=' AND (title LIKE ? OR subject LIKE ?)'; args += [f'%{q}%',f'%{q}%']
    if grade: sql+=' AND grade=?'; args.append(grade)
    if subject: sql+=' AND subject=?'; args.append(subject)
    sql+=' ORDER BY id DESC'
    with db() as c: items=c.execute(sql,args).fetchall()
    return render_template('library.html', items=items, q=q, grade=grade, subject=subject)

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        name=request.form['name'].strip(); email=request.form['email'].strip().lower(); pw=request.form['password']
        if len(pw)<8: flash('Password must be at least 8 characters.'); return redirect(url_for('register'))
        try:
            with db() as c: c.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',(name,email,generate_password_hash(pw),'student'))
            flash('Account created. Please sign in.'); return redirect(url_for('login'))
        except sqlite3.IntegrityError: flash('That email is already registered.')
    return render_template('auth.html', mode='register')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        with db() as c: u=c.execute('SELECT * FROM users WHERE email=?',(request.form['email'].strip().lower(),)).fetchone()
        if u and check_password_hash(u['password'],request.form['password']):
            session.update(uid=u['id'],name=u['name'],role=u['role']); return redirect(url_for('dashboard'))
        flash('Email or password is incorrect.')
    return render_template('auth.html', mode='login')

@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def dashboard():
    with db() as c:
        items=c.execute('SELECT * FROM resources ORDER BY id DESC').fetchall()
    return render_template('dashboard.html', items=items)

@app.route('/upload', methods=['GET','POST'])
@login_required
def upload():
    if session.get('role') not in ('admin','teacher'): abort(403)
    if request.method=='POST':
        f=request.files.get('file'); title=request.form['title'].strip()
        if not f or not f.filename or not allowed(f.filename): flash('Choose a supported file (PDF, video, image, DOCX or PPTX).'); return redirect(url_for('upload'))
        filename=secure_filename(f.filename); filename=f'{session["uid"]}_{os.urandom(5).hex()}_{filename}'; f.save(os.path.join(UPLOADS,filename))
        with db() as c: c.execute('INSERT INTO resources(title,grade,subject,unit,kind,filename,uploaded_by) VALUES(?,?,?,?,?,?,?)',(title,request.form['grade'],request.form['subject'],request.form.get('unit',''),request.form['kind'],filename,session['uid']))
        flash('Learning resource uploaded.'); return redirect(url_for('dashboard'))
    return render_template('upload.html')

@app.route('/files/<path:filename>')
def files(filename): return send_from_directory(UPLOADS, filename, as_attachment=False)

@app.route('/about')
def about(): return render_template('about.html')

if __name__=='__main__':
    init_db()
    app.run(host='127.0.0.1', port=5000, debug=True)
