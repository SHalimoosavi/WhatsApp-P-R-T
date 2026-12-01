"""Dues blueprint - CRUD and mark-as-paid."""

from flask import Blueprint, request, jsonify, current_app, session
from app import create_app, db
from app.db import Tenant, Customer, Dues, MessageLog
import uuid


bp = Blueprint("dues", __name__, url_prefix="/dues")


@bp.get("")
def list_dues():
    """List dues for the current tenant."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    # Filter by status if specified
    status_filter = request.args.get("status", None)
    query = Dues.query.filter_by(tenant_id=tenant_id)

    if status_filter == "pending":
        query = query.filter_by(status="pending")
    elif status_filter == "overdue":
        from datetime import date
        query = query.filter(
            Dues.status == "pending", Dues.due_date < date.today()
        )

    dues_list = query.order_by(Dues.due_date.asc()).all()

    return {
        "dues": [
            {
                "id": str(d.id),
                "customer_id": str(d.customer_id),
                "customer_name": d.customer.name if d.customer else "Unknown",
                "amount": float(d.amount),
                "due_date": d.due_date.isoformat(),
                "status": d.status,
                "days_overdue": (
                    (date.today() - d.due_date).days
                    if d.status == "pending" and d.due_date < date.today()
                    else 0
                ),
            }
            for d in dues_list
        ]
    }, 200


@bp.post("")
def create_due():
    """Create a new dues record (manual entry)."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    data = request.get_json()
    if not data or not "customer_id" in data or not "amount" in data or not "due_date" in data:
        return {"error": "customer_id, amount, and due_date required"}, 400

    customer_id = data["customer_id"]
    amount = float(data["amount"])
    due_date = data["due_date"]

    # Verify customer belongs to tenant
    customer = Customer.query.filter_by(
        id=customer_id, tenant_id=tenant_id
    ).first_or_404()

    # Parse due_date
    from datetime import datetime, date
    if isinstance(due_date, str):
        parsed_date = datetime.strptime(due_date, "%Y-%m-%d").date()
    elif isinstance(due_date, date):
        parsed_date = due_date
    else:
        return {"error": "invalid due_date format, use YYYY-MM-DD"}, 400

    due = Dues(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        customer_id=customer_id,
        amount=amount,
        due_date=parsed_date,
        status="pending",
    )
    db.session.add(due)
    db.session.commit()

    return {
        "id": str(due.id),
        "customer_id": customer_id,
        "customer_name": customer.name,
        "amount": amount,
        "due_date": due_date.isoformat(),
        "status": "pending",
    }, 201


@bp.post("/<string:due_id>/mark-paid")
def mark_paid(due_id):
    """Mark a due as paid and update message log."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    due = Dues.query.filter_by(id=due_id, tenant_id=tenant_id).first_or_404()

    # Mark as paid
    due.status = "paid"
    due.paid_at = datetime.utcnow()

    # Check if customer opted in for WhatsApp
    customer = due.customer
    if customer and customer.opted_in_for_whatsapp:
        # Send payment confirmation via WhatsApp (mock for now)
        send_payment_confirmation(due, customer)

    db.session.commit()

    return {
        "id": str(due.id),
        "status": "paid",
        "paid_at": due.paid_at.isoformat() if due.paid_at else None,
        "message": "due marked as paid",
    }, 200


def send_payment_confirmation(due: Dues, customer: Customer):
    """Send WhatsApp payment confirmation message."""
    from app.reminders import send_whatsapp_message

    # Generate UPI link
    upi_link = generate_upi_link(
        amount=due.amount,
        business_name=customer.name,
    )

    # Send message
    send_whatsapp_message(
        to_phone=customer.phone,
        template="payment_confirmed",
        variables={
            "name": customer.name,
            "amount": due.amount,
            "upi_link": upi_link,
        },
    )


def generate_upi_link(amount: float, business_name: str) -> str:
    """Generate a UPI deep link for payment."""
    # UPI ID placeholder - in production, this would be the business's UPI ID
    upi_id = "biz.example@upi"

    import urllib.parse
    upi_params = {
        "pa": upi_id,
        "pn": business_name,
        "mc": int(amount),
        "cu": "INR",
    }
    upi_link = "upi://pay?" + urllib.parse.urlencode(upi_params)
    return upi_link