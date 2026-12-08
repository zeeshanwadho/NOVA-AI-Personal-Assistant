from datetime import datetime
import mysql.connector
from mysql.connector import Error
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from services.ai_service import chat_reply, summarize_text
from services.document_service import extract_text

app = Flask(__name__)
app.config.from_object(Config)

def db():
    return mysql.connector.connect(
        host=app.config["MYSQL_HOST"], port=app.config["MYSQL_PORT"],
        user=app.config["MYSQL_USER"], password=app.config["MYSQL_PASSWORD"],
        database=app.config["MYSQL_DATABASE"])

def signed_in():
    return session.get("user_id") is not None

@app.route("/")
def home():
    return redirect(url_for("dashboard") if signed_in() else url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, email, and a password of at least 8 characters.")
            return render_template("login.html", mode="register")
        conn = db()
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO users (name,email,password_hash) VALUES (%s,%s,%s)",
                        (name, email, generate_password_hash(password)))
            conn.commit()
            session["user_id"], session["user_name"] = cur.lastrowid, name
            return redirect(url_for("dashboard"))
        except Error:
            conn.rollback()
            flash("That email may already be registered.")
        finally:
            cur.close()
            conn.close()
    return render_template("login.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        conn = db()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id,name,password_hash FROM users WHERE email=%s",
                    (request.form.get("email", "").strip().lower(),))
        user = cur.fetchone()
        cur.close()
        conn.close()
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            session["user_id"], session["user_name"] = user["id"], user["name"]
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect.")
    return render_template("login.html", mode="login")

@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.get("/dashboard")
def dashboard():
    if not signed_in():
        return redirect(url_for("login"))
    conn = db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM tasks WHERE user_id=%s ORDER BY is_done, due_date IS NULL, due_date",
                (session["user_id"],))
    tasks = cur.fetchall()
    cur.execute("SELECT COUNT(*) total, SUM(is_done=0) pending, SUM(is_done=1) completed FROM tasks WHERE user_id=%s",
                (session["user_id"],))
    stats = cur.fetchone()
    cur.close()
    conn.close()
    return render_template("dashboard.html", tasks=tasks, stats=stats)

@app.post("/tasks")
def add_task():
    if not signed_in():
        return redirect(url_for("login"))
    title = request.form.get("title", "").strip()
    due = request.form.get("due_date", "").strip()
    if title:
        due_value = datetime.fromisoformat(due) if due else None
        conn = db()
        cur = conn.cursor()
        cur.execute("INSERT INTO tasks (user_id,title,description,due_date) VALUES (%s,%s,%s,%s)",
                    (session["user_id"], title, request.form.get("description", "").strip(), due_value))
        conn.commit()
        cur.close()
        conn.close()
    return redirect(url_for("dashboard"))

@app.post("/tasks/<int:task_id>/toggle")
def toggle_task(task_id):
    if not signed_in():
        return redirect(url_for("login"))
    conn = db()
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET is_done=NOT is_done WHERE id=%s AND user_id=%s",
                (task_id, session["user_id"]))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for("dashboard"))

@app.post("/tasks/<int:task_id>/delete")
def delete_task(task_id):
    if not signed_in():
        return redirect(url_for("login"))
    conn = db()
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE id=%s AND user_id=%s", (task_id, session["user_id"]))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for("dashboard"))

@app.get("/api/history")
def history():
    if not signed_in():
        return jsonify({"error": "Please sign in."}), 401
    conn = db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT role,content,created_at FROM chat_messages WHERE user_id=%s ORDER BY id DESC LIMIT 30",
                (session["user_id"],))
    rows = list(reversed(cur.fetchall()))
    cur.close()
    conn.close()
    return jsonify(rows)

@app.post("/api/chat")
def api_chat():
    if not signed_in():
        return jsonify({"error": "Please sign in."}), 401
    message = str((request.get_json(silent=True) or {}).get("message", "")).strip()
    if not message or len(message) > 4000:
        return jsonify({"error": "Message must be between 1 and 4000 characters."}), 400
    conn = db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT role,content FROM chat_messages WHERE user_id=%s ORDER BY id DESC LIMIT 10",
                (session["user_id"],))
    previous = list(reversed(cur.fetchall()))
    cur.execute("INSERT INTO chat_messages (user_id,role,content) VALUES (%s,'user',%s)",
                (session["user_id"], message))
    conn.commit()
    try:
        answer = chat_reply(previous + [{"role": "user", "content": message}])
    except Exception as exc:
        answer = "NOVA configuration issue: " + str(exc)
    cur.execute("INSERT INTO chat_messages (user_id,role,content) VALUES (%s,'assistant',%s)",
                (session["user_id"], answer))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"reply": answer})

@app.post("/api/documents")
def upload_document():
    if not signed_in():
        return jsonify({"error": "Please sign in."}), 401
    uploaded = request.files.get("document")
    if not uploaded or not uploaded.filename:
        return jsonify({"error": "Choose a document first."}), 400
    try:
        extracted = extract_text(uploaded.filename, uploaded.read())
        if not extracted.strip():
            return jsonify({"error": "No readable text found in this document."}), 400
        summary = summarize_text(extracted)
        conn = db()
        cur = conn.cursor()
        cur.execute("INSERT INTO documents (user_id,original_name,extracted_text,summary) VALUES (%s,%s,%s,%s)",
                    (session["user_id"], uploaded.filename[:255], extracted[:100000], summary))
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"filename": uploaded.filename, "summary": summary})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

if __name__ == "__main__":
    app.run(debug=True)
