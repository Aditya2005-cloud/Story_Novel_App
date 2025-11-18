from datetime import datetime

from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from flask_app.models import (
    create_post,
    list_posts,
    get_post,
    delete_post,
    search_posts as search_posts_model,
    get_user_liked_post_ids,
    get_user_liked_comment_ids,
    toggle_post_like,
    report_post,
    get_users_to_follow,
    get_trending_posts,
    get_featured_posts,
    get_popular_posts,
    get_recent_posts,
    get_following_posts,
)
from flask_app.db import execute_db, get_db
from flask_app.blueprints.posts.forms import PostForm, PostLikeForm, PostDeleteForm, PostReportForm
from flask_app.blueprints.comments.forms import (
    CommentForm,
    CommentLikeForm,
    CommentDeleteForm,
    CommentReportForm,
)
from . import posts_bp


# ----------------------------------------------------------
# HOME / POST LIST
# ----------------------------------------------------------
@posts_bp.route("/", endpoint="view_posts")
def view_posts():
    """
    Display posts with category filtering and featured carousel.
    """
    category = request.args.get("category", "all").lower()
    viewer_id = current_user.user_id if current_user.is_authenticated else None
    
    # Get posts based on category
    if category == "popular":
        posts = get_popular_posts(limit=100, viewer_id=viewer_id)
    elif category == "recent":
        posts = get_recent_posts(limit=100, viewer_id=viewer_id)
    elif category == "following":
        if current_user.is_authenticated:
            posts = get_following_posts(current_user.user_id, limit=100)
        else:
            posts = []
    else:  # "all" or default
        posts = list_posts(limit=100, viewer_id=viewer_id)

    liked_post_ids = set()
    if current_user.is_authenticated:
        liked_post_ids = get_user_liked_post_ids(current_user.user_id)

    for post in posts:
        post["liked"] = post["id"] in liked_post_ids

    post_like_form = PostLikeForm()

    # Featured posts for carousel
    featured_posts = get_featured_posts(limit=5, viewer_id=viewer_id)
    for post in featured_posts:
        post["liked"] = post["id"] in liked_post_ids

    # Sidebar data
    users_to_follow = []
    my_recent_posts = []
    if current_user.is_authenticated:
        users_to_follow = get_users_to_follow(current_user.user_id, limit=5)
        my_recent_posts = list_posts(limit=5, viewer_id=viewer_id, author_id=current_user.user_id)
    
    trending_posts = get_trending_posts(limit=5, viewer_id=viewer_id)
    for post in trending_posts:
        post["liked"] = post["id"] in liked_post_ids

    return render_template(
        "home.html",
        posts=posts,
        search_query=None,
        post_like_form=post_like_form,
        showing_personal_feed=False,
        users_to_follow=users_to_follow,
        trending_posts=trending_posts,
        featured_posts=featured_posts,
        my_recent_posts=my_recent_posts,
        current_category=category,
    )


# ----------------------------------------------------------
# SEARCH POSTS
# ----------------------------------------------------------
@posts_bp.route("/search", methods=["GET"], endpoint="search_posts")
def search_posts_route():
    """
    Search posts by title, content, or author.
    """
    query = request.args.get("q", "").strip()
    if not query:
        flash(" Please enter something to search.", "warning")
        return redirect(url_for("posts.view_posts"))

    posts = search_posts_model(
        query,
        viewer_id=current_user.user_id if current_user.is_authenticated else None,
    )

    liked_post_ids = set()
    if current_user.is_authenticated:
        liked_post_ids = get_user_liked_post_ids(current_user.user_id)

    for post in posts:
        post["liked"] = post["id"] in liked_post_ids

    post_like_form = PostLikeForm()

    # Featured posts for carousel (even in search)
    featured_posts = get_featured_posts(limit=5, viewer_id=current_user.user_id if current_user.is_authenticated else None)
    for post in featured_posts:
        post["liked"] = post["id"] in liked_post_ids

    # Sidebar data
    users_to_follow = []
    my_recent_posts = []
    if current_user.is_authenticated:
        users_to_follow = get_users_to_follow(current_user.user_id, limit=5)
        my_recent_posts = list_posts(limit=5, viewer_id=current_user.user_id, author_id=current_user.user_id)
    
    trending_posts = get_trending_posts(limit=5, viewer_id=current_user.user_id if current_user.is_authenticated else None)
    for post in trending_posts:
        post["liked"] = post["id"] in liked_post_ids

    return render_template(
        "home.html",
        posts=posts,
        search_query=query,
        post_like_form=post_like_form,
        showing_personal_feed=False,
        users_to_follow=users_to_follow,
        trending_posts=trending_posts,
        featured_posts=featured_posts,
        my_recent_posts=my_recent_posts,
        current_category="search",
    )


