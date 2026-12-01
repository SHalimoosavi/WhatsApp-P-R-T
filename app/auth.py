"""Authentication blueprint - email magic links."""

import uuid
import time
from flask import Blueprint, request, current_app, session, g
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from app import db
from app.db import Tenant, Customer

bp = Blueprint("auth", __name__, url_prefix="/auth")

# Simple in-memory rate limiter per IP
# Key: ip_address, Value: (count, window_start)
_rate_limit_store = {}


def _rate_limit_key():
    """Get the rate limit key (IP address or identifier)."""
    # Use remote address; fall back to a per-tenant key if behind proxy
    return request.remote_addr or "unknown"


def _check_rate_limit():
    """Check if the request is within rate limits.

    Returns True if allowed, False if rate limited.
    Max 5 magic link requests per 15 minutes per IP.
    """
    now = time.time()
    key = _rate_limit_key()

    if key in _rate_limit_store:
        count, window_start = _rate_limit_store[key]
        # Reset window if 15 minutes have passed
        if now - window_start > 900:  # 15 minutes in seconds
            _rate_limit_store[key] = (1, now)
            return True
        # Increment count within window
        if count >= 5:
            return False  # Rate limit exceeded
        _rate_limit_store[key] = (count + 1, window_start)
        return True
    else:
        _rate_limit_store[key] = (1, now)
        return True


def send_magic_link_email(email: str, token: str, tenant_name: str):
    """Send magic link via email. Stubbed for now."""
    # In production, use SendGrid, Mailgun, or similar
    # For now, just log and note that email would be sent
    import logging

    logger = logging.getLogger(__name__)
    logger.info(f"MAGIC LINK for {email} tenant={tenant_name} " f"token={token[:20]}...")
    # TODO: Integrate with actual email service
    # email_sendgrid.send(
    #     to=email,
    #     subject=f"Login to {tenant_name}",
    #     template="magic_link.html",
    #     dynamic_template_data={"token": token, "tenant_name": tenant_name},
    # )


@bp.post("/request-magic-link")
def request_magic_link():
    """Send magic link to email."""
    # Rate limit: 5 magic link requests per 15 minutes per IP
    if not _check_rate_limit():
        return {"error": "rate limit exceeded. Maximum 5 magic link requests per 15 minutes."}, 429

    data = request.get_json()
    if not data or "email" not in data:
        return {"error": "email required"}, 400

    email = data["email"].lower().strip()
    tenant_name = data.get("tenant_name", "WhatsApp-P-R-T")

    # Find or create tenant
    tenant = Tenant.query.filter_by(owner_email=email).first()
    if not tenant:
        tenant = Tenant(
            id=str(uuid.uuid4()),
            name=tenant_name,
            owner_email=email,
        )
        db.session.add(tenant)
        db.session.commit()

    # Create signed token
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="magic-link")
    token = serializer.dumps(email)

    # Send email (stubbed)
    # send_magic_link_email(email, token, tenant_name)

    # Return token reference (client completes verification via GET)
    response = {"message": "If the email is valid, a login link has been sent."}
    if current_app.debug:  # dev only, never in production
        response["dev_token"] = token
    return response, 200


@bp.get("/magic-link-verify")
def magic_link_verify():
    """Verify magic link token and log in."""
    token = request.args.get("token")
    if not token:
        return {"error": "token required"}, 400

    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="magic-link")
    try:
        email = serializer.loads(token, max_age=3600)
    except (SignatureExpired, BadSignature):
        return {"error": "invalid or expired token"}, 400

    # Find or create tenant by email
    tenant = Tenant.query.filter_by(owner_email=email.lower()).first()
    if not tenant:
        tenant = Tenant(
            id=str(uuid.uuid4()),
            name="WhatsApp-P-R-T",
            owner_email=email.lower(),
        )
        db.session.add(tenant)
        db.session.commit()

        # Create default customer (no hardcoded "Admin" or fake phone)
        customer = Customer(
            id=str(uuid.uuid4()),
            tenant_id=tenant.id,
            name=email.lower(),
            phone=None,
            email=email.lower(),
            opted_in_for_whatsapp=False,
        )
        db.session.add(customer)
        db.session.commit()
    else:
        # Get or create the associated customer
        customer = Customer.query.filter_by(tenant_id=tenant.id, email=email.lower()).first()
        if not customer:
            customer = Customer(
                id=str(uuid.uuid4()),
                tenant_id=tenant.id,
                name=email.lower(),
                phone=None,
                email=email.lower(),
                opted_in_for_whatsapp=False,
            )
            db.session.add(customer)
            db.session.commit()
        else:
            # Ensure customer has email set
            if not customer.email:
                customer.email = email.lower()
                db.session.commit()

    # Set session
    session["tenant_id"] = tenant.id
    session["customer_id"] = customer.id

    return {
        "message": "logged in",
        "tenant_id": tenant.id,
        "customer_id": customer.id,
    }, 200


@bp.get("/me")
def me():
    """Return current user/tenant info."""
    tenant_id = session.get("tenant_id")
    customer_id = session.get("customer_id")

    if not tenant_id:
        return {"error": "not authenticated"}, 401

    tenant = Tenant.query.get(tenant_id)
    customer = Customer.query.get(customer_id) if customer_id else None

    return {
        "authenticated": True,
        "tenant": (
            {
                "id": tenant.id,
                "name": tenant.name,
                "owner_email": tenant.owner_email,
            }
            if tenant
            else None
        ),
        "customer": (
            {
                "id": customer.id,
                "name": customer.name,
                "phone": customer.phone,
                "opted_in_for_whatsapp": customer.opted_in_for_whatsapp,
            }
            if customer
            else None
        ),
    }, 200
