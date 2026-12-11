import sqlite3, os, secrets
from pathlib import Path
from flask import Flask, request, session, jsonify, g, send_from_directory
from werkzeug.security import generate_password_hash as gph, check_password_hash as cph

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=str(BASE_DIR / "static"))
secret_from_env = os.environ.get("SKILLSWAP_SECRET_KEY")
secret_file = BASE_DIR / ".secret_key"
if secret_from_env:
    app.secret_key = secret_from_env
else:
    if not secret_file.exists():
        secret_file.write_text(secrets.token_urlsafe(48), encoding="utf-8")
        try: secret_file.chmod(0o600)
        except OSError: pass
    app.secret_key = secret_file.read_text(encoding="utf-8").strip()
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
    PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 7,
    MAX_CONTENT_LENGTH=1 * 1024 * 1024,
)
DB = os.environ.get("SKILLSWAP_DB_PATH", str(BASE_DIR / "skillswap.db"))

ROLES = {"python": ["Python Developer", "Data Analyst", "Automation Engineer"], "java": ["Java Developer", "Backend Developer", "Android Developer"],
 "c": ["Embedded Systems Engineer", "Systems Programmer"], "c++": ["C++ Developer", "Game Developer"], "javascript": ["Frontend Developer", "Full-Stack Developer"],
 "html": ["Frontend Developer", "Web Developer"], "css": ["Frontend Developer", "Web Designer"], "react": ["React Developer", "Full-Stack Developer"],
 "node.js": ["Backend Developer", "Node.js Developer"], "sql": ["SQL Developer", "Database Administrator", "Data Analyst"], "git": ["Software Developer", "DevOps Engineer"],
 "figma": ["UI/UX Designer", "Product Designer"], "ui/ux": ["UI/UX Designer", "Product Designer"], "canva": ["Graphic Designer", "Content Designer"],
 "machine learning": ["Machine Learning Engineer", "Data Scientist", "AI Engineer"], "data analysis": ["Data Analyst", "Business Analyst"]}

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB); g.db.row_factory = sqlite3.Row; g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close(e):
    d = g.pop("db", None)
    if d: d.close()

def q(sql, a=(), one=False, commit=False):
    c = db().execute(sql, a)
    if commit: db().commit(); return c.lastrowid
    r = c.fetchall()
    return (r[0] if r else None) if one else r

