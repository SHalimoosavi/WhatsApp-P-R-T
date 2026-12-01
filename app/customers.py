"""Customers blueprint - CRUD and CSV import."""

import csv
import io
import re
from flask import Blueprint, request, jsonify, current_app, session, send_file
from app import create_app, db
from app.db import Tenant, Customer, Dues
from werkzeug.exceptions import BadRequest


bp = Blueprint("customers", __name__, url_prefix="/customers")


def validate_indian_phone(phone: str) -> bool:
    """Validate phone in E.164 format: +91 followed by 10 digits."""
    pattern = re.compile(r"^\+91[6-9]\d{9}$")
    return bool(pattern.match(phone))


@bp.get("")
def list_customers():
    """List customers for the current tenant."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)

    query = Customer.query.filter_by(tenant_id=tenant_id)
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return {
        "customers": [
            {
                "id": str(c.id),
                "name": c.name,
                "phone": c.phone,
                "email": c.email,
                "opted_in_for_whatsapp": c.opted_in_for_whatsapp,
            }
            for c in pagination.items
        ],
        "total": pagination.total,
        "pages": pagination.pages,
        "page": pagination.page,
    }, 200


@bp.post("")
def create_customer():
    """Create a new customer."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    data = request.get_json()
    if not data or not "name" in data or not "phone" in data:
        return {"error": "name and phone required"}, 400

    name = data["name"].strip()
    phone = data["phone"].strip()

    # Validate phone
    if not validate_indian_phone(phone):
        return {"error": "phone must be in format +91XXXXXXXXXX"}, 400

    # Check for duplicate phone within tenant
    existing = Customer.query.filter_by(
        tenant_id=tenant_id, phone=phone
    ).first()
    if existing:
        return {"error": "customer with this phone already exists"}, 409

    customer = Customer(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        name=name,
        phone=phone,
        email=data.get("email", "").strip() or None,
        opted_in_for_whatsapp=data.get("opted_in_for_whatsapp", False),
    )
    db.session.add(customer)
    db.session.commit()

    return {
        "id": str(customer.id),
        "name": customer.name,
        "phone": customer.phone,
        "email": customer.email,
        "opted_in_for_whatsapp": customer.opted_in_for_whatsapp,
    }, 201


@bp.get("/<string:customer_id>")
def get_customer(customer_id):
    """Get a single customer."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    customer = Customer.query.filter_by(
        id=customer_id, tenant_id=tenant_id
    ).first_or_404()

    return {
        "id": str(customer.id),
        "name": customer.name,
        "phone": customer.phone,
        "email": customer.email,
        "opted_in_for_whatsapp": customer.opted_in_for_whatsapp,
    }, 200


@bp.put("/<string:customer_id>")
def update_customer(customer_id):
    """Update a customer."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    customer = Customer.query.filter_by(
        id=customer_id, tenant_id=tenant_id
    ).first_or_404()

    data = request.get_json()
    if not data:
        return {"error": "no data provided"}, 400

    if "name" in data:
        customer.name = data["name"].strip()
    if "phone" in data:
        new_phone = data["phone"].strip()
        if not validate_indian_phone(new_phone):
            return {"error": "phone must be in format +91XXXXXXXXXX"}, 400
        customer.phone = new_phone
    if "email" in data:
        customer.email = data["email"].strip() or None
    if "opted_in_for_whatsapp" in data:
        customer.opted_in_for_whatsapp = data["opted_in_for_whatsapp"]

    db.session.commit()

    return {
        "id": str(customer.id),
        "name": customer.name,
        "phone": customer.phone,
        "email": customer.email,
        "opted_in_for_whatsapp": customer.opted_in_for_whatsapp,
    }, 200


@bp.post("/import-csv")
def import_csv():
    """Import customers from CSV. Strict validation."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    if "file" not in request.files:
        return {"error": "no file uploaded"}, 400

    file = request.files["file"]
    if not file.filename.endswith(".csv"):
        return {"error": "file must be .csv"}, 400

    # Read and parse CSV
    stream = io.StringIO(file.read().decode("utf-8"))
    reader = csv.reader(stream)

    headers = next(reader, None)
    if not headers:
        return {"error": "CSV has no headers"}, 400

    # Whitelist of allowed headers
    allowed_headers = {"name", "phone", "email", "opted_in_for_whatsapp"}
    header_set = {h.strip().lower() for h in headers}
    if not header_set.issubset(allowed_headers):
        invalid = header_set - allowed_headers
        return {
            "error": f"invalid CSV headers: {', '.join(invalid)}",
        }, 400

    # Required headers check
    if "name" not in header_set or "phone" not in header_set:
        return {
            "error": "CSV must contain 'name' and 'phone' columns",
        }, 400

    success_count = 0
    error_count = 0
    errors = []

    row_num = 0
    for row in reader:
        row_num += 1
        if row_num > current_app.config["CSV_MAX_ROWS"]:
            return {
                "error": f"too many rows (max {current_app.config['CSV_MAX_ROWS']})",
            }, 400

        if len(row) > current_app.config["CSV_MAX_COLUMNS"]:
            return {
                "error": f"too many columns (max {current_app.config['CSV_MAX_COLUMNS']})",
            }, 400

        # Map row to dict based on headers
        row_dict = {}
        for i, header in enumerate(headers):
            if i < len(row):
                row_dict[header.strip().lower()] = row[i].strip()

        name = row_dict.get("name", "").strip()
        phone = row_dict.get("phone", "").strip()
        email = row_dict.get("email", "").strip() or None
        opted_in = row_dict.get("opted_in_for_whatsapp", "").lower() in (
            "true",
            "1",
            "yes",
        )

        if not name or not phone:
            errors.append(f"Row {row_num}: name and phone required")
            error_count += 1
            continue

        # Validate phone format
        if not validate_indian_phone(phone):
            # Try to fix: add +91 if missing or wrong format
            cleaned = re.sub(r"\D", "", phone)  # strip all non-digits
            if len(cleaned) == 10:
                phone = f"+91{cleaned}"
            else:
                errors.append(
                    f"Row {row_num}: invalid phone format '{phone}'"
                )
                error_count += 1
                continue

        # Check for duplicate phone within tenant
        existing = Customer.query.filter_by(
            tenant_id=tenant_id, phone=phone
        ).first()
        if existing:
            errors.append(f"Row {row_num}: duplicate phone {phone}")
            error_count += 1
            continue

        customer = Customer(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name=name,
            phone=phone,
            email=email,
            opted_in_for_whatsapp=opted_in,
        )
        db.session.add(customer)
        success_count += 1

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        return {"error": "database error during import"}, 500

    return {
        "message": f"import complete: {success_count} succeeded, {error_count} failed",
        "errors": errors[:20],  # limit displayed errors
        "success_count": success_count,
        "error_count": error_count,
    }, 200


@bp.post("/<string:customer_id>/mark-opt-in")
def mark_opt_in(customer_id):
    """Toggle whatsapp opt-in for a customer."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    customer = Customer.query.filter_by(
        id=customer_id, tenant_id=tenant_id
    ).first_or_404()

    customer.opted_in_for_whatsapp = not customer.opted_in_for_whatsapp
    db.session.commit()

    return {
        "id": str(customer.id),
        "opted_in_for_whatsapp": customer.opted_in_for_whatsapp,
    }, 200


@bp.post("/<string:customer_id>/opt-out")
def opt_out(customer_id):
    """Opt out a customer from WhatsApp reminders."""
    tenant_id = session.get("tenant_id")
    if not tenant_id:
        return {"error": "not authenticated"}, 401

    customer = Customer.query.filter_by(
        id=customer_id, tenant_id=tenant_id
    ).first_or_404()

    customer.opted_in_for_whatsapp = False
    # Also create/updated consent record to show revoked
    db.session.commit()

    return {
        "id": str(customer.id),
        "opted_in_for_whatsapp": customer.opted_in_for_whatsapp,
        "message": "customer opted out of WhatsApp reminders",
    }, 200