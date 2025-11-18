from datetime import datetime, timedelta
from typing import Iterable, List, Set
from flask_login import UserMixin
from flask_app.db import get_db
from flask_app.extensions import bcrypt, login_manager

REPORT_THRESHOLD = 30
SUSPENSION_DURATION = timedelta(days=1)


# -------------------------------------------------------------
# USER MODEL (for Flask-Login)
# -------------------------------------------------------------
class User(UserMixin):
    """Lightweight wrapper for Flask-Login."""
    def __init__(self, row):
        self.user_id = row["user_id"]
        self.username = row["username"]
        self.email = row["email"]
        self.password_hash = row["password"]
        self.suspended_until = _parse_timestamp(row["suspended_until"]) if "suspended_until" in row.keys() else None

    def get_id(self):
        return str(self.user_id)

    @property
    def is_suspended(self):
        return self.suspended_until is not None and self.suspended_until > datetime.utcnow()


@login_manager.user_loader
def load_user(user_id):
    """Load user from database by ID (for Flask-Login)."""
    db = get_db()
    row = db.execute("SELECT * FROM user WHERE user_id = ?", (user_id,)).fetchone()
    return User(row) if row else None


# -------------------------------------------------------------
# USER FUNCTIONS
# -------------------------------------------------------------
def _parse_timestamp(raw_value):
    """Convert SQLite timestamp strings to datetime objects."""
    if not raw_value:
        return None
    if isinstance(raw_value, datetime):
        return raw_value

    value = str(raw_value)
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        pass

    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def _serialize_comment(row, like_count=0):
    """Return a dict that matches template expectations for comments."""
    return {
        "id": row["comment_id"],
        "content": row["description"],
        "timestamp": _parse_timestamp(row["created_at"]),
        "likes": like_count,
        "user": {
            "id": row["user_id"],
            "username": row["username"],
        },
    }


def _serialize_post(row, comment_count=0, comments=None, like_count=0, viewer_comment=None):
    """Return a dict that matches template expectations for posts."""
    serialized_comments = comments if comments is not None else [
        {} for _ in range(comment_count)
    ]

    author_suspended_until = None
    if "author_suspended_until" in row.keys():
        author_suspended_until = _parse_timestamp(row["author_suspended_until"])

    return {
        "id": row["post_id"],
        "title": row["title"],
        "content": row["content"],
        "timestamp": _parse_timestamp(row["created_at"]),
        "likes": like_count,
        "author": {
            "id": row["user_id"],
            "username": row["author_name"],
            "suspended_until": author_suspended_until,
        },
        "comments": serialized_comments,
        "viewer_comment": viewer_comment,
    }


def register_user(username, email, password, bio=""):
    """Register a new user."""
    db = get_db()
    hashed = bcrypt.generate_password_hash(password).decode("utf-8")
    db.execute(
        "INSERT INTO user (username, email, password, bio) VALUES (?, ?, ?, ?)",
        (username, email, hashed, bio),
    )
    db.commit()


def verify_user(email, password):
    """Verify credentials and return User if valid."""
    db = get_db()
    row = db.execute("SELECT * FROM user WHERE email = ?", (email,)).fetchone()
    if row and bcrypt.check_password_hash(row["password"], password):
        return User(row)
    return None


# -------------------------------------------------------------
# POST FUNCTIONS
# -------------------------------------------------------------
def create_post(user_id, title, content):
    """Create a new post."""
    db = get_db()
    db.execute(
        "INSERT INTO post (user_id, title, content) VALUES (?, ?, ?)",
        (user_id, title, content),
    )
    db.commit()


def get_post(post_id):
    """Fetch a single post by ID."""
    db = get_db()
    row = db.execute(
        """SELECT p.*, u.username AS author_name, u.suspended_until AS author_suspended_until
           FROM post p
           JOIN user u ON p.user_id = u.user_id
           WHERE p.post_id = ?""",
        (post_id,),
    ).fetchone()

    if not row:
        return None

    comments = get_comments(post_id)
    like_count = get_post_like_count(post_id)
    return _serialize_post(
        row,
        comment_count=len(comments),
        comments=comments,
        like_count=like_count,
    )


def _comment_counts_for(post_ids: List[int]):
    """Return a mapping of post_id -> comment count for provided ids."""
    if not post_ids:
        return {}

    db = get_db()
    placeholders = ",".join("?" for _ in post_ids)
    rows = db.execute(
        f"SELECT post_id, COUNT(*) AS total FROM comment "
        f"WHERE post_id IN ({placeholders}) GROUP BY post_id",
        post_ids,
    ).fetchall()
    return {row["post_id"]: row["total"] for row in rows}


