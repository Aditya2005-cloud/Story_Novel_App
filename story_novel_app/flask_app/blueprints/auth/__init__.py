"""
Initialize the authentication blueprint.
Handles user registration, login, and logout.
"""

from flask import Blueprint

# Create the blueprint instance
auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/auth",            # all routes will start with /auth/
    template_folder="templates"    # for login/register templates
)

# Import routes to register them
from . import routes
