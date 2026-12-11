"""
Auth & RBAC Module (FR-1, NFR-3.1, NFR-3.2)
Register, login, logout, and the decorators that protect the routes.
"""
from functools import wraps

from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from models import User, db

auth_bp = Blueprint("auth", __name__)


def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return db.session.get(User, user_id)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user() is None:
            return jsonify({"error": "Please log in first"}), 401
        return view(*args, **kwargs)
    return wrapper


def admin_required(view):
    # NFR-3.2: a DONOR calling any /admin/* route gets 403
    @wraps(view)
    def wrapper(*args, **kwargs):
        user = current_user()
        if user is None:
            return jsonify({"error": "Please log in first"}), 401
        if user.role != "ADMIN":
            return jsonify({"error": "Admins only"}), 403
        return view(*args, **kwargs)
    return wrapper


# ---------- FR-1 / UC-01: Register ----------
@auth_bp.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not full_name or not email or not password:
        return jsonify({"error": "full_name, email and password are required"}), 400
    if "@" not in email:
        return jsonify({"error": "Email is not valid"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "This email is already registered"}), 409

    # New accounts are always DONOR. Admin accounts are created by the system only.
    user = User(full_name=full_name, email=email, role="DONOR",
                # NFR-3.1: salted hash, never the plain password
                password_hash=generate_password_hash(password))
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": "Account created", "user": user.to_dict()}), 201


# ---------- FR-1 / UC-02: Login ----------
@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()
    if user is None or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Wrong email or password"}), 401

    session.clear()
    session["user_id"] = user.user_id
    return jsonify({"message": "Logged in", "user": user.to_dict()})


# ---------- FR-1 / UC-02: Logout ----------
@auth_bp.route("/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


# ---------- Who is logged in now (used by the frontend) ----------
@auth_bp.route("/auth/me", methods=["GET"])
@login_required
def me():
    return jsonify(current_user().to_dict())
