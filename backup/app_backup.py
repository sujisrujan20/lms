from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, session
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta, date, timezone
import os
from models import db, User, Book, Author, Category, LocationRack, Issue
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Enhanced session configuration
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=3)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'info'
login_manager.session_protection = 'strong'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def init_database():
    """🔒 PERSISTENT DATABASE - NEVER LOSES YOUR DATA"""
    with app.app_context():
        db_path = os.path.abspath('library.db')
        db_exists = os.path.exists(db_path)
        
        # Always ensure tables exist (safe operation)
        db.create_all()
        
        # Only add default data if database is completely empty
        if not db_exists or User.query.count() == 0:
            print("🔄 First-time setup: Adding default users and data...")
            
            try:
                # Default users - ONLY if none exist
                if User.query.count() == 0:
                    default_users = [
                        User(username='admin', password=generate_password_hash('admin123'), name='Admin User', role='admin', roll_number='ADMIN001', mobile='9999999999'),
                        User(username='staff', password=generate_password_hash('staff123'), name='Staff Member', role='staff', roll_number='STAFF001', mobile='8888888888'),
                        User(username='ramesh', password=generate_password_hash('ramesh123'), name='Ramesh Kumar', role='student', roll_number='STU001', mobile='7777777777'),
                        User(username='priya', password=generate_password_hash('priya123'), name='Priya Sharma', role='student', roll_number='STU002', mobile='6666666666')
                    ]
                    db.session.add_all(default_users)
                    db.session.commit()
                
                # Default categories - ONLY if none exist
                if Category.query.count() == 0:
                    default_categories = [
                        Category(name='Fiction'), Category(name='Science'), Category(name='History'),
                        Category(name='Technology'), Category(name='Biography'), Category(name='Mathematics'),
                        Category(name='Literature'), Category(name='Philosophy')
                    ]
                    db.session.add_all(default_categories)
                    db.session.commit()
                
                # Default authors - ONLY if none exist
                if Author.query.count() == 0:
                    default_authors = [
                        Author(name='J.K. Rowling'), Author(name='Stephen Hawking'), Author(name='George Orwell'),
                        Author(name='Isaac Asimov'), Author(name='Agatha Christie'), Author(name='Albert Einstein'),
                        Author(name='William Shakespeare'), Author(name='Charles Dickens')
                    ]
                    db.session.add_all(default_authors)
                    db.session.commit()
                
                # Default location racks - ONLY if none exist
                if LocationRack.query.count() == 0:
                    default_racks = [
                        LocationRack(code='A-01'), LocationRack(code='A-02'), LocationRack(code='B-01'),
                        LocationRack(code='B-02'), LocationRack(code='C-01'), LocationRack(code='C-02'),
                        LocationRack(code='D-01'), LocationRack(code='D-02')
                    ]
                    db.session.add_all(default_racks)
                    db.session.commit()
                
                # Default books - ONLY if none exist
                if Book.query.count() == 0:
                    default_books = [
                        Book(title='Harry Potter and the Philosopher\'s Stone', author=1, category=1, location_rack=1, copies=5, available=4),
                        Book(title='A Brief History of Time', author=2, category=2, location_rack=2, copies=3, available=3),
                        Book(title='1984', author=3, category=1, location_rack=3, copies=4, available=4),
                        Book(title='Foundation', author=4, category=4, location_rack=4, copies=2, available=2),
                        Book(title='Murder on the Orient Express', author=5, category=1, location_rack=5, copies=3, available=2),
                        Book(title='The Theory of Relativity', author=6, category=2, location_rack=6, copies=2, available=2),
                        Book(title='Romeo and Juliet', author=7, category=7, location_rack=7, copies=4, available=4),
                        Book(title='A Tale of Two Cities', author=8, category=7, location_rack=8, copies=3, available=3)
                    ]
                    db.session.add_all(default_books)
                    db.session.commit()
                
                # Sample issues for demonstration
                if Issue.query.count() == 0:
                    sample_issues = [
                        Issue(book_id=1, user_id=3, issue_date=datetime.now(timezone.utc) - timedelta(days=5), due_date=datetime.now(timezone.utc) + timedelta(days=9), return_date=None, fine=0),
                        Issue(book_id=2, user_id=4, issue_date=datetime.now(timezone.utc) - timedelta(days=3), due_date=datetime.now(timezone.utc) + timedelta(days=11), return_date=None, fine=0)
                    ]
                    db.session.add_all(sample_issues)
                    db.session.commit()
                
                print("✅ Database initialized with default data!")
                
            except Exception as e:
                print(f"❌ Database initialization error: {e}")
                db.session.rollback()
        else:
            print("📚 Using existing database - ALL YOUR DATA IS PRESERVED!")

