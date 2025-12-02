from flask import Flask, render_template, request, redirect, url_for, flash
from flask_pymongo import PyMongo
from bson.objectid import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from datetime import datetime
import pandas as pd
import csv

app = Flask(__name__)
app.config['MONGO_URI'] = 'mongodb://localhost:27017/janseva'
app.config['SECRET_KEY'] = 'your_secret_key'
mongo = PyMongo(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# -------------------- User Class --------------------
class User(UserMixin):
    def __init__(self, user_data):
        self.id = str(user_data['_id'])
        self.username = user_data.get('username', '')
        self.email = user_data.get('email', '')
        self.password = user_data.get('password', '')

@login_manager.user_loader
def load_user(user_id):
    user = mongo.db.users.find_one({"_id": ObjectId(user_id)})
    if user:
        return User(user)
    return None

# -------------------- Routes --------------------
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        username = request.form.get('username')
        dob = request.form.get('dob')  # Expected format: YYYY-MM-DD
        gender = request.form.get('gender')
        phone = request.form.get('phone')
        email = request.form.get('email')
        password = generate_password_hash(request.form.get('password'))

        existing_user = mongo.db.users.find_one({"email": email})
        if existing_user:
            flash('Email already registered!', 'danger')
            return redirect(url_for('register'))

        mongo.db.users.insert_one({
            'first_name': first_name,
            'last_name': last_name,
            'username': username,
            'dob': dob,
            'gender': gender,
            'phone': phone,
            'email': email,
            'password': password,
            'created_at': datetime.now()
        })

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('home'))

    return render_template('register.html')

@app.route('/login', methods=['POST'])
def login():
    email = request.form['email']
    password = request.form['password']

    user = mongo.db.users.find_one({"email": email})

    if user and check_password_hash(user['password'], password):
        user_obj = User(user)
        login_user(user_obj)

        mongo.db.users.update_one(
            {"_id": user["_id"]},
            {"$set": {"last_login": datetime.now()}}
        )
        return redirect(url_for('dashboard'))

    flash('Invalid email or password!', 'danger')
    return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def dashboard():
    user_data = mongo.db.users.find_one({"_id": ObjectId(current_user.id)})
    return render_template('dashboard.html',
                           current_user=current_user,
                           created_at=user_data.get('created_at'),
                           last_login=user_data.get('last_login'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route('/my_schemes')
def my_schemes():
    try:
        df = pd.read_csv('MP_Farmer_Schemes.csv')
        farmer_schemes = df.to_dict(orient='records')
    except Exception as e:
        print("Error reading CSV file:", e)
        farmer_schemes = []

    return render_template('my_schemes.html', farmer_schemes=farmer_schemes)

@app.route('/view_profile')
@login_required
def view_profile():
    user_data = mongo.db.users.find_one({"_id": ObjectId(current_user.id)})

    # Format dob to yyyy-mm-dd for HTML input
    if 'dob' in user_data:
        try:
            dob = datetime.strptime(user_data['dob'], '%d-%m-%Y')
            user_data['dob'] = dob.strftime('%Y-%m-%d')
        except ValueError:
            try:
                dob = datetime.strptime(user_data['dob'], '%Y-%m-%d')
                user_data['dob'] = dob.strftime('%Y-%m-%d')
            except:
                user_data['dob'] = ''

    return render_template("view_profile.html", user=user_data)

@app.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_password = request.form['current_password']
        new_password = request.form['new_password']

        user = mongo.db.users.find_one({'email': current_user.email})

        if user and check_password_hash(user['password'], current_password):
            hashed_new_password = generate_password_hash(new_password)
            mongo.db.users.update_one(
                {'email': current_user.email},
                {'$set': {'password': hashed_new_password}}
            )
            flash("Password updated successfully!", "success")
        else:
            flash("Incorrect current password.", "error")

        return redirect(url_for('change_password'))

    return render_template('change_password.html')

@app.route('/profile')
@login_required
def profile():
    user_data = mongo.db.users.find_one({"_id": ObjectId(current_user.id)})

    if 'dob' in user_data:
        try:
            dob = datetime.strptime(user_data['dob'], '%d-%m-%Y')
            user_data['dob'] = dob.strftime('%Y-%m-%d')
        except:
            user_data['dob'] = ''

    return render_template('profile.html', user=user_data)

@app.route('/update_profile', methods=['POST'])
@login_required
def update_profile():
    # Get the data from the form
    email = request.form['email']
    dob = request.form['dob']
    category = request.form['category']

    # Update the user data in MongoDB
    mongo.db.users.update_one(
        {"_id": ObjectId(current_user.id)},
        {"$set": {
            "email": email,
            "dob": dob,
            "category": category,
            "updated_at": datetime.now()
        }}
    )

    # Flash a success message
    flash('Profile updated successfully!', 'success')
    
    return redirect(url_for('view_profile'))

@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')

        mongo.db.feedback.insert_one({
            'name': name,
            'email': email,
            'message': message,
            'submitted_at': datetime.now()
        })

        flash('Thank you for your feedback!', 'success')
        return redirect(url_for('feedback'))

    return render_template('feedback.html')

@app.route('/help')
def help():
    try:
        return render_template('help.html')
    except Exception as e:
        flash(f"Error loading help page: {str(e)}", "danger")
        return redirect(url_for('dashboard'))

@app.route('/farmer')
def farmer():
    # Assuming you load the CSV here
    schemes = []
    with open('farmer_schemes.csv', newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            schemes.append(row)
    return render_template('farmer.html', schemes=schemes)

@app.route('/farmer_schemes')
def farmer_schemes():
    try:
        df = pd.read_csv('farmer_schemes.csv')
        schemes = df.to_dict(orient='records')
    except Exception as e:
        print("Error reading CSV file:", e)
        schemes = []
    return render_template('farmer_schemes.html', schemes=schemes)

# -------------------- Run App --------------------
if __name__ == '__main__':
    app.run(debug=True)