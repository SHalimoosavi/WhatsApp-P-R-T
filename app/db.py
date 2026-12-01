"""Database initialization and models for WhatsApp-P-R-T."""

import os
import uuid
from datetime import datetime, timezone

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app: Flask):
    """Initialize SQLAlchemy with the Flask app."""
    db.init_app(app)
    with app.app_context():
        db.create_all()


# --- Models ---


class Tenant(db.Model):
    __tablename__ = "tenants"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(255), nullable=False)
    owner_email = db.Column(db.String(255), nullable=False, unique=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    customers = db.relationship("Customer", back_populates="tenant", cascade="all, delete-orphange")
    dues = db.relationship("Dues", back_populates="tenant", cascade="all, delete-orphange")
    message_log = db.relationship("MessageLog", back_populates="tenant", cascade="all, delete-orphange")
    consent_records = db.relationship("ConsentRecord", back_populates="tenant", cascade="all, delete-orphange")


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = db.Column(
        db.UUID(as_uuid=True), db.ForeignKey("tenants.id"), nullable=False
    )
    name = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(15), nullable=False)  # +91XXXXXXXXXX
    email = db.Column(db.String(255), nullable=True)
    opted_in_for_whatsapp = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    tenant = db.relationship("Tenant", back_populates="customers")
    dues = db.relationship("Dues", back_populates="customer")


class Dues(db.Model):
    __tablename__ = "dues"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = db.Column(
        db.UUID(as_uuid=True), db.ForeignKey("customers.id"), nullable=False
    )
    tenant_id = db.Column(
        db.UUID(as_uuid=True), db.ForeignKey("tenants.id"), nullable=False
    )
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    status = db.Column(
        db.String(20),
        default="pending",
        nullable=False,
    )
    created_at = db.Column(
        db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    paid_at = db.Column(db.DateTime(timezone=True), nullable=True)

    customer = db.relationship("Customer", back_populates="dues")
    tenant = db.relationship("Tenant", back_populates="dues")


class MessageLog(db.Model):
    __tablename__ = "message_log"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = db.Column(
        db.UUID(as_uuid=True), db.ForeignKey("tenants.id"), nullable=False
    )
    customer_id = db.Column(
        db.UUID(as_uuid=True), db.ForeignKey("customers.id"), nullable=True
    )
    message_template = db.Column(db.String(100), nullable=False)
    variables_used = db.Column(db.JSON, nullable=False, default=dict)
    whatsapp_message_id = db.Column(db.String(255), nullable=True)
    status = db.Column(
        db.String(20),
        default="sent",
        nullable=False,
    )
    sent_at = db.Column(
        db.DateTime(timezone=True), nullable=True
    )
    created_at = db.Column(
        db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    tenant = db.relationship("Tenant", back_populates="message_log")
    customer = db.relationship("Customer", back_populates="message_log")


class ConsentRecord(db.Model):
    __tablename__ = "consent_records"

    id = db.Column(db.UUID(as_uuid=True), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = db.Column(
        db.UUID(as_uuid=True), db.ForeignKey("tenants.id"), nullable=False
    )
    customer_id = db.Column(
        db.UUID(as_uuid=True), db.ForeignKey("customers.id"), nullable=False
    )
    consented_at = db.Column(
        db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    consent_version = db.Column(db.String(20), default="v1.0", nullable=False)
    revoked_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    tenant = db.relationship("Tenant", back_populates="consent_records")
    customer = db.relationship("Customer", back_populates="consent_records")