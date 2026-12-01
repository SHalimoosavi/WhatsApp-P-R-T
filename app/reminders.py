"""Reminders blueprint - scheduling and WhatsApp sending."""

import json
import logging
from flask import Blueprint, request, jsonify, current_app, session
from app import create_app, db
from app.db import Tenant, Customer, Dues, MessageLog
from app.config import Config
import uuid
from datetime import datetime, date, timedelta

bp = Blueprint("reminders", __name__, url_prefix="/reminders")

logger = logging.getLogger(__name__)


# --- WhatsApp Provider Interface ---


class WhatsAppProvider:
    """Abstract base class for WhatsApp providers."""

    @staticmethod
    @abstractmethod
    def send_message(to_phone: str, template: str, variables: dict) -> dict:
        """Send a WhatsApp message. Returns API response."""
        pass


class MockWhatsAppProvider(WhatsAppProvider):
    """Mock provider for tests and dry-run mode.

    Logs what would be sent instead of actually calling the API.
    """

    @staticmethod
    def send_message(to_phone: str, template: str, variables: dict) -> dict:
        logger.info(
            f"[MOCK WHATSAPP] Would send to {to_phone}: "
            f"template={template}, variables={variables}"
        )
        # Record in message log
        try:
            tenant_id = session.get("tenant_id")
            customer = Customer.query.filter_by(
                tenant_id=tenant_id
            ).first()  # simplified
            if customer:
                ml = MessageLog(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    customer_id=customer.id,
                    message_template=template,
                    variables_used=variables,
                    whatsapp_message_id=f"mock-{uuid.uuid4()}",
                    status="sent",
                    sent_at=datetime.utcnow(),
                )
                current_app.db.session.add(ml)
                current_app.db.session.commit()
        except Exception as e:
            logger.warning(f"Could not record mock message: {e}")

        return {
            "status": "mock_sent",
            "message_id": f"mock-{uuid.uuid4()}",
            "to": to_phone,
            "template": template,
        }


class ProductionWhatsAppProvider(WhatsAppProvider):
    """Real WhatsApp Cloud API provider.

    Calls the WhatsApp Cloud API via the local gateway.
    """

    @staticmethod
    def send_message(to_phone: str, template: str, variables: dict) -> dict:
        """Send via WhatsApp Cloud API."""
        import requests

        access_token = current_app.config["WHATSAPP_ACCESS_TOKEN"]
        phone_number_id = current_app.config["WHATSAPP_PHONE_NUMBER_ID"]

        if not access_token or not phone_number_id:
            return {
                "error": "WhatsApp credentials not configured",
                "status": "error",
            }, 500

        # Build the template body with variables
        template_body = build_template(template, variables)

        # WhatsApp Cloud API endpoint
        url = f"https://graph.facebook.com/v20.0/{phone_number_id}/messages"

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

        payload = {
            "messaging_product": "whatsapp",
            "to": to_phone,
            "type": "template",
            "template": {
                "name": template,
                "language": {"code": "en_IN"},
                "components": [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": variables.get("name", "")},
                            {"type": "text", "text": str(variables.get("amount", ""))},
                            {"type": "text", "text": variables.get("due_date", "")},
                            {
                                "type": "reply_button",
                                "index": 0,
                                "parameters": [
                                    {
                                        "type": "url",
                                        "url": variables.get("upi_link", ""),
                                        "id": "1",
                                    }
                                ],
                            },
                        ],
                    }
                ],
            },
        }

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()

            # Record in message log
            try:
                tenant_id = session.get("tenant_id")
                customer = Customer.query.filter_by(
                    tenant_id=tenant_id
                ).first()
                if customer:
                    ml = MessageLog(
                        id=str(uuid.uuid4()),
                        tenant_id=tenant_id,
                        customer_id=customer.id,
                        message_template=template,
                        variables_used=variables,
                        whatsapp_message_id=response.json().get(
                            "messages", [{}]
                        )[0].get("id", f"sent-{uuid.uuid4()}"),
                        status="sent",
                        sent_at=datetime.utcnow(),
                    )
                    current_app.db.session.add(ml)
                    current_app.db.session.commit()
            except Exception as e:
                logger.warning(f"Could not record message log: {e}")

            return response.json(), 200

        except requests.exceptions.HTTPError as e:
            logger.error(f"WhatsApp API HTTP error: {e.response.status_code} {e.response.text}")
            # Record failed attempt
            try:
                tenant_id = session.get("tenant_id")
                customer = Customer.query.filter_by(
                    tenant_id=tenant_id
                ).first()
                if customer:
                    ml = MessageLog(
                        id=str(uuid.uuid4()),
                        tenant_id=tenant_id,
                        customer_id=customer.id,
                        message_template=template,
                        variables_used=variables,
                        whatsapp_message_id=f"failed-{uuid.uuid4()}",
                        status="failed",
                        sent_at=datetime.utcnow(),
                    )
                    current_app.db.session.add(ml)
                    current_app.db.session.commit()
            except Exception:
                pass

            return {
                "error": f"WhatsApp API error: {e.response.status_code}",
                "status": "failed",
            }, e.response.status_code

        except requests.exceptions.RequestException as e:
            logger.error(f"WhatsApp API connection error: {e}")
            return {
                "error": f"WhatsApp API connection failed: {str(e)}",
                "status": "error",
            }, 500


