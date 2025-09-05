import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app, db
from app.models.user import User

app = create_app()

def create_database_and_user():
    with app.app_context():
        # 🔧 First create the tables
        db.create_all()


        new_user = User(username='manit', email='manit@example.com', role='admin')
        new_user.set_password('yourpassword')
        db.session.add(new_user)
        db.session.commit()

        print("✅ User created and table initialized!")

if __name__ == '__main__':
    create_database_and_user()
