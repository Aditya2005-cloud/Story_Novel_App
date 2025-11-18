from flask_login import LoginManager
from flask_bcrypt import Bcrypt

# Initialize the extensions
login_manager = LoginManager()
bcrypt = Bcrypt()

# Configure login behavior
login_manager.login_view = "auth.login"           # Redirect to 'auth.login' if unauthenticated
login_manager.login_message = "Please log in to continue."
login_manager.login_message_category = "info"