# ----------------------------------------------------------
# SINGLE POST DETAIL (with comments)
# ----------------------------------------------------------
@posts_bp.route("/<int:post_id>")
def post_detail(post_id):
    """
    View a single post and its comments.
    """
    post = get_post(post_id)
    if not post:
        flash(" Post not found.", "danger")
        return redirect(url_for("posts.view_posts"))

    author_suspended_until = post["author"].get("suspended_until") if post.get("author") else None
    if author_suspended_until and author_suspended_until > datetime.utcnow():
        if not current_user.is_authenticated or current_user.user_id != post["author"]["id"]:
            flash(" This story is temporarily unavailable.", "warning")
            return redirect(url_for("posts.view_posts"))

    comment_form = CommentForm()
    post_like_form = PostLikeForm()
    post_delete_form = PostDeleteForm()
    post_report_form = PostReportForm()
    comment_like_form = CommentLikeForm()
    comment_delete_form = CommentDeleteForm()
    comment_report_form = CommentReportForm()

    liked_post_ids = set()
    liked_comment_ids = set()
    if current_user.is_authenticated:
        liked_post_ids = get_user_liked_post_ids(current_user.user_id)
        liked_comment_ids = get_user_liked_comment_ids(current_user.user_id)

    post["liked"] = post["id"] in liked_post_ids
    for comment in post["comments"]:
        comment["liked"] = comment["id"] in liked_comment_ids

    return render_template(
        "post_detail.html",
        post=post,
        comments=post["comments"],
        form=comment_form,
        post_like_form=post_like_form,
        post_delete_form=post_delete_form,
        post_report_form=post_report_form,
        comment_like_form=comment_like_form,
        comment_delete_form=comment_delete_form,
        comment_report_form=comment_report_form,
    )


# ----------------------------------------------------------
# CREATE NEW POST
# ----------------------------------------------------------
@posts_bp.route("/create", methods=["GET", "POST"], endpoint="create_post")
@login_required
def create_post_route():
    """
    Allows an authenticated user to create a new post.
    """
    if current_user.is_suspended:
        until = current_user.suspended_until.strftime("%Y-%m-%d %H:%M") if current_user.suspended_until else "soon"
        flash(
            f" Your account is temporarily restricted from posting until {until}.",
            "warning",
        )
        return redirect(url_for("posts.view_posts"))

    form = PostForm()
    if form.validate_on_submit():
        create_post(current_user.user_id, form.title.data, form.content.data)
        flash(" Post created successfully!", "success")
        return redirect(url_for("posts.view_posts"))
    return render_template("create_post.html", form=form)


# ----------------------------------------------------------
# EDIT POST
# ----------------------------------------------------------
@posts_bp.route("/edit/<int:post_id>", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    """
    Allows the author to edit their post.
    """
    db = get_db()
    post = db.execute("SELECT * FROM post WHERE post_id = ?", (post_id,)).fetchone()

    if not post:
        flash(" Post not found.", "danger")
        return redirect(url_for("posts.view_posts"))

    if post["user_id"] != current_user.user_id:
        flash(" Unauthorized access.", "danger")
        return redirect(url_for("posts.view_posts"))

    form = PostForm(data={"title": post["title"], "content": post["content"]})

    if form.validate_on_submit():
        execute_db(
            "UPDATE post SET title = ?, content = ? WHERE post_id = ?",
            (form.title.data, form.content.data, post_id),
        )
        flash(" Post updated successfully!", "success")
        return redirect(url_for("posts.post_detail", post_id=post_id))

    return render_template("edit_post.html", form=form)


# ----------------------------------------------------------
# DELETE POST
# ----------------------------------------------------------
@posts_bp.route("/delete/<int:post_id>", methods=["POST"])
@login_required
def delete_post_route(post_id):
    """
    Allows the author to delete their own post.
    """
    form = PostDeleteForm()
    if form.validate_on_submit():
        success = delete_post(post_id, current_user.user_id)
        if success:
            flash(" Post deleted successfully.", "info")
        else:
            flash(" Unauthorized or post not found.", "danger")
    else:
        flash(" Unable to process delete request.", "warning")
    return redirect(url_for("posts.view_posts"))


@posts_bp.route("/<int:post_id>/like", methods=["POST"], endpoint="toggle_post_like")
@login_required
def toggle_post_like_route(post_id):
    """Toggle the like status for a post."""
    form = PostLikeForm()
    if form.validate_on_submit():
        toggle_post_like(post_id, current_user.user_id)
    return redirect(request.referrer or url_for("posts.post_detail", post_id=post_id))


@posts_bp.route("/<int:post_id>/report", methods=["POST"], endpoint="report_post_route")
@login_required
def report_post_route(post_id):
    form = PostReportForm()
    if form.validate_on_submit():
        success, message, suspended_until, target_user_id = report_post(post_id, current_user.user_id)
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

    return redirect(request.referrer or url_for("posts.post_detail", post_id=post_id))
