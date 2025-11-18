"""
Initialize the posts blueprint.
Handles post creation, listing, and viewing.
"""

from flask import Blueprint

# Create the blueprint instance
posts_bp = Blueprint(
    "posts",
    __name__,
    url_prefix="/posts",            # All post routes start with /posts/
    template_folder="templates"     # Post-related templates can go here
)

# Import route definitions
from . import routes
