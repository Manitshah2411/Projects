import os
import secrets
from PIL import Image
from flask import render_template, url_for, flash, redirect, Blueprint, current_app, request, abort
from flask_login import login_user, current_user, logout_user, login_required
from app.extensions import db, bcrypt, socketio
from app.models.user import User, Salon, Appointment, PageContent, Review, Service
from app.forms import (SignUpForm, LoginForm, SalonForm, EditAboutForm, 
                       BookingForm, ReviewForm, ProfileForm, ServiceForm)
from datetime import datetime, timedelta, timezone, date
from sqlalchemy import func
from functools import wraps

# Create the Blueprint for all our routes
main = Blueprint('main', __name__)


# =============================================
# DECORATORS & HELPER FUNCTIONS
# =============================================

def logout_required(f):
    """Decorator to ensure a user is logged out before accessing a page."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.is_authenticated:
            if current_user.role == 'customer':
                return redirect(url_for('main.customer_dashboard'))
            else:
                return redirect(url_for('main.admin_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def save_picture(form_picture, folder):
    """Saves an uploaded picture to a specified folder with a random filename."""
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(current_app.root_path, f'static/{folder}', picture_fn)
    os.makedirs(os.path.dirname(picture_path), exist_ok=True)
    
    output_size = (500, 500)
    i = Image.open(form_picture)
    i.thumbnail(output_size)
    i.save(picture_path)
    return picture_fn


# =============================================
# STATIC & AUTHENTICATION ROUTES
# =============================================

@main.route("/")
@main.route("/home")
def home():
    """Renders the home page, redirecting logged-in users to their dashboard."""
    if current_user.is_authenticated:
        return redirect(url_for('main.customer_dashboard' if current_user.role == 'customer' else 'main.admin_dashboard'))
    return render_template('home.html')

@main.route('/about')
@logout_required
def about_us():
    """Renders the editable 'About Us' page."""
    page = PageContent.query.filter_by(page_name='about_us').first()
    if not page:
        page = PageContent(page_name='about_us', title='About BarberQ', content='Welcome to BarberQ! This is the default content.')
        db.session.add(page)
        db.session.commit()
    return render_template('about_us.html', title='About Us', page=page)

@main.route("/signup", methods=['GET', 'POST'])
def signup():
    """Handles user registration."""
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    form = SignUpForm()
    if form.validate_on_submit():
        hashed_password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        user = User(username=form.username.data, email=form.email.data, password_hash=hashed_password, role=form.role.data)
        db.session.add(user)
        db.session.commit()
        flash('Your account has been created! You can now log in.', 'success')
        return redirect(url_for('main.signin'))
    return render_template('signup.html', title='Sign Up', form=form)

@main.route("/signin", methods=['GET', 'POST'])
def signin():
    """Handles user login."""
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password_hash, form.password.data):
            login_user(user, remember=True)
            next_page = request.args.get('next')
            if user.role == 'customer':
                return redirect(next_page or url_for('main.customer_dashboard'))
            else:
                return redirect(next_page or url_for('main.admin_dashboard'))
        else:
            flash('Login Unsuccessful. Please check email and password.', 'danger')
    return render_template('signin.html', title='Sign In', form=form)

@main.route("/logout")
@login_required
def logout():
    """Handles user logout."""
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('main.home'))


# =============================================
# CUSTOMER ROUTES
# =============================================

@main.route("/dashboard/customer")
@login_required
def customer_dashboard():
    """Displays the customer's dashboard with upcoming and past appointments."""
    if current_user.role != 'customer':
        return redirect(url_for('main.admin_dashboard'))
    
    upcoming_appointments = Appointment.query.filter(Appointment.customer_id == current_user.id, Appointment.status != 'Completed').order_by(Appointment.appointment_time.asc()).all()
    past_appointments = Appointment.query.filter(Appointment.customer_id == current_user.id, Appointment.status == 'Completed').order_by(Appointment.appointment_time.desc()).all()
    
    return render_template('dashboards/customer_dashboard.html', title='My Dashboard', upcoming=upcoming_appointments, past=past_appointments)

