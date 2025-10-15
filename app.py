from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# Dynamic database path
def get_db_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'library.db')

# Initialize database with schema
def init_db():
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()

    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'student',
            name TEXT,
            mobile TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # Categories table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # Authors table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS authors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            bio TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # Location racks
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS location_racks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rack_number TEXT UNIQUE NOT NULL,
            section TEXT NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Books table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author_id INTEGER,
            category_id INTEGER,
            location_rack_id INTEGER,
            isbn TEXT UNIQUE,
            total_copies INTEGER DEFAULT 1,
            available_copies INTEGER DEFAULT 1,
            publication_year INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (author_id) REFERENCES authors(id),
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (location_rack_id) REFERENCES location_racks(id)
        )
    ''')

    # Book issues
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS book_issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            book_id INTEGER,
            issue_date DATE NOT NULL,
            due_date DATE NOT NULL,
            return_date DATE,
            fine_amount DECIMAL(10,2) DEFAULT 0.0,
            status TEXT DEFAULT 'issued',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (book_id) REFERENCES books(id)
        )
    ''')

    # Seed admin user if not exists
    cursor.execute("SELECT * FROM users WHERE role='admin'")
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (username, email, password, role, name, mobile) VALUES (?, ?, ?, ?, ?, ?)",
                       ('admin', 'admin@library.com', generate_password_hash('admin123'), 'admin', 'Admin User', '9999999999'))
    # Insert sample data
    insert_sample_data(cursor)

    conn.commit()
    conn.close()

def insert_sample_data(cursor):
    # categories
    categories = [
        ('Fiction', 'Fictional books and novels'),
        ('Science', 'Scientific and educational books'),
        ('History', 'History books'),
        ('Technology', 'Tech and programming books'),
        ('Literature', 'Classic literature')
    ]
    for name, desc in categories:
        cursor.execute('INSERT OR IGNORE INTO categories (name, description) VALUES (?, ?)', (name, desc))
    # authors
    authors = [
        ('J.K. Rowling', 'Harry Potter author'),
        ('Stephen Hawking', 'Physicist'),
        ('George Orwell', 'Author of 1984'),
        ('Agatha Christie', 'Detective Novels'),
        ('Isaac Asimov', 'Science Fiction')
    ]
    for name, bio in authors:
        cursor.execute('INSERT OR IGNORE INTO authors (name, bio) VALUES (?, ?)', (name, bio))
    # racks
    racks = [
        ('A1', 'Fiction', 'First floor, fiction'),
        ('B1', 'Science', 'Ground floor, science'),
        ('C1', 'History', 'Second floor, history'),
        ('D1', 'Technology', 'First floor, tech'),
        ('E1', 'Literature', 'Second floor, literature')
    ]
    for rack_no, section, desc in racks:
        cursor.execute('INSERT OR IGNORE INTO location_racks (rack_number, section, description) VALUES (?, ?, ?)', (rack_no, section, desc))
    # sample books
    cursor.execute('SELECT id FROM authors LIMIT 1')
    auth_id = cursor.fetchone()[0]
    cursor.execute('SELECT id FROM categories LIMIT 1')
    cat_id = cursor.fetchone()[0]

# Home route
@app.route('/')
def home():
    return redirect(url_for('login'))

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        conn = sqlite3.connect(get_db_path())
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cursor.fetchone()
        conn.close()
        if user and check_password_hash(user[3], password):
            session['user_id'] = user[0]
            session['role'] = user[4]
            if user[4] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid credentials', 'danger')
    return render_template('login.html')

# Registration route
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        role = request.form.get('role', 'student')
        conn = sqlite3.connect(get_db_path())
        cursor = conn.cursor()
        try:
            cursor.execute('INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)',
                           (username, email, generate_password_hash(password), role))
            conn.commit()
            flash('Registration successful. Login now.', 'success')
        except sqlite3.IntegrityError:
            flash('Username or email exists.', 'danger')
        conn.close()
    return render_template('register.html')

# Admin dashboard
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    stats = {
        'total_books': cursor.execute('SELECT COUNT(*) FROM books').fetchone()[0],
        'total_authors': cursor.execute('SELECT COUNT(*) FROM authors').fetchone()[0],
        'total_categories': cursor.execute('SELECT COUNT(*) FROM categories').fetchone()[0],
        'total_racks': cursor.execute('SELECT COUNT(*) FROM location_racks').fetchone()[0],
        'current_issues': cursor.execute("SELECT COUNT(*) FROM book_issues WHERE status='issued'").fetchone()[0],
        'overdue_books': cursor.execute("SELECT COUNT(*) FROM book_issues WHERE due_date < date('now') AND status='issued'").fetchone()[0],
        'returned_books': cursor.execute("SELECT COUNT(*) FROM book_issues WHERE status='returned'").fetchone()[0],
        'total_fines': cursor.execute("SELECT COALESCE(SUM(fine_amount),0) FROM book_issues WHERE fine_amount > 0").fetchone()[0]
    }
    conn.close()
    return render_template('admin_dashboard.html', stats=stats)

# Run app
if __name__ == '__main__':
    init_db()
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
