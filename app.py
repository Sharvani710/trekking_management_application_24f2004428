from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os

from config import Config
from models import db, User, Trek, Booking, StaffProfile

app = Flask(__name__, instance_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance'))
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

# ==========================================
# ADMIN DASHBOARD & MANAGEMENT ROUTES
# ==========================================

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    total_treks = Trek.query.count()
    total_users = User.query.filter_by(role='trekker').count()
    total_staff = User.query.filter_by(role='staff').count()
    total_bookings = Booking.query.count()
    
    # recent bookings: last 5 bookings
    recent_bookings = Booking.query.order_by(Booking.booking_date.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html',
                           total_treks=total_treks,
                           total_users=total_users,
                           total_staff=total_staff,
                           total_bookings=total_bookings,
                           recent_bookings=recent_bookings)


@app.route('/admin/treks')
@login_required
@admin_required
def admin_treks():
    q = request.args.get('q', '')
    if q:
        if q.isdigit():
            treks = Trek.query.filter((Trek.name.like(f'%{q}%')) | (Trek.id == int(q))).all()
        else:
            treks = Trek.query.filter(Trek.name.like(f'%{q}%')).all()
    else:
        treks = Trek.query.all()
        
    approved_staff = User.query.filter_by(role='staff').join(StaffProfile, User.id == StaffProfile.user_id).filter(StaffProfile.approval_status == 'Approved').all()
    
    return render_template('admin/treks.html', treks=treks, approved_staff=approved_staff, q=q)


@app.route('/admin/treks/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_trek():
    if request.method == 'POST':
        name = request.form.get('name')
        location = request.form.get('location')
        difficulty = request.form.get('difficulty')
        duration_days = request.form.get('duration_days')
        total_slots = request.form.get('total_slots')
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        price = request.form.get('price')
        description = request.form.get('description')
        
        if not all([name, location, difficulty, duration_days, total_slots, price]):
            flash('Please fill in all required fields.', 'danger')
            return render_template('admin/add_trek.html')
            
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else None
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str else None
            
            new_trek = Trek(
                name=name,
                location=location,
                difficulty=difficulty,
                duration_days=int(duration_days),
                total_slots=int(total_slots),
                available_slots=int(total_slots),
                start_date=start_date,
                end_date=end_date,
                price=float(price),
                description=description,
                status='Pending'
            )
            db.session.add(new_trek)
            db.session.commit()
            flash('Trek added successfully and is pending approval.', 'success')
            return redirect(url_for('admin_treks'))
        except Exception as e:
            flash(f'Error adding trek: {str(e)}', 'danger')
            return render_template('admin/add_trek.html')
            
    return render_template('admin/add_trek.html')


@app.route('/admin/treks/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_trek(id):
    trek = Trek.query.get_or_404(id)
    if request.method == 'POST':
        name = request.form.get('name')
        location = request.form.get('location')
        difficulty = request.form.get('difficulty')
        duration_days = request.form.get('duration_days')
        total_slots = request.form.get('total_slots')
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        price = request.form.get('price')
        description = request.form.get('description')
        
        if not all([name, location, difficulty, duration_days, total_slots, price]):
            flash('Please fill in all required fields.', 'danger')
            return render_template('admin/edit_trek.html', trek=trek)
            
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else None
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str else None
            
            old_total = trek.total_slots
            new_total = int(total_slots)
            slot_diff = new_total - old_total
            new_available = trek.available_slots + slot_diff
            
            if new_available < 0:
                flash('Cannot reduce total slots below currently booked slots.', 'danger')
                return render_template('admin/edit_trek.html', trek=trek)
                
            trek.name = name
            trek.location = location
            trek.difficulty = difficulty
            trek.duration_days = int(duration_days)
            trek.total_slots = new_total
            trek.available_slots = new_available
            trek.start_date = start_date
            trek.end_date = end_date
            trek.price = float(price)
            trek.description = description
            
            db.session.commit()
            flash('Trek updated successfully.', 'success')
            return redirect(url_for('admin_treks'))
        except Exception as e:
            flash(f'Error updating trek: {str(e)}', 'danger')
            return render_template('admin/edit_trek.html', trek=trek)
            
    return render_template('admin/edit_trek.html', trek=trek)


@app.route('/admin/treks/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_trek(id):
    trek = Trek.query.get_or_404(id)
    Booking.query.filter_by(trek_id=trek.id).delete()
    db.session.delete(trek)
    db.session.commit()
    flash('Trek and its associated bookings deleted successfully.', 'success')
    return redirect(url_for('admin_treks'))


@app.route('/admin/treks/approve/<int:id>', methods=['POST'])
@login_required
@admin_required
def approve_trek(id):
    trek = Trek.query.get_or_404(id)
    if trek.status == 'Pending':
        trek.status = 'Approved'
        db.session.commit()
        flash('Trek status set to Approved.', 'success')
    else:
        flash('Trek is not pending approval.', 'warning')
    return redirect(url_for('admin_treks'))


@app.route('/admin/treks/assign_staff/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def assign_staff(id):
    trek = Trek.query.get_or_404(id)
    approved_staff = User.query.filter_by(role='staff').join(StaffProfile, User.id == StaffProfile.user_id).filter(StaffProfile.approval_status == 'Approved').all()
    
    if request.method == 'POST':
        staff_id = request.form.get('staff_id')
        if staff_id:
            trek.assigned_staff_id = int(staff_id)
            if trek.status in ['Approved', 'Pending']:
                trek.status = 'Open'
            db.session.commit()
            flash('Staff assigned and trek set to Open.', 'success')
        else:
            trek.assigned_staff_id = None
            db.session.commit()
            flash('Staff assignment cleared.', 'success')
        return redirect(url_for('admin_treks'))
        
    return render_template('admin/assign_staff.html', trek=trek, approved_staff=approved_staff)


@app.route('/admin/users')
@login_required
@admin_required
def admin_users():
    q = request.args.get('q', '')
    query = User.query.filter_by(role='trekker')
    if q:
        if q.isdigit():
            query = query.filter((User.username.like(f'%{q}%')) | (User.full_name.like(f'%{q}%')) | (User.id == int(q)))
        else:
            query = query.filter((User.username.like(f'%{q}%')) | (User.full_name.like(f'%{q}%')))
            
    users = query.all()
    return render_template('admin/users.html', users=users, q=q)


@app.route('/admin/users/blacklist/<int:id>', methods=['POST'])
@login_required
@admin_required
def blacklist_user(id):
    user = User.query.get_or_404(id)
    user.is_blacklisted = not user.is_blacklisted
    db.session.commit()
    status_str = "blacklisted" if user.is_blacklisted else "unblacklisted"
    flash(f'User {user.username} {status_str} successfully.', 'success')
    return redirect(url_for('admin_users'))


@app.route('/admin/staff')
@login_required
@admin_required
def admin_staff():
    q = request.args.get('q', '')
    query = User.query.filter_by(role='staff').join(StaffProfile, User.id == StaffProfile.user_id)
    
    if q:
        if q.isdigit():
            query = query.filter((User.username.like(f'%{q}%')) | (User.full_name.like(f'%{q}%')) | (User.id == int(q)))
        else:
            query = query.filter((User.username.like(f'%{q}%')) | (User.full_name.like(f'%{q}%')))
            
    staff_members = query.all()
    return render_template('admin/staff.html', staff_members=staff_members, q=q)


@app.route('/admin/staff/approve/<int:id>', methods=['POST'])
@login_required
@admin_required
def approve_staff(id):
    staff_user = User.query.get_or_404(id)
    profile = StaffProfile.query.filter_by(user_id=staff_user.id).first()
    if profile:
        profile.approval_status = 'Approved'
        profile.approved_by = current_user.id
        staff_user.is_active = True
        db.session.commit()
        flash(f'Staff {staff_user.username} approved successfully.', 'success')
    else:
        flash('Staff profile not found.', 'danger')
    return redirect(url_for('admin_staff'))


@app.route('/admin/staff/reject/<int:id>', methods=['POST'])
@login_required
@admin_required
def reject_staff(id):
    staff_user = User.query.get_or_404(id)
    profile = StaffProfile.query.filter_by(user_id=staff_user.id).first()
    if profile:
        profile.approval_status = 'Rejected'
        db.session.commit()
        flash(f'Staff {staff_user.username} rejected.', 'warning')
    else:
        flash('Staff profile not found.', 'danger')
    return redirect(url_for('admin_staff'))


@app.route('/admin/staff/blacklist/<int:id>', methods=['POST'])
@login_required
@admin_required
def blacklist_staff(id):
    staff_user = User.query.get_or_404(id)
    staff_user.is_blacklisted = not staff_user.is_blacklisted
    db.session.commit()
    status_str = "blacklisted" if staff_user.is_blacklisted else "unblacklisted"
    flash(f'Staff {staff_user.username} {status_str} successfully.', 'success')
    return redirect(url_for('admin_staff'))


@app.route('/admin/bookings')
@login_required
@admin_required
def admin_bookings():
    trek_id = request.args.get('trek_id')
    status = request.args.get('status')
    
    query = Booking.query
    if trek_id:
        query = query.filter_by(trek_id=int(trek_id))
    if status:
        query = query.filter_by(status=status)
        
    bookings = query.order_by(Booking.booking_date.desc()).all()
    treks = Trek.query.all()
    
    return render_template('admin/bookings.html', bookings=bookings, treks=treks, selected_trek=trek_id, selected_status=status)

# ==========================================
# STAFF DASHBOARD & TREK MANAGEMENT ROUTES
# ==========================================

@app.route('/staff/dashboard')
@login_required
@staff_required
def staff_dashboard():
    assigned_treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()
    
    trek_stats = []
    for trek in assigned_treks:
        booking_count = Booking.query.filter_by(trek_id=trek.id, status='Booked').count()
        trek_stats.append({
            'trek': trek,
            'booking_count': booking_count
        })
        
    return render_template('staff/dashboard.html', trek_stats=trek_stats)


@app.route('/staff/my_treks')
@login_required
@staff_required
def staff_my_treks():
    assigned_treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()
    
    trek_data = []
    for trek in assigned_treks:
        booking_count = Booking.query.filter_by(trek_id=trek.id, status='Booked').count()
        allowed_statuses = ['Open', 'Closed', 'Completed']
        trek_data.append({
            'trek': trek,
            'booking_count': booking_count,
            'allowed_statuses': allowed_statuses
        })
        
    return render_template('staff/my_treks.html', trek_data=trek_data)


@app.route('/staff/trek/update/<int:id>', methods=['POST'])
@login_required
@staff_required
def staff_update_trek(id):
    trek = Trek.query.get_or_404(id)
    
    if trek.assigned_staff_id != current_user.id:
        abort(403)
        
    new_slots_str = request.form.get('available_slots')
    new_status = request.form.get('status')
    
    if not new_slots_str or not new_status:
        flash('All update fields are required.', 'danger')
        return redirect(url_for('staff_my_treks'))
        
    try:
        new_slots = int(new_slots_str)
        
        if new_slots < 0:
            flash('Available slots cannot be negative.', 'danger')
            return redirect(url_for('staff_my_treks'))
        if new_slots > trek.total_slots:
            flash(f'Available slots cannot exceed total slots ({trek.total_slots}).', 'danger')
            return redirect(url_for('staff_my_treks'))
            
        if new_status not in ['Open', 'Closed', 'Completed']:
            flash('Invalid status change requested.', 'danger')
            return redirect(url_for('staff_my_treks'))
            
        trek.available_slots = new_slots
        trek.status = new_status
        db.session.commit()
        
        flash(f'Trek "{trek.name}" updated successfully.', 'success')
    except ValueError:
        flash('Invalid value entered for slots.', 'danger')
    except Exception as e:
        flash(f'Error updating trek: {str(e)}', 'danger')
        
    return redirect(url_for('staff_my_treks'))


@app.route('/staff/participants/<int:trek_id>')
@login_required
@staff_required
def staff_participants(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    
    if trek.assigned_staff_id != current_user.id:
        abort(403)
        
    bookings = Booking.query.filter_by(trek_id=trek_id).all()
    return render_template('staff/participants.html', trek=trek, bookings=bookings)

# ==========================================
# TREKKER/USER DASHBOARD & BOOKING ROUTES
# ==========================================

@app.route('/user/dashboard')
@login_required
@trekker_required
def user_dashboard():
    active_bookings = Booking.query.filter_by(user_id=current_user.id, status='Booked').all()
    featured_treks = Trek.query.filter_by(status='Open').limit(3).all()
    return render_template('user/dashboard.html', active_bookings=active_bookings, featured_treks=featured_treks)


@app.route('/user/browse')
@login_required
@trekker_required
def user_browse():
    difficulty = request.args.get('difficulty', '')
    location = request.args.get('location', '')
    q = request.args.get('q', '')
    
    query = Trek.query.filter_by(status='Open')
    
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    if location:
        query = query.filter(Trek.location.like(f'%{location}%'))
    if q:
        query = query.filter(Trek.name.like(f'%{q}%'))
        
    treks = query.all()
    return render_template('user/browse_treks.html', treks=treks, difficulty=difficulty, location=location, q=q)


@app.route('/user/book/<int:trek_id>', methods=['POST'])
@login_required
@trekker_required
def book_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    
    if trek.status != 'Open':
        flash('This trek is not open for booking.', 'danger')
        return redirect(url_for('user_browse'))
        
    if trek.available_slots <= 0:
        flash('No slots available for this trek.', 'danger')
        return redirect(url_for('user_browse'))
        
    existing = Booking.query.filter_by(user_id=current_user.id, trek_id=trek_id, status='Booked').first()
    if existing:
        flash('You have already booked this trek.', 'warning')
        return redirect(url_for('user_my_bookings'))
        
    booking = Booking(
        user_id=current_user.id,
        trek_id=trek_id,
        status='Booked',
        payment_status='Pending'
    )
    
    trek.available_slots -= 1
    if trek.available_slots < 0:
        trek.available_slots = 0
        
    db.session.add(booking)
    db.session.commit()
    
    flash('Trek booked successfully! Your booking is pending payment.', 'success')
    return redirect(url_for('user_my_bookings'))


@app.route('/user/my_bookings')
@login_required
@trekker_required
def user_my_bookings():
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.booking_date.desc()).all()
    return render_template('user/my_bookings.html', bookings=bookings)


@app.route('/user/cancel/<int:booking_id>', methods=['POST'])
@login_required
@trekker_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    
    if booking.user_id != current_user.id:
        abort(403)
        
    if booking.status != 'Booked':
        flash('Cannot cancel this booking as it is already completed or cancelled.', 'danger')
        return redirect(url_for('user_my_bookings'))
        
    if booking.trek_ref.status == 'Completed':
        flash('Cannot cancel bookings for treks that have been completed.', 'danger')
        return redirect(url_for('user_my_bookings'))
        
    booking.status = 'Cancelled'
    booking.trek_ref.available_slots += 1
    if booking.trek_ref.available_slots > booking.trek_ref.total_slots:
        booking.trek_ref.available_slots = booking.trek_ref.total_slots
        
    db.session.commit()
    flash('Booking cancelled successfully.', 'success')
    return redirect(url_for('user_my_bookings'))


@app.route('/user/profile', methods=['GET', 'POST'])
@login_required
@trekker_required
def user_profile():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        change_password = request.form.get('change_password')
        
        if not email:
            flash('Email is required.', 'danger')
            return render_template('user/profile.html')
            
        other_user = User.query.filter(User.email == email, User.id != current_user.id).first()
        if other_user:
            flash('This email address is already registered by another user.', 'danger')
            return render_template('user/profile.html')
            
        current_user.full_name = full_name
        current_user.email = email
        current_user.phone = phone
        current_user.address = address
        
        if change_password:
            current_pass = request.form.get('current_password')
            new_pass = request.form.get('new_password')
            confirm_new_pass = request.form.get('confirm_new_password')
            
            if not current_pass or not new_pass or not confirm_new_pass:
                flash('All password fields are required to update password.', 'danger')
                return render_template('user/profile.html')
                
            if not check_password_hash(current_user.password_hash, current_pass):
                flash('Current password is incorrect.', 'danger')
                return render_template('user/profile.html')
                
            if new_pass != confirm_new_pass:
                flash('New passwords do not match.', 'danger')
                return render_template('user/profile.html')
                
            current_user.password_hash = generate_password_hash(new_pass)
            
        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('user_profile'))
        
    return render_template('user/profile.html')

# ==========================================
# ERROR HANDLERS
# ==========================================

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(403)
def forbidden_error(error):
    return render_template('403.html'), 403

if __name__ == '__main__':
    app.run(debug=True)