@main.route("/profile", methods=['GET', 'POST'])
@login_required
def profile():
    """Displays and handles updates for the user's profile."""
    form = ProfileForm()
    if form.validate_on_submit():
        if form.picture.data:
            picture_file = save_picture(form.picture.data, folder='profile_pics')
            current_user.image_file = picture_file
        current_user.username = form.username.data
        current_user.email = form.email.data
        db.session.commit()
        flash('Your account has been updated!', 'success')
        return redirect(url_for('main.profile'))
    elif request.method == 'GET':
        form.username.data = current_user.username
        form.email.data = current_user.email
        
    image_file = url_for('static', filename='profile_pics/' + current_user.image_file)
    return render_template('profile.html', title='Account', image_file=image_file, form=form)

@main.route("/salons")
@login_required
def list_salons():
    """Displays a list of all available salons."""
    salons = Salon.query.all()
    return render_template('list_salons.html', title='Find a Salon', salons=salons)

@main.route("/salon/<int:salon_id>", methods=['GET', 'POST'])
@login_required
def view_salon(salon_id):
    """Displays a single salon's details and handles appointment booking."""
    salon = Salon.query.get_or_404(salon_id)
    form = BookingForm()
    form.service.choices = [(s.id, f"{s.name} - ₹{s.price} ({s.duration} mins)") for s in salon.services]

    if form.validate_on_submit():
        service = Service.query.get(form.service.data)
        appointment_time = form.appointment_time.data
        
        new_appointment = Appointment(appointment_time=appointment_time, customer_id=current_user.id, salon_id=salon.id, service_id=service.id)
        db.session.add(new_appointment)
        db.session.commit()
        
        socketio.emit('queue_updated', {'salon_id': salon.id})
        flash(f'Your appointment for {service.name} at {salon.name} has been booked!', 'success')
        return redirect(url_for('main.customer_dashboard'))

    return render_template('view_salon.html', title=salon.name, salon=salon, form=form)

@main.route("/appointment/cancel/<int:appointment_id>", methods=['POST'])
@login_required
def cancel_appointment(appointment_id):
    """Handles the cancellation of an appointment by a customer."""
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.customer != current_user:
        abort(403)
    
    db.session.delete(appointment)
    db.session.commit()
    
    socketio.emit('queue_updated', {'salon_id': appointment.salon_id})
    flash('Your appointment has been successfully cancelled.', 'success')
    return redirect(url_for('main.customer_dashboard'))

@main.route("/review/new/<int:appointment_id>", methods=['GET', 'POST'])
@login_required
def leave_review(appointment_id):
    """Handles the submission of a review for a completed appointment."""
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.customer != current_user or appointment.status != 'Completed':
        abort(403)
    
    existing_review = Review.query.filter_by(user_id=current_user.id, salon_id=appointment.salon_id, appointment_id=appointment.id).first()
    if existing_review:
        flash('You have already reviewed this appointment.', 'info')
        return redirect(url_for('main.customer_dashboard'))

    form = ReviewForm()
    if form.validate_on_submit():
        review = Review(rating=int(form.rating.data), content=form.content.data, user_id=current_user.id, salon_id=appointment.salon.id, appointment_id=appointment.id)
        db.session.add(review)
        db.session.commit()
        flash('Thank you for your feedback!', 'success')
        return redirect(url_for('main.customer_dashboard'))

    return render_template('leave_review.html', title='Leave a Review', form=form, salon=appointment.salon)


# =============================================
# ADMIN / BARBER ROUTES
# =============================================

