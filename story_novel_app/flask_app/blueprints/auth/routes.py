from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from flask_app.models import register_user, verify_user
from . import auth_bp
from .forms import LoginForm, RegisterForm
from flask_app.db import get_db


# ------------------------------------------------------
# REGISTER
# ------------------------------------------------------
@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new user."""
    if current_user.is_authenticated:
        return redirect(url_for("posts.view_posts"))

    form = RegisterForm()
    if form.validate_on_submit():
        db = get_db()

        # Check for duplicates
        existing_user = db.execute(
            "SELECT * FROM user WHERE email = ? OR username = ?",
            (form.email.data, form.username.data),
        ).fetchone()
        if existing_user:
            flash(" Username or email already exists!", "warning")
            return render_template("register.html", form=form)

        # Register new user
        register_user(
            username=form.username.data,
            email=form.email.data,
            password=form.password.data,
        )
        flash(" Account created successfully! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", form=form)


# ------------------------------------------------------
# LOGIN
# ------------------------------------------------------
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """User login."""
    if current_user.is_authenticated:
        return redirect(url_for("posts.view_posts"))

    form = LoginForm()
    if form.validate_on_submit():
        user = verify_user(form.email.data, form.password.data)
        if user:
            login_user(user)
            flash(f" Welcome back, {user.username}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("posts.view_posts"))
        else:
            flash(" Invalid email or password.", "danger")

    return render_template("login.html", form=form)


# ------------------------------------------------------
# LOGOUT
# ------------------------------------------------------
@auth_bp.route("/logout")
@login_required
def logout():
    """Logout the current user."""
    logout_user()
    flash(" You have been logged out.", "info")
    return redirect(url_for("auth.login"))
