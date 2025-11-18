"""
Initialize the admin blueprint.
Used for reports, moderation tools, and admin dashboard.
"""

from flask import Blueprint

# Create the blueprint instance
admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/admin",            # All admin routes start with /admin/
    template_folder="templates"     # Optional: folder for admin-specific templates
)

# Import routes so they get registered with the app
from . import routes
