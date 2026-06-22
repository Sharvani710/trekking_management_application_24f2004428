from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os

from config import Config
from models import db, User, Trek, Booking, StaffProfile

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Custom decorators
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def staff_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'staff':
            flash('Staff access required.', 'danger')
            return redirect(url_for('login'))
        if current_user.is_blacklisted:
            logout_user()
            flash('Your account has been blacklisted. Contact admin.', 'danger')
            return redirect(url_for('login'))
        profile = StaffProfile.query.filter_by(user_id=current_user.id).first()
        if not profile or profile.approval_status != 'Approved':
            return redirect(url_for('pending_approval'))
        return f(*args, **kwargs)
    return decorated_function

def trekker_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'trekker':
            flash('Trekker access required.', 'danger')
            return redirect(url_for('login'))
        if current_user.is_blacklisted:
            logout_user()
            flash('Your account has been blacklisted. Contact admin.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# ==========================================
# AUTHENTICATION ROUTES
# ==========================================

@app.route('/')
def index():
    if not current_user.is_authenticated:
        return redirect(url_for('login'))
    if current_user.role == 'admin':
        return redirect(url_for('admin_dashboard'))
    elif current_user.role == 'staff':
        profile = StaffProfile.query.filter_by(user_id=current_user.id).first()
        if profile and profile.approval_status == 'Approved':
            return redirect(url_for('staff_dashboard'))
        else:
            return redirect(url_for('pending_approval'))
    elif current_user.role == 'trekker':
        return redirect(url_for('user_dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if not user:
            flash('Invalid credentials', 'danger')
            return render_template('auth/login.html')
            
        if user.is_blacklisted:
            flash('Your account has been blacklisted. Contact admin.', 'danger')
            return render_template('auth/login.html')
            
        if not check_password_hash(user.password_hash, password):
            flash('Invalid credentials', 'danger')
            return render_template('auth/login.html')
            
        login_user(user)
        flash(f'Welcome back, {user.full_name or user.username}!', 'success')
        return redirect(url_for('index'))
        
    return render_template('auth/login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully', 'success')
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        role = request.form.get('role')
        
        # Validations
        if not all([username, email, password, confirm_password, role]):
            flash('All required fields must be filled.', 'danger')
            return render_template('auth/register.html')
            
        if role not in ['staff', 'trekker']:
            flash('Invalid role selected.', 'danger')
            return render_template('auth/register.html')
            
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')
            
        if User.query.filter_by(username=username).first():
            flash('Username is already taken.', 'danger')
            return render_template('auth/register.html')
            
        if User.query.filter_by(email=email).first():
            flash('Email is already registered.', 'danger')
            return render_template('auth/register.html')
            
        new_user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            role=role,
            full_name=full_name,
            phone=phone,
            is_active=True
        )
        db.session.add(new_user)
        db.session.commit()
        
        if role == 'staff':
            staff_prof = StaffProfile(
                user_id=new_user.id,
                bio='New staff member.',
                experience_years=0,
                approval_status='Pending'
            )
            db.session.add(staff_prof)
            db.session.commit()
            
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
        
    return render_template('auth/register.html')


@app.route('/pending_approval')
@login_required
def pending_approval():
    if current_user.role != 'staff':
        return redirect(url_for('index'))
    profile = StaffProfile.query.filter_by(user_id=current_user.id).first()
    if profile and profile.approval_status == 'Approved':
        return redirect(url_for('index'))
    return render_template('pending_approval.html')


# ==========================================
# STUB VIEWS (To prevent BuildErrors before implementing other milestones)
# ==========================================

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    return "Admin Dashboard Stub - Milestone 2"

@app.route('/staff/dashboard')
@login_required
@staff_required
def staff_dashboard():
    return "Staff Dashboard Stub - Milestone 2"

@app.route('/user/dashboard')
@login_required
@trekker_required
def user_dashboard():
    return "User Dashboard Stub - Milestone 2"

if __name__ == '__main__':
    app.run(debug=True)
