from flask import Flask, render_template, request, redirect, session, url_for
import random
import sqlite3
import os
import bcrypt
import mysql.connector
import psycopg2
from psycopg2.extras import RealDictCursor
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "secret123")

# ✅ Database Configuration (Environment Driven)
DB_TYPE = os.getenv("DB_TYPE", "sqlite") # 'mysql', 'postgresql', or 'sqlite'
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "flask_app")
DB_PORT = os.getenv("DB_PORT", "3306")

def get_db_connection():
    if DB_TYPE == "mysql":
        # ... (existing mysql logic)
        retries = 10
        delay = 3
        last_error = None
        while retries > 0:
            try:
                conn = mysql.connector.connect(
                    host=DB_HOST,
                    user=DB_USER,
                    password=DB_PASSWORD,
                    database=DB_NAME,
                    port=int(DB_PORT)
                )
                return conn
            except mysql.connector.Error as e:
                last_error = str(e)
                print(f"Waiting for MySQL at {DB_HOST}:{DB_PORT}... ({retries} retries left)")
                time.sleep(delay)
                retries -= 1
        raise Exception(f"Could not connect to MySQL: {last_error}")
    
    elif DB_TYPE == "postgresql":
        # Aurora PostgreSQL logic
        retries = 10
        delay = 3
        last_error = None
        while retries > 0:
            try:
                conn = psycopg2.connect(
                    host=DB_HOST,
                    user=DB_USER,
                    password=DB_PASSWORD,
                    dbname=DB_NAME,
                    port=int(DB_PORT)
                )
                return conn
            except Exception as e:
                last_error = str(e)
                print(f"Waiting for PostgreSQL at {DB_HOST}:{DB_PORT}... ({retries} retries left)")
                time.sleep(delay)
                retries -= 1
        raise Exception(f"Could not connect to PostgreSQL: {last_error}")
        
    else:
        # SQLite logic
        DB_PATH = "flask_app.db"
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

# Initialize Database
def init_db():
    if DB_TYPE == "mysql":
        # ... (existing mysql init logic)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(255) NOT NULL,
                password VARCHAR(255) NOT NULL
            )
        """)
        conn.commit()
        cursor.close()
        conn.close()
    elif DB_TYPE == "postgresql":
        # PostgreSQL init logic
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(255) NOT NULL,
                password VARCHAR(255) NOT NULL
            )
        """)
        conn.commit()
        cursor.close()
        conn.close()
    else:
        DB_PATH = "flask_app.db"
        if not os.path.exists(DB_PATH):
            conn = get_db_connection()
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    password TEXT NOT NULL
                )
            """)
            conn.commit()
            conn.close()

init_db()

# HELPER: Get row dictionary
def get_row_dict(row):
    if DB_TYPE == "mysql":
        return row # mysql returns tuples by default, but we can fix this
    return row # sqlite with row_factory returns Row objects

# REGISTER
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # 🔐 HASH PASSWORD
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        hashed_str = hashed.decode('utf-8')

        conn = get_db_connection()
        cursor = conn.cursor() if DB_TYPE in ["mysql", "postgresql"] else conn
        
        if DB_TYPE == "mysql":
            cursor.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (username, hashed_str))
            conn.commit()
            cursor.close()
        elif DB_TYPE == "postgresql":
            cursor.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (username, hashed_str))
            conn.commit()
            cursor.close()
        else:
            cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, hashed_str))
            conn.commit()
        
        conn.close()
        return redirect(url_for('login'))

    return render_template("register.html")

# LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        
        if DB_TYPE == "mysql":
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
            user = cursor.fetchone()
            cursor.close()
        elif DB_TYPE == "postgresql":
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
            user = cursor.fetchone()
            cursor.close()
        else:
            cursor = conn
            user = cursor.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        
        conn.close()

        if user:
            stored_password = user['password']

            # 🔐 CHECK HASH
            if bcrypt.checkpw(password.encode('utf-8'), stored_password.encode('utf-8')):
                session['user'] = username
                return redirect(url_for('dashboard'))
        
        return render_template("login.html", error="Invalid Credentials")

    return render_template("login.html")

# DASHBOARD
@app.route('/dashboard')
def dashboard():
    if 'user' in session:
        return render_template("dashboard.html", user=session['user'])
    return redirect(url_for('login'))

# VIEW ALL USERS
@app.route('/users')
def users():
    conn = get_db_connection()
    
    if DB_TYPE == "mysql":
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users")
        all_users = cursor.fetchall()
        cursor.close()
    elif DB_TYPE == "postgresql":
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT * FROM users")
        all_users = cursor.fetchall()
        cursor.close()
    else:
        all_users = conn.execute("SELECT * FROM users").fetchall()
    
    conn.close()
    return render_template("users.html", users=all_users)

# OTP FEATURE
@app.route('/otp')
def otp():
    if 'user' in session:
        otp_value = random.randint(100000, 999999)
        return render_template("dashboard.html", user=session['user'], otp=otp_value)
    return redirect(url_for('login'))

# LOGOUT
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

# RUN
if __name__ == '__main__':
    app.run(debug=True, port=5001)