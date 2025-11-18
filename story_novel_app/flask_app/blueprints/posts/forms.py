from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length


class PostForm(FlaskForm):
    """
    Form for users to create or edit a post.
    Works with sqlite3 backend — saves data via models.create_post().
    """
    title = StringField(
        "Title",
        validators=[
            DataRequired(message="Please enter a post title."),
            Length(min=3, max=200, message="Title must be between 3 and 200 characters.")
        ],
        render_kw={"placeholder": "Enter your post title here..."}
    )

    content = TextAreaField(
        "Content",
        validators=[
            DataRequired(message="Please enter the content of your post.")
        ],
        render_kw={
            "rows": 8,
            "placeholder": "Write your story or article content here..."
        }
    )

    submit = SubmitField("Publish Post")


class PostLikeForm(FlaskForm):
    """Simple form to handle post like toggles."""
    submit = SubmitField("Like")


class PostDeleteForm(FlaskForm):
    """Confirm deletion of a post."""
    submit = SubmitField("Delete Post")


class PostReportForm(FlaskForm):
    """Submit a report for a post."""
    submit = SubmitField("Report Post")