def init():
    con = sqlite3.connect(DB)
    con.executescript("""
    PRAGMA foreign_keys = ON;
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
      email TEXT NOT NULL UNIQUE COLLATE NOCASE, pw TEXT NOT NULL,
      year TEXT DEFAULT '1st Year', branch TEXT DEFAULT 'CSE',
      bio TEXT DEFAULT '', avail TEXT DEFAULT 'Weekends',
      created TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS skills(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      name TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('teach','learn')),
      UNIQUE(user_id,name,kind)
    );
    CREATE TABLE IF NOT EXISTS swaps(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      from_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      to_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      learn TEXT NOT NULL, teach TEXT NOT NULL, msg TEXT DEFAULT '',
      status TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending','accepted','rejected','cancelled','completed')),
      created TEXT DEFAULT CURRENT_TIMESTAMP, CHECK(from_id <> to_id)
    );
    CREATE TABLE IF NOT EXISTS messages(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      swap_id INTEGER NOT NULL REFERENCES swaps(id) ON DELETE CASCADE,
      sender INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      body TEXT NOT NULL CHECK(length(body) <= 500),
      created TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS reviews(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      swap_id INTEGER NOT NULL REFERENCES swaps(id) ON DELETE CASCADE,
      rater INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      ratee INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      stars INTEGER NOT NULL CHECK(stars BETWEEN 1 AND 5),
      comment TEXT DEFAULT '', UNIQUE(swap_id,rater), CHECK(rater <> ratee)
    );
    CREATE INDEX IF NOT EXISTS idx_skills_user_kind ON skills(user_id,kind);
    CREATE INDEX IF NOT EXISTS idx_swaps_from ON swaps(from_id,status);
    CREATE INDEX IF NOT EXISTS idx_swaps_to ON swaps(to_id,status);
    CREATE INDEX IF NOT EXISTS idx_messages_swap ON messages(swap_id,id);
    CREATE INDEX IF NOT EXISTS idx_reviews_ratee ON reviews(ratee);
    """)
    if not con.execute("SELECT 1 FROM users").fetchone():
        demo = [("Aditi", "aditi@demo.com", "2nd Year", "CSE", "Weekends 10AM-4PM", ["Python", "C", "UI/UX"], ["Figma", "Git"]),
                ("Rahul", "rahul@demo.com", "3rd Year", "ISE", "Evenings", ["Python", "Java", "Git"], ["UI/UX", "React"]),
                ("Meera", "meera@demo.com", "2nd Year", "CSE", "Weekdays after 5PM", ["Figma", "Canva", "SQL"], ["Python", "Machine Learning"]),
                ("Karan", "karan@demo.com", "4th Year", "AI&ML", "Sundays", ["Machine Learning", "Data Analysis", "Python"], ["JavaScript", "Figma"])]
        for n, e, y, b, av, t, l in demo:
            uid = con.execute("INSERT INTO users(name,email,pw,year,branch,avail) VALUES(?,?,?,?,?,?)", (n, e, gph("demo123"), y, b, av)).lastrowid
            for s in t: con.execute("INSERT INTO skills(user_id,name,kind) VALUES(?,?,'teach')", (uid, s))
            for s in l: con.execute("INSERT INTO skills(user_id,name,kind) VALUES(?,?,'learn')", (uid, s))
    con.commit(); con.close()

def me():
    return session.get("uid")

def need_login(f):
    from functools import wraps
    @wraps(f)
    def w(*a, **k):
        if not me(): return jsonify(error="Please log in"), 401
        return f(*a, **k)
    return w

def user_out(u, full=True):
    s = q("SELECT id,name,kind FROM skills WHERE user_id=?", (u["id"],))
    teach = [{"id": x["id"], "name": x["name"]} for x in s if x["kind"] == "teach"]
    learn = [{"id": x["id"], "name": x["name"]} for x in s if x["kind"] == "learn"]
    r = q("SELECT AVG(stars) a, COUNT(*) c FROM reviews WHERE ratee=?", (u["id"],), one=True)
    d = dict(id=u["id"], name=u["name"], year=u["year"], branch=u["branch"], bio=u["bio"], avail=u["avail"], teach=teach, learn=learn,
             rating=round(r["a"], 1) if r["a"] else None, reviews=r["c"])
    if full:
        names = {x["name"].lower() for x in teach + learn}
        roles = []
        for n in names:
            for r_ in ROLES.get(n, []):
                if r_ not in roles: roles.append(r_)
        d["roles"] = roles[:6]
    return d

def clean(v): return (v or "").strip()

@app.route("/")
def index(): return send_from_directory(str(BASE_DIR / "static"), "index.html")

@app.post("/api/register")
def register():
    d = request.json or {}
    n, e, p = clean(d.get("name")), clean(d.get("email")).lower(), d.get("password") or ""
    if not n or "@" not in e or len(p) < 6: return jsonify(error="Enter name, valid email and a password of 6+ characters"), 400
    if q("SELECT 1 FROM users WHERE email=?", (e,), one=True): return jsonify(error="Email already registered"), 400
    uid = q("INSERT INTO users(name,email,pw,year,branch) VALUES(?,?,?,?,?)", (n, e, gph(p), d.get("year", "1st Year"), d.get("branch", "CSE")), commit=True)
    session.clear()
    session["uid"] = uid
    session.permanent = True
    return jsonify(ok=True)

