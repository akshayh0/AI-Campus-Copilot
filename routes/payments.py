from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from models import db, Payment, Wallet

pay_bp = Blueprint('payments', __name__)

@pay_bp.route('/payments')
@login_required
def index():
    if current_user.role != 'student':
        flash("Only students have wallets.", "warning")
        return redirect(url_for('dashboard.index'))
        
    wallet = current_user.wallet
    if not wallet:
        # Create wallet if it doesn't exist (safety check)
        wallet = Wallet(user_id=current_user.id, balance=0.0)
        db.session.add(wallet)
        db.session.commit()
        
    transactions = Payment.query.filter_by(user_id=current_user.id).order_by(Payment.timestamp.desc()).all()
    
    return render_template('payments.html', wallet=wallet, transactions=transactions)

@pay_bp.route('/payments/add-money', methods=['POST'])
@login_required
def add_money():
    if current_user.role != 'student':
        return redirect(url_for('dashboard.index'))
        
    amount = float(request.form.get('amount', 0))
    if amount <= 0:
        flash('Invalid amount', 'danger')
        return redirect(url_for('payments.index'))
        
    # Simulate payment gateway success
    current_user.wallet.balance += amount
    
    # Record as a positive transaction/deposit (optional, if tracking deposits)
    # We will just track 'payments' out, but adding a deposit record is good practice
    deposit = Payment(user_id=current_user.id, amount=amount, purpose="Added to Wallet (Top-up)")
    db.session.add(deposit)
    
    db.session.commit()
    flash(f'₹{amount:.2f} added to your wallet successfully!', 'success')
    return redirect(url_for('payments.index'))

@pay_bp.route('/payments/pay', methods=['POST'])
@login_required
def pay():
    if current_user.role != 'student':
        return redirect(url_for('dashboard.index'))
        
    amount = float(request.form.get('amount', 0))
    purpose = request.form.get('purpose')
    
    if amount <= 0 or not purpose:
        flash('Invalid payment details.', 'danger')
        return redirect(url_for('payments.index'))
        
    if current_user.wallet.balance < amount:
        flash('Insufficient wallet balance. Please add money first.', 'danger')
        return redirect(url_for('payments.index'))
        
    # Process payment
    current_user.wallet.balance -= amount
    
    payment = Payment(user_id=current_user.id, amount=amount, purpose=purpose)
    db.session.add(payment)
    
    db.session.commit()
    flash(f'Payment of ₹{amount:.2f} for {purpose} was successful.', 'success')
    return redirect(url_for('payments.index'))
