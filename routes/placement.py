import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
import anthropic

from models import db, Company, Application, InterviewQuestion

placement_bp = Blueprint('placement', __name__)

@placement_bp.route('/placement')
@login_required
def index():
    if current_user.role != 'student':
        flash("Only students can access placements.", "warning")
        return redirect(url_for('dashboard.index'))
        
    companies = Company.query.order_by(Company.visit_date).all()
    user_applications = Application.query.filter_by(user_id=current_user.id).all()
    
    # Create dict of applied company IDs for easy checking in template
    applied_company_ids = {app.company_id: app for app in user_applications}
    
    return render_template('placement.html', 
                         companies=companies, 
                         applied_map=applied_company_ids)

@placement_bp.route('/placement/apply/<int:company_id>', methods=['POST'])
@login_required
def apply(company_id):
    if current_user.role != 'student':
        return jsonify({'error': 'Unauthorized'}), 403
        
    company = Company.query.get_or_404(company_id)
    
    # Check if already applied
    existing = Application.query.filter_by(user_id=current_user.id, company_id=company_id).first()
    if existing:
        return jsonify({'error': 'Already applied'}), 400
        
    new_app = Application(user_id=current_user.id, company_id=company_id)
    db.session.add(new_app)
    db.session.commit()
    
    return jsonify({'status': 'success', 'message': f'Successfully applied to {company.name}'})

@placement_bp.route('/placement/mock-interview', methods=['POST'])
@login_required
def mock_interview():
    data = request.json
    role = data.get('role', 'Software Engineer')
    question = data.get('question')
    answer = data.get('answer')
    
    if not question or not answer:
        return jsonify({'error': 'Missing question or answer'}), 400
        
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        return jsonify({
            'feedback': "MOCK AI FEEDBACK: Your answer covers the basics well. To improve, try adding more specific examples from your past projects or detailing edge cases, especially for a role like " + role + ". Ensure you structure your answer using the STAR method when applicable."
        })
        
    try:
        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=400,
            system=f"You are an expert technical interviewer evaluating a candidate for a {role} position. Provide concise, constructive feedback on their answer. Highlight what they did well and 1-2 areas for improvement. Be encouraging but realistic.",
            messages=[
                {"role": "user", "content": f"Question: {question}\n\nCandidate's Answer: {answer}"}
            ]
        )
        return jsonify({'feedback': message.content[0].text})
    except Exception as e:
        return jsonify({'error': f"AI Error: {str(e)}"}), 500