def _post_like_counts(post_ids: Iterable[int]):
    """Return a mapping of post_id -> like count."""
    post_ids = list(post_ids)
    if not post_ids:
        return {}

    db = get_db()
    placeholders = ",".join("?" for _ in post_ids)
    rows = db.execute(
        f"SELECT post_id, COUNT(*) AS total FROM like "
        f"WHERE post_id IN ({placeholders}) GROUP BY post_id",
        post_ids,
    ).fetchall()
    return {row["post_id"]: row["total"] for row in rows}


def _comment_like_counts(comment_ids: Iterable[int]):
    """Return a mapping of comment_id -> like count."""
    comment_ids = list(comment_ids)
    if not comment_ids:
        return {}

    db = get_db()
    placeholders = ",".join("?" for _ in comment_ids)
    rows = db.execute(
        f"SELECT comment_id, COUNT(*) AS total FROM comment_like "
        f"WHERE comment_id IN ({placeholders}) GROUP BY comment_id",
        comment_ids,
    ).fetchall()
    return {row["comment_id"]: row["total"] for row in rows}


def _get_viewer_comment_map(user_id: int, post_ids: Iterable[int]):
    """Return the latest comment per post authored by the viewer."""
    post_ids = list(post_ids)
    if not post_ids:
        return {}

    db = get_db()
    placeholders = ",".join("?" for _ in post_ids)
    rows = db.execute(
        f"""SELECT comment_id, post_id, description, created_at
               FROM comment
               WHERE user_id = ? AND post_id IN ({placeholders})
               ORDER BY created_at DESC""",
        (user_id, *post_ids),
    ).fetchall()

    comment_map = {}
    for row in rows:
        post_id = row["post_id"]
        if post_id in comment_map:
            continue
        comment_map[post_id] = {
            "id": row["comment_id"],
            "content": row["description"],
            "timestamp": _parse_timestamp(row["created_at"]),
        }
    return comment_map


def _serialize_post_rows(post_rows, comment_counts, like_counts, viewer_id=None, only_with_viewer_comment=False):
    """Serialize post rows, optionally annotating with viewer-specific data."""
    post_ids = [row["post_id"] for row in post_rows]
    viewer_comments = _get_viewer_comment_map(viewer_id, post_ids) if viewer_id else {}
    now = datetime.utcnow()
    serialized = []

    for row in post_rows:
        suspended_until = None
        if "author_suspended_until" in row.keys():
            suspended_until = _parse_timestamp(row["author_suspended_until"])
        if suspended_until and suspended_until > now and (viewer_id is None or row["user_id"] != viewer_id):
            continue

        viewer_comment = viewer_comments.get(row["post_id"]) if viewer_id else None
        if only_with_viewer_comment and viewer_comment is None:
            continue

        serialized.append(
            _serialize_post(
                row,
                comment_count=comment_counts.get(row["post_id"], 0),
                like_count=like_counts.get(row["post_id"], 0),
                viewer_comment=viewer_comment,
            )
        )

    return serialized


def list_posts(limit=20, viewer_id=None, only_with_viewer_comment=False, author_id=None):
    """List posts, optionally filtered for an author and annotated for a specific viewer."""
    db = get_db()

    base_query = [
        "SELECT p.*, u.username AS author_name, u.suspended_until AS author_suspended_until",
        "FROM post p JOIN user u ON p.user_id = u.user_id",
    ]
    params = []

    if author_id is not None:
        base_query.append("WHERE p.user_id = ?")
        params.append(author_id)

    base_query.append("ORDER BY p.created_at DESC LIMIT ?")
    params.append(limit)

    post_rows = db.execute("\n".join(base_query), tuple(params)).fetchall()

    comment_counts = _comment_counts_for([row["post_id"] for row in post_rows])
    like_counts = _post_like_counts([row["post_id"] for row in post_rows])
    return _serialize_post_rows(
        post_rows,
        comment_counts,
        like_counts,
        viewer_id=viewer_id,
        only_with_viewer_comment=only_with_viewer_comment,
    )


