import os
import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
import anthropic

from models import db, Announcement

ann_bp = Blueprint('announcements', __name__)

@ann_bp.route('/announcements')
@login_required
def index():
    if current_user.role != 'student':
        flash('Admins manage announcements from the Admin Panel.', 'info')
        return redirect(url_for('dashboard.index'))
        
    # Get general and branch-specific announcements
    announcements = Announcement.query.filter(
        db.or_(Announcement.branch == 'All', Announcement.branch == current_user.branch)
    ).order_by(Announcement.date.desc()).all()
    
    return render_template('announcements.html', announcements=announcements)

@ann_bp.route('/announcements/filter', methods=['POST'])
@login_required
def ai_filter():
    if current_user.role != 'student':
        return jsonify({'error': 'Unauthorized'}), 403
        
    announcements = Announcement.query.filter(
        db.or_(Announcement.branch == 'All', Announcement.branch == current_user.branch)
    ).order_by(Announcement.date.desc()).all()
    
    if not announcements:
        return jsonify({'relevant_ids': [], 'reasoning': 'No announcements available.'})
        
    # Prepare data for AI
    anno_data = [{"id": a.id, "title": a.title, "content": a.content} for a in announcements]
    student_profile = f"Branch: {current_user.branch}, Semester: {current_user.semester}"
    
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        # Mock fallback: return top 2
        mock_ids = [a.id for a in announcements[:2]] if len(announcements) >= 2 else [a.id for a in announcements]
        return jsonify({
            'relevant_ids': mock_ids,
            'reasoning': "MOCK AI FILTER: Without an API key, I've just selected the 2 most recent announcements as relevant."
        })
        
    try:
        client = anthropic.Anthropic(api_key=api_key)
        prompt = f"""
Student Profile: {student_profile}
Available Announcements: {json.dumps(anno_data)}

Determine which of these announcements are highly relevant/important for this specific student right now. 
Return ONLY a JSON array of integers representing the IDs of the relevant announcements.
Example output: [1, 4]
"""
        message = client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=100,
            system="You are an AI assistant filtering college announcements. Output ONLY raw JSON. No markdown formatting or explanation.",
            messages=[{"role": "user", "content": prompt}]
        )
        
        # Parse JSON response
        try:
            # Clean up potential markdown formatting if the model disobeys
            text_resp = message.content[0].text.strip()
            if text_resp.startswith('```json'): text_resp = text_resp[7:]
            if text_resp.endswith('```'): text_resp = text_resp[:-3]
            text_resp = text_resp.strip()
            
            relevant_ids = json.loads(text_resp)
        except json.JSONDecodeError:
            # Fallback if AI didn't return proper JSON
            relevant_ids = [a.id for a in announcements]
            
        return jsonify({
            'relevant_ids': relevant_ids,
            'reasoning': 'Analyzed based on your profile.'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
