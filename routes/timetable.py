from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from datetime import date

from models import db, Timetable, Attendance

time_bp = Blueprint('timetable', __name__)

@time_bp.route('/timetable')
@login_required
def index():
    if current_user.role != 'student':
        flash('Admins can manage the timetable from the Admin Panel.', 'info')
        return redirect(url_for('dashboard.index'))
        
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    
    # Get all timetable entries for student's branch and semester
    schedule = Timetable.query.filter_by(
        branch=current_user.branch,
        semester=current_user.semester
    ).all()
    
    # Organize by day
    timetable_dict = {day: [] for day in days}
    subjects = set()
    
    for cls in schedule:
        if cls.day in timetable_dict:
            timetable_dict[cls.day].append(cls)
            subjects.add(cls.subject)
            
    # Sort classes by time for each day
    for day in days:
        timetable_dict[day].sort(key=lambda x: x.time)
        
    # Calculate Attendance
    attendance_stats = {}
    total_classes = 0
    total_attended = 0
    
    for sub in subjects:
        records = Attendance.query.filter_by(user_id=current_user.id, subject=sub).all()
        sub_total = len(records)
        sub_present = sum(1 for r in records if r.status == 'present')
        
        total_classes += sub_total
        total_attended += sub_present
        
        percent = (sub_present / sub_total * 100) if sub_total > 0 else 100
        
        attendance_stats[sub] = {
            'total': sub_total,
            'present': sub_present,
            'percent': round(percent, 1),
            'alert': percent < 75.0 and sub_total > 0
        }
        
    overall_percent = (total_attended / total_classes * 100) if total_classes > 0 else 100
        
    today_str = date.today().strftime("%A")
        
    return render_template('timetable.html', 
                         timetable=timetable_dict, 
                         days=days, 
                         today=today_str,
                         attendance=attendance_stats,
                         overall=round(overall_percent, 1))

@time_bp.route('/attendance/mark', methods=['POST'])
@login_required
def mark_attendance():
    if current_user.role != 'student':
        return jsonify({'error': 'Unauthorized'}), 403
        
    data = request.json
    subject = data.get('subject')
    status = data.get('status') # 'present' or 'absent'
    
    if not subject or status not in ['present', 'absent']:
        return jsonify({'error': 'Invalid data'}), 400
        
    # In a real app, this would be tied to a specific class instance/date
    # For simulation, we just add a record for today
    today = date.today()
    
    # Check if already marked today
    existing = Attendance.query.filter_by(
        user_id=current_user.id, 
        subject=subject, 
        date=today
    ).first()
    
    if existing:
        existing.status = status
    else:
        new_record = Attendance(
            user_id=current_user.id,
            subject=subject,
            date=today,
            status=status
        )
        db.session.add(new_record)
        
    db.session.commit()
    return jsonify({'status': 'success'})
