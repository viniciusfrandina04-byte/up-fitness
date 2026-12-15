from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "troque-esta-chave-antes-de-publicar"
DB = Path(__file__).with_name("up_fitness.db")

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'student'
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price TEXT NOT NULL DEFAULT 'A consultar',
                description TEXT DEFAULT '',
                active INTEGER NOT NULL DEFAULT 1
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                cpf TEXT NOT NULL,
                birth TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT NOT NULL,
                address TEXT DEFAULT '',
                plan_id INTEGER,
                notes TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Pendente',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(plan_id) REFERENCES plans(id)
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                description TEXT NOT NULL,
                due_date TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Em aberto',
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        admin = con.execute("SELECT id FROM users WHERE email = ?", ("admin@upfitness.local",)).fetchone()
        if not admin:
            con.execute(
                "INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)",
                ("Administrador UP Fitness", "admin@upfitness.local",
                 generate_password_hash("UpFitness@123"), "admin")
            )
        if con.execute("SELECT COUNT(*) FROM plans").fetchone()[0] == 0:
            con.executemany(
                "INSERT INTO plans (name,price,description) VALUES (?,?,?)",
                [
                    ("Mensal", "A consultar", "Treine e evolua mês a mês."),
                    ("Trimestral", "A consultar", "Mais tempo para alcançar seus objetivos."),
                    ("Semestral", "A consultar", "Constância para sua evolução."),
                    ("Anual", "A consultar", "Um ano inteiro de compromisso com você.")
                ]
            )

def login_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not session.get("user_id"):
                flash("Faça login para continuar.", "warning")
                return redirect(url_for("login"))
            if role and session.get("role") not in role:
                flash("Você não tem permissão para acessar esta área.", "error")
                return redirect(url_for("index"))
            return fn(*args, **kwargs)
        return wrapper
    return decorator

@app.route("/")
def index():
    with db() as con:
        plans = con.execute("SELECT * FROM plans WHERE active=1 ORDER BY id").fetchall()
    return render_template("index.html", plans=plans)

@app.route("/matricula", methods=["GET", "POST"])
def matricula():
    with db() as con:
        plans = con.execute("SELECT * FROM plans WHERE active=1 ORDER BY id").fetchall()
        if request.method == "POST":
            fields = ["name", "cpf", "birth", "phone", "email"]
            if any(not request.form.get(f, "").strip() for f in fields):
                flash("Preencha todos os campos obrigatórios.", "error")
                return render_template("matricula.html", plans=plans)
            con.execute("""
                INSERT INTO applications (name,cpf,birth,phone,email,address,plan_id,notes)
                VALUES (?,?,?,?,?,?,?,?)
            """, (
                request.form["name"].strip(), request.form["cpf"].strip(),
                request.form["birth"], request.form["phone"].strip(),
                request.form["email"].strip(), request.form.get("address","").strip(),
                request.form.get("plan_id") or None, request.form.get("notes","").strip()
            ))
    if request.method == "POST":
        flash("Solicitação enviada! Aguarde a aprovação da UP Fitness Brasil.", "success")
        return redirect(url_for("matricula"))
    return render_template("matricula.html", plans=plans)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            return redirect(url_for("admin" if user["role"] in ("admin","staff") else "aluno"))
        flash("E-mail ou senha incorretos.", "error")
    return render_template("login.html")

@app.route("/sair")
def sair():
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin")
@login_required(role=("admin", "staff"))
def admin():
    with db() as con:
        applications = con.execute("""
            SELECT applications.*, plans.name AS plan_name
            FROM applications LEFT JOIN plans ON plans.id=applications.plan_id
            ORDER BY applications.created_at DESC
        """).fetchall()
        counts = {
            "pending": con.execute("SELECT COUNT(*) FROM applications WHERE status='Pendente'").fetchone()[0],
            "approved": con.execute("SELECT COUNT(*) FROM applications WHERE status='Aprovada'").fetchone()[0],
            "rejected": con.execute("SELECT COUNT(*) FROM applications WHERE status='Recusada'").fetchone()[0]
        }
        plans = con.execute("SELECT * FROM plans ORDER BY id").fetchall()
        staff = con.execute("SELECT id,name,email,role FROM users WHERE role IN ('admin','staff') ORDER BY id").fetchall()
    return render_template("admin.html", applications=applications, counts=counts, plans=plans, staff=staff)

@app.post("/admin/matricula/<int:application_id>/<action>")
@login_required(role=("admin", "staff"))
def update_application(application_id, action):
    status = {"aprovar": "Aprovada", "recusar": "Recusada"}.get(action)
    if not status:
        flash("Ação inválida.", "error")
    else:
        with db() as con:
            con.execute("UPDATE applications SET status=? WHERE id=?", (status, application_id))
        flash(f"Solicitação {status.lower()} com sucesso.", "success")
    return redirect(url_for("admin"))

@app.post("/admin/plano")
@login_required(role=("admin",))
def add_plan():
    name = request.form.get("name","").strip()
    price = request.form.get("price","A consultar").strip() or "A consultar"
    description = request.form.get("description","").strip()
    if name:
        with db() as con:
            con.execute("INSERT INTO plans (name,price,description) VALUES (?,?,?)", (name,price,description))
        flash("Plano adicionado.", "success")
    return redirect(url_for("admin"))

@app.route("/admin/funcionario", methods=["POST"])
@login_required(role=("admin",))
def add_staff():
    name = request.form.get("name","").strip()
    email = request.form.get("email","").strip().lower()
    password = request.form.get("password","")
    if not name or not email or len(password) < 8:
        flash("Informe nome, e-mail e senha com pelo menos 8 caracteres.", "error")
    else:
        try:
            with db() as con:
                con.execute("INSERT INTO users (name,email,password,role) VALUES (?,?,?,'staff')",
                            (name,email,generate_password_hash(password)))
            flash("Funcionário cadastrado.", "success")
        except sqlite3.IntegrityError:
            flash("Este e-mail já está cadastrado.", "error")
    return redirect(url_for("admin"))

@app.route("/aluno")
@login_required(role=("student",))
def aluno():
    with db() as con:
        user = con.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
        payments = con.execute("SELECT * FROM payments WHERE user_id=? ORDER BY id DESC", (session["user_id"],)).fetchall()
    return render_template("aluno.html", user=user, payments=payments)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
