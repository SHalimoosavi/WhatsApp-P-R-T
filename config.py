import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Configuration class for WhatsApp-P-R-T."""

    # Security
    SECRET_KEY = os.environ.get("SECRET_KEY") or "change-this-to-a-proper-argon2id-generated-key"

    # Database
    DATABASE_URL = (
        os.environ.get("DATABASE_URL") or f"sqlite:///{os.path.join(basedir, 'instance', 'app.db')}"
    )

    # WhatsApp Cloud API
    WHATSAPP_ACCESS_TOKEN = os.environ.get("WHATSAPP_ACCESS_TOKEN", "")
    WHATSAPP_PHONE_NUMBER_ID = os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "")

    # Razorpay (stub)
    RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "")
    RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")

    # Email (magic links)
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.example.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "True").lower() in ("true", "1", "yes")
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")

    # Rate limiting
    RATELIMIT_DEFAULT = "200 per day;50 per hour"
    RATELIMIT_HEADERS_ENABLED = True

    # Flask-Talisman (HTTPS enforcement)
    FORCE_HTTPS = os.environ.get("FORCE_HTTPS", "False").lower() in ("true", "1", "yes")

    # DPDP Act
    CONSENT_VERSION = "v1.0"

    # Debug
    DEBUG = os.environ.get("FLASK_ENV") != "production"

    # Server
    HOST = "0.0.0.0"
    PORT = int(os.environ.get("PORT", "5000"))

    # WhatsApp reminder scheduling
    REMINDER_SCHEDULES = {
        "3_days_before": 3,
        "on_due_date": 0,
        "3_days_overdue": 3,
        "7_days_overdue": 7,
    }

    # Message template variables (whitelist)
    TEMPLATE_VARIABLES = {"name", "amount", "due_date", "upi_link", "business_name"}

    # CSV import limits
    CSV_MAX_ROWS = 1000
    CSV_MAX_COLUMNS = 50