@app.post("/api/login")
def login():
    d = request.json or {}
    u = q("SELECT * FROM users WHERE email=?", (clean(d.get("email")).lower(),), one=True)
    if not u or not cph(u["pw"], d.get("password") or ""): return jsonify(error="Wrong email or password"), 401
    session.clear()
    session["uid"] = u["id"]
    session.permanent = True
    return jsonify(ok=True)

@app.post("/api/logout")
def logout():
    session.clear(); return jsonify(ok=True)

@app.get("/api/me")
@need_login
def get_me():
    u = q("SELECT * FROM users WHERE id=?", (me(),), one=True)
    out = user_out(u)
    out["pending"] = q("SELECT COUNT(*) c FROM swaps WHERE to_id=? AND status='pending'", (me(),), one=True)["c"]
    return jsonify(out)

@app.put("/api/me")
@need_login
def upd_me():
    d = request.json or {}
    name = clean(d.get("name"))[:80]
    if not name: return jsonify(error="Name is required"), 400
    q("UPDATE users SET name=?,year=?,branch=?,bio=?,avail=? WHERE id=?", (name, clean(d.get("year"))[:30], clean(d.get("branch"))[:50], clean(d.get("bio"))[:500], clean(d.get("avail"))[:100], me()), commit=True)
    return jsonify(ok=True)

@app.post("/api/skills")
@need_login
def add_skill():
    d = request.json or {}
    n, k = clean(d.get("name"))[:60], d.get("kind")
    if not n or k not in ("teach", "learn"): return jsonify(error="Enter a skill and choose teach or learn"), 400
    if q("SELECT 1 FROM skills WHERE user_id=? AND kind=? AND lower(name)=lower(?)", (me(), k, n), one=True): return jsonify(error="Already added"), 400
    try:
        q("INSERT INTO skills(user_id,name,kind) VALUES(?,?,?)", (me(), n, k), commit=True)
    except sqlite3.IntegrityError:
        return jsonify(error="That skill is already in your list"), 400
    return jsonify(ok=True)

@app.delete("/api/skills/<int:sid>")
@need_login
def del_skill(sid):
    q("DELETE FROM skills WHERE id=? AND user_id=?", (sid, me()), commit=True); return jsonify(ok=True)

@app.get("/api/users")
@need_login
def users():
    s = clean(request.args.get("q")).lower()
    mine = user_out(q("SELECT * FROM users WHERE id=?", (me(),), one=True), False)
    mylearn = {x["name"].lower() for x in mine["learn"]}; myteach = {x["name"].lower() for x in mine["teach"]}
    out = []
    for u in q("SELECT * FROM users WHERE id!=?", (me(),)):
        o = user_out(u, False)
        th = {x["name"].lower() for x in o["teach"]}; lr = {x["name"].lower() for x in o["learn"]}
        a, b = len(th & mylearn), len(lr & myteach)
        o["score"] = min(100, 45 * a + 35 * b + (10 if a and b else 0))
        o["mutual"] = bool(a and b)
        if s and s not in u["name"].lower() and not any(s in x for x in th | lr): continue
        out.append(o)
    out.sort(key=lambda x: -x["score"])
    return jsonify(out)

@app.get("/api/users/<int:uid>")
@need_login
def one_user(uid):
    u = q("SELECT * FROM users WHERE id=?", (uid,), one=True)
    if not u: return jsonify(error="Not found"), 404
    o = user_out(u)
    o["comments"] = [dict(r) for r in q("SELECT r.stars,r.comment,u.name FROM reviews r JOIN users u ON u.id=r.rater WHERE r.ratee=? ORDER BY r.id DESC LIMIT 5", (uid,))]
    return jsonify(o)

