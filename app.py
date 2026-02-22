from flask import Flask, request, render_template, redirect, url_for, send_file
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import letter
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# ---------------- DATABASE ---------------- #

def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT)""")

    c.execute("""CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    content TEXT)""")
    conn.commit()
    conn.close()

init_db()

# ---------------- USER CLASS ---------------- #

class User(UserMixin):
    def __init__(self, id):
        self.id = id

@login_manager.user_loader
def load_user(user_id):
    return User(user_id)

# ---------------- PDF ---------------- #

def generate_pdf(content):
    file_path = "study_plan.pdf"
    doc = SimpleDocTemplate(file_path, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    style = styles["Normal"]

    for line in content.split("\n"):
        elements.append(Paragraph(line, style))
        elements.append(Spacer(1, 0.2 * inch))

    doc.build(elements)
    return file_path

# ---------------- REGISTER ---------------- #

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")

# ---------------- LOGIN ---------------- #

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            login_user(User(user[0]))
            return redirect(url_for("home"))

    return render_template("login.html")

# ---------------- LOGOUT ---------------- #

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

# ---------------- MAIN APP ---------------- #

@app.route("/", methods=["GET", "POST"])
@login_required
def home():
    response_text = ""

    if request.method == "POST":
        user_input = request.form["user_input"]
        task_type = request.form["task"]

        response_text = f"Study tool result for: {user_input}"

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("INSERT INTO history (user_id, content) VALUES (?, ?)", (current_user.id, response_text))
        conn.commit()
        conn.close()

        if "download" in request.form:
            pdf_file = generate_pdf(response_text)
            return send_file(pdf_file, as_attachment=True)

    return render_template("index.html", response=response_text)

# ---------------- HISTORY ---------------- #

@app.route("/history")
@login_required
def history():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT content FROM history WHERE user_id=?", (current_user.id,))
    data = c.fetchall()
    conn.close()

    return render_template("history.html", history=data)

if __name__ == "__main__":
    app.run()