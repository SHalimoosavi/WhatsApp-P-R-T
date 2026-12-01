"""Dashboard blueprint - outstanding/recovered amounts."""

from flask import Blueprint, request, jsonify, session
from app import create_app, db
from app.db import Tenant, Customer, Dues, MessageLog
from datetime import date


bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@bp.get("")
def dashboard():
    """Main dashboard with outstanding, recovered, and overdue info."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    today = date.today()

    # Outstanding (pending) dues
    outstanding = (
        current_app.db.session.query(Dues)
        .filter(
            Dues.tenant_id == tenant_id,
            Dues.status == "pending",
        )
        .all()
    )

    # Paid/recovered dues (within last 2 years for reference)
    recovered = (
        current_app.db.session.query(Dues)
        .filter(
            Dues.tenant_id == tenant_id,
            Dues.status == "paid",
            Dues.paid_at >= today.replace(year=today.year - 2),
        )
        .all()
    )

    # Overdue specifically
    overdue = (
        current_app.db.session.query(Dues)
        .filter(
            Dues.tenant_id == tenant_id,
            Dues.status == "pending",
            Dues.due_date < today,
        )
        .all()
    )

    # Calculations
    outstanding_amount = sum(float(d.amount) for d in outstanding)
    recovered_amount = sum(float(d.amount) for d in recovered)
    overdue_amount = sum(float(d.amount) for d in overdue)
    total_original = outstanding_amount + recovered_amount

    # Message log summary
    total_messages = (
        current_app.db.session.query(MessageLog)
        .filter(MessageLog.tenant_id == tenant_id)
        .count()
    )
    sent_messages = (
        current_app.db.session.query(MessageLog)
        .filter(
            MessageLog.tenant_id == tenant_id,
            MessageLog.status == "sent",
        )
        .count()
    )
    failed_messages = (
        current_app.db.session.query(MessageLog)
        .filter(
            MessageLog.tenant_id == tenant_id,
            MessageLog.status == "failed",
        )
        .count()
    )

    return {
        "summary": {
            "outstanding_amount": round(outstanding_amount, 2),
            "recovered_amount": round(recovered_amount, 2),
            "overdue_amount": round(overdue_amount, 2),
            "total_original": round(total_original, 2),
            "outstanding_count": len(outstanding),
            "recovered_count": len(recovered),
            "overdue_count": len(overdue),
        },
        "outstanding": [
            {
                "id": str(d.id),
                "customer_name": d.customer.name if d.customer else "Unknown",
                "amount": float(d.amount),
                "due_date": d.due_date.isoformat(),
                "days_overdue": (today - d.due_date).days if d.due_date < today else 0,
            }
            for d in outstanding
        ],
        "overdue": [
            {
                "id": str(d.id),
                "customer_name": d.customer.name if d.customer else "Unknown",
                "amount": float(d.amount),
                "due_date": d.due_date.isoformat(),
                "days_overdue": (today - d.due_date).days,
            }
            for d in overdue
        ],
        "recovered": [
            {
                "id": str(d.id),
                "customer_name": d.customer.name if d.customer else "Unknown",
                "amount": float(d.amount),
                "paid_at": d.paid_at.isoformat() if d.paid_at else None,
            }
            for d in recovered
        ],
        "message_stats": {
            "total_messages": total_messages,
            "sent": sent_messages,
            "failed": failed_messages,
            "success_rate": round((sent_messages / max(total_messages, 1)) * 100, 2),
        },
    }, 200