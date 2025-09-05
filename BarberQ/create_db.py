from app import create_app, db
# Ensure ALL models are imported
from app.models.user import User, Salon, Appointment, PageContent, Review, Service

app = create_app()

with app.app_context():
    db.create_all()
    print(" Database and all tables created!")