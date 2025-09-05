from flask import Flask
from .extensions import db, login_manager, bcrypt, socketio
from config import Config
from dotenv import load_dotenv
from pathlib import Path 

env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)


    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    socketio.init_app(app)


    from .models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from .routes import main as main_blueprint
    app.register_blueprint(main_blueprint)

    return app