def redirect_user_to_dashboard():
    """Smart redirect based on user role"""
    if current_user.role == 'admin':
        return redirect(url_for('dashboard'))
    elif current_user.role == 'staff':
        return redirect(url_for('staff_dashboard'))
    else:
        return redirect(url_for('student_dashboard'))

# =================== CORE ROUTES ===================
@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        user_type = request.form.get('user_type', '').strip()
        
        if not all([username, password, user_type]):
            flash('Please fill all fields and select user type!', 'danger')
            return render_template('login.html')
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            if user.role != user_type:
                flash(f'Wrong user type! You are registered as {user.role.title()}.', 'danger')
                return render_template('login.html')
            
            login_user(user, remember=False)
            session.permanent = False
            flash(f'Welcome {user.name}! 🎉', 'success')
            
            return redirect_user_to_dashboard()
        else:
            flash('Invalid username or password! Please try again.', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    user_name = current_user.name if current_user.is_authenticated else 'User'
    logout_user()
    session.clear()
    flash(f'Goodbye {user_name}! You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

# =================== ADMIN DASHBOARD ===================
@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'admin':
        flash('🚫 Access denied! Admin privileges required.', 'danger')
        return redirect_user_to_dashboard()
    
    # Dashboard statistics
    total_books = Book.query.count()
    total_authors = Author.query.count()
    total_categories = Category.query.count()
    total_racks = LocationRack.query.count()
    total_users = User.query.count()
    issued_books = Issue.query.filter(Issue.return_date == None).count()
    
    current_time = datetime.now(timezone.utc)
    overdue_books = Issue.query.filter(Issue.return_date == None, Issue.due_date < current_time).count()
    returned_books = Issue.query.filter(Issue.return_date != None).count()
    
    # Calculate total fines
    total_fines = 0
    
    # Fines from returned books
    returned_with_fines = Issue.query.filter(Issue.return_date != None, Issue.fine > 0).all()
    for issue in returned_with_fines:
        total_fines += issue.fine
    
    # Fines from overdue books
    overdue_issues = Issue.query.filter(Issue.return_date == None, Issue.due_date < current_time).all()
    for issue in overdue_issues:
        days_late = (current_time.date() - issue.due_date.date()).days
        total_fines += days_late * 10
    
    return render_template('dashboard.html',
        total_books=total_books, total_authors=total_authors, total_categories=total_categories,
        total_racks=total_racks, total_users=total_users, issued_books=issued_books,
        overdue_books=overdue_books, returned_books=returned_books, total_fines=total_fines
    )

# =================== STUDENT DASHBOARD & ROUTES ===================
@app.route('/student_dashboard')
@login_required
def student_dashboard():
    if current_user.role != 'student':
        return redirect_user_to_dashboard()
    
    total_books_in_library = Book.query.count()
    books_taken = Issue.query.filter_by(user_id=current_user.id, return_date=None).all()
    books_taken_count = len(books_taken)
    books_returned_count = Issue.query.filter_by(user_id=current_user.id).filter(Issue.return_date != None).count()
    
    # Calculate days remaining for each book
    current_time = datetime.now(timezone.utc)
    for issue in books_taken:
        if issue.due_date > current_time:
            issue.days_remaining = (issue.due_date.date() - current_time.date()).days
        else:
            issue.days_remaining = -(current_time.date() - issue.due_date.date()).days
    
    return render_template('student_dashboard.html',
        total_books_in_library=total_books_in_library, books_taken=books_taken,
        books_taken_count=books_taken_count, books_returned_count=books_returned_count
    )

@app.route('/student_books_library')
@login_required
def student_books_library():
    if current_user.role != 'student':
        return redirect_user_to_dashboard()
    
    books = Book.query.all()
    total_count = len(books)
    available_count = sum(1 for book in books if book.available > 0)
    
    return render_template('student_books_library.html', 
        books=books, total_count=total_count, available_count=available_count
    )

@app.route('/student_books_taken')
@login_required
def student_books_taken():
    if current_user.role != 'student':
        return redirect_user_to_dashboard()
    
    books_taken = Issue.query.filter_by(user_id=current_user.id, return_date=None).all()
    current_time = datetime.now(timezone.utc)
    
    for issue in books_taken:
        if issue.due_date > current_time:
            issue.days_remaining = (issue.due_date.date() - current_time.date()).days
        else:
            issue.days_remaining = -(current_time.date() - issue.due_date.date()).days
    
    return render_template('student_books_taken.html', books_taken=books_taken)

@app.route('/student_books_returned')
@login_required
def student_books_returned():
    if current_user.role != 'student':
        return redirect_user_to_dashboard()
    
    books_returned = Issue.query.filter_by(user_id=current_user.id).filter(Issue.return_date != None).all()
    return render_template('student_books_returned.html', books_returned=books_returned)

@app.route('/student_location_racks')
@login_required
def student_location_racks():
    if current_user.role != 'student':
        return redirect_user_to_dashboard()
    
    racks = LocationRack.query.all()
    return render_template('student_location_racks.html', racks=racks)

@app.route('/student_rack_books/<int:rack_id>')
@login_required
def student_rack_books(rack_id):
    if current_user.role != 'student':
        return redirect_user_to_dashboard()
    
    rack = LocationRack.query.get_or_404(rack_id)
    books = Book.query.filter_by(location_rack=rack_id).all()
    return render_template('student_rack_books.html', rack=rack, books=books)

# =================== STAFF DASHBOARD & ROUTES ===================
@app.route('/staff_dashboard')
@login_required
def staff_dashboard():
    if current_user.role != 'staff':
        return redirect_user_to_dashboard()
    
    total_books_in_library = Book.query.count()
    books_taken = Issue.query.filter_by(user_id=current_user.id, return_date=None).all()
    books_taken_count = len(books_taken)
    books_returned_count = Issue.query.filter_by(user_id=current_user.id).filter(Issue.return_date != None).count()
    
    # Calculate days remaining
    current_time = datetime.now(timezone.utc)
    for issue in books_taken:
        if issue.due_date > current_time:
            issue.days_remaining = (issue.due_date.date() - current_time.date()).days
        else:
            issue.days_remaining = -(current_time.date() - issue.due_date.date()).days
    
    # Additional library statistics for staff
    total_issued_books = Issue.query.filter(Issue.return_date == None).count()
    total_overdue_books = Issue.query.filter(Issue.return_date == None, Issue.due_date < current_time).count()
    
    return render_template('staff_dashboard.html',
        total_books_in_library=total_books_in_library, books_taken=books_taken,
        books_taken_count=books_taken_count, books_returned_count=books_returned_count,
        total_issued_books=total_issued_books, total_overdue_books=total_overdue_books
    )

@app.route('/staff_books_library')
@login_required
def staff_books_library():
    if current_user.role != 'staff':
        return redirect_user_to_dashboard()
    
    books = Book.query.all()
    total_count = len(books)
    available_count = sum(1 for book in books if book.available > 0)
    
    return render_template('staff_books_library.html', 
        books=books, total_count=total_count, available_count=available_count
    )

@app.route('/staff_books_taken')
@login_required
def staff_books_taken():
    if current_user.role != 'staff':
        return redirect_user_to_dashboard()
    
    books_taken = Issue.query.filter_by(user_id=current_user.id, return_date=None).all()
    current_time = datetime.now(timezone.utc)
    
    for issue in books_taken:
        if issue.due_date > current_time:
            issue.days_remaining = (issue.due_date.date() - current_time.date()).days
        else:
            issue.days_remaining = -(current_time.date() - issue.due_date.date()).days
    
    return render_template('staff_books_taken.html', books_taken=books_taken)

@app.route('/staff_books_returned')
@login_required
def staff_books_returned():
    if current_user.role != 'staff':
        return redirect_user_to_dashboard()
    
    books_returned = Issue.query.filter_by(user_id=current_user.id).filter(Issue.return_date != None).all()
    return render_template('staff_books_returned.html', books_returned=books_returned)

@app.route('/staff_location_racks')
@login_required
def staff_location_racks():
    if current_user.role != 'staff':
        return redirect_user_to_dashboard()
    
    racks = LocationRack.query.all()
    return render_template('staff_location_racks.html', racks=racks)

@app.route('/staff_rack_books/<int:rack_id>')
@login_required
def staff_rack_books(rack_id):
    if current_user.role != 'staff':
        return redirect_user_to_dashboard()
    
    rack = LocationRack.query.get_or_404(rack_id)
    books = Book.query.filter_by(location_rack=rack_id).all()
    return render_template('staff_rack_books.html', rack=rack, books=books)

# =================== ADMIN MANAGEMENT ROUTES ===================
@app.route('/category', methods=['GET', 'POST'])
@login_required
def category():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    if request.method == 'POST':
        name = request.form.get('category_name', '').strip()
        if name:
            if not Category.query.filter_by(name=name).first():
                new_cat = Category(name=name)
                db.session.add(new_cat)
                db.session.commit()
                flash(f'✅ Category "{name}" added successfully!', 'success')
            else:
                flash(f'⚠️ Category "{name}" already exists!', 'warning')
        else:
            flash('❌ Please enter a category name!', 'danger')
    
    categories = Category.query.order_by(Category.name).all()
    return render_template('category.html', categories=categories)

@app.route('/author', methods=['GET', 'POST'])
@login_required
def author():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    if request.method == 'POST':
        name = request.form.get('author_name', '').strip()
        if name:
            if not Author.query.filter_by(name=name).first():
                new_author = Author(name=name)
                db.session.add(new_author)
                db.session.commit()
                flash(f'✅ Author "{name}" added successfully!', 'success')
            else:
                flash(f'⚠️ Author "{name}" already exists!', 'warning')
        else:
            flash('❌ Please enter an author name!', 'danger')
    
    authors = Author.query.order_by(Author.name).all()
    return render_template('author.html', authors=authors)

@app.route('/location_rack', methods=['GET', 'POST'])
@login_required
def location_rack():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    if request.method == 'POST':
        code = request.form.get('rack_code', '').strip().upper()
        if code:
            if not LocationRack.query.filter_by(code=code).first():
                new_rack = LocationRack(code=code)
                db.session.add(new_rack)
                db.session.commit()
                flash(f'✅ Location Rack "{code}" added successfully!', 'success')
            else:
                flash(f'⚠️ Location Rack "{code}" already exists!', 'warning')
        else:
            flash('❌ Please enter a rack code!', 'danger')
    
    racks = LocationRack.query.order_by(LocationRack.code).all()
    return render_template('location_rack.html', racks=racks)

@app.route('/books', methods=['GET', 'POST'])
@login_required
def books():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        author_id = request.form.get('author')
        category_id = request.form.get('category')
        location_rack_id = request.form.get('location_rack')
        copies = request.form.get('copies')
        
        if all([title, author_id, category_id, location_rack_id, copies]):
            try:
                copies = int(copies)
                new_book = Book(
                    title=title, author=int(author_id), category=int(category_id),
                    location_rack=int(location_rack_id), copies=copies, available=copies
                )
                db.session.add(new_book)
                db.session.commit()
                flash(f'✅ Book "{title}" added successfully with {copies} copies!', 'success')
            except ValueError:
                flash('❌ Please enter valid numbers for copies!', 'danger')
        else:
            flash('❌ Please fill all fields!', 'danger')
    
    books = Book.query.order_by(Book.title).all()
    authors = Author.query.order_by(Author.name).all()
    categories = Category.query.order_by(Category.name).all()
    racks = LocationRack.query.order_by(LocationRack.code).all()
    
    return render_template('books.html', 
        books=books, authors=authors, categories=categories, racks=racks
    )

@app.route('/users')
@login_required
def users():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    users = User.query.order_by(User.role, User.name).all()
    return render_template('users.html', users=users)

@app.route('/student_register', methods=['GET', 'POST'])
@login_required
def student_register():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        name = request.form.get('name', '').strip()
        roll_number = request.form.get('roll_number', '').strip()
        mobile = request.form.get('mobile', '').strip()
        
        if all([username, password, name, roll_number, mobile]):
            if User.query.filter_by(username=username).first():
                flash(f'❌ Username "{username}" already exists!', 'danger')
            elif User.query.filter_by(roll_number=roll_number).first():
                flash(f'❌ Roll number "{roll_number}" already exists!', 'danger')
            else:
                new_student = User(
                    username=username, password=generate_password_hash(password),
                    name=name, role='student', roll_number=roll_number, mobile=mobile
                )
                db.session.add(new_student)
                db.session.commit()
                flash(f'✅ Student "{name}" registered successfully!', 'success')
        else:
            flash('❌ Please fill all fields!', 'danger')
    
    students = User.query.filter_by(role='student').order_by(User.name).all()
    return render_template('student_register.html', students=students)

@app.route('/staff_register', methods=['GET', 'POST'])
@login_required
def staff_register():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        name = request.form.get('name', '').strip()
        roll_number = request.form.get('roll_number', '').strip()
        mobile = request.form.get('mobile', '').strip()
        
        if all([username, password, name, roll_number, mobile]):
            if User.query.filter_by(username=username).first():
                flash(f'❌ Username "{username}" already exists!', 'danger')
            elif User.query.filter_by(roll_number=roll_number).first():
                flash(f'❌ Staff ID "{roll_number}" already exists!', 'danger')
            else:
                new_staff = User(
                    username=username, password=generate_password_hash(password),
                    name=name, role='staff', roll_number=roll_number, mobile=mobile
                )
                db.session.add(new_staff)
                db.session.commit()
                flash(f'✅ Staff "{name}" registered successfully!', 'success')
        else:
            flash('❌ Please fill all fields!', 'danger')
    
    staff_members = User.query.filter_by(role='staff').order_by(User.name).all()
    return render_template('staff_register.html', staff_members=staff_members)

@app.route('/issue_book', methods=['GET', 'POST'])
@login_required
def issue_book():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    if request.method == 'POST':
        book_id = request.form.get('book_id')
        user_id = request.form.get('user_id')
        due_days = request.form.get('due_days', '14')
        
        if all([book_id, user_id, due_days]):
            try:
                book = Book.query.get_or_404(int(book_id))
                user = User.query.get_or_404(int(user_id))
                due_days = int(due_days)
                
                if book.available < 1:
                    flash(f'❌ No available copies of "{book.title}"!', 'danger')
                    return redirect(url_for('issue_book'))
                
                existing_issue = Issue.query.filter_by(book_id=book.id, user_id=user.id, return_date=None).first()
                if existing_issue:
                    flash(f'⚠️ {user.name} already has "{book.title}" issued!', 'warning')
                    return redirect(url_for('issue_book'))
                
                issue = Issue(
                    book_id=book.id, user_id=user.id,
                    due_date=datetime.now(timezone.utc) + timedelta(days=due_days)
                )
                book.available -= 1
                db.session.add(issue)
                db.session.commit()
                
                flash(f'✅ Book "{book.title}" issued to {user.name} for {due_days} days!', 'success')
                return redirect(url_for('issue_book'))
                
            except (ValueError, TypeError):
                flash('❌ Invalid input! Please check your selections.', 'danger')
        else:
            flash('❌ Please fill all fields!', 'danger')
    
    available_books = Book.query.filter(Book.available > 0).order_by(Book.title).all()
    eligible_users = User.query.filter(User.role.in_(['student', 'staff'])).order_by(User.name).all()
    current_issues = Issue.query.filter(Issue.return_date == None).order_by(Issue.issue_date.desc()).all()
    today = datetime.now(timezone.utc).date()  # ADD THIS LINE
    
    return render_template('issue_book.html', 
        books=available_books, users=eligible_users, current_issues=current_issues, today=today
    )

@app.route('/return_books')
@login_required
def return_books():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    issues = Issue.query.filter(Issue.return_date == None).all()
    today = datetime.now(timezone.utc).date()
    return render_template('return_books.html', issues=issues, today=today)

@app.route('/overdue_books')
@login_required
def overdue_books():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    current_time = datetime.now(timezone.utc)
    overdue_issues = Issue.query.filter(Issue.return_date == None, Issue.due_date < current_time).all()
    
    for issue in overdue_issues:
        days_late = (current_time.date() - issue.due_date.date()).days
        issue.current_fine = days_late * 10
    
    today = current_time.date()
    return render_template('overdue.html', issues=overdue_issues, today=today)

@app.route('/overdue')
@login_required
def overdue():
    return redirect(url_for('overdue_books'))

@app.route('/book_details')
@login_required
def book_details():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    books = Book.query.all()
    return render_template('book_details.html', books=books)

@app.route('/author_details')
@login_required
def author_details():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    authors = Author.query.all()
    return render_template('author_details.html', authors=authors)

@app.route('/returned_books')
@login_required
def returned_books():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    returned_issues = Issue.query.filter(Issue.return_date != None).all()
    today = datetime.now(timezone.utc).date()
    return render_template('returned_books.html', issues=returned_issues, today=today)

@app.route('/fine_management')
@login_required
def fine_management():
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    current_time = datetime.now(timezone.utc)
    fine_records = []
    
    returned_with_fines = Issue.query.filter(
        Issue.return_date != None,
        Issue.fine > 0
    ).all()
    
    for issue in returned_with_fines:
        days_late = (issue.return_date.date() - issue.due_date.date()).days if issue.return_date > issue.due_date else 0
        fine_records.append({
            'user_name': issue.user.name,
            'roll_number': issue.user.roll_number,
            'book_title': issue.book.title,
            'due_date': issue.due_date,
            'return_date': issue.return_date,
            'days_late': days_late,
            'fine_amount': issue.fine,
            'status': 'Returned with Fine',
            'issue_id': issue.id
        })
    
    overdue_issues = Issue.query.filter(
        Issue.return_date == None,
        Issue.due_date < current_time
    ).all()
    
    for issue in overdue_issues:
        days_late = (current_time.date() - issue.due_date.date()).days
        fine_amount = days_late * 10
        fine_records.append({
            'user_name': issue.user.name,
            'roll_number': issue.user.roll_number,
            'book_title': issue.book.title,
            'due_date': issue.due_date,
            'return_date': None,
            'days_late': days_late,
            'fine_amount': fine_amount,
            'status': 'Overdue (Pending Return)',
            'issue_id': issue.id
        })
    
    fine_records.sort(key=lambda x: x['fine_amount'], reverse=True)
    return render_template('fine_management.html', fine_records=fine_records)

@app.route('/rack_books/<int:rack_id>')
@login_required
def rack_books(rack_id):
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    rack = LocationRack.query.get_or_404(rack_id)
    books = Book.query.filter_by(location_rack=rack_id).all()
    return render_template('rack_books.html', rack=rack, books=books)

# =================== EDIT FUNCTIONALITY ROUTES ===================
@app.route('/edit_book/<int:book_id>', methods=['GET', 'POST'])
@login_required
def edit_book(book_id):
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    book = Book.query.get_or_404(book_id)
    
    if request.method == 'POST':
        book.title = request.form.get('title', '').strip()
        book.author = int(request.form.get('author'))
        book.category = int(request.form.get('category'))
        book.location_rack = int(request.form.get('location_rack'))
        book.copies = int(request.form.get('copies'))
        
        # Adjust available count if total copies changed
        current_issued = book.copies - book.available
        book.available = max(0, book.copies - current_issued)
        
        db.session.commit()
        flash(f'✅ Book "{book.title}" updated successfully!', 'success')
        return redirect(url_for('books'))
    
    authors = Author.query.order_by(Author.name).all()
    categories = Category.query.order_by(Category.name).all()
    racks = LocationRack.query.order_by(LocationRack.code).all()
    
    return render_template('edit_book.html', book=book, authors=authors, categories=categories, racks=racks)

@app.route('/edit_author/<int:author_id>', methods=['GET', 'POST'])
@login_required
def edit_author(author_id):
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    author = Author.query.get_or_404(author_id)
    
    if request.method == 'POST':
        new_name = request.form.get('author_name', '').strip()
        if new_name:
            # Check if name already exists (excluding current author)
            existing = Author.query.filter(Author.name == new_name, Author.id != author_id).first()
            if existing:
                flash(f'⚠️ Author name "{new_name}" already exists!', 'warning')
            else:
                author.name = new_name
                db.session.commit()
                flash(f'✅ Author updated to "{new_name}" successfully!', 'success')
                return redirect(url_for('author'))
        else:
            flash('❌ Please enter an author name!', 'danger')
    
    return render_template('edit_author.html', author=author)

@app.route('/edit_category/<int:category_id>', methods=['GET', 'POST'])
@login_required
def edit_category(category_id):
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    category = Category.query.get_or_404(category_id)
    
    if request.method == 'POST':
        new_name = request.form.get('category_name', '').strip()
        if new_name:
            # Check if name already exists (excluding current category)
            existing = Category.query.filter(Category.name == new_name, Category.id != category_id).first()
            if existing:
                flash(f'⚠️ Category name "{new_name}" already exists!', 'warning')
            else:
                category.name = new_name
                db.session.commit()
                flash(f'✅ Category updated to "{new_name}" successfully!', 'success')
                return redirect(url_for('category'))
        else:
            flash('❌ Please enter a category name!', 'danger')
    
    return render_template('edit_category.html', category=category)

@app.route('/edit_rack/<int:rack_id>', methods=['GET', 'POST'])
@login_required
def edit_rack(rack_id):
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    rack = LocationRack.query.get_or_404(rack_id)
    
    if request.method == 'POST':
        new_code = request.form.get('rack_code', '').strip().upper()
        if new_code:
            # Check if code already exists (excluding current rack)
            existing = LocationRack.query.filter(LocationRack.code == new_code, LocationRack.id != rack_id).first()
            if existing:
                flash(f'⚠️ Rack code "{new_code}" already exists!', 'warning')
            else:
                rack.code = new_code
                db.session.commit()
                flash(f'✅ Location Rack updated to "{new_code}" successfully!', 'success')
                return redirect(url_for('location_rack'))
        else:
            flash('❌ Please enter a rack code!', 'danger')
    
    return render_template('edit_rack.html', rack=rack)

@app.route('/edit_user/<int:user_id>', methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        user.name = request.form.get('name', '').strip()
        user.mobile = request.form.get('mobile', '').strip()
        new_username = request.form.get('username', '').strip()
        new_roll_number = request.form.get('roll_number', '').strip()
        
        # Check for duplicates (excluding current user)
        if User.query.filter(User.username == new_username, User.id != user_id).first():
            flash(f'❌ Username "{new_username}" already exists!', 'danger')
        elif User.query.filter(User.roll_number == new_roll_number, User.id != user_id).first():
            flash(f'❌ Roll number "{new_roll_number}" already exists!', 'danger')
        else:
            user.username = new_username
            user.roll_number = new_roll_number
            
            # Update password if provided
            new_password = request.form.get('password', '').strip()
            if new_password:
                user.password = generate_password_hash(new_password)
            
            db.session.commit()
            flash(f'✅ User "{user.name}" updated successfully!', 'success')
            return redirect(url_for('users'))
    
    return render_template('edit_user.html', user=user)

@app.route('/edit_issue/<int:issue_id>', methods=['GET', 'POST'])
@login_required
def edit_issue(issue_id):
    if current_user.role != 'admin':
        flash('🚫 Admin access required!', 'danger')
        return redirect_user_to_dashboard()
    
    issue = Issue.query.get_or_404(issue_id)
    
    if request.method == 'POST':
        new_due_date = request.form.get('due_date')
        if new_due_date:
            issue.due_date = datetime.strptime(new_due_date, '%Y-%m-%d')
            db.session.commit()
            flash(f'✅ Due date updated for "{issue.book.title}" successfully!', 'success')
            return redirect(url_for('issue_book'))
        else:
            flash('❌ Please select a due date!', 'danger')
    
    return render_template('edit_issue.html', issue=issue)

# =================== DELETE ROUTES ===================
@app.route('/delete_issue/<int:issue_id>')
@login_required
def delete_issue(issue_id):
    if current_user.role != 'admin':
        flash('🚫 Only admin can delete issue records!', 'danger')
        return redirect_user_to_dashboard()
    
    issue = Issue.query.get_or_404(issue_id)
    
    if issue.return_date is None:
        book = Book.query.get(issue.book_id)
        book.available += 1
    
    db.session.delete(issue)
    db.session.commit()
    flash('✅ Issue record deleted successfully!', 'success')
    return redirect(url_for('issue_book'))

@app.route('/delete_book/<int:book_id>')
@login_required
def delete_book(book_id):
    if current_user.role != 'admin':
        flash('🚫 Only admin can delete books!', 'danger')
        return redirect_user_to_dashboard()
    
    book = Book.query.get_or_404(book_id)
    
    active_issues = Issue.query.filter_by(book_id=book_id, return_date=None).count()
    if active_issues > 0:
        flash(f'❌ Cannot delete book "{book.title}" - it has {active_issues} active issues!', 'danger')
        return redirect(url_for('books'))
    
    db.session.delete(book)
    db.session.commit()
    flash(f'✅ Book "{book.title}" deleted successfully!', 'success')
    return redirect(url_for('books'))

@app.route('/delete_book_from_rack/<int:book_id>/<int:rack_id>')
@login_required
def delete_book_from_rack(book_id, rack_id):
    if current_user.role != 'admin':
        flash('🚫 Only admin can delete books!', 'danger')
        return redirect_user_to_dashboard()
    
    book = Book.query.get_or_404(book_id)
    
    active_issues = Issue.query.filter_by(book_id=book_id, return_date=None).count()
    if active_issues > 0:
        flash(f'❌ Cannot delete book "{book.title}" - it has {active_issues} active issues!', 'danger')
        return redirect(url_for('rack_books', rack_id=rack_id))
    
    db.session.delete(book)
    db.session.commit()
    flash(f'✅ Book "{book.title}" deleted successfully!', 'success')
    return redirect(url_for('rack_books', rack_id=rack_id))

@app.route('/delete_user/<int:user_id>')
@login_required
def delete_user(user_id):
    if current_user.role != 'admin':
        flash('🚫 Only admin can delete users!', 'danger')
        return redirect_user_to_dashboard()
    
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('❌ You cannot delete your own account!', 'danger')
        return redirect(url_for('users'))
    
    active_issues = Issue.query.filter_by(user_id=user_id, return_date=None).count()
    if active_issues > 0:
        flash(f'❌ Cannot delete user "{user.name}" - they have {active_issues} active book issues!', 'danger')
        return redirect(url_for('users'))
    
    unpaid_fines = Issue.query.filter_by(user_id=user_id).filter(Issue.fine > 0).count()
    if unpaid_fines > 0:
        flash(f'❌ Cannot delete user "{user.name}" - they have unpaid fines!', 'danger')
        return redirect(url_for('users'))
    
    db.session.delete(user)
    db.session.commit()
    flash(f'✅ User "{user.name}" deleted successfully!', 'success')
    return redirect(url_for('users'))

@app.route('/delete_author/<int:author_id>')
@login_required
def delete_author(author_id):
    if current_user.role != 'admin':
        flash('🚫 Only admin can delete authors!', 'danger')
        return redirect_user_to_dashboard()
    
    author = Author.query.get_or_404(author_id)
    
    book_count = Book.query.filter_by(author=author_id).count()
    if book_count > 0:
        flash(f'❌ Cannot delete author "{author.name}" - they have {book_count} books in the library!', 'danger')
        return redirect(url_for('author'))
    
    db.session.delete(author)
    db.session.commit()
    flash(f'✅ Author "{author.name}" deleted successfully!', 'success')
    return redirect(url_for('author'))

@app.route('/delete_category/<int:category_id>')
@login_required
def delete_category(category_id):
    if current_user.role != 'admin':
        flash('🚫 Only admin can delete categories!', 'danger')
        return redirect_user_to_dashboard()
    
    category = Category.query.get_or_404(category_id)
    
    book_count = Book.query.filter_by(category=category_id).count()
    if book_count > 0:
        flash(f'❌ Cannot delete category "{category.name}" - it has {book_count} books!', 'danger')
        return redirect(url_for('category'))
    
    db.session.delete(category)
    db.session.commit()
    flash(f'✅ Category "{category.name}" deleted successfully!', 'success')
    return redirect(url_for('category'))

@app.route('/delete_rack/<int:rack_id>')
@login_required
def delete_rack(rack_id):
    if current_user.role != 'admin':
        flash('🚫 Only admin can delete location racks!', 'danger')
        return redirect_user_to_dashboard()
    
    rack = LocationRack.query.get_or_404(rack_id)
    
    book_count = Book.query.filter_by(location_rack=rack_id).count()
    if book_count > 0:
        flash(f'❌ Cannot delete rack "{rack.code}" - it has {book_count} books!', 'danger')
        return redirect(url_for('location_rack'))
    
    db.session.delete(rack)
    db.session.commit()
    flash(f'✅ Location Rack "{rack.code}" deleted successfully!', 'success')
    return redirect(url_for('location_rack'))

@app.route('/return/<int:issue_id>')
@login_required
def return_book(issue_id):
    if current_user.role != 'admin':
        flash('🚫 Access denied! Admin access required.', 'danger')
        return redirect_user_to_dashboard()
    
    issue = Issue.query.get_or_404(issue_id)
    
    if issue.return_date is not None:
        flash("ℹ️ This book is already returned.", "info")
        return redirect(url_for('issue_book'))
    
    current_time = datetime.now(timezone.utc)
    if issue.due_date < current_time:
        days_late = (current_time.date() - issue.due_date.date()).days
        issue.fine = days_late * 10
        flash(f"⚠️ Book returned with fine: Rs. {issue.fine} for {days_late} days late", "warning")
    else:
        flash("✅ Book returned on time. No fine applied.", "success")
    
    issue.return_date = current_time
    book = Book.query.get(issue.book_id)
    book.available += 1
    db.session.commit()
    flash(f'✅ Book "{book.title}" returned successfully!', 'success')
    return redirect(url_for('issue_book'))

if __name__ == '__main__':
    init_database()
    print("🚀 Library Management System is starting...")
    print("📚 Database is persistent - your data will never be lost!")
    print("🌐 Access your system at: http://127.0.0.1:5000")
    print("👤 Login credentials:")
    print("   Admin: admin / admin123")
    print("   Staff: staff / staff123") 
    print("   Student: ramesh / ramesh123")
    app.run(debug=True, host='127.0.0.1', port=5000)
