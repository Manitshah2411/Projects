import os
from dotenv import load_dotenv
from pathlib import Path

# --- THIS IS THE FIX ---
# Define the base directory of the project
basedir = Path(__file__).parent
# Load the .env file from the base directory
load_dotenv(dotenv_path=basedir / '.env')

class Config:
    """Set Flask configuration variables from .env file."""

    # General Config
    SECRET_KEY = os.environ.get('SECRET_KEY')
    FLASK_APP = os.environ.get('FLASK_APP')
    FLASK_ENV = os.environ.get('FLASK_ENV')

    # Database
    # Use an absolute path for the database to avoid ambiguity.
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + str(basedir / 'barberq.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

