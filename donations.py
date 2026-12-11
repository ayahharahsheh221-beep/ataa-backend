"""
Donation Transaction Service (FR-3 and FR-4)
Submit a donation, view my donations, edit/cancel a PENDING donation,
and admin confirmation with an atomic update.
"""
from flask import Blueprint, jsonify, request

from auth import admin_required, current_user, login_required
from models import Campaign, Donation, db

donations_bp = Blueprint("donations", __name__)


def read_amount(value):
    """Returns (amount, error_message)."""
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return None, "amount must be a number"
    if amount <= 0:
        return None, "amount must be greater than 0"
    return round(amount, 2), None


# ---------- FR-3 / UC-05: Submit a donation ----------
@donations_bp.route("/campaigns/<int:campaign_id>/donate", methods=["POST"])
@login_required
def donate(campaign_id):
    user = current_user()
    if user.role != "DONOR":
        return jsonify({"error": "Only donors can donate"}), 403

    campaign = db.session.get(Campaign, campaign_id)
    if campaign is None:
        return jsonify({"error": "Campaign not found"}), 404
    if campaign.status != "ACTIVE":
        return jsonify({"error": "This campaign is closed"}), 409

    data = request.get_json(silent=True) or {}
    amount, error = read_amount(data.get("amount"))
    if error:
        return jsonify({"error": error}), 400

    note = (data.get("note") or "").strip()[:255] or None

    # The donation starts as PENDING. collected_amount does NOT change yet.
    donation = Donation(donor_id=user.user_id, campaign_id=campaign_id,
                        amount=amount, note=note, status="PENDING")
    db.session.add(donation)
    db.session.commit()
    return jsonify({"message": "Donation submitted and waiting for confirmation",
                    "donation": donation.to_dict()}), 201


# ---------- FR-3 / UC-06: My donations ----------
@donations_bp.route("/donations/mine", methods=["GET"])
@login_required
def my_donations():
    user = current_user()
    donations = (Donation.query.filter_by(donor_id=user.user_id)
                 .order_by(Donation.created_at.desc()).all())

    return jsonify({
        "total_confirmed": sum(d.amount for d in donations if d.status == "CONFIRMED"),
        "pending_count": sum(1 for d in donations if d.status == "PENDING"),
        "total_count": len(donations),
        "donations": [d.to_dict() for d in donations],
    })


# ---------- FR-4 / UC-07: Edit or cancel my donation ----------
@donations_bp.route("/donations/<int:donation_id>", methods=["PUT"])
@login_required
def update_my_donation(donation_id):
    user = current_user()
    donation = db.session.get(Donation, donation_id)
    if donation is None:
        return jsonify({"error": "Donation not found"}), 404

    # NFR-3.3: a donor can only change their own donation
    if donation.donor_id != user.user_id:
        return jsonify({"error": "This is not your donation"}), 403

    if donation.status != "PENDING":
        return jsonify({"error": "Only PENDING donations can be changed"}), 409

    data = request.get_json(silent=True) or {}

    if "status" in data:
        if (data.get("status") or "").upper() != "CANCELLED":
            return jsonify({"error": "You can only set status to CANCELLED"}), 400
        donation.status = "CANCELLED"

    if "amount" in data:
        amount, error = read_amount(data.get("amount"))
        if error:
            return jsonify({"error": error}), 400
        donation.amount = amount

    if "note" in data:
        donation.note = (data.get("note") or "").strip()[:255] or None

    db.session.commit()
    return jsonify({"message": "Donation updated", "donation": donation.to_dict()})


# ---------- FR-4: Admin - list donations (e.g. ?status=PENDING) ----------
@donations_bp.route("/admin/donations", methods=["GET"])
@admin_required
def admin_list_donations():
    query = Donation.query
    status = (request.args.get("status") or "").upper()
    if status:
        query = query.filter_by(status=status)
    donations = query.order_by(Donation.created_at.desc()).all()
    return jsonify([d.to_dict() for d in donations])


# ---------- FR-4 / UC-08: Admin - confirm a donation (atomic) ----------
@donations_bp.route("/admin/donations/<int:donation_id>/confirm", methods=["POST"])
@admin_required
def confirm_donation(donation_id):
    donation = db.session.get(Donation, donation_id)
    if donation is None:
        return jsonify({"error": "Donation not found"}), 404

    # NFR-4.3: confirming twice must not add the money twice
    if donation.status != "PENDING":
        return jsonify({"error": "Only PENDING donations can be confirmed"}), 409

    try:
        # NFR-4.1: both changes are saved together, or nothing is saved
        donation.status = "CONFIRMED"
        campaign = db.session.get(Campaign, donation.campaign_id)
        campaign.collected_amount = (campaign.collected_amount or 0) + donation.amount
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Something went wrong. Nothing was changed"}), 500

    return jsonify({"message": "Donation confirmed",
                    "donation": donation.to_dict(),
                    "campaign": campaign.to_dict()})
