# app.py - EduTrack Backend (Flask + SQLite) - V2 with Payment History
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

DB = "students.db"

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    # Old students table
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
            totalDays INTEGER DEFAULT 0,
            last_paid TEXT DEFAULT ''
        )
    """)
    # NEW: Payment History - har mahine kab pay ki
    conn.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            amount INTEGER DEFAULT 0,
            paid_date TEXT,
            month_label TEXT,
            method TEXT DEFAULT 'Cash',
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
        )
    """)
    # Purane DB me last_paid column nahi hoga, to add kar do - warna error ayega
    try:
        conn.execute("ALTER TABLE students ADD COLUMN last_paid TEXT DEFAULT ''")
    except:
        pass
    conn.commit()
    conn.close()

init_db()

@app.route("/")
def home():
    return send_from_directory(".", "index.html")

@app.route("/manifest.json")
def manifest():
    return send_from_directory(".", "manifest.json")

# 1. Saare students + last payment info
@app.route("/api/students", methods=["GET"])
def get_students():
    conn = get_db()
    rows = conn.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        # Last payment nikalo
        p = conn.execute("SELECT * FROM payments WHERE student_id=? ORDER BY paid_date DESC LIMIT 1", (d["id"],)).fetchone()
        d["last_payment"] = dict(p) if p else None
        # Total payments count
        c = conn.execute("SELECT COUNT(*) as c FROM payments WHERE student_id=?", (d["id"],)).fetchone()
        d["payment_count"] = c["c"]
        out.append(d)
    conn.close()
    return jsonify(out)

# 2. Naya student
@app.route("/api/students", methods=["POST"])
def add_student():
    d = request.json
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO students (name, className, phone, fees, date, status, progress, subject, present, totalDays, last_paid) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (d.get("name"), d.get("className"), d.get("phone",""), d.get("fees",0), d.get("date",""), d.get("status","Unpaid"), d.get("progress",50), d.get("subject","Maths"), 0, 0, "")
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"ok": True, "id": new_id})

# 3. Update student
@app.route("/api/students/<int:sid>", methods=["PUT"])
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

# 3B. NEW: Mark Paid - History me save hoga
@app.route("/api/students/<int:sid>/pay", methods=["POST"])
def mark_paid(sid):
    d = request.json or {}
    today = datetime.now().strftime("%Y-%m-%d")
    month_label = datetime.now().strftime("%B %Y") # e.g. December 2026
    amount = d.get("amount")
    method = d.get("method", "Cash")
    conn = get_db()
    s = conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    if not s:
        conn.close()
        return jsonify({"ok": False, "error": "Student not found"}), 404
    if not amount:
        amount = s["fees"]
    # 1. History me add
    conn.execute("INSERT INTO payments (student_id, amount, paid_date, month_label, method) VALUES (?,?,?,?,?)", (sid, amount, today, month_label, method))
    # 2. Student ko Paid + Last Paid update
    conn.execute("UPDATE students SET status='Paid', last_paid=? WHERE id=?", (today, sid))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "paid_date": today, "month": month_label})

# 3C. NEW: Mark Unpaid - agle mahine ke liye, history delete nahi hogi
@app.route("/api/students/<int:sid>/unpaid", methods=["POST"])
def mark_unpaid(sid):
    conn = get_db()
    conn.execute("UPDATE students SET status='Unpaid' WHERE id=?", (sid,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

# 4. Payment History dekho
@app.route("/api/students/<int:sid>/payments", methods=["GET"])
def get_payments(sid):
    conn = get_db()
    rows = conn.execute("SELECT * FROM payments WHERE student_id=? ORDER BY paid_date DESC", (sid,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# 5. Delete
@app.route("/api/students/<int:sid>", methods=["DELETE"])
def delete_student(sid):
    conn = get_db()
    conn.execute("DELETE FROM payments WHERE student_id=?", (sid,))
    conn.execute("DELETE FROM students WHERE id=?", (sid,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

# 6. Revenue
@app.route("/api/revenue", methods=["GET"])
def revenue():
    conn = get_db()
    rows = conn.execute("SELECT * FROM students").fetchall()
    conn.close()
    collected = sum([r["fees"] for r in rows if r["status"]=="Paid"])
    pending = sum([r["fees"] for r in rows if r["status"]!="Paid"])
    return jsonify({
        "collected": collected, "pending": pending,
        "total": collected+pending, "totalStudents": len(rows),
        "paidList": [dict(r) for r in rows if r["status"]=="Paid"],
        "unpaidList": [dict(r) for r in rows if r["status"]!="Paid"]
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
