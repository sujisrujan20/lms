from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime, timedelta
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

# Database initialization
def init_db():
    conn = sqlite3.connect('library.db')
    cursor = conn.cursor()
    
    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'student',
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
    
    # Location Racks table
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
            FOREIGN KEY (author_id) REFERENCES authors (id),
            FOREIGN KEY (category_id) REFERENCES categories (id),
            FOREIGN KEY (location_rack_id) REFERENCES location_racks (id)
        )
    ''')
    
    # Book Issues table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS book_issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            book_id INTEGER,
            issue_date DATE NOT NULL,
            due_date DATE NOT NULL,
            return_date DATE,
            fine_amount DECIMAL(10,2) DEFAULT 0.00,
            status TEXT DEFAULT 'issued',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (book_id) REFERENCES books (id)
        )
    ''')
    
    # Create default admin user
    cursor.execute("SELECT * FROM users WHERE role = 'admin'")
    if not cursor.fetchone():
        admin_password = generate_password_hash('admin123')
        cursor.execute('''
            INSERT INTO users (username, email, password, role)
            VALUES (?, ?, ?, ?)
        ''', ('admin', 'admin@library.com', admin_password, 'admin'))
    
    # Insert sample data
    insert_sample_data(cursor)
    
    conn.commit()
    conn.close()

def insert_sample_data(cursor):
    # Sample categories
    categories = [
        ('Fiction', 'Fictional books and novels'),
        ('Science', 'Scientific and educational books'),
        ('History', 'Historical books and documentaries'),
        ('Technology', 'Technology and programming books'),
        ('Literature', 'Classic literature and poetry')
    ]
    
    for category in categories:
        cursor.execute('INSERT OR IGNORE INTO categories (name, description) VALUES (?, ?)', category)
    
    # Sample authors
    authors = [
        ('J.K. Rowling', 'British author best known for Harry Potter series'),
        ('Stephen Hawking', 'Theoretical physicist and cosmologist'),
        ('George Orwell', 'English novelist and journalist'),
        ('Agatha Christie', 'English writer known for detective novels'),
        ('Isaac Asimov', 'American writer and professor of biochemistry')
    ]
    
    for author in authors:
        cursor.execute('INSERT OR IGNORE INTO authors (name, bio) VALUES (?, ?)', author)
    
    # Sample location racks
    racks = [
        ('A1', 'Fiction Section', 'First floor fiction books'),
        ('B1', 'Science Section', 'Ground floor science books'),
        ('C1', 'History Section', 'Second floor history books'),
        ('D1', 'Technology Section', 'First floor technology books'),
        ('E1', 'Literature Section', 'Second floor literature books')
    ]
    
    for rack in racks:
        cursor.execute('INSERT OR IGNORE INTO location_racks (rack_number, section, description) VALUES (?, ?, ?)', rack)

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect('library.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        
        if user and check_password_hash(user[3], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['role'] = user[4]
            
            if user[4] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        role = request.form.get('role', 'student')
        
        hashed_password = generate_password_hash(password)
        
        conn = sqlite3.connect('library.db')
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO users (username, email, password, role)
                VALUES (?, ?, ?, ?)
            ''', (username, email, hashed_password, role))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username or email already exists', 'error')
        finally:
            conn.close()
    
    return render_template('register.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('library.db')
    cursor = conn.cursor()
    
    # Get statistics
    cursor.execute('SELECT COUNT(*) FROM books')
    total_books = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM authors')
    total_authors = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM categories')
    total_categories = cursor.fetchone()[0]
    
    cursor.execute('SELECT COUNT(*) FROM location_racks')
    total_racks = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM book_issues WHERE status = 'issued'")
    current_issues = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM book_issues WHERE due_date < date('now') AND status = 'issued'")
    overdue_books = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM book_issues WHERE status = 'returned'")
    returned_books = cursor.fetchone()[0]
    
    cursor.execute("SELECT COALESCE(SUM(fine_amount), 0) FROM book_issues WHERE fine_amount > 0")
    total_fines = cursor.fetchone()[0]
    
    conn.close()
    
    stats = {
        'total_books': total_books,
        'total_authors': total_authors,
        'total_categories': total_categories,
        'total_racks': total_racks,
        'current_issues': current_issues,
        'overdue_books': overdue_books,
        'returned_books': returned_books,
        'total_fines': total_fines
    }
    
    return render_template('admin_dashboard.html', stats=stats)

@app.route('/admin/books')
def admin_books():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('library.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT b.*, a.name as author_name, c.name as category_name, lr.rack_number
        FROM books b
        LEFT JOIN authors a ON b.author_id = a.id
        LEFT JOIN categories c ON b.category_id = c.id
        LEFT JOIN location_racks lr ON b.location_rack_id = lr.id
        ORDER BY b.created_at DESC
    ''')
    books = cursor.fetchall()
    conn.close()
    
    return render_template('admin_books.html', books=books)

@app.route('/admin/authors')
def admin_authors():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('library.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM authors ORDER BY created_at DESC')
    authors = cursor.fetchall()
    conn.close()
    
    return render_template('admin_authors.html', authors=authors)

@app.route('/admin/categories')
def admin_categories():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('library.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM categories ORDER BY created_at DESC')
    categories = cursor.fetchall()
    conn.close()
    
    return render_template('admin_categories.html', categories=categories)

@app.route('/admin/location-racks')
def admin_location_racks():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('library.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM location_racks ORDER BY created_at DESC')
    racks = cursor.fetchall()
    conn.close()
    
    return render_template('admin_location_racks.html', racks=racks)

@app.route('/admin/issued-books')
def admin_issued_books():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('library.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT bi.*, u.username, b.title, b.isbn
        FROM book_issues bi
        JOIN users u ON bi.user_id = u.id
        JOIN books b ON bi.book_id = b.id
        WHERE bi.status = 'issued'
        ORDER BY bi.issue_date DESC
    ''')
    issued_books = cursor.fetchall()
    conn.close()
    
    return render_template('admin_issued_books.html', issued_books=issued_books)

@app.route('/admin/overdue-books')
def admin_overdue_books():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('library.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT bi.*, u.username, b.title, b.isbn
        FROM book_issues bi
        JOIN users u ON bi.user_id = u.id
        JOIN books b ON bi.book_id = b.id
        WHERE bi.status = 'issued' AND bi.due_date < date('now')
        ORDER BY bi.due_date ASC
    ''')
    overdue_books = cursor.fetchall()
    conn.close()
    
    return render_template('admin_overdue_books.html', overdue_books=overdue_books)

@app.route('/admin/returned-books')
def admin_returned_books():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('library.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT bi.*, u.username, b.title, b.isbn
        FROM book_issues bi
        JOIN users u ON bi.user_id = u.id
        JOIN books b ON bi.book_id = b.id
        WHERE bi.status = 'returned'
        ORDER BY bi.return_date DESC
    ''')
    returned_books = cursor.fetchall()
    conn.close()
    
    return render_template('admin_returned_books.html', returned_books=returned_books)

@app.route('/admin/users')
def admin_users():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))
    
    conn = sqlite3.connect('library.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
    users = cursor.fetchall()
    conn.close()
    
    return render_template('admin_users.html', users=users)

@app.route('/student/dashboard')
def student_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    return render_template('student_dashboard.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