def search_posts(query, limit=50, viewer_id=None):
    """Search posts by title, content, or author username."""
    db = get_db()
    like_term = f"%{query.lower()}%"
    post_rows = db.execute(
        """SELECT p.*, u.username AS author_name, u.suspended_until AS author_suspended_until
           FROM post p
           JOIN user u ON p.user_id = u.user_id
           WHERE lower(p.title) LIKE ?
              OR lower(p.content) LIKE ?
              OR lower(u.username) LIKE ?
           ORDER BY p.created_at DESC
           LIMIT ?""",
        (like_term, like_term, like_term, limit),
    ).fetchall()

    comment_counts = _comment_counts_for([row["post_id"] for row in post_rows])
    like_counts = _post_like_counts([row["post_id"] for row in post_rows])
    return _serialize_post_rows(
        post_rows,
        comment_counts,
        like_counts,
        viewer_id=viewer_id,
        only_with_viewer_comment=False,
    )


def delete_post(post_id, user_id):
    """Delete a post if the user is the author."""
    db = get_db()
    post = db.execute("SELECT * FROM post WHERE post_id = ?", (post_id,)).fetchone()
    if post and post["user_id"] == user_id:
        db.execute("DELETE FROM post WHERE post_id = ?", (post_id,))
        db.commit()
        return True
    return False


# -------------------------------------------------------------
# COMMENT FUNCTIONS
# -------------------------------------------------------------
def add_comment(post_id, user_id, content):
    """Add a new comment to a post."""
    db = get_db()
    db.execute(
        "INSERT INTO comment (post_id, user_id, description) VALUES (?, ?, ?)",
        (post_id, user_id, content),
    )
    db.commit()


def get_comments(post_id):
    """Fetch all comments for a specific post."""
    db = get_db()
    rows = db.execute(
        """SELECT c.*, u.username FROM comment c
           JOIN user u ON c.user_id = u.user_id
           WHERE c.post_id = ? ORDER BY c.created_at ASC""",
        (post_id,),
    ).fetchall()
    like_counts = _comment_like_counts([row["comment_id"] for row in rows])
    return [
        _serialize_comment(row, like_count=like_counts.get(row["comment_id"], 0))
        for row in rows
    ]


def delete_comment(comment_id, user_id):
    """Delete a comment if the current user is the author."""
    db = get_db()
    comment = db.execute(
        "SELECT * FROM comment WHERE comment_id = ?", (comment_id,)
    ).fetchone()
    if comment and comment["user_id"] == user_id:
        db.execute("DELETE FROM comment WHERE comment_id = ?", (comment_id,))
        db.commit()
        return True
    return False


# -------------------------------------------------------------
# FETCH USER BY ID (for Flask-Login)
# -------------------------------------------------------------
def get_user_by_id(user_id):
    """Fetch a single user by ID (used by Flask-Login)."""
    db = get_db()
    row = db.execute("SELECT * FROM user WHERE user_id = ?", (user_id,)).fetchone()
    return User(row) if row else None


# -------------------------------------------------------------
# LIKE HELPERS
# -------------------------------------------------------------
def get_post_like_count(post_id: int) -> int:
    """Return the number of likes for a post."""
    db = get_db()
    row = db.execute(
        "SELECT COUNT(*) AS total FROM like WHERE post_id = ?", (post_id,)
    ).fetchone()
    return row["total"] if row else 0


def get_comment_like_count(comment_id: int) -> int:
    """Return the number of likes for a comment."""
    db = get_db()
    row = db.execute(
        "SELECT COUNT(*) AS total FROM comment_like WHERE comment_id = ?",
        (comment_id,),
    ).fetchone()
    return row["total"] if row else 0


def get_user_liked_post_ids(user_id: int) -> Set[int]:
    """Return a set of post IDs liked by the user."""
    db = get_db()
    rows = db.execute(
        "SELECT post_id FROM like WHERE user_id = ?", (user_id,)
    ).fetchall()
    return {row["post_id"] for row in rows}


def get_user_liked_comment_ids(user_id: int) -> Set[int]:
    """Return a set of comment IDs liked by the user."""
    db = get_db()
    rows = db.execute(
        "SELECT comment_id FROM comment_like WHERE user_id = ?", (user_id,)
    ).fetchall()
    return {row["comment_id"] for row in rows}


