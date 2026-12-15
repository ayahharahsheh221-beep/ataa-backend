"""
Ataa - Donation & Needy Family Sponsorship System
Tier 2: Application & Business Logic Layer (Flask)
Run:  python app.py   then open http://127.0.0.1:5000
"""
import os

from flask import Flask, jsonify, send_from_directory
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.security import generate_password_hash

from auth import auth_bp
from campaigns import campaigns_bp
from donations import donations_bp
from models import User, db


# NFR-4.2: SQLite checks FOREIGN KEYS only when this is turned on
@event.listens_for(Engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///ataa.db"
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(campaigns_bp)
    app.register_blueprint(donations_bp)

    @app.route("/")
    def home():
        return jsonify({"message": "Ataa backend is running"})

    # Tier 1: serve the frontend from the same server (no CORS, session cookie works)
    @app.route("/ui")
    @app.route("/ui/<path:filename>")
    def serve_frontend(filename="index.html"):
        return send_from_directory("frontend", filename)

    with app.app_context():
        db.create_all()
        # First admin account, so someone can manage campaigns
        if not User.query.filter_by(role="ADMIN").first():
            db.session.add(User(full_name="System Admin", email="admin@ataa.com",
                                role="ADMIN",
                                password_hash=generate_password_hash("admin123")))
            db.session.commit()

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
