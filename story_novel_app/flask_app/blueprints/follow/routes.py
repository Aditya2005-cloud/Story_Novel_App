from flask import redirect, url_for, flash, request
from flask_login import login_required, current_user
from flask_app.models import follow_user, unfollow_user
from . import follow_bp


@follow_bp.route("/<int:user_id>", methods=["POST"], endpoint="follow_user")
@login_required
def follow_user_route(user_id):
    """Follow a user."""
    if user_id == current_user.user_id:
        flash("You cannot follow yourself.", "warning")
        return redirect(request.referrer or url_for("posts.view_posts"))
    
    success = follow_user(current_user.user_id, user_id)
    if success:
        flash("You are now following this user.", "success")
    else:
        flash("You are already following this user.", "info")
    
    return redirect(request.referrer or url_for("posts.view_posts"))


@follow_bp.route("/<int:user_id>/unfollow", methods=["POST"], endpoint="unfollow_user")
@login_required
def unfollow_user_route(user_id):
    """Unfollow a user."""
    unfollow_user(current_user.user_id, user_id)
    flash("You have unfollowed this user.", "info")
    return redirect(request.referrer or url_for("posts.view_posts"))