def build_template(template_name: str, variables: dict) -> str:
    """Build the full template body from the template name and variables.

    Uses a whitelist of allowed variables to prevent injection.
    """
    templates = {
        "reminder_3d": "Hi {name}, this is a payment reminder for your outstanding balance. ₹{amount} is due on {due_date}. Pay now: {upi_link}\nReply STOP to opt-out.",
        "reminder_due": "Hi {name}, payment of ₹{amount} was due on {due_date}. Please complete the payment at your earliest convenience. {upi_link}\nReply STOP to opt-out.",
        "reminder_3d_overdue": "Hi {name}, your payment of ₹{amount} was due {due_date} and is now 3 days overdue. Please settle at: {upi_link}\nReply STOP to opt-out.",
        "reminder_7d_overdue": "Hi {name}, your payment of ₹{amount} was due {due_date} and is now 7 days overdue. Immediate settlement required at: {upi_link}\nReply STOP to opt-out.",
        "payment_confirmed": "Hi {name}, your payment of ₹{amount} has been received. Thank you! {upi_link}\nReply STOP to opt-out.",
    }

    template_body = templates.get(
        template_name, templates["reminder_3d"]
    )

    # Simple variable substitution with whitelist
    for var_name in Config.TEMPLATE_VARIABLES:
        if var_name in variables:
            template_body = template_body.replace(
                "{" + var_name + "}", str(variables[var_name])
            )
        else:
            # Remove empty placeholders
            template_body = template_body.replace("{" + var_name + "}", "")

    return template_body


# --- Scheduling Logic ---


def get_reminder_schedule(due_date: date, today: date = None) -> list:
    """Determine which reminder schedules apply to a given due date.

    Returns list of (template_name, days_relative_to_due) tuples.
    """
    if today is None:
        today = date.today()

    schedules = []

    # 3 days before due date
    three_days_before = due_date - timedelta(days=3)
    if three_days_before >= today:
        schedules.append(("reminder_3d", -3))

    # On due date
    if due_date == today:
        schedules.append(("reminder_due", 0))

    # +3 days overdue
    if due_date < today and (today - due_date).days <= 3:
        schedules.append(("reminder_3d_overdue", 3))

    # +7 days overdue
    if due_date < today and (today - due_date).days <= 7:
        schedules.append(("reminder_7d_overdue", 7))

    return schedules


# --- API Endpoints ---


