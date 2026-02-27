import os
from flask import Flask, redirect, url_for
from flask_login import LoginManager
from dotenv import load_dotenv

from models import db, User

load_dotenv(override=True)

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-123')
    
    # Database config
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'campus.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Upload config
    app.config['UPLOAD_FOLDER'] = os.path.join(basedir, 'uploads')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 # 16 MB max
    
    # Initialize extensions
    db.init_app(app)
    
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'
    login_manager.init_app(app)
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
        
    # Register blueprints 
    from routes.auth import auth_bp
    from routes.dashboard import dash_bp
    from routes.assignments import assign_bp
    from routes.placement import placement_bp
    from routes.payments import pay_bp
    from routes.notes import notes_bp
    from routes.timetable import time_bp
    from routes.announcements import ann_bp
    from routes.admin import admin_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dash_bp)
    app.register_blueprint(assign_bp)
    app.register_blueprint(placement_bp)
    app.register_blueprint(pay_bp)
    app.register_blueprint(notes_bp)
    app.register_blueprint(time_bp)
    app.register_blueprint(ann_bp)
    app.register_blueprint(admin_bp)
    
    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))
        
    # Create tables
    with app.app_context():
        db.create_all()
        
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
