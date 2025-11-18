"""
routes.py
Admin routes for moderation and reporting.
Uses sqlite3 + Flask-Login.
"""

from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from flask_app.db import get_db, execute_db
from . import admin_bp


# ----------------------------------------------------------
# Simple Admin Checker
# ----------------------------------------------------------
def is_admin(user):
    """
    Basic admin check.
    Replace this with a proper role column or permission system later.
    """
    return user.email == "admin@example.com"


# ----------------------------------------------------------
# Admin Dashboard
# ----------------------------------------------------------
@admin_bp.route("/")
@login_required
def dashboard():
    """
    Admin dashboard showing all reports and users.
    """
    if not is_admin(current_user):
        flash(" Access denied. Admins only.", "danger")
        return redirect(url_for("posts.view_posts"))

    db = get_db()

    # Fetch all reports and users
    reports = db.execute(
        """SELECT r.*, 
                  p.title AS post_title, 
                  c.description AS comment_text, 
                  u.username AS reporter_name
           FROM report r
           LEFT JOIN post p ON r.post_id = p.post_id
           LEFT JOIN comment c ON r.comment_id = c.comment_id
           LEFT JOIN user u ON r.reporter_id = u.user_id
           ORDER BY r.created_at DESC"""
    ).fetchall()

    users = db.execute(
        "SELECT user_id, username, email, created_at FROM user ORDER BY created_at DESC"
    ).fetchall()

    return render_template("admin.html", reports=reports, users=users)


# ----------------------------------------------------------
# Delete a Report
# ----------------------------------------------------------
@admin_bp.route("/report/<int:report_id>/delete", methods=["POST"])
@login_required
def delete_report(report_id):
    """
    Allows the admin to delete a report.
    """
    if not is_admin(current_user):
        flash("Access denied. Admins only.", "danger")
        return redirect(url_for("posts.view_posts"))

    db = get_db()
    report = db.execute(
        "SELECT * FROM report WHERE report_id = ?", (report_id,)
    ).fetchone()

    if not report:
        flash(" Report not found.", "warning")
        return redirect(url_for("admin.dashboard"))

    execute_db("DELETE FROM report WHERE report_id = ?", (report_id,))
    flash(" Report deleted successfully.", "info")
    return redirect(url_for("admin.dashboard"))
