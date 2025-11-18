"""
routes.py
Handles adding and deleting comments for posts.
Uses sqlite3 + Flask-Login + Flask-WTF.
"""

from datetime import datetime

from flask import redirect, url_for, flash, request
from flask_login import login_required, current_user
from flask_app.models import add_comment, get_post, toggle_comment_like, report_comment
from flask_app.db import execute_db, get_db
from flask_app.blueprints.comments.forms import (
    CommentForm,
    CommentLikeForm,
    CommentDeleteForm,
    CommentReportForm,
)
from . import comments_bp

# ----------------------------------------------------------
# Add a new comment to a post
# ----------------------------------------------------------
@comments_bp.route("/add/<int:post_id>", methods=["POST"], endpoint="add_comment")
@login_required
def add_comment_route(post_id):
    """
    Handles comment submission on a post.
    """
    form = CommentForm()
    if current_user.is_suspended:
        flash(" Your account is temporarily restricted from commenting.", "warning")
        return redirect(url_for("posts.post_detail", post_id=post_id))

    post = get_post(post_id)

    if not post:
        flash(" Post not found.", "danger")
        return redirect(url_for("posts.view_posts"))

    author_suspended_until = post["author"].get("suspended_until") if post.get("author") else None
    if author_suspended_until and author_suspended_until > datetime.utcnow() and current_user.user_id != post["author"]["id"]:
        flash(" This story is temporarily unavailable.", "warning")
        return redirect(url_for("posts.view_posts"))

    if form.validate_on_submit():
        add_comment(
            post_id=post_id,
            user_id=current_user.user_id,
            content=form.content.data.strip(),
        )
        flash(" Comment added successfully!", "success")
    else:
        flash(" Comment cannot be empty or too long.", "warning")

    return redirect(url_for("posts.post_detail", post_id=post_id))

# ----------------------------------------------------------
# Delete a comment (only the author can delete)
# ----------------------------------------------------------
@comments_bp.route("/delete/<int:comment_id>", methods=["POST"])
@login_required
def delete_comment(comment_id):
    """
    Deletes a comment if the logged-in user is the author.
    """
    form = CommentDeleteForm()
    if not form.validate_on_submit():
        flash(" Unable to process delete request.", "warning")
        return redirect(request.referrer or url_for("posts.view_posts"))

    conn = get_db()
    comment = conn.execute(
        "SELECT * FROM comment WHERE comment_id = ?", (comment_id,)
    ).fetchone()

    if not comment:
        flash(" Comment not found.", "danger")
        return redirect(request.referrer or url_for("posts.view_posts"))

    if comment["user_id"] != current_user.user_id:
        flash(" You are not authorized to delete this comment.", "danger")
        return redirect(url_for("posts.post_detail", post_id=comment["post_id"]))

    execute_db("DELETE FROM comment WHERE comment_id = ?", (comment_id,))
    flash(" Comment deleted successfully.", "info")
    return redirect(url_for("posts.post_detail", post_id=comment["post_id"]))

@comments_bp.route("/like/<int:comment_id>", methods=["POST"], endpoint="toggle_like")
@login_required
def toggle_comment_like_route(comment_id):
    """Toggle the like status for a comment."""
    form = CommentLikeForm()
    if form.validate_on_submit():
        toggle_comment_like(comment_id, current_user.user_id)
    return redirect(request.referrer or url_for("posts.view_posts"))

@comments_bp.route("/report/<int:comment_id>", methods=["POST"], endpoint="report_comment")
@login_required
def report_comment_route(comment_id):
    form = CommentReportForm()
    redirect_post_id = None
    if form.validate_on_submit():
        success, message, suspended_until, redirect_post_id, target_user_id = report_comment(comment_id, current_user.user_id)
        flash(message, "success" if success else "warning")
        if success and suspended_until:
            flash(
                f" The author has been temporarily restricted until {suspended_until.strftime('%Y-%m-%d %H:%M')} due to repeated reports.",
                "info",
            )
        if target_user_id == current_user.user_id and suspended_until:
            current_user.suspended_until = suspended_until
    else:
        flash(" Unable to submit report.", "warning")

    return redirect(
        request.referrer
        or (url_for("posts.post_detail", post_id=redirect_post_id) if redirect_post_id else url_for("posts.view_posts"))
    )
