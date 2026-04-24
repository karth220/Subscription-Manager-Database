from flask import Blueprint, request, jsonify
from db import query, execute

users_bp = Blueprint("users", __name__)


# ── GET /api/users ────────────────────────────────────────────────────────────
@users_bp.route("/", methods=["GET"])
def list_users():
    rows = query("SELECT * FROM User ORDER BY UserID")
    return jsonify(rows)


# ── GET /api/users/<id> ───────────────────────────────────────────────────────
@users_bp.route("/<int:user_id>", methods=["GET"])
def get_user(user_id):
    rows = query("SELECT * FROM User WHERE UserID = %s", (user_id,))
    if not rows:
        return jsonify({"error": "User not found"}), 404
    return jsonify(rows[0])


# ── POST /api/users ───────────────────────────────────────────────────────────
@users_bp.route("/", methods=["POST"])
def create_user():
    data = request.get_json(force=True)
    required = ("name", "email")
    if not all(k in data for k in required):
        return jsonify({"error": "name and email are required"}), 400

    uid = execute(
        "INSERT INTO User (Name, Email, Phone, Currency) VALUES (%s, %s, %s, %s)",
        (data["name"], data["email"], data.get("phone"), data.get("currency", "USD")),
    )
    return jsonify({"message": "User created", "user_id": uid}), 201


# ── PUT /api/users/<id> ───────────────────────────────────────────────────────
@users_bp.route("/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    data = request.get_json(force=True)
    execute(
        """UPDATE User
              SET Name     = COALESCE(%s, Name),
                  Email    = COALESCE(%s, Email),
                  Phone    = COALESCE(%s, Phone),
                  Currency = COALESCE(%s, Currency)
            WHERE UserID = %s""",
        (data.get("name"), data.get("email"), data.get("phone"), data.get("currency"), user_id),
    )
    return jsonify({"message": "User updated"})


# ── DELETE /api/users/<id> ────────────────────────────────────────────────────
@users_bp.route("/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    """
    The DB trigger 'PreventUserDeletion' raises an error if the user
    still has active subscriptions — we surface that cleanly.
    """
    try:
        execute("DELETE FROM User WHERE UserID = %s", (user_id,))
        return jsonify({"message": "User deleted"})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 409


# ── GET /api/users/<id>/summary ───────────────────────────────────────────────
@users_bp.route("/<int:user_id>/summary", methods=["GET"])
def user_summary(user_id):
    rows = query(
        "SELECT * FROM ActiveSubscriptionsSummary WHERE UserID = %s", (user_id,)
    )
    if not rows:
        return jsonify({"error": "User not found"}), 404
    return jsonify(rows[0])


# ── GET /api/users/<id>/alerts ────────────────────────────────────────────────
@users_bp.route("/<int:user_id>/alerts", methods=["GET"])
def user_alerts(user_id):
    rows = query(
        "SELECT * FROM Alert WHERE UserID = %s ORDER BY AlertDate DESC", (user_id,)
    )
    return jsonify(rows)


# ── GET /api/users/<id>/total-spending ───────────────────────────────────────
@users_bp.route("/<int:user_id>/total-spending", methods=["GET"])
def total_spending(user_id):
    rows = query(
        "SELECT GetUserTotalSpending(%s) AS total_spending", (user_id,)
    )
    return jsonify(rows[0])
