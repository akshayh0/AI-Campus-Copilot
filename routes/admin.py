from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime

from models import db, User, Company, Announcement, Payment, Timetable

admin_bp = Blueprint('admin', __name__)

# Security decorator for all routes in this blueprint
@admin_bp.before_request
@login_required
def require_admin():
    if current_user.role != 'admin':
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('dashboard.index'))

@admin_bp.route('/admin')
def index():
    students = User.query.filter_by(role='student').all()
    companies = Company.query.order_by(Company.visit_date).all()
    announcements = Announcement.query.order_by(Announcement.date.desc()).all()
    payments = Payment.query.order_by(Payment.timestamp.desc()).limit(20).all()
    
    return render_template('admin.html', 
                         students=students,
                         companies=companies,
                         announcements=announcements,
                         payments=payments)

# --- Announcements Management ---

@admin_bp.route('/admin/announcements/add', methods=['POST'])
def add_announcement():
    title = request.form.get('title')
    content = request.form.get('content')
    branch = request.form.get('branch')
    
    if title and content:
        new_ann = Announcement(title=title, content=content, branch=branch)
        db.session.add(new_ann)
        db.session.commit()
        flash('Announcement posted successfully.', 'success')
    else:
        flash('Title and content are required.', 'danger')
        
    return redirect(url_for('admin.index'))

@admin_bp.route('/admin/announcements/delete/<int:id>', methods=['POST'])
def delete_announcement(id):
    ann = Announcement.query.get_or_404(id)
    db.session.delete(ann)
    db.session.commit()
    flash('Announcement removed.', 'info')
    return redirect(url_for('admin.index'))

# --- Companies Management ---

@admin_bp.route('/admin/companies/add', methods=['POST'])
def add_company():
    name = request.form.get('name')
    visit_date_str = request.form.get('visit_date')
    eligibility_cgpa = request.form.get('eligibility_cgpa')
    ctc = request.form.get('ctc')
    description = request.form.get('description')
    
    if name and visit_date_str:
        try:
            visit_date = datetime.strptime(visit_date_str, '%Y-%m-%d').date()
            new_comp = Company(
                name=name,
                visit_date=visit_date,
                eligibility_cgpa=float(eligibility_cgpa) if eligibility_cgpa else None,
                ctc=ctc,
                description=description
            )
            db.session.add(new_comp)
            db.session.commit()
            flash(f'{name} added to placement drive.', 'success')
        except ValueError:
            flash('Invalid form data format.', 'danger')
            
    return redirect(url_for('admin.index'))

@admin_bp.route('/admin/companies/delete/<int:id>', methods=['POST'])
def delete_company(id):
    comp = Company.query.get_or_404(id)
    db.session.delete(comp)
    db.session.commit()
    flash('Company record removed.', 'info')
    return redirect(url_for('admin.index'))
