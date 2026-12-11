"""
Tier 3: Data Access Layer
The 3 tables from the team's database design: USERS, CAMPAIGNS, DONATIONS.
"""
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('DONOR', 'ADMIN')", name="ck_user_role"),
    )

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="DONOR")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    def to_dict(self):
        # password_hash is never sent to the frontend
        return {
            "user_id": self.user_id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "created_at": self.created_at.isoformat(),
        }


class Campaign(db.Model):
    __tablename__ = "campaigns"
    __table_args__ = (
        CheckConstraint("target_amount > 0", name="ck_campaign_target"),
        CheckConstraint("collected_amount >= 0", name="ck_campaign_collected"),
        CheckConstraint("status IN ('ACTIVE', 'CLOSED')", name="ck_campaign_status"),
    )

    campaign_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(50), nullable=False)
    target_amount = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False)
    collected_amount = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False, default=0)
    status = db.Column(db.String(10), nullable=False, default="ACTIVE")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    def remaining_amount(self):
        # Derived attribute: calculated when needed, not saved in the database
        return max(self.target_amount - self.collected_amount, 0)

    def progress_percent(self):
        return round(self.collected_amount / self.target_amount * 100)

    def to_dict(self):
        return {
            "campaign_id": self.campaign_id,
            "created_by": self.created_by,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "target_amount": self.target_amount,
            "collected_amount": self.collected_amount,
            "remaining_amount": self.remaining_amount(),
            "progress_percent": self.progress_percent(),
            "status": self.status,
            "created_at": self.created_at.isoformat(),
        }


class Donation(db.Model):
    __tablename__ = "donations"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_donation_amount"),
        CheckConstraint("status IN ('PENDING', 'CONFIRMED', 'CANCELLED')",
                        name="ck_donation_status"),
    )

    donation_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    donor_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.campaign_id"), nullable=False)
    amount = db.Column(db.Numeric(10, 2, asdecimal=False), nullable=False)
    status = db.Column(db.String(10), nullable=False, default="PENDING")
    note = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.now,
                           onupdate=datetime.now)

    donor = db.relationship("User")
    campaign = db.relationship("Campaign")

    def to_dict(self):
        return {
            "donation_id": self.donation_id,
            "donor_id": self.donor_id,
            "donor_name": self.donor.full_name if self.donor else None,
            "campaign_id": self.campaign_id,
            "campaign_title": self.campaign.title if self.campaign else None,
            "campaign_category": self.campaign.category if self.campaign else None,
            "amount": self.amount,
            "status": self.status,
            "note": self.note,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }
