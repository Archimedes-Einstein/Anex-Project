from flask_wtf import FlaskForm
from wtforms import SubmitField,StringField,EmailField,PasswordField, SelectField
from wtforms import validators
from wtforms.fields.simple import URLField
from wtforms.validators import Email,Length,InputRequired,URL
from wtforms.fields.datetime import DateField
from wtforms.validators import DataRequired
from flask_ckeditor import CKEditorField

class SignUpForm(FlaskForm):
    name = StringField('Name',[DataRequired()])
    email = EmailField('Email Address',[DataRequired(),Email('Invalid Email')],render_kw={'placeholder':'You@gmail.com','class':'form-control form-control-lg'})
    tel_no = StringField('Phone Number', [DataRequired()],render_kw={'class':'form-control form-control-lg','placeholder':'+234 (555) 000-0000'})
    password = PasswordField('Password',[InputRequired(),Length(min=8, message='Password must be at least 8 characters long.')],render_kw={'class':'form-control form-control-lg'})
    submit = SubmitField("Create Account",render_kw={'class':'btn btn-primary btn-lg w-100 mb-3'})

class LoginForm(FlaskForm):
    email = EmailField('Email',[DataRequired(),Email('Invalid Email')],render_kw={'placeholder':'You@gmail.com','class':'form-control form-control-lg'})
    password = PasswordField('Password',[InputRequired(),Length(min=8, message='Password must be at least 8 characters long.')],render_kw={'class':'form-control form-control-lg'})
    submit = SubmitField("Login",render_kw={'class':'btn btn-primary btn-lg w-100 mb-3'})

class ContactForm(FlaskForm):
    name = StringField('Name:',[DataRequired()])
    email = EmailField('Email:',[DataRequired()])
    tel_no = StringField('Phone Number:',[DataRequired()])
    msg = CKEditorField('Message:',[DataRequired()])
    submit = SubmitField('Send Now!',render_kw={'class':'btn btn-primary btn-lg w-100 mb-3'})

class MerchantForm(FlaskForm):
    name = StringField('Name:', [DataRequired()])
    email = EmailField('Email:',[DataRequired()])
    password = PasswordField('Password:',[DataRequired()])
    cac_reg_no = StringField('CAC Registration Number:',[DataRequired()])
    tel_no = StringField('Phone Number:', [DataRequired()])
    submit = SubmitField('Create let\'s go',render_kw={'class':'btn btn-primary btn-lg w-100 mb-3'})

class AddProductForm(FlaskForm):
    img_url = URLField('Image URL:',[DataRequired(),URL(message='Invalid URL: Please insert a valid URL.')])
    product_name = StringField('Product Name:',[DataRequired()])
    description = StringField('Product Description:',[DataRequired()])
    price = StringField('Price:',[DataRequired()])
    instock = StringField('Volume in Stock:',[DataRequired()])
    rating = SelectField('Rating',choices=[])
    submit = SubmitField('Add Product !')

class MerchantLoginForm(FlaskForm):
    email = EmailField('Email',[DataRequired(),Email('Invalid Email')],render_kw={'placeholder':'You@gmail.com','class':'form-control form-control-lg'})
    password = PasswordField('Password',[InputRequired(),Length(min=8, message='Password must be at least 8 characters long.')],render_kw={'class':'form-control form-control-lg'})
    submit = SubmitField("Login",render_kw={'class':'btn btn-primary btn-lg w-100 mb-3'})

class ApproveForm(FlaskForm):
    submit = SubmitField('Approve', render_kw={'class':'btn btn-success rounded-pill'})

class RejectForm(FlaskForm):
    submit = SubmitField('Reject', render_kw={'class':'btn btn-danger rounded-pill'})
