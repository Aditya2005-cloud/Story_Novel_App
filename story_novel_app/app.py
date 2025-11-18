import os
from flask import Flask, render_template, redirect, url_for
from dotenv import load_dotenv
from flask_login import LoginManager
from flask_app.db import init_db
from flask_app.models import get_user_by_id, list_posts  # ✅ added list_posts
from flask_app.blueprints.auth import auth_bp
from flask_app.blueprints.posts import posts_bp
from flask_app.blueprints.comments import comments_bp
from flask_app.blueprints.follow import follow_bp
# from flask_app.blueprints.badges import badges_bp
from flask_app.blueprints.admin import admin_bp


# ----------------------------------------------------------
# Load environment variables
# ----------------------------------------------------------
load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_PATH = os.path.join(BASE_DIR, "instance")
DATABASE_PATH = os.path.join(INSTANCE_PATH, "story_novel.db")

if not os.path.exists(INSTANCE_PATH):
    os.makedirs(INSTANCE_PATH)


# ----------------------------------------------------------
# Flask App Factory
# ----------------------------------------------------------
def create_app():
    app = Flask(
        __name__,
        instance_path=INSTANCE_PATH,
        instance_relative_config=True,
        template_folder="flask_app/templates",   # ✅ explicitly set
        static_folder="flask_app/static"         # ✅ explicitly set
    )

    # ------------------------------------------------------
    # Config
    # ------------------------------------------------------
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev_secret_key_123")
    app.config["DATABASE_PATH"] = DATABASE_PATH

    # ------------------------------------------------------
    # Initialize DB
    # ------------------------------------------------------
    with app.app_context():
        init_db()

    # ------------------------------------------------------
    # Login Setup
    # ------------------------------------------------------
    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return get_user_by_id(user_id)

    # ------------------------------------------------------
    # Register Blueprints
    # ------------------------------------------------------
    app.register_blueprint(auth_bp)
    app.register_blueprint(posts_bp)
    app.register_blueprint(comments_bp)
    app.register_blueprint(follow_bp)
    # app.register_blueprint(badges_bp)
    app.register_blueprint(admin_bp)

    # ------------------------------------------------------
    # Routes
    # ------------------------------------------------------
    @app.route("/")
    def home():
        """Display the homepage (redirects to posts list)."""
        return redirect(url_for("posts.view_posts"))

    # ------------------------------------------------------
    # Error Pages
    # ------------------------------------------------------
    @app.errorhandler(404)
    def not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("500.html"), 500

    return app


# ----------------------------------------------------------
# Run
# ----------------------------------------------------------
if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
