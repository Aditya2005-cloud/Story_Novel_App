"""
forms.py
Flask-WTF form for adding comments to posts.
"""

from flask_wtf import FlaskForm
from wtforms import SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length


class CommentForm(FlaskForm):
    """Form for users to submit comments under a post."""

    content = TextAreaField(
        "Add a Comment",
        validators=[
            DataRequired(message="Please enter a comment."),
            Length(min=1, max=500, message="Comment must be between 1 and 500 characters."),
        ],
        render_kw={"rows": 3, "placeholder": "Write your thoughts..."},
    )

    submit = SubmitField("Post Comment")


class CommentLikeForm(FlaskForm):
    """Simple form to toggle likes on a comment."""

    submit = SubmitField("Like")


class CommentDeleteForm(FlaskForm):
    """Confirm deletion of a comment."""
    submit = SubmitField("Delete Comment")


class CommentReportForm(FlaskForm):
    """Submit a report for a comment."""
    submit = SubmitField("Report Comment")

