from flask import Blueprint, request, jsonify
from db import query, execute

alerts_bp = Blueprint("alerts", __name__)


# ── GET /api/alerts ───────────────────────────────────────────────────────────
@alerts_bp.route("/", methods=["GET"])
def list_alerts():
    user_id  = request.args.get("user_id")
    is_read  = request.args.get("is_read")        # "true" / "false"
    alert_type = request.args.get("alert_type")

    sql    = "SELECT * FROM Alert WHERE 1=1"
    params = []
    if user_id:
        sql += " AND UserID = %s";     params.append(user_id)
    if is_read is not None:
        sql += " AND IsRead = %s";     params.append(1 if is_read == "true" else 0)
    if alert_type:
        sql += " AND AlertType = %s";  params.append(alert_type)
    sql += " ORDER BY AlertDate DESC"

    return jsonify(query(sql, params))


# ── GET /api/alerts/<id> ──────────────────────────────────────────────────────
@alerts_bp.route("/<int:alert_id>", methods=["GET"])
def get_alert(alert_id):
    rows = query("SELECT * FROM Alert WHERE AlertID = %s", (alert_id,))
    if not rows:
        return jsonify({"error": "Alert not found"}), 404
    return jsonify(rows[0])


# ── POST /api/alerts ──────────────────────────────────────────────────────────
@alerts_bp.route("/", methods=["POST"])
def create_alert():
    data = request.get_json(force=True)
    required = ("user_id", "alert_type", "message")
    if not all(k in data for k in required):
        return jsonify({"error": f"Required fields: {', '.join(required)}"}), 400

    aid = execute(
        """INSERT INTO Alert (UserID, SubscriptionID, AlertType, Message)
           VALUES (%s, %s, %s, %s)""",
        (data["user_id"], data.get("subscription_id"),
         data["alert_type"], data["message"]),
    )
    return jsonify({"message": "Alert created", "alert_id": aid}), 201


# ── PATCH /api/alerts/<id>/read ───────────────────────────────────────────────
@alerts_bp.route("/<int:alert_id>/read", methods=["PATCH"])
def mark_read(alert_id):
    execute("UPDATE Alert SET IsRead = TRUE WHERE AlertID = %s", (alert_id,))
    return jsonify({"message": "Alert marked as read"})


# ── PATCH /api/alerts/user/<user_id>/read-all ─────────────────────────────────
@alerts_bp.route("/user/<int:user_id>/read-all", methods=["PATCH"])
def mark_all_read(user_id):
    execute("UPDATE Alert SET IsRead = TRUE WHERE UserID = %s", (user_id,))
    return jsonify({"message": "All alerts marked as read"})


# ── DELETE /api/alerts/<id> ───────────────────────────────────────────────────
@alerts_bp.route("/<int:alert_id>", methods=["DELETE"])
def delete_alert(alert_id):
    execute("DELETE FROM Alert WHERE AlertID = %s", (alert_id,))
    return jsonify({"message": "Alert deleted"})
