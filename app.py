# app.py - EduTrack Backend (Flask + SQLite)
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import os

app = Flask(__name__)
CORS(app)  # Ammi ke phone se bhi connect hoga

DB = "students.db"

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            className TEXT,
            phone TEXT,
            fees INTEGER DEFAULT 0,
            date TEXT,
            status TEXT DEFAULT 'Unpaid',
            progress INTEGER DEFAULT 50,
            subject TEXT,
            present INTEGER DEFAULT 0,
            totalDays INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

init_db()

# Frontend serve karega - http://localhost:5000 pe App khulega
@app.route("/")
def home():
    return send_from_directory(".", "index.html")

# 1. Saare students lao
@app.route("/api/students", methods=["GET"])
def get_students():
    conn = get_db()
    rows = conn.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# 2. Naya student add karo
@app.route("/api/students", methods=["POST"])
def add_student():
    d = request.json
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO students (name, className, phone, fees, date, status, progress, subject, present, totalDays) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (d.get("name"), d.get("className"), d.get("phone",""), d.get("fees",0), d.get("date",""), d.get("status","Unpaid"), d.get("progress",50), d.get("subject","Maths"), 0, 0)
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"ok": True, "id": new_id})

# 3. Student update karo
@app.route("/api/students/<int>(sid)", methods=["PUT"])
def update_student(sid):
    d = request.json
    conn = get_db()
    conn.execute(
        "UPDATE students SET name=?, className=?, phone=?, fees=?, date=?, status=?, progress=?, subject=?, present=?, totalDays=? WHERE id=?",
        (d.get("name"), d.get("className"), d.get("phone",""), d.get("fees",0), d.get("date",""), d.get("status","Unpaid"), d.get("progress",50), d.get("subject","Maths"), d.get("present",0), d.get("totalDays",0), sid)
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

# 4. Student delete karo
@app.route("/api/students/<int>(sid)", methods=["DELETE"])
def delete_student(sid):
    conn = get_db()
    conn.execute("DELETE FROM students WHERE id=?", (sid,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

# 5. Revenue summary - alag page ke liye
@app.route("/api/revenue", methods=["GET"])
def revenue():
    conn = get_db()
    rows = conn.execute("SELECT * FROM students").fetchall()
    conn.close()
    collected = sum([r["fees"] for r in rows if r["status"]=="Paid"])
    pending = sum([r["fees"] for r in rows if r["status"]!="Paid"])
    return jsonify({
        "collected": collected,
        "pending": pending,
        "total": collected+pending,
        "totalStudents": len(rows),
        "paidList": [dict(r) for r in rows if r["status"]=="Paid"],
        "unpaidList": [dict(r) for r in rows if r["status"]!="Paid"]
    })

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)