def toggle_post_like(post_id: int, user_id: int) -> None:
    """Toggle a like for a post by a user."""
    db = get_db()
    existing = db.execute(
        "SELECT 1 FROM like WHERE post_id = ? AND user_id = ?", (post_id, user_id)
    ).fetchone()
    if existing:
        db.execute(
            "DELETE FROM like WHERE post_id = ? AND user_id = ?", (post_id, user_id)
        )
    else:
        db.execute(
            "INSERT INTO like (user_id, post_id) VALUES (?, ?)", (user_id, post_id)
        )
    db.commit()


def toggle_comment_like(comment_id: int, user_id: int) -> None:
    """Toggle a like for a comment by a user."""
    db = get_db()
    existing = db.execute(
        "SELECT 1 FROM comment_like WHERE comment_id = ? AND user_id = ?",
        (comment_id, user_id),
    ).fetchone()
    if existing:
        db.execute(
            "DELETE FROM comment_like WHERE comment_id = ? AND user_id = ?",
            (comment_id, user_id),
        )
    else:
        db.execute(
            "INSERT INTO comment_like (user_id, comment_id) VALUES (?, ?)",
            (user_id, comment_id),
        )
    db.commit()


def _get_total_reports_for_user(user_id: int) -> int:
    db = get_db()
    row = db.execute(
        """SELECT COUNT(*) AS total
               FROM report r
               LEFT JOIN post p ON r.post_id = p.post_id
               LEFT JOIN comment c ON r.comment_id = c.comment_id
               WHERE p.user_id = ? OR c.user_id = ?""",
        (user_id, user_id),
    ).fetchone()
    return row["total"] if row else 0


def _apply_suspension_if_needed(user_id: int):
    db = get_db()
    total_reports = _get_total_reports_for_user(user_id)
    row = db.execute("SELECT suspended_until FROM user WHERE user_id = ?", (user_id,)).fetchone()
    current_until = _parse_timestamp(row["suspended_until"]) if row and row["suspended_until"] else None

    if total_reports >= REPORT_THRESHOLD:
        proposed_until = datetime.utcnow() + SUSPENSION_DURATION
        if not current_until or proposed_until > current_until:
            db.execute("UPDATE user SET suspended_until = ? WHERE user_id = ?", (proposed_until, user_id))
            db.commit()
            return proposed_until
        return current_until

    return current_until if current_until and current_until > datetime.utcnow() else None


def report_post(post_id: int, reporter_id: int):
    db = get_db()
    post = db.execute("SELECT user_id FROM post WHERE post_id = ?", (post_id,)).fetchone()
    if not post:
        return False, "Post not found.", None, None
    if post["user_id"] == reporter_id:
        return False, "You cannot report your own post.", None, post["user_id"]

    existing = db.execute(
        "SELECT 1 FROM report WHERE post_id = ? AND reporter_id = ?",
        (post_id, reporter_id),
    ).fetchone()
    if existing:
        return False, "You have already reported this post.", None, post["user_id"]

    db.execute(
        "INSERT INTO report (post_id, reporter_id) VALUES (?, ?)",
        (post_id, reporter_id),
    )
    db.commit()

    suspended_until = _apply_suspension_if_needed(post["user_id"])
    return True, "Post reported successfully.", suspended_until, post["user_id"]


def report_comment(comment_id: int, reporter_id: int):
    db = get_db()
    comment = db.execute(
        "SELECT comment_id, post_id, user_id FROM comment WHERE comment_id = ?",
        (comment_id,),
    ).fetchone()
    if not comment:
        return False, "Comment not found.", None, None, None
    if comment["user_id"] == reporter_id:
        return False, "You cannot report your own comment.", None, comment["post_id"], comment["user_id"]

    existing = db.execute(
        "SELECT 1 FROM report WHERE comment_id = ? AND reporter_id = ?",
        (comment_id, reporter_id),
    ).fetchone()
    if existing:
        return False, "You have already reported this comment.", None, comment["post_id"], comment["user_id"]

    db.execute(
        "INSERT INTO report (comment_id, reporter_id) VALUES (?, ?)",
        (comment_id, reporter_id),
    )
    db.commit()

    suspended_until = _apply_suspension_if_needed(comment["user_id"])
    return True, "Comment reported successfully.", suspended_until, comment["post_id"], comment["user_id"]


# -------------------------------------------------------------
# FOLLOW SYSTEM FUNCTIONS
# -------------------------------------------------------------
def follow_user(follower_id: int, following_id: int) -> bool:
    """Follow a user. Returns True if successful, False if already following or invalid."""
    if follower_id == following_id:
        return False
    
    db = get_db()
    existing = db.execute(
        "SELECT 1 FROM follow WHERE follower_id = ? AND following_id = ?",
        (follower_id, following_id)
    ).fetchone()
    
    if existing:
        return False
    
    db.execute(
        "INSERT INTO follow (follower_id, following_id) VALUES (?, ?)",
        (follower_id, following_id)
    )
    db.commit()
    return True


