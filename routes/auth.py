from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from urllib.parse import urlparse

from models import db, User, Wallet

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user, remember=True)
            
            # Handle next parameter for redirecting back after login
            next_page = request.args.get('next')
            if not next_page or urlparse(next_page).netloc != '':
                if user.role == 'admin':
                    next_page = url_for('admin.index')
                else:
                    next_page = url_for('dashboard.index')
                    
            return redirect(next_page)
        else:
            flash('Invalid email or password. Please try again.', 'danger')
            
    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
        
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', 'student')
        branch = request.form.get('branch')
        semester = request.form.get('semester')
        
        # Validation
        if not email.endswith('@college.edu'):
            flash('Please register using your official college email (@college.edu)', 'warning')
            return redirect(url_for('auth.register'))
            
        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('Email address already registered.', 'danger')
            return redirect(url_for('auth.register'))
            
        # Create user
        new_user = User(
            name=name,
            email=email,
            password=generate_password_hash(password, method='pbkdf2:sha256'),
            role=role,
            branch=branch if role == 'student' else None,
            semester=int(semester) if role == 'student' and semester else None
        )
        
        db.session.add(new_user)
        db.session.commit()
        
        # Create wallet for student
        if role == 'student':
            wallet = Wallet(user_id=new_user.id, balance=0.0)
            db.session.add(wallet)
            db.session.commit()
            
        flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('register.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))
