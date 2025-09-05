from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_socketio import SocketIO 


db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()
socketio = SocketIO() 
# Configure login manager
login_manager.login_view = 'main.signin' # The route for the login page
login_manager.login_message_category = 'info' # The bootstrap class for flashed messages