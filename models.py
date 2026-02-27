from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student') # student or admin
    branch = db.Column(db.String(50))
    semester = db.Column(db.Integer)
    
    # Relationships
    assignments = db.relationship('Assignment', backref='student', lazy=True)
    applications = db.relationship('Application', backref='applicant', lazy=True)
    payments = db.relationship('Payment', backref='user', lazy=True)
    wallet = db.relationship('Wallet', backref='owner', uselist=False)
    notes = db.relationship('Note', backref='author', lazy=True)
    attendance = db.relationship('Attendance', backref='student', lazy=True)

class Assignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    deadline = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='pending') # pending, submitted
    file_path = db.Column(db.String(255))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class Company(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    visit_date = db.Column(db.Date, nullable=False)
    eligibility_cgpa = db.Column(db.Float)
    ctc = db.Column(db.String(50))
    description = db.Column(db.Text)
    
    questions = db.relationship('InterviewQuestion', backref='company', lazy=True)
    applications = db.relationship('Application', backref='company', lazy=True)

class InterviewQuestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('company.id'), nullable=False)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text)

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    company_id = db.Column(db.Integer, db.ForeignKey('company.id'), nullable=False)
    status = db.Column(db.String(50), default='Applied') # Applied, Shortlisted, Selected
    applied_on = db.Column(db.DateTime, default=datetime.utcnow)

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    purpose = db.Column(db.String(100), nullable=False) # fees, canteen, events, library fines
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class Wallet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, unique=True)
    balance = db.Column(db.Float, default=0.0)

class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text) # Text content or summary
    file_path = db.Column(db.String(255)) # Path if PDF uploaded
    uploaded_on = db.Column(db.DateTime, default=datetime.utcnow)

class Timetable(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    branch = db.Column(db.String(50), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    day = db.Column(db.String(20), nullable=False) # Monday, Tuesday...
    subject = db.Column(db.String(100), nullable=False)
    time = db.Column(db.String(50), nullable=False) # e.g., "09:00 AM - 10:00 AM"

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False) # present, absent

class Announcement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    branch = db.Column(db.String(50)) # specific branch or "All"
    date = db.Column(db.DateTime, default=datetime.utcnow)
