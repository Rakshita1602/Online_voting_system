from flask import Flask, render_template, request, redirect, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
import os

# ---------------- APP SETUP ----------------
app = Flask(__name__)
app.config['SECRET_KEY'] = 'secure_voting_system_2026'

basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'database.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------- MODELS ----------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    has_voted = db.Column(db.Boolean, default=False)


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))


class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    votes = db.Column(db.Integer, default=0)


# ---------------- DATABASE INIT ----------------
with app.app_context():
    db.create_all()

    # Default admin
    if not Admin.query.first():
        admin = Admin(
            username="admin",
            password=generate_password_hash("admin123")
        )
        db.session.add(admin)

    # Default candidates
    if not Candidate.query.first():
        db.session.add_all([
            Candidate(name="Candidate A"),
            Candidate(name="Candidate B"),
            Candidate(name="Candidate C")
        ])

    db.session.commit()


# ---------------- 🏠 HOME ROUTE (NEW ADDED) ----------------
@app.route('/')
def home():
    return render_template('index.html')


# ---------------- USER REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        if User.query.filter_by(username=username).first():
            flash("User already exists")
            return redirect('/register')

        user = User(
            username=username,
            password=generate_password_hash(password)
        )

        db.session.add(user)
        db.session.commit()

        return redirect('/login')

    return render_template('register.html')


# ---------------- USER LOGIN ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        print("USERNAME ENTERED:", username)

        user = User.query.filter_by(username=username).first()

        print("USER FOUND:", user)

        if user and check_password_hash(user.password, password):

            session.clear()
            session['user_id'] = user.id

            return redirect('/dashboard')

        flash("Invalid credentials")

    return render_template('login.html')


# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')

    candidates = Candidate.query.all()
    return render_template('dashboard.html', candidates=candidates)


# ---------------- VOTE (ONE USER ONE VOTE) ----------------
@app.route('/vote/<int:id>')
def vote(id):
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])

    if user.has_voted:
        flash("❌ You already voted!")
        return redirect('/results')

    candidate = Candidate.query.get(id)

    if candidate:
        candidate.votes += 1
        user.has_voted = True
        db.session.commit()

    return redirect('/results')


# ---------------- RESULTS ----------------
@app.route('/results')
def results():
    candidates = Candidate.query.all()
    return render_template('result.html', candidates=candidates)


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


# ---------------- ADMIN LOGIN ----------------
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        admin = Admin.query.filter_by(username=username).first()

        if admin and check_password_hash(admin.password, password):
            session.clear()
            session['admin'] = admin.id
            return redirect('/admin/dashboard')

        flash("Invalid admin login")

    return render_template('admin_login.html')


# ---------------- ADMIN DASHBOARD ----------------
@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin/login')

    candidates = Candidate.query.all()
    return render_template('admin_dashboard.html', candidates=candidates)


# ---------------- ADD CANDIDATE ----------------
@app.route('/admin/add_candidate', methods=['POST'])
def add_candidate():
    if 'admin' not in session:
        return redirect('/admin/login')

    name = request.form['name']
    db.session.add(Candidate(name=name))
    db.session.commit()

    return redirect('/admin/dashboard')


# ---------------- DELETE CANDIDATE ----------------
@app.route('/admin/delete_candidate/<int:id>')
def delete_candidate(id):
    if 'admin' not in session:
        return redirect('/admin/login')

    candidate = Candidate.query.get(id)

    if candidate:
        db.session.delete(candidate)
        db.session.commit()

    return redirect('/admin/dashboard')


# ---------------- EDIT CANDIDATE ----------------
@app.route('/admin/edit_candidate/<int:id>', methods=['GET', 'POST'])
def edit_candidate(id):
    if 'admin' not in session:
        return redirect('/admin/login')

    candidate = Candidate.query.get(id)

    if request.method == 'POST':
        candidate.name = request.form['name']
        db.session.commit()
        return redirect('/admin/dashboard')

    return render_template('edit_candidate.html', candidate=candidate)


# ---------------- ADMIN LOGOUT ----------------
@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect('/admin/login')


# ---------------- RUN APP ----------------
if __name__ == '__main__':
    app.run(debug=True)