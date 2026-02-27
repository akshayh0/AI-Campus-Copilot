import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app, send_file
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from datetime import datetime
import PyPDF2
from huggingface_hub import InferenceClient
import io

from models import db, Note

notes_bp = Blueprint('notes', __name__)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'pdf', 'txt'}

def extract_text(file_path):
    text = ""
    if file_path.endswith('.pdf'):
        try:
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text += page.extract_text() + "\n"
        except:
            pass
    elif file_path.endswith('.txt'):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
        except:
            pass
    return text

@notes_bp.route('/notes')
@login_required
def index():
    if current_user.role != 'student':
        flash('Only students have access to AI Notes.', 'warning')
        return redirect(url_for('dashboard.index'))
        
    notes = Note.query.filter_by(user_id=current_user.id).order_by(Note.uploaded_on.desc()).all()
    return render_template('notes.html', notes=notes)

@notes_bp.route('/notes/upload', methods=['POST'])
@login_required
def upload():
    title = request.form.get('title')
    
    if 'note_file' not in request.files or not title:
        flash('Title and file are required.', 'danger')
        return redirect(url_for('notes.index'))
        
    file = request.files['note_file']
    if file.filename == '':
        flash('No file selected.', 'danger')
        return redirect(url_for('notes.index'))
        
    if file and allowed_file(file.filename):
        filename = secure_filename(f"note_{current_user.id}_{int(datetime.now().timestamp())}_{file.filename}")
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(save_path)
        
        # Extract text initially to save in DB for faster Q&A
        raw_text = extract_text(save_path)
        
        new_note = Note(
            user_id=current_user.id,
            title=title,
            file_path=filename,
            content=raw_text[:50000] # store up to 50k chars for fast retrieval
        )
        db.session.add(new_note)
        db.session.commit()
        
        flash('Note uploaded successfully.', 'success')
        return redirect(url_for('notes.index', active_id=new_note.id))
        
    flash('Invalid file type. Only PDF and TXT allowed.', 'danger')
    return redirect(url_for('notes.index'))

@notes_bp.route('/notes/ask', methods=['POST'])
@login_required
def ask():
    data = request.json
    note_id = data.get('note_id')
    question = data.get('question')
    
    if not note_id or not question:
        return jsonify({'error': 'Missing parameters'}), 400
        
    note = Note.query.get_or_404(note_id)
    if note.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
        
    context = note.content
    if not context:
        return jsonify({'error': 'Note has no readable text content.'}), 400
        
    # Truncate to save tokens if huge
    if len(context) > 20000:
        context = context[:20000] + "...[truncated]"
        
    api_key = os.environ.get('HUGGINGFACE_API_KEY')
    if not api_key:
        return jsonify({
            'answer': "MOCK AI ANSWER: I see your question about the notes. Since no HuggingFace API key is configured, I am generating this simulated response based on your query."
        })
        
    try:
        client = InferenceClient(api_key=api_key)
        messages = [
            {"role": "user", "content": f"System: You are an AI Campus Copilot tutoring a student based on their uploaded notes. Answer their question strictly using the provided note content as context. If the answer is not in the notes, say 'I cannot find the answer to this in your notes'.\n\nHere are my notes:\n\n{context}\n\nMy Question: {question}"}
        ]
        completion = client.chat.completions.create(model="microsoft/Phi-3-mini-4k-instruct", messages=messages, max_tokens=500)
        return jsonify({'answer': completion.choices[0].message.content})
    except Exception as e:
        return jsonify({'error': f"AI Error: {str(e)}"}), 500

@notes_bp.route('/notes/summarize/<int:id>', methods=['POST'])
@login_required
def summarize(id):
    note = Note.query.get_or_404(id)
    if note.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403
        
    api_key = os.environ.get('HUGGINGFACE_API_KEY')
    if not api_key:
        return jsonify({'summary': "MOCK AI SUMMARY: This lecture covers core definitions, three main equations, and concludes with a summary of applications in the real world. (Requires HuggingFace API key for real summary)."})
        
    try:
        context = note.content[:15000] if note.content else ""
        client = InferenceClient(api_key=api_key)
        messages = [
            {"role": "user", "content": f"System: Generate a comprehensive but structured summary of these student notes. Use headings and bullet points.\n\nSummarize these notes:\n\n{context}"}
        ]
        completion = client.chat.completions.create(model="microsoft/Phi-3-mini-4k-instruct", messages=messages, max_tokens=600)
        return jsonify({'summary': completion.choices[0].message.content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@notes_bp.route('/notes/download/<int:id>')
@login_required
def download_summary(id):
    note = Note.query.get_or_404(id)
    if note.user_id != current_user.id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('notes.index'))
        
    summary_text = request.args.get('text', 'No summary provided.')
    
    # Create in-memory file
    mem = io.BytesIO()
    mem.write(summary_text.encode('utf-8'))
    mem.seek(0)
    
    return send_file(
        mem,
        as_attachment=True,
        download_name=f"{note.title.replace(' ', '_')}_Summary.txt",
        mimetype='text/plain'
    )
