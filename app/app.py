from flask import Flask, render_template
from flask_cors import CORS
import os

def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config['SECRET_KEY'] = 'dev-secret-key-change-in-prod'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tourism.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    CORS(app)

    from .models import db, User
    db.init_app(app)

    from flask_login import LoginManager
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    with app.app_context():
        db.create_all()
        try:
            from sqlalchemy import text
            db.session.execute(text("ALTER TABLE user ADD COLUMN documents TEXT"))
            db.session.commit()
        except Exception:
            pass

    # Register Blueprints
    from .routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    from .routes.core import core_bp
    app.register_blueprint(core_bp)

    from .routes.chatbot import chatbot_bp
    app.register_blueprint(chatbot_bp)
    
    from .routes.user import user_bp
    app.register_blueprint(user_bp)

    @app.route('/')
    def index():
        return render_template('home.html')

    return app
