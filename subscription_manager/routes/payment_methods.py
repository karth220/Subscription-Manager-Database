from flask import Blueprint, request, jsonify
from db import query, execute

payment_methods_bp = Blueprint("payment_methods", __name__)


# ── GET /api/payment-methods ──────────────────────────────────────────────────
@payment_methods_bp.route("/", methods=["GET"])
def list_payment_methods():
    user_id = request.args.get("user_id")
    sql     = "SELECT * FROM PaymentMethod"
    params  = []
    if user_id:
        sql += " WHERE UserID = %s"; params.append(user_id)
    sql += " ORDER BY PaymentMethodID"
    return jsonify(query(sql, params))


# ── GET /api/payment-methods/<id> ────────────────────────────────────────────
@payment_methods_bp.route("/<int:pm_id>", methods=["GET"])
def get_payment_method(pm_id):
    rows = query("SELECT * FROM PaymentMethod WHERE PaymentMethodID = %s", (pm_id,))
    if not rows:
        return jsonify({"error": "Payment method not found"}), 404
    return jsonify(rows[0])


# ── POST /api/payment-methods ─────────────────────────────────────────────────
@payment_methods_bp.route("/", methods=["POST"])
def create_payment_method():
    data = request.get_json(force=True)
    required = ("user_id", "type", "last_four_digits")
    if not all(k in data for k in required):
        return jsonify({"error": f"Required fields: {', '.join(required)}"}), 400

    is_default = data.get("is_default", False)
    # If this is the new default, unset existing default first
    if is_default:
        execute(
            "UPDATE PaymentMethod SET IsDefault = FALSE WHERE UserID = %s",
            (data["user_id"],)
        )

    pm_id = execute(
        """INSERT INTO PaymentMethod (UserID, Type, LastFourDigits, ExpiryDate, IsDefault)
           VALUES (%s, %s, %s, %s, %s)""",
        (data["user_id"], data["type"], data["last_four_digits"],
         data.get("expiry_date"), is_default),
    )
    return jsonify({"message": "Payment method added", "payment_method_id": pm_id}), 201


# ── PATCH /api/payment-methods/<id>/set-default ───────────────────────────────
@payment_methods_bp.route("/<int:pm_id>/set-default", methods=["PATCH"])
def set_default(pm_id):
    rows = query("SELECT UserID FROM PaymentMethod WHERE PaymentMethodID = %s", (pm_id,))
    if not rows:
        return jsonify({"error": "Payment method not found"}), 404
    user_id = rows[0]["UserID"]

    execute("UPDATE PaymentMethod SET IsDefault = FALSE WHERE UserID = %s", (user_id,))
    execute("UPDATE PaymentMethod SET IsDefault = TRUE  WHERE PaymentMethodID = %s", (pm_id,))
    return jsonify({"message": "Default payment method updated"})


# ── DELETE /api/payment-methods/<id> ─────────────────────────────────────────
@payment_methods_bp.route("/<int:pm_id>", methods=["DELETE"])
def delete_payment_method(pm_id):
    execute("DELETE FROM PaymentMethod WHERE PaymentMethodID = %s", (pm_id,))
    return jsonify({"message": "Payment method deleted"})