def unfollow_user(follower_id: int, following_id: int) -> bool:
    """Unfollow a user. Returns True if successful."""
    db = get_db()
    db.execute(
        "DELETE FROM follow WHERE follower_id = ? AND following_id = ?",
        (follower_id, following_id)
    )
    db.commit()
    return True


def is_following(follower_id: int, following_id: int) -> bool:
    """Check if a user is following another user."""
    if follower_id is None or following_id is None:
        return False
    db = get_db()
    row = db.execute(
        "SELECT 1 FROM follow WHERE follower_id = ? AND following_id = ?",
        (follower_id, following_id)
    ).fetchone()
    return row is not None


def get_follower_count(user_id: int) -> int:
    """Get the number of followers for a user."""
    db = get_db()
    row = db.execute(
        "SELECT COUNT(*) AS total FROM follow WHERE following_id = ?",
        (user_id,)
    ).fetchone()
    return row["total"] if row else 0


def get_following_count(user_id: int) -> int:
    """Get the number of users a user is following."""
    db = get_db()
    row = db.execute(
        "SELECT COUNT(*) AS total FROM follow WHERE follower_id = ?",
        (user_id,)
    ).fetchone()
    return row["total"] if row else 0


def get_users_to_follow(viewer_id: int, limit: int = 10) -> List[dict]:
    """Get a list of users that the viewer is not following, excluding themselves."""
    db = get_db()
    rows = db.execute(
        """SELECT u.user_id, u.username, u.bio,
                  (SELECT COUNT(*) FROM follow WHERE following_id = u.user_id) AS follower_count
           FROM user u
           WHERE u.user_id != ?
             AND u.user_id NOT IN (
                 SELECT following_id FROM follow WHERE follower_id = ?
             )
           ORDER BY follower_count DESC, u.created_at DESC
           LIMIT ?""",
        (viewer_id, viewer_id, limit)
    ).fetchall()
    
    return [
        {
            "id": row["user_id"],
            "username": row["username"],
            "bio": row["bio"] or "",
            "follower_count": row["follower_count"],
        }
        for row in rows
    ]


def get_trending_posts(limit: int = 5, viewer_id: int = None) -> List[dict]:
    """Get trending posts based on likes, comments, and views."""
    db = get_db()
    
    # Calculate engagement score: (likes * 2) + (comments * 1.5) + (views * 0.1)
    # Order by engagement score and recency
    rows = db.execute(
        """SELECT p.*, u.username AS author_name, u.suspended_until AS author_suspended_until,
                  COALESCE(like_counts.like_count, 0) AS like_count,
                  COALESCE(comment_counts.comment_count, 0) AS comment_count,
                  COALESCE(p.views, 0) AS view_count,
                  (COALESCE(like_counts.like_count, 0) * 2 + 
                   COALESCE(comment_counts.comment_count, 0) * 1.5 + 
                   COALESCE(p.views, 0) * 0.1) AS engagement_score
           FROM post p
           JOIN user u ON p.user_id = u.user_id
           LEFT JOIN (
               SELECT post_id, COUNT(*) AS like_count
               FROM like
               GROUP BY post_id
           ) like_counts ON p.post_id = like_counts.post_id
           LEFT JOIN (
               SELECT post_id, COUNT(*) AS comment_count
               FROM comment
               GROUP BY post_id
           ) comment_counts ON p.post_id = comment_counts.post_id
           WHERE (u.suspended_until IS NULL OR datetime(u.suspended_until) < datetime('now'))
           ORDER BY engagement_score DESC, p.created_at DESC
           LIMIT ?""",
        (limit,)
    ).fetchall()
    
    post_ids = [row["post_id"] for row in rows]
    like_counts_map = _post_like_counts(post_ids)
    comment_counts_map = _comment_counts_for(post_ids)
    
    return _serialize_post_rows(
        rows,
        comment_counts_map,
        like_counts_map,
        viewer_id=viewer_id,
        only_with_viewer_comment=False,
    )


