
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
import math
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from scoring import estimate, tips

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "creditlift-development-secret-change-before-deployment")

DATABASE = "creditlift.db"


# ========================================
# DATABASE CONNECTION
# ========================================

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# ========================================
# CREATE DATABASE TABLES
# ========================================

def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS credit_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            credit_limit REAL NOT NULL,
            outstanding REAL NOT NULL,
            missed_payments INTEGER NOT NULL,
            enquiries INTEGER NOT NULL,
            utilization REAL NOT NULL,
            category TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            payment_name TEXT NOT NULL,
            amount REAL NOT NULL,
            due_date TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


# Run on import so the tables also exist under gunicorn (Render)
init_db()


# ========================================
# LOGIN REQUIRED HELPER
# ========================================

def logged_in():
    return session.get("user_id") is not None


# ========================================
# HOMEPAGE
# ========================================

@app.route("/")
def home():
    if logged_in():
        return redirect(url_for("dashboard"))
    return render_template("index.html")


# ========================================
# REGISTRATION API
# ========================================

@app.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not name or len(name) > 100:
        return jsonify({"error": "Please enter a valid name."}), 400

    if not email or "@" not in email or len(email) > 254:
        return jsonify({"error": "Please enter a valid email."}), 400

    if len(password) < 8:
        return jsonify({"error": "Password must contain at least 8 characters."}), 400

    conn = get_db()

    try:
        cursor = conn.execute("""
            INSERT INTO users (name, email, password, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            name,
            email,
            generate_password_hash(password),
            datetime.now().isoformat(timespec="seconds")
        ))

        conn.commit()
        user_id = cursor.lastrowid

    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "Email is already registered."}), 409

    conn.close()

    session["user_id"] = user_id
    session["user_name"] = name

    return jsonify({"message": "Registration successful!"}), 201


# ========================================
# LOGIN API
# ========================================

@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    conn = get_db()

    user = conn.execute("""
        SELECT * FROM users WHERE email = ?
    """, (email,)).fetchone()

    conn.close()

    if user is None or not check_password_hash(user["password"], password):
        return jsonify({"error": "Invalid email or password."}), 401

    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]

    return jsonify({
        "message": "Login successful!",
        "name": user["name"]
    })


# ========================================
# LOGOUT API
# ========================================

@app.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({"message": "Logged out successfully."})


# ========================================
# DASHBOARD PAGE
# ========================================

@app.route("/dashboard")
def dashboard():

    if not logged_in():
        return redirect(url_for("home"))

    return render_template(
        "dashboard.html",
        name=session.get("user_name")
    )


# ========================================
# CREDIT ANALYZER API
# ========================================

@app.route("/api/analyze", methods=["POST"])
def analyze_credit():

    if not logged_in():
        return jsonify({"error": "Please login first."}), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request data."}), 400

    try:
        credit_limit = float(data["creditLimit"])
        outstanding = float(data["outstanding"])
        missed_payments = int(data["missedPayments"])
        enquiries = int(data["enquiries"])

        values = [
            credit_limit,
            outstanding,
            missed_payments,
            enquiries
        ]

        if not all(math.isfinite(v) for v in values):
            raise ValueError()

        if (
            credit_limit <= 0
            or outstanding < 0
            or outstanding > credit_limit
            or missed_payments < 0
            or enquiries < 0
        ):
            raise ValueError()

    except (ValueError, TypeError, KeyError, OverflowError):
        return jsonify({"error": "Please enter valid credit details."}), 400

    utilization = (outstanding / credit_limit) * 100

    if utilization <= 30:
        category = "Relatively Low"
    elif utilization <= 50:
        category = "Moderate"
    else:
        category = "High"

    recommendations = tips(utilization, missed_payments, enquiries)

    conn = get_db()

    conn.execute("""
        INSERT INTO credit_records
        (user_id, credit_limit, outstanding, missed_payments,
         enquiries, utilization, category, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        credit_limit,
        outstanding,
        missed_payments,
        enquiries,
        utilization,
        category,
        datetime.now().isoformat(timespec="seconds")
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "utilization": round(utilization, 2),
        "category": category,
        "score": estimate(utilization, missed_payments, enquiries),
        "recommendations": recommendations
    })


# ========================================
# CREDIT ANALYSIS HISTORY API
# ========================================

