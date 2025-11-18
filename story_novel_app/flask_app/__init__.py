"""
__init__.py
Application factory for the Story & Novel Flask app (sqlite3 version).
"""

from flask import Flask
from flask_app.extensions import login_manager, bcrypt
from flask_app.db import init_app, init_db
from flask_app.blueprints.auth import auth_bp
from flask_app.blueprints.posts import posts_bp
from flask_app.blueprints.comments import comments_bp
# from flask_app.blueprints.badges import badges_bp
from flask_app.blueprints.admin import admin_bp


def create_app():
    """Factory function to create and configure the Flask app."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object("config.Config")

    # Initialize Flask extensions (no SQLAlchemy)
    login_manager.init_app(app)
    bcrypt.init_app(app)

    # Register DB connection teardown
    init_app(app)

    # Initialize the SQLite database (create tables if needed)
    with app.app_context():
        init_db()

    # Register blueprints (modular routes)
    app.register_blueprint(auth_bp)
    app.register_blueprint(posts_bp)
    app.register_blueprint(comments_bp)
    # app.register_blueprint(badges_bp)
    app.register_blueprint(admin_bp)

    return app
