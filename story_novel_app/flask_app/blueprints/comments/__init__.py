"""
Initialize the comments blueprint.
"""

from flask import Blueprint

# Create the blueprint instance
comments_bp = Blueprint(
    "comments",
    __name__,
    url_prefix="/comments",          # all comment routes start with /comments
    template_folder="templates"      # relative to flask_app/blueprints/comments/
)

# Import routes to register them with the blueprint
from . import routes
