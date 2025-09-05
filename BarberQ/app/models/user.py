from app.extensions import db
from flask_login import UserMixin
import json
from datetime import datetime, timezone

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(10), nullable=False)
    
    # --- NEW PROFILE FIELDS ---
    full_name = db.Column(db.String(100), nullable=True)
    phone_number = db.Column(db.String(20), nullable=True)
    image_file = db.Column(db.String(20), nullable=False, default='default.jpg')
    
    salon = db.relationship('Salon', backref='owner', uselist=False, cascade="all, delete-orphan")
    reviews = db.relationship('Review', back_populates='author', lazy=True, cascade="all, delete-orphan")

class Salon(db.Model):
    __tablename__ = 'salons'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(200), nullable=False)
    phone_number = db.Column(db.String(20), nullable=True)
    image_file = db.Column(db.String(20), nullable=False, default='default.jpg')
    price_range = db.Column(db.String(50), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    services = db.relationship('Service', backref='salon', lazy=True, cascade="all, delete-orphan")
    appointments = db.relationship('Appointment', backref='salon', lazy=True, cascade="all, delete-orphan")
    reviews = db.relationship('Review', back_populates='salon', lazy=True, cascade="all, delete-orphan")

class Service(db.Model):
    __tablename__ = 'services'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    price = db.Column(db.Float, nullable=False)
    duration = db.Column(db.Integer, nullable=False)
    salon_id = db.Column(db.Integer, db.ForeignKey('salons.id'), nullable=False)
    appointments = db.relationship('Appointment', backref='service', lazy=True, cascade="all, delete-orphan")

class Appointment(db.Model):
    __tablename__ = 'appointments'
    id = db.Column(db.Integer, primary_key=True)
    appointment_time = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    status = db.Column(db.String(20), nullable=False, default='Scheduled')
    customer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    salon_id = db.Column(db.Integer, db.ForeignKey('salons.id'), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id'), nullable=False)
    customer = db.relationship('User', foreign_keys=[customer_id])

class Review(db.Model):
    __tablename__ = 'reviews'
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    salon_id = db.Column(db.Integer, db.ForeignKey('salons.id'), nullable=False)
  
    # This links a review to a specific, completed appointment.
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'), unique=True, nullable=False)

    # Relationships
    author = db.relationship('User', back_populates='reviews')
    salon = db.relationship('Salon', back_populates='reviews')

class PageContent(db.Model):
    __tablename__ = 'page_content'
    id = db.Column(db.Integer, primary_key=True)
    page_name = db.Column(db.String(50), unique=True, nullable=False)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