@app.post("/api/swaps")
@need_login
def new_swap():
    d = request.json or {}
    to = d.get("to_id")
    try: to = int(to)
    except (TypeError, ValueError): return jsonify(error="Choose a valid student"), 400
    learn, teach = clean(d.get("learn"))[:60], clean(d.get("teach"))[:60]
    msg = clean(d.get("msg"))[:500]
    if to == me() or not q("SELECT 1 FROM users WHERE id=?", (to,), one=True): return jsonify(error="Invalid student"), 400
    if not learn or not teach: return jsonify(error="Select both skills for the exchange"), 400
    if q("SELECT 1 FROM swaps WHERE from_id=? AND to_id=? AND learn=? AND status IN ('pending','accepted')", (me(), to, learn), one=True):
        return jsonify(error="You already have an active request for this skill"), 400
    q("INSERT INTO swaps(from_id,to_id,learn,teach,msg) VALUES(?,?,?,?,?)", (me(), to, learn, teach, msg), commit=True)
    return jsonify(ok=True)

@app.get("/api/swaps")
@need_login
def swaps():
    rows = q("""SELECT s.*, f.name fname, t.name tname FROM swaps s JOIN users f ON f.id=s.from_id JOIN users t ON t.id=s.to_id
                WHERE s.from_id=? OR s.to_id=? ORDER BY s.id DESC""", (me(), me()))
    out = []
    for r in rows:
        d = dict(r); d["incoming"] = r["to_id"] == me()
        d["reviewed"] = bool(q("SELECT 1 FROM reviews WHERE swap_id=? AND rater=?", (r["id"], me()), one=True))
        out.append(d)
    return jsonify(out)

def my_swap(sid):
    return q("SELECT * FROM swaps WHERE id=? AND (from_id=? OR to_id=?)", (sid, me(), me()), one=True)

@app.post("/api/swaps/<int:sid>/<action>")
@need_login
def swap_action(sid, action):
    s = my_swap(sid)
    if not s: return jsonify(error="Not found"), 404
    ok = {"accept": ("pending", s["to_id"], "accepted"), "reject": ("pending", s["to_id"], "rejected"),
          "cancel": ("pending", s["from_id"], "cancelled"), "complete": ("accepted", me(), "completed")}.get(action)
    if not ok or s["status"] != ok[0] or ok[1] != me(): return jsonify(error="Action not allowed"), 400
    q("UPDATE swaps SET status=? WHERE id=?", (ok[2], sid), commit=True); return jsonify(ok=True)

@app.route("/api/swaps/<int:sid>/messages", methods=["GET", "POST"])
@need_login
def msgs(sid):
    s = my_swap(sid)
    if not s or s["status"] not in ("accepted", "completed"): return jsonify(error="Chat opens after the request is accepted"), 400
    if request.method == "POST":
        b = clean((request.json or {}).get("body"))[:500]
        if not b: return jsonify(error="Message cannot be empty"), 400
        q("INSERT INTO messages(swap_id,sender,body) VALUES(?,?,?)", (sid, me(), b), commit=True)
        return jsonify(ok=True)
    return jsonify([dict(r, mine=r["sender"] == me()) for r in q("SELECT * FROM messages WHERE swap_id=? ORDER BY id", (sid,))])

@app.post("/api/swaps/<int:sid>/review")
@need_login
def review(sid):
    s = my_swap(sid); d = request.json or {}
    if not s or s["status"] != "completed": return jsonify(error="Complete the swap first"), 400
    other = s["to_id"] if s["from_id"] == me() else s["from_id"]
    try: stars = int(d.get("stars", 5))
    except (TypeError, ValueError): return jsonify(error="Rating must be a number from 1 to 5"), 400
    if stars < 1 or stars > 5: return jsonify(error="Rating must be between 1 and 5"), 400
    try: q("INSERT INTO reviews(swap_id,rater,ratee,stars,comment) VALUES(?,?,?,?,?)", (sid, me(), other, stars, clean(d.get("comment"))[:500]), commit=True)
    except sqlite3.IntegrityError: return jsonify(error="Already reviewed"), 400
    return jsonify(ok=True)

@app.get("/api/popular")
@need_login
def popular():
    return jsonify([r["name"] for r in q("SELECT name,COUNT(*) c FROM skills GROUP BY lower(name) ORDER BY c DESC LIMIT 8")])

init()
if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)
