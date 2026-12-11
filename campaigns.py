"""
Campaign Service (FR-2 and FR-5)
Browse and search campaigns, admin CRUD, and the summary report.
"""
from flask import Blueprint, jsonify, request

from auth import admin_required, current_user
from models import Campaign, Donation, db

campaigns_bp = Blueprint("campaigns", __name__)


def read_campaign_fields(data, partial=False):
    """Checks the campaign data. Returns (fields, error_message)."""
    fields = {}

    if "title" in data or not partial:
        title = (data.get("title") or "").strip()
        if not title:
            return None, "title is required"
        fields["title"] = title[:150]

    if "category" in data or not partial:
        category = (data.get("category") or "").strip()
        if not category:
            return None, "category is required"
        fields["category"] = category[:50]

    if "target_amount" in data or not partial:
        try:
            target = float(data.get("target_amount"))
        except (TypeError, ValueError):
            return None, "target_amount must be a number"
        if target <= 0:
            return None, "target_amount must be greater than 0"
        fields["target_amount"] = target

    if "description" in data:
        fields["description"] = data.get("description")

    if "status" in data:
        status = (data.get("status") or "").upper()
        if status not in ("ACTIVE", "CLOSED"):
            return None, "status must be ACTIVE or CLOSED"
        fields["status"] = status

    return fields, None


# ---------- FR-2 / UC-03: Browse and search ----------
@campaigns_bp.route("/campaigns", methods=["GET"])
def list_campaigns():
    query = Campaign.query.filter_by(status="ACTIVE")

    q = (request.args.get("q") or "").strip()
    if q:
        # NFR-3.4: SQLAlchemy sends q as a parameter, so SQL injection does not work
        like = f"%{q}%"
        query = query.filter(db.or_(Campaign.title.ilike(like),
                                    Campaign.description.ilike(like)))

    category = (request.args.get("category") or "").strip()
    if category:
        query = query.filter(Campaign.category == category)

    campaigns = query.order_by(Campaign.created_at.desc()).all()
    return jsonify([c.to_dict() for c in campaigns])


# ---------- FR-2 / UC-04: Campaign details ----------
@campaigns_bp.route("/campaigns/<int:campaign_id>", methods=["GET"])
def get_campaign(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if campaign is None:
        return jsonify({"error": "Campaign not found"}), 404
    return jsonify(campaign.to_dict())


# ---------- FR-5: Admin - list all campaigns (ACTIVE and CLOSED) ----------
@campaigns_bp.route("/admin/campaigns", methods=["GET"])
@admin_required
def admin_list_campaigns():
    campaigns = Campaign.query.order_by(Campaign.created_at.desc()).all()
    return jsonify([c.to_dict() for c in campaigns])


# ---------- FR-5 / UC-09: Admin - create ----------
@campaigns_bp.route("/admin/campaigns", methods=["POST"])
@admin_required
def create_campaign():
    fields, error = read_campaign_fields(request.get_json(silent=True) or {})
    if error:
        return jsonify({"error": error}), 400

    campaign = Campaign(created_by=current_user().user_id, collected_amount=0, **fields)
    db.session.add(campaign)
    db.session.commit()
    return jsonify({"message": "Campaign created", "campaign": campaign.to_dict()}), 201


# ---------- FR-5 / UC-09: Admin - update (also close / reopen) ----------
@campaigns_bp.route("/admin/campaigns/<int:campaign_id>", methods=["PUT"])
@admin_required
def update_campaign(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if campaign is None:
        return jsonify({"error": "Campaign not found"}), 404

    fields, error = read_campaign_fields(request.get_json(silent=True) or {}, partial=True)
    if error:
        return jsonify({"error": error}), 400

    for name, value in fields.items():
        setattr(campaign, name, value)
    db.session.commit()
    return jsonify({"message": "Campaign updated", "campaign": campaign.to_dict()})


# ---------- FR-5 / UC-09: Admin - delete ----------
@campaigns_bp.route("/admin/campaigns/<int:campaign_id>", methods=["DELETE"])
@admin_required
def delete_campaign(campaign_id):
    campaign = db.session.get(Campaign, campaign_id)
    if campaign is None:
        return jsonify({"error": "Campaign not found"}), 404

    # A campaign that has donations is kept, so the donation history is not lost
    if Donation.query.filter_by(campaign_id=campaign_id).count() > 0:
        return jsonify({"error": "This campaign has donations. Close it instead of deleting it"}), 409

    db.session.delete(campaign)
    db.session.commit()
    return jsonify({"message": "Campaign deleted"})


# ---------- FR-5 / UC-10: Admin - summary report ----------
@campaigns_bp.route("/admin/reports/summary", methods=["GET"])
@admin_required
def summary_report():
    campaigns = Campaign.query.order_by(Campaign.campaign_id).all()
    total_target = sum(c.target_amount for c in campaigns)
    total_collected = sum(c.collected_amount for c in campaigns)
    total_remaining = sum(c.remaining_amount() for c in campaigns)
    pending_count = Donation.query.filter_by(status="PENDING").count()

    return jsonify({
        "total_target": total_target,
        "total_collected": total_collected,
        "total_remaining": total_remaining,
        "pending_donations_count": pending_count,
        "overall_progress_percent": round(total_collected / total_target * 100) if total_target else 0,
        "campaigns": [c.to_dict() for c in campaigns],
    })
