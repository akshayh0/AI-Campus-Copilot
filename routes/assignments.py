import os
from flask import Blueprint, render_template, current_app, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from datetime import datetime, date
import PyPDF2
from huggingface_hub import InferenceClient

from models import db, Assignment

assign_bp = Blueprint('assignments', __name__)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'pdf', 'txt', 'doc', 'docx'}

@assign_bp.route('/assignments', methods=['GET'])
@login_required
def index():
    # Only show assignments for the logged-in student
    if current_user.role != 'student':
        flash("Only students can access assignments.", "warning")
        return redirect(url_for('dashboard.index'))
        
    assignments = Assignment.query.filter_by(user_id=current_user.id).order_by(Assignment.deadline).all()
    
    # Calculate urgency
    today = datetime.now()
    for a in assignments:
        days_left = (a.deadline - today).days
        if days_left < 0:
            a.urgency = 'danger'
            a.urgency_text = 'Overdue'
        elif days_left <= 2:
            a.urgency = 'danger'
            a.urgency_text = 'Urgent'
        elif days_left <= 5:
            a.urgency = 'warning'
            a.urgency_text = 'Upcoming'
        else:
            a.urgency = 'success'
            a.urgency_text = 'Normal'
            
    return render_template('assignments.html', assignments=assignments, today=today)

@assign_bp.route('/assignments/add', methods=['POST'])
@login_required
def add():
    title = request.form.get('title')
    subject = request.form.get('subject')
    deadline_str = request.form.get('deadline')
    
    if not all([title, subject, deadline_str]):
        flash('All fields are required.', 'danger')
        return redirect(url_for('assignments.index'))
        
    try:
        deadline = datetime.strptime(deadline_str, '%Y-%m-%dT%H:%M')
        
        # Handle optional file upload
        file_path = None
        if 'notes_file' in request.files:
            file = request.files['notes_file']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(f"{current_user.id}_{int(datetime.now().timestamp())}_{file.filename}")
                save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(save_path)
                file_path = filename
                
        new_assignment = Assignment(
            title=title,
            subject=subject,
            deadline=deadline,
            user_id=current_user.id,
            file_path=file_path
        )
        
        db.session.add(new_assignment)
        db.session.commit()
        flash('Assignment added successfully!', 'success')
        
    except ValueError:
        flash('Invalid date format.', 'danger')
        
    return redirect(url_for('assignments.index'))

@assign_bp.route('/assignments/toggle/<int:id>', methods=['POST'])
@login_required
def toggle_status(id):
    assignment = Assignment.query.get_or_404(id)
    if assignment.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
        
    assignment.status = 'submitted' if assignment.status == 'pending' else 'pending'
    db.session.commit()
    
    return jsonify({'status': 'success', 'new_status': assignment.status})

@assign_bp.route('/assignments/summarize/<int:id>', methods=['POST'])
@login_required
def summarize(id):
    assignment = Assignment.query.get_or_404(id)
    if assignment.user_id != current_user.id or not assignment.file_path:
        return jsonify({'error': 'Unauthorized or no file attached'}), 403
        
    file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], assignment.file_path)
    
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
        
    # Extract text based on file type
    text = ""
    if assignment.file_path.endswith('.pdf'):
        try:
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text += page.extract_text() + "\n"
        except Exception as e:
            return jsonify({'error': f"Failed to read PDF: {str(e)}"}), 500
    else:
        # Fallback for txt
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
        except:
            return jsonify({'error': 'Unsupported file format for summarization'}), 400
            
    # Truncate text if too long
    if len(text) > 15000:
        text = text[:15000] + "\n...[truncated]"
        
    # Call Hugging Face API
    api_key = os.environ.get('HUGGINGFACE_API_KEY')
    if not api_key:
        return jsonify({
            'summary': "MOCK AI SUMMARY: This is a placeholder since no HUGGINGFACE_API_KEY was found in .env.\n\nKey Points:\n- The document discusses core concepts of " + assignment.subject + ".\n- Make sure to review the assignment objectives before the deadline.\n- This is a simulated RAG response."
        })
        
    try:
        client = InferenceClient(api_key=api_key)
        messages = [
            {"role": "user", "content": f"System: You are an AI Campus Copilot helping a college student. Summarize the following assignment notes attached by the student. Break the summary into 'Key Concepts', 'Action Items', and 'Important Formulas/Terms' if applicable. Keep it concise, formatted with markdown bullets, and easy to read quickly.\n\nHere are the notes for my assignment '{assignment.title}':\n\n{text}"}
        ]
        completion = client.chat.completions.create(model="microsoft/Phi-3-mini-4k-instruct", messages=messages, max_tokens=500)
        return jsonify({'summary': completion.choices[0].message.content})
    except Exception as e:
        return jsonify({'error': f"AI Error: {str(e)}"}), 500
