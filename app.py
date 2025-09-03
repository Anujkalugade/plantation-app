from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin, login_user, LoginManager, login_required, logout_user, current_user
import os
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = "supersecretkey"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///plants.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# Load JSON data
def _load_guides():
    with open(os.path.join("ai", "guides.json")) as f:
        return json.load(f)

def _load_rules():
    with open(os.path.join("ai", "rules.json")) as f:
        return json.load(f)

guides_data = _load_guides()
rules_data = _load_rules()

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    plants = db.relationship('Plant', backref='owner', lazy=True)

class Plant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    image = db.Column(db.String(300), nullable=True)
    latitude = db.Column(db.String(50), nullable=True)
    longitude = db.Column(db.String(50), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if User.query.filter_by(username=username).first():
            flash("⚠️ Username already exists!", "danger")
            return redirect(url_for("signup"))
        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()
        flash("✅ Account created! Please login.", "success")
        return redirect(url_for("login"))
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username, password=password).first()
        if user:
            login_user(user)
            return redirect(url_for("dashboard"))
        else:
            flash("❌ Invalid username or password!", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    plants = Plant.query.filter_by(user_id=current_user.id).all()
    return render_template("dashboard.html", plants=plants, guides=guides_data)

@app.route("/add_plant", methods=["GET", "POST"])
@login_required
def add_plant():
    if request.method == "POST":
        name = request.form["name"]
        description = request.form["description"]
        latitude = request.form.get("latitude")
        longitude = request.form.get("longitude")
        image = request.files["image"]
        filename = None
        if image:
            filename = image.filename
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            image.save(filepath)
        new_plant = Plant(
            name=name,
            description=description,
            image=filename,
            latitude=latitude,
            longitude=longitude,
            user_id=current_user.id
        )
        db.session.add(new_plant)
        db.session.commit()
        flash("🌱 Plant added successfully!", "success")
        return redirect(url_for("dashboard"))
    return render_template("add_plant.html")

@app.route("/recommend", methods=["POST"])
def recommend():
    soil = request.json.get("soil")
    climate = request.json.get("climate")
    key = f"{soil}__{climate}"
    if key in rules_data["pairs"]:
        return jsonify(rules_data["pairs"][key])
    else:
        return jsonify({"crops": [], "why": "No exact match found. Try different options."})

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
