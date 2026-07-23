from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    trips = db.relationship('Trip', backref='user', lazy=True)
    
    # Profile & Settings
    username = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    avatar = db.Column(db.String(200)) # URL to image
    preferences = db.Column(db.Text) # JSON string for travel preferences
    settings = db.Column(db.Text) # JSON string for app settings
    documents = db.Column(db.Text) # JSON string for travel documents metadata

class Trip(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    # Core Wizard Fields
    mood = db.Column(db.String(50), nullable=False)
    mood_details = db.Column(db.String(200)) # e.g. "Vegetarian" for Hungry
    scope = db.Column(db.String(50)) # Local, State, etc.
    companion = db.Column(db.String(50)) # Solo, Couple, etc.
    duration = db.Column(db.Integer) # Number of days
    budget_pref = db.Column(db.Float)
    
    # Location
    start_lat = db.Column(db.Float)
    start_lng = db.Column(db.Float)
    
    # Outcome
    destination_name = db.Column(db.String(200)) # Recommneded place
    itinerary_json = db.Column(db.Text) # Stored JSON of the plan
    
    # Status
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    completed = db.Column(db.Boolean, default=False)