def get_featured_posts(limit: int = 5, viewer_id: int = None) -> List[dict]:
    """Get featured posts (top trending with high engagement)."""
    db = get_db()
    
    # Get top posts by engagement score
    rows = db.execute(
        """SELECT p.*, u.username AS author_name, u.suspended_until AS author_suspended_until,
                  COALESCE(like_counts.like_count, 0) AS like_count,
                  COALESCE(comment_counts.comment_count, 0) AS comment_count,
                  COALESCE(p.views, 0) AS view_count,
                  (COALESCE(like_counts.like_count, 0) * 3 + 
                   COALESCE(comment_counts.comment_count, 0) * 2 + 
                   COALESCE(p.views, 0) * 0.2) AS engagement_score
           FROM post p
           JOIN user u ON p.user_id = u.user_id
           LEFT JOIN (
               SELECT post_id, COUNT(*) AS like_count
               FROM like
               GROUP BY post_id
           ) like_counts ON p.post_id = like_counts.post_id
           LEFT JOIN (
               SELECT post_id, COUNT(*) AS comment_count
               FROM comment
               GROUP BY post_id
           ) comment_counts ON p.post_id = comment_counts.post_id
           WHERE (u.suspended_until IS NULL OR datetime(u.suspended_until) < datetime('now'))
           ORDER BY engagement_score DESC, p.created_at DESC
           LIMIT ?""",
        (limit,)
    ).fetchall()
    
    post_ids = [row["post_id"] for row in rows]
    like_counts_map = _post_like_counts(post_ids)
    comment_counts_map = _comment_counts_for(post_ids)
    
    return _serialize_post_rows(
        rows,
        comment_counts_map,
        like_counts_map,
        viewer_id=viewer_id,
        only_with_viewer_comment=False,
    )


def get_popular_posts(limit: int = 20, viewer_id: int = None) -> List[dict]:
    """Get popular posts based on likes and comments."""
    db = get_db()
    
    rows = db.execute(
        """SELECT p.*, u.username AS author_name, u.suspended_until AS author_suspended_until,
                  COALESCE(like_counts.like_count, 0) AS like_count,
                  COALESCE(comment_counts.comment_count, 0) AS comment_count
           FROM post p
           JOIN user u ON p.user_id = u.user_id
           LEFT JOIN (
               SELECT post_id, COUNT(*) AS like_count
               FROM like
               GROUP BY post_id
           ) like_counts ON p.post_id = like_counts.post_id
           LEFT JOIN (
               SELECT post_id, COUNT(*) AS comment_count
               FROM comment
               GROUP BY post_id
           ) comment_counts ON p.post_id = comment_counts.post_id
           WHERE (u.suspended_until IS NULL OR datetime(u.suspended_until) < datetime('now'))
           ORDER BY (COALESCE(like_counts.like_count, 0) + COALESCE(comment_counts.comment_count, 0)) DESC,
                    p.created_at DESC
           LIMIT ?""",
        (limit,)
    ).fetchall()
    
    post_ids = [row["post_id"] for row in rows]
    like_counts_map = _post_like_counts(post_ids)
    comment_counts_map = _comment_counts_for(post_ids)
    
    return _serialize_post_rows(
        rows,
        comment_counts_map,
        like_counts_map,
        viewer_id=viewer_id,
        only_with_viewer_comment=False,
    )


def get_recent_posts(limit: int = 20, viewer_id: int = None) -> List[dict]:
    """Get most recently published posts."""
    return list_posts(limit=limit, viewer_id=viewer_id, only_with_viewer_comment=False, author_id=None)


def get_following_posts(follower_id: int, limit: int = 20) -> List[dict]:
    """Get posts from users that the current user is following."""
    db = get_db()
    
    rows = db.execute(
        """SELECT p.*, u.username AS author_name, u.suspended_until AS author_suspended_until
           FROM post p
           JOIN user u ON p.user_id = u.user_id
           JOIN follow f ON p.user_id = f.following_id
           WHERE f.follower_id = ?
             AND (u.suspended_until IS NULL OR datetime(u.suspended_until) < datetime('now'))
           ORDER BY p.created_at DESC
           LIMIT ?""",
        (follower_id, limit)
    ).fetchall()
    
    post_ids = [row["post_id"] for row in rows]
    comment_counts = _comment_counts_for(post_ids)
    like_counts = _post_like_counts(post_ids)
    
    return _serialize_post_rows(
        rows,
        comment_counts,
        like_counts,
        viewer_id=follower_id,
        only_with_viewer_comment=False,
    )