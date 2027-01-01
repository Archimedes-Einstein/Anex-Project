import socket

from flask import Flask, render_template, redirect, flash, url_for, abort, request, session,make_response
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import Integer, Float, String
from sqlalchemy import MetaData
from flask_ckeditor import CKEditor
from flask_bootstrap import Bootstrap5
from flask_gravatar import Gravatar
from form import *
from flask_login import UserMixin, LoginManager, current_user, login_required, login_user, logout_user
from functools import wraps
import smtplib
from email.message import EmailMessage
from flask_bcrypt import Bcrypt
from flask_migrate import Migrate

login_manager = LoginManager()
import os
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
bootstrap = Bootstrap5(app)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv('SQLALCHEMY_DATABASE_URI')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
login_manager.init_app(app)
convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
ckeditor = CKEditor(app)
gravatar = Gravatar(app,
                    size=100,
                    rating='g',
                    default='retro',
                    force_default=False,
                    force_lower=False,
                    use_ssl=False,
                    base_url=None)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=convention)


db = SQLAlchemy(model_class=Base)
db.init_app(app)
migrate = Migrate(app, db)
bcrypt = Bcrypt(app)


class Users(UserMixin, db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    password: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False)
    tel_no: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[str] = mapped_column(String, default='user')


class Merchants(UserMixin, db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False)
    password: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String(22), default='pending', nullable=False)
    cac_reg_number: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)

    tel_no: Mapped[int] = mapped_column(Integer, nullable=False)
    products = relationship('Products', back_populates='merchant')


class Products(UserMixin, db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_name: Mapped[str] = mapped_column(String, nullable=False)
    product_img: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String)
    price: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str] = mapped_column(String, nullable=False)
    instock: Mapped[int] = mapped_column(Integer, nullable=False)
    rating: Mapped[float] = mapped_column(Float)
    merchant_id: Mapped[int] = mapped_column(Integer, db.ForeignKey('merchants.id'))
    merchant = relationship('Merchants', back_populates='products')


with app.app_context():
    db.create_all()


def admin_only(f):
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.id == 1:
            return f(*args, **kwargs)
        return abort(403)

    return wrapper


@login_manager.user_loader
def load_user(user_id):
    cac_reg_no = request.cookies.get('cac_reg_num')
    if not cac_reg_no:
        return db.get_or_404(Users, user_id)
    return Merchants.query.where(Merchants.cac_reg_number == cac_reg_no).scalar()


def merchant_only(f):
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        if current_user.status == 'approved':
            return f(*args, **kwargs)
        else:
            return abort(403)

    return wrapper


@app.route('/')
def home():
    products = db.session.execute(db.select(Products).order_by(Products.id.desc()).limit(4)).scalars().all()
    try:
        if current_user.id == 1:
            merchants = Merchants.query.order_by(Merchants.id).all()
            approve_form = ApproveForm()
            reject_form = RejectForm()
            users = Users.query.order_by(Users.id).all()
            return render_template('admin-dashboard.html', merchants=merchants, users=users, approve_form=approve_form,reject_form=reject_form )
    except AttributeError:
        return render_template('index.html', products=products)
    else:
        if current_user.id == 1:
            merchants = Merchants.query.order_by(Merchants.id).all()
            approve_form = ApproveForm()
            reject_form = RejectForm()
            users = Users.query.order_by(Users.id).all()
            return render_template('admin-dashboard.html', merchants=merchants, users=users, approve_form=approve_form,reject_form=reject_form )
        elif current_user.is_authenticated:
            return render_template('user.html', products=products)


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        if current_user.is_authenticated:
            return redirect(url_for('user_home'))
        return redirect(url_for('home'))
    return render_template('contact.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user_email = form.email.data
        password = form.password.data
        user = db.session.execute(db.select(Users).where(Users.email == user_email)).scalar()
        if user:
            if bcrypt.check_password_hash(user.password, password):
                login_user(user)
                return redirect(url_for('user_home'))
            else:
                flash('Invalid Password')
                return redirect(url_for('login'))
        else:
            flash('Invalid Email. Please try again.')
            return redirect(url_for('login'))
    return render_template('login.html', form=form)


@app.route('/sign-up.html', methods=['GET', 'POST'])
def sign_up():
    form = SignUpForm()
    if form.validate_on_submit():
        email = form.email.data
        already_a_user = db.session.execute(db.select(Users).where(Users.email == email)).scalar()
        if not already_a_user:
            password = bcrypt.generate_password_hash(form.password.data)
            with app.app_context():
                new_user = Users(name=form.name.data,
                                 email=form.email.data,
                                 password=password,
                                 tel_no=form.tel_no.data
                                 )
                db.session.add(new_user)
                db.session.commit()
                login_user(new_user)
                return redirect(url_for('user_home'))
        flash('This user already exists. Try logining in.')
        return redirect(url_for('login'))
    return render_template('sign-up.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))


@app.route('/merchant-login', methods=["POST", 'GET'])
def merchant_login():
    form = MerchantLoginForm()
    if form.validate_on_submit():
        merchant_email = form.email.data
        merchant_password = form.password.data
        merchant = db.session.execute(db.select(Merchants).where(Merchants.email == merchant_email)).scalar()
        hashed_passwd = merchant.password
        if merchant:
            if bcrypt.check_password_hash(hashed_passwd, merchant_password):
                logout_user()
                login_user(merchant)
                response = make_response('Status cookie')
                response.set_cookie('cac_reg_num',merchant.cac_reg_number)mmmmmmmm
                return redirect(url_for('merchant_home'))

            flash('Invalid password. Please key in the correct password.')
            return redirect(url_for('merchant_login'))

        flash('Invalid email. Please input the correct email.')
        return redirect(url_for('merchant_login'))

    return render_template('merchant-login.html', form=form)


@app.route('/change-user/<int:user_id>')
@login_required
def switch_user(user_id):
    merchant = db.session.execute(db.select(Merchants).where(Merchants.id == user_id)).scalar()
    if merchant.status == "approved":
        return redirect(url_for('merchant_login'))
    return render_template('pending-page.html')


@app.route('/approve-merchant/<int:merchant_id>',methods=["POST"])
@login_required
@admin_only
def approve_merchant(merchant_id):
    form = ApproveForm()
    merchant = Merchants.query.where(Merchants.id == merchant_id).scalar()
    merchant.status = "approved"
    db.session.commit()
    return redirect(url_for('home'))


@app.route('/reject-merchant/<int:merchant_id>',methods=["POST"])
@login_required
@admin_only
def reject_merchant(merchant_id):
    form = RejectForm()
    merchant = Merchants.query.where(Merchants.id == merchant_id).scalar()
    merchant.status = "rejected"
    db.session.commit()
    return redirect(url_for('home'))


@app.route('/delete-merchant/<int:merchant_id>')
@login_required
@admin_only
def delete_merchant(merchant_id):
    merchant = Merchants.query.where(Merchants.id == merchant_id).scalar()
    db.session.delete(merchant)
    db.session.commit()
    return redirect(url_for('home'))


@app.route('/delete-user/<int:user_id>')
@login_required
@admin_only
def delete_user(user_id):
    user = Users.query.where(Users.id == user_id).scalar()
    db.session.delete(user)
    db.session.commit()
    return redirect(url_for('home'))

@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/products', methods=["POST", "GET"])
def products():
    term = request.args.get('q', '').strip()
    query = db.select(Products).order_by(Products.id.desc())
    if term:
        query = query.where(Products.product_name.ilike(f'%{term}%') | Products.category.ilike(f'%{term}%'))
    product = db.session.execute(query).scalars().all()
    return render_template('products.html', products=product)


@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = db.get_or_404(Products, product_id)
    return render_template('product-detail.html', product=product)


@app.route('/cart')
def cart():
    cart_data = session.get('cart', {})
    items = []
    total = 0.0
    for product_id, quantity in cart_data.items():
        product = db.session.get(Products, int(product_id))
        if product:
            try:
                price = float(str(product.price).replace(',', '').replace('₦', '').strip())
            except (TypeError, ValueError):
                price = 0.0
            qty = max(1, int(quantity))
            subtotal = price * qty
            total += subtotal
            items.append({'product': product, 'quantity': qty, 'subtotal': subtotal})
    return render_template('cart.html', items=items, total=total)


@app.route('/cart/add/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    product = db.get_or_404(Products, product_id)
    cart_data = session.get('cart', {})
    key = str(product.id)
    cart_data[key] = int(cart_data.get(key, 0)) + 1
    session['cart'] = cart_data
    flash(f'{product.product_name} added to your cart.')
    return redirect(request.referrer or url_for('cart'))


@app.route('/cart/update/<int:product_id>', methods=['POST'])
def update_cart(product_id):
    cart_data = session.get('cart', {})
    key = str(product_id)
    quantity = request.form.get('quantity', type=int)
    if quantity is None or quantity < 1:
        cart_data.pop(key, None)
    else:
        cart_data[key] = min(quantity, 99)
    session['cart'] = cart_data
    return redirect(url_for('cart'))


@app.route('/checkout')
def checkout():
    items = []
    total = 0.0
    for product_id, quantity in session.get('cart', {}).items():
        product = db.session.get(Products, int(product_id))
        if product:
            try:
                price = float(str(product.price).replace(',', '').replace('₦', '').strip())
            except (TypeError, ValueError):
                price = 0.0
            qty = max(1, int(quantity))
            subtotal = price * qty
            total += subtotal
            items.append({'product': product, 'quantity': qty, 'subtotal': subtotal})
    return render_template('checkout.html', items=items, total=total)


@app.route('/create-merchant-account', methods=['GET', 'POST'])
@login_required
def create_merchant_account():
    form = MerchantForm()
    if form.validate_on_submit():
        email = form.email.data
        cac_reg_no = form.cac_reg_no.data
        already_exits = db.session.execute(
            db.select(Merchants).where(Merchants.email == email or Merchants.cac_reg_number == cac_reg_no)).scalar()
        if already_exits:
            return redirect(url_for('switch_user', user_id=already_exits.id))
        admin_user = Users.query.where(Users.id == 1).scalar()
        email = EmailMessage()
        email['Subject'] = 'Anexify Merchant Verification'
        email['From'] = os.getenv('GMAIL')
        email['To'] = 'ekejiubaarchimedes@gmail.com'
        email.set_content(f"""
        Name:{form.name.data}
        Email:{form.email.data}
        CAC Registration Number: {form.cac_reg_no.data}
        Tel_no:{form.tel_no.data}
        """)
        try:
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
                smtp.login(os.getenv('GMAIL'), os.getenv('APP_PASSWORD'))
                smtp.send_message(email)
        except socket.gaierror:
            flash('Sorry you are not connected to the internet ', 'danger')
            return redirect(request.url)
        else:
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
                smtp.login(os.getenv('GMAIL'), os.getenv('APP_PASSWORD'))
                smtp.send_message(email)
        finally:
            new_merchant = Merchants(
                business_name=form.name.data,
                email=form.email.data,
                password=bcrypt.generate_password_hash(form.password.data),
                cac_reg_number=form.cac_reg_no.data,
                tel_no=form.tel_no.data,
            )
            db.session.add(new_merchant)
            db.session.commit()
        return render_template('pending-page.html')

    return render_template('merchant-sign-up.html', form=form)


@app.route('/add-product/<category>', methods=['GET', 'POST'])
@login_required
def add_product(category):
    form = AddProductForm()
    already_a_merchant = db.session.execute(db.select(Merchants).where(Merchants.email == current_user.email)).scalar()
    if not already_a_merchant:
        return redirect(url_for('create_merchant_account'))
    if form.validate_on_submit():
        with app.app_context():
            new_product = Products(product_name=form.product_name.data,
                                   price=form.price.data,
                                   product_img=form.img_url.data,
                                   description=form.description.data,
                                   category=category,
                                   instock=form.instock.data,
                                   )
            db.session.add(new_product)
            db.session.commit()
            return redirect(url_for('merchant_home'))
    return render_template('add-products.html', form=form)


@app.route('/merchant-page')
@merchant_only
def merchant_home():
    merchant = db.session.execute(db.select(Merchants).where(Merchants.email == current_user.email)).scalar()
    return render_template('merchant.html', merchant=merchant)


@app.route('/user-page', methods=['GET', 'POST'])
@login_required
def user_home():
    product = db.session.execute(db.select(Products).order_by(Products.id)).scalars().all()
    return render_template('user.html', products=product)


if __name__ == "__main__":
    app.run(debug=True)