@main.route("/dashboard/admin")
@login_required
def admin_dashboard():
    """Displays the admin's dashboard with live analytics."""
    if current_user.role not in ['barber', 'admin']:
        return redirect(url_for('main.customer_dashboard'))
    
    salon = current_user.salon
    analytics = {'todays_bookings': 0, 'weekly_revenue': 0, 'waiting_in_queue': 0, 'new_reviews_count': 0}
    live_queue = []

    if salon:
        today = date.today()
        seven_days_ago = today - timedelta(days=7)
        
        analytics['todays_bookings'] = Appointment.query.filter(Appointment.salon_id == salon.id, func.date(Appointment.appointment_time) == today).count()
        analytics['weekly_revenue'] = db.session.query(func.sum(Service.price)).join(Appointment).filter(Appointment.salon_id == salon.id, Appointment.status == 'Completed', func.date(Appointment.appointment_time) >= seven_days_ago).scalar() or 0
        analytics['waiting_in_queue'] = Appointment.query.filter(Appointment.salon_id == salon.id, func.date(Appointment.appointment_time) == today, Appointment.status.in_(['Scheduled', 'In Progress'])).count()
        analytics['new_reviews_count'] = Review.query.filter(Review.salon_id == salon.id, func.date(Review.date_posted) >= seven_days_ago).count()
        live_queue = Appointment.query.filter(Appointment.salon_id == salon.id, func.date(Appointment.appointment_time) == today, Appointment.status.in_(['Scheduled', 'In Progress'])).order_by(Appointment.appointment_time.asc()).all()

    return render_template('dashboards/admin_dashboard.html', title='Admin Dashboard', salon=salon, live_queue=live_queue, **analytics)

@main.route('/add_shop', methods=['GET', 'POST'])
@login_required
def add_shop():
    """Handles the creation of a new salon by a barber."""
    if current_user.role not in ['barber', 'admin'] or current_user.salon:
        return redirect(url_for('main.admin_dashboard'))
    
    form = SalonForm()
    if form.validate_on_submit():
        picture_file = 'default.jpg'
        if form.picture.data:
            picture_file = save_picture(form.picture.data, folder='salon_pics')
        
        new_salon = Salon(name=form.name.data, address=form.address.data, phone_number=form.phone_number.data, price_range=form.price_range.data, image_file=picture_file, owner=current_user)
        db.session.add(new_salon)
        db.session.commit()
        flash('Your salon has been created!', 'success')
        return redirect(url_for('main.admin_dashboard'))
    
    return render_template('add_shop.html', title='Create Your Shop', form=form)

@main.route("/admin/shop-settings", methods=['GET', 'POST'])
@login_required
def shop_settings():
    """Handles updates to a barber's salon details."""
    salon = current_user.salon
    if not salon:
        return redirect(url_for('main.add_shop'))

    form = SalonForm()
    if form.validate_on_submit():
        salon.name = form.name.data
        salon.address = form.address.data
        salon.phone_number = form.phone_number.data
        salon.price_range = form.price_range.data
        if form.picture.data:
            salon.image_file = save_picture(form.picture.data, folder='salon_pics')
        db.session.commit()
        flash('Your shop settings have been updated!', 'success')
        return redirect(url_for('main.admin_dashboard'))
    elif request.method == 'GET':
        form.name.data = salon.name
        form.address.data = salon.address
        form.phone_number.data = salon.phone_number
        form.price_range.data = salon.price_range

    return render_template('admin/shop_settings.html', title="Shop Settings", form=form)

@main.route("/admin/services")
@login_required
def manage_services():
    """Displays a list of all services for the barber's salon."""
    if not current_user.salon:
        return redirect(url_for('main.add_shop'))
    services = current_user.salon.services
    return render_template('admin/manage_services.html', title="Manage Services", services=services)

@main.route("/admin/service/new", methods=['GET', 'POST'])
@login_required
def add_service():
    """Handles the creation of a new service."""
    if not current_user.salon:
        return redirect(url_for('main.add_shop'))
    
    form = ServiceForm()
    if form.validate_on_submit():
        new_service = Service(name=form.name.data, description=form.description.data, price=form.price.data, duration=form.duration.data, salon=current_user.salon)
        db.session.add(new_service)
        db.session.commit()
        flash('New service has been added!', 'success')
        return redirect(url_for('main.manage_services'))
        
    return render_template('admin/add_edit_service.html', title="Add Service", form=form, legend="Add New Service")