@app.route("/api/history", methods=["GET"])
def get_history():

    if not logged_in():
        return jsonify({"error": "Please login first."}), 401

    conn = get_db()

    records = conn.execute("""
        SELECT * FROM credit_records
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    return jsonify([
        dict(r, score=estimate(r["utilization"], r["missed_payments"], r["enquiries"]))
        for r in records
    ])


@app.route("/api/simulate", methods=["POST"])
def simulate():

    if not logged_in():
        return jsonify({"error": "Please login first."}), 401

    data = request.get_json(silent=True) or {}

    try:
        utilization = float(data["utilization"])
        missed = int(data["missedPayments"])
        enquiries = int(data["enquiries"])
        if not 0 <= utilization <= 100 or missed < 0 or enquiries < 0:
            raise ValueError()
    except (ValueError, TypeError, KeyError, OverflowError):
        return jsonify({"error": "Please enter valid details."}), 400

    return jsonify({"score": estimate(utilization, missed, enquiries)})


# ========================================
# ADD PAYMENT API
# ========================================

@app.route("/api/payments", methods=["POST"])
def add_payment():

    if not logged_in():
        return jsonify({"error": "Please login first."}), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid payment details."}), 400

    try:
        payment_name = str(data["payment_name"]).strip()
        amount = float(data["amount"])
        due_date = str(data["due_date"])
        status = str(data["status"])

        datetime.strptime(due_date, "%Y-%m-%d")

        if not payment_name or len(payment_name) > 100:
            raise ValueError()

        if not math.isfinite(amount) or amount <= 0:
            raise ValueError()

        if status not in ["Paid", "Pending"]:
            raise ValueError()

    except (ValueError, TypeError, KeyError, OverflowError):
        return jsonify({"error": "Please enter valid payment details."}), 400

    conn = get_db()

    conn.execute("""
        INSERT INTO payments
        (user_id, payment_name, amount, due_date, status)
        VALUES (?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        payment_name,
        amount,
        due_date,
        status
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Payment added successfully!"
    }), 201


# ========================================
# VIEW PAYMENTS API
# ========================================

@app.route("/api/payments", methods=["GET"])
def get_payments():

    if not logged_in():
        return jsonify({"error": "Please login first."}), 401

    conn = get_db()

    payments = conn.execute("""
        SELECT * FROM payments
        WHERE user_id = ?
        ORDER BY due_date ASC
    """, (session["user_id"],)).fetchall()

    conn.close()

    return jsonify([dict(payment) for payment in payments])


# ========================================
# UPDATE PAYMENT STATUS API
# ========================================

@app.route("/api/payments/<int:payment_id>", methods=["PUT"])
def update_payment(payment_id):

    if not logged_in():
        return jsonify({"error": "Please login first."}), 401

    data = request.get_json(silent=True) or {}
    status = data.get("status")

    if status not in ["Paid", "Pending"]:
        return jsonify({"error": "Invalid payment status."}), 400

    conn = get_db()

    cursor = conn.execute("""
        UPDATE payments
        SET status = ?
        WHERE id = ? AND user_id = ?
    """, (
        status,
        payment_id,
        session["user_id"]
    ))

    conn.commit()
    updated = cursor.rowcount
    conn.close()

    if updated == 0:
        return jsonify({"error": "Payment not found."}), 404

    return jsonify({
        "message": "Payment status updated successfully!"
    })


# ========================================
# DELETE PAYMENT API
# ========================================

@app.route("/api/payments/<int:payment_id>", methods=["DELETE"])
def delete_payment(payment_id):

    if not logged_in():
        return jsonify({"error": "Please login first."}), 401

    conn = get_db()

    cursor = conn.execute("""
        DELETE FROM payments
        WHERE id = ? AND user_id = ?
    """, (
        payment_id,
        session["user_id"]
    ))

    conn.commit()
    deleted = cursor.rowcount
    conn.close()

    if deleted == 0:
        return jsonify({"error": "Payment not found."}), 404

    return jsonify({
        "message": "Payment deleted successfully!"
    })


# ========================================
# DASHBOARD SUMMARY API
# ========================================

@app.route("/api/dashboard", methods=["GET"])
def dashboard_summary():

    if not logged_in():
        return jsonify({"error": "Please login first."}), 401

    conn = get_db()

    total_analyses = conn.execute(
        "SELECT COUNT(*) FROM credit_records WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()[0]

    total_payments = conn.execute(
        "SELECT COUNT(*) FROM payments WHERE user_id = ?",
        (session["user_id"],)
    ).fetchone()[0]

    pending_payments = conn.execute(
        "SELECT COUNT(*) FROM payments WHERE user_id = ? AND status = 'Pending'",
        (session["user_id"],)
    ).fetchone()[0]

    paid_payments = conn.execute(
        "SELECT COUNT(*) FROM payments WHERE user_id = ? AND status = 'Paid'",
        (session["user_id"],)
    ).fetchone()[0]

    conn.close()

    return jsonify({
        "total_analyses": total_analyses,
        "total_payments": total_payments,
        "pending_payments": pending_payments,
        "paid_payments": paid_payments
    })


# ========================================
# RUN APPLICATION
# ========================================

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