@bp.post("/send-now")
def send_now():
    """Send reminders for all overdue/pending dues immediately."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    from app.dues import generate_upi_link

    today = date.today()

    # Get all pending dues that are overdue or have upcoming reminders
    pending_dues = (
        current_app.db.session.query(Dues)
        .filter(
            Dues.tenant_id == tenant_id,
            Dues.status == "pending",
        )
        .all()
    )

    sent_count = 0
    failed_count = 0
    skipped_count = 0
    details = []

    for due in pending_dues:
        customer = due.customer

        # Skip if customer opted out
        if not customer or not customer.opted_in_for_whatsapp:
            skipped_count += 1
            details.append(
                {
                    "due_id": str(due.id),
                    "customer_name": customer.name if customer else "Unknown",
                    "reason": "customer_opted_out_or_missing",
                }
            )
            continue

        # Determine which schedules apply
        schedules = get_reminder_schedule(due.due_date, today)

        for template_name, days_relative in schedules:
            # Generate UPI link
            upi_link = generate_upi_link(amount=due.amount, business_name=customer.name)

            # Send message
            result = send_whatsapp_message(
                to_phone=customer.phone,
                template=template_name,
                variables={
                    "name": customer.name,
                    "amount": due.amount,
                    "due_date": str(due.due_date),
                    "upi_link": upi_link,
                },
            )

            if result.get("status") in ("sent", "mock_sent"):
                sent_count += 1
                details.append(
                    {
                        "due_id": str(due.id),
                        "customer_name": customer.name,
                        "template": template_name,
                        "status": result.get("status"),
                    }
                )
            else:
                failed_count += 1
                details.append(
                    {
                        "due_id": str(due.id),
                        "customer_name": customer.name,
                        "template": template_name,
                        "error": result.get("error"),
                    }
                )

    return {
        "message": f"sent={sent_count}, failed={failed_count}, skipped={skipped_count}",
        "details": details,
        "today": str(today),
    }, 200


@bp.post("/send-to-client")
def send_to_client():
    """Send a reminder to a specific customer."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    data = request.get_json()
    if not data or not "customer_id" in data or not "template" in data or not "variables" in data:
        return {"error": "customer_id, template, and variables required"}, 400

    customer_id = data["customer_id"]
    template = data["template"]
    variables = data["variables"]

    # Verify customer belongs to tenant
    customer = Customer.query.filter_by(
        id=customer_id, tenant_id=tenant_id
    ).first_or_404()

    # Skip if customer opted out
    if not customer.opted_in_for_whatsapp:
        return {
            "error": "customer has opted out of WhatsApp reminders",
        }, 403

    # Send message
    result = send_whatsapp_message(template, variables)

    return {
        "message": "message sent" if result.get("status") in ("sent", "mock_sent") else "failed",
        "result": result,
    }, 200


def send_whatsapp_message(template: str, variables: dict) -> dict:
    """Send a WhatsApp message using the appropriate provider.

    Defaults to MockWhatsAppProvider for tests/dry-run.
    """
    # Use mock provider by default; set WHATSAPP_PRODUCTION=1 env var for production
    import os

    if os.environ.get("WHATSAPP_PRODUCTION", "0") == "1":
        provider = current_app.production_provider
    else:
        provider = MockWhatsAppProvider

    return provider.send_message(
        to_phone=variables.get("to_phone", ""),
        template=template,
        variables=variables,
    )


# --- Dashboard data endpoint (separate for clarity) ---


@bp.get("/schedule")
def get_schedule():
    """Get reminder schedule status."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    today = date.today()

    pending_dues = (
        current_app.db.session.query(Dues)
        .filter(
            Dues.tenant_id == tenant_id,
            Dues.status == "pending",
        )
        .all()
    )

    schedule_info = {
        "reminders_to_send": 0,
        "overdue_count": len(pending_dues),
        "details": [],
    }

    for due in pending_dues:
        customer = due.customer
        schedules = get_reminder_schedule(due.due_date, today)

        for template_name, days_relative in schedules:
            schedule_info["reminders_to_send"] += 1
            schedule_info["details"].append(
                {
                    "due_id": str(due.id),
                    "customer_name": customer.name if customer else "Unknown",
                    "due_date": str(due.due_date),
                    "template": template_name,
                    "days_relative": days_relative,
                }
            )

    return schedule_info, 200