"""WhatsApp Payment Reminder Tool - Application Factory"""

from flask import Flask
from config import Config
from app.db import init_db
from app.auth import bp as auth_bp
from app.customers import bp as customers_bp
from app.dues import bp as dues_bp
from app.reminders import bp as reminders_bp
from app.dashboard import bp as dashboard_bp


def create_app(config_class=Config):
    """Application factory pattern."""
    app = Flask(__name__)
    app.config.from_object(config_class)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY must be set")

    # Initialize database
    init_db(app)

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(customers_bp, url_prefix="/customers")
    app.register_blueprint(dues_bp, url_prefix="/dues")
    app.register_blueprint(reminders_bp, url_prefix="/reminders")
    app.register_blueprint(dashboard_bp, url_prefix="/dashboard")

    # Health check
    @app.get("/healthz")
    def health_check():
        from datetime import datetime, timezone
        return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat() + "Z"}

    # Security headers
    @app.after_request
    def set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    return app
