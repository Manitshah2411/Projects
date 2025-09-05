# app/forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, PasswordField, SelectField, BooleanField, widgets, SelectField, SelectMultipleField, TextAreaField,FloatField, IntegerField, DateTimeLocalField
from wtforms.validators import Length, EqualTo, Email, DataRequired, ValidationError, NumberRange
from app.models.user import User, Salon, Appointment, PageContent
from flask_wtf.file import FileField, FileAllowed
from flask_login import current_user


class SignUpForm(FlaskForm):
    username = StringField(label="Username", validators=[Length(min=2,max=30), DataRequired()])
    email = StringField(label="Email", validators=[Email(),DataRequired()])
    password = PasswordField(label="Password", validators=[Length(min=8), DataRequired()])
    confirm_password = PasswordField(label="Confirm Password", validators=[EqualTo('password'), DataRequired()])
    role = SelectField("Role", choices=[('customer', 'Customer'), ('barber', 'Barber')], validators=[DataRequired()])
    submit = SubmitField(label="Sign up")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data).first():
            raise ValidationError("Email already registered.")

    def validate_username(self, field):
        if User.query.filter_by(username=field.data).first():
            raise ValidationError("Username already taken.")
        
class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember_me = BooleanField("Remember Me")  # make sure this is included too
    submit = SubmitField("Sign In")


# This is a helper widget to render checkboxes nicely
class MultiCheckboxField(SelectMultipleField):
    widget = widgets.ListWidget(prefix_label=False)
    option_widget = widgets.CheckboxInput()

# --- THIS IS THE NEW SALON FORM ---
class SalonForm(FlaskForm):
    name = StringField('Shop Name', validators=[DataRequired(), Length(min=2, max=100)])
    address = StringField('Address', validators=[DataRequired()])
    phone_number = StringField('Phone Number', validators=[DataRequired()])
    
    picture = FileField('Upload Shop Picture', validators=[FileAllowed(['jpg', 'png', 'jpeg'])])
    
    price_range = SelectField('Price Range', choices=[
        ('$', 'upto 50$ (Affordable)'),
        ('$$', 'upto 100$ (Mid-Range)'),
        ('$$$', 'above 200$ (Premium)')
    ], validators=[DataRequired()])

    submit = SubmitField('Create Shop')


class EditAboutForm(FlaskForm):
    title = StringField('Page Title', validators=[DataRequired()])
    content = TextAreaField('Page Content', validators=[DataRequired()])
    submit = SubmitField('Update Content')


class ServiceForm(FlaskForm):
    name = StringField('Service Name', validators=[DataRequired(), Length(min=2, max=100)])
    description = TextAreaField('Description')
    price = FloatField('Price (₹)', validators=[DataRequired(), NumberRange(min=0)])
    duration = IntegerField('Duration (in minutes)', validators=[DataRequired(), NumberRange(min=5)])
    submit = SubmitField('Save Service')


class BookingForm(FlaskForm):
    # The choices for this field will be populated dynamically in the route
    service = SelectField('Select a Service', coerce=int, validators=[DataRequired()])
    appointment_time = DateTimeLocalField('Choose Date and Time', format='%Y-%m-%dT%H:%M', validators=[DataRequired()])
    submit = SubmitField('Book Now')


class ReviewForm(FlaskForm):
    rating = SelectField('Rating', choices=[
        ('5', '★★★★★ - Excellent'),
        ('4', '★★★★☆ - Very Good'),
        ('3', '★★★☆☆ - Good'),
        ('2', '★★☆☆☆ - Fair'),
        ('1', '★☆☆☆☆ - Poor')
    ], validators=[DataRequired()])
    content = TextAreaField('Your Review', validators=[DataRequired(), Length(min=10)])
    submit = SubmitField('Submit Review')


class ProfileForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    picture = FileField('Update Profile Picture', validators=[FileAllowed(['jpg', 'png'])])
    submit = SubmitField('Update Profile')

    def validate_username(self, username):
        if username.data != current_user.username:
            user = User.query.filter_by(username=username.data).first()
            if user:
                raise ValidationError('That username is taken. Please choose a different one.')

    def validate_email(self, email):
        if email.data != current_user.email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('That email is taken. Please choose a different one.')
