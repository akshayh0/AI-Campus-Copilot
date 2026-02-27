from flask import Blueprint, render_template
from flask_login import login_required, current_user
from datetime import date

from models import db, User, Assignment, Application, Payment, Timetable, Announcement

dash_bp = Blueprint('dashboard', __name__)

@dash_bp.route('/dashboard')
@login_required
def index():
    if current_user.role == 'admin':
        # Admin dashboard stats
        total_students = User.query.filter_by(role='student').count()
        total_payments = db.session.query(db.func.sum(Payment.amount)).scalar() or 0
        recent_announcements = Announcement.query.order_by(Announcement.date.desc()).limit(5).all()
        
        return render_template('dashboard.html', 
                             total_students=total_students, 
                             total_payments=total_payments,
                             recent_announcements=recent_announcements)
    
    # Student dashboard stats
    today = date.today().strftime("%A")
    
    # 1. Today's Classes
    todays_classes = Timetable.query.filter_by(
        branch=current_user.branch, 
        semester=current_user.semester, 
        day=today
    ).all()
    
    # 2. Pending Assignments
    pending_assignments = Assignment.query.filter_by(
        user_id=current_user.id, 
        status='pending'
    ).order_by(Assignment.deadline).all()
    
    # 3. Recent Applications
    applications = Application.query.filter_by(user_id=current_user.id).all()
    
    # 4. Wallet Balance
    wallet_balance = current_user.wallet.balance if current_user.wallet else 0.0
    
    # 5. Announcements (All + Branch specific)
    announcements = Announcement.query.filter(
        db.or_(Announcement.branch == 'All', Announcement.branch == current_user.branch)
    ).order_by(Announcement.date.desc()).limit(3).all()
    
    return render_template('dashboard.html',
                         todays_classes=todays_classes,
                         pending_assignments=pending_assignments,
                         applications=applications,
                         wallet_balance=wallet_balance,
                         announcements=announcements,
                         today=today)