@main.route("/admin/service/<int:service_id>/edit", methods=['GET', 'POST'])
@login_required
def edit_service(service_id):
    """Handles editing an existing service."""
    service = Service.query.get_or_404(service_id)
    if service.salon.owner != current_user:
        abort(403)
        
    form = ServiceForm()
    if form.validate_on_submit():
        service.name = form.name.data
        service.description = form.description.data
        service.price = form.price.data
        service.duration = form.duration.data
        db.session.commit()
        flash('The service has been updated!', 'success')
        return redirect(url_for('main.manage_services'))
    elif request.method == 'GET':
        form.name.data = service.name
        form.description.data = service.description
        form.price.data = service.price
        form.duration.data = service.duration
        
    return render_template('admin/add_edit_service.html', title="Edit Service", form=form, legend="Edit Service")

@main.route("/admin/service/<int:service_id>/delete", methods=['POST'])
@login_required
def delete_service(service_id):
    """Handles the deletion of a service."""
    service = Service.query.get_or_404(service_id)
    if service.salon.owner != current_user:
        abort(403)
    db.session.delete(service)
    db.session.commit()
    flash('The service has been deleted.', 'success')
    return redirect(url_for('main.manage_services'))

@main.route("/admin/queue")
@login_required
def manage_queue():
    """Displays the live queue of appointments for the current day."""
    if not current_user.salon:
        return redirect(url_for('main.add_shop'))
    
    today = date.today()
    todays_appointments = Appointment.query.filter(Appointment.salon_id == current_user.salon.id, func.date(Appointment.appointment_time) == today).order_by(Appointment.appointment_time.asc()).all()

    return render_template('admin/manage_queue.html', title="Manage Queue", appointments=todays_appointments)

@main.route("/admin/appointment/<int:appointment_id>/update_status", methods=['POST'])
@login_required
def update_appointment_status(appointment_id):
    """Updates the status of an appointment (e.g., 'In Progress', 'Completed')."""
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.salon.owner != current_user:
        abort(403)
        
    new_status = request.form.get('status')
    if new_status in ['In Progress', 'Completed']:
        appointment.status = new_status
        db.session.commit()
        socketio.emit('queue_updated', {'salon_id': appointment.salon_id})
        flash(f'Appointment status updated to "{new_status}".', 'success')
    else:
        flash('Invalid status.', 'danger')
        
    return redirect(url_for('main.manage_queue'))

@main.route("/admin/appointments")
@login_required
def manage_appointments():
    """Displays a list of all upcoming and past appointments."""
    if not current_user.salon:
        return redirect(url_for('main.add_shop'))
    
    upcoming_appointments = Appointment.query.filter(Appointment.salon_id == current_user.salon.id, Appointment.status != 'Completed').order_by(Appointment.appointment_time.asc()).all()
    past_appointments = Appointment.query.filter(Appointment.salon_id == current_user.salon.id, Appointment.status == 'Completed').order_by(Appointment.appointment_time.desc()).all()

    return render_template('admin/manage_appointments.html', title="Manage Appointments", upcoming=upcoming_appointments, past=past_appointments)

@main.route("/admin/feedback")
@login_required
def manage_feedback():
    """Displays all feedback received by the salon."""
    if not current_user.salon:
        return redirect(url_for('main.add_shop'))
    reviews = current_user.salon.reviews
    return render_template('admin/manage_feedback.html', title="Manage Feedback", reviews=reviews)

@main.route('/edit_about', methods=['GET', 'POST'])
@login_required
def edit_about_us():
    """Handles editing of the 'About Us' page content."""
    if current_user.role not in ['admin', 'barber']:
        abort(403)
    page = PageContent.query.filter_by(page_name='about_us').first_or_404()
    form = EditAboutForm()
    if form.validate_on_submit():
        page.title = form.title.data
        page.content = form.content.data
        db.session.commit()
        flash('The About Us page has been updated!', 'success')
        return redirect(url_for('main.about_us'))
    elif request.method == 'GET':
        form.title.data = page.title
        form.content.data = page.content
    return render_template('edit_about_us.html', title='Edit About Us', form=form)
