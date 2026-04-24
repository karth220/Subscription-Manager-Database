from flask import Blueprint, request, jsonify
from db import query, execute

transactions_bp = Blueprint("transactions", __name__)


# ── GET /api/transactions ─────────────────────────────────────────────────────
@transactions_bp.route("/", methods=["GET"])
def list_transactions():
    sub_id = request.args.get("subscription_id")
    status = request.args.get("status")
    limit  = int(request.args.get("limit", 50))

    sql    = "SELECT * FROM Transaction WHERE 1=1"
    params = []
    if sub_id:
        sql += " AND SubscriptionID = %s"; params.append(sub_id)
    if status:
        sql += " AND Status = %s";         params.append(status)
    sql += " ORDER BY TransactionDate DESC LIMIT %s"; params.append(limit)

    return jsonify(query(sql, params))


# ── GET /api/transactions/<id> ────────────────────────────────────────────────
@transactions_bp.route("/<int:txn_id>", methods=["GET"])
def get_transaction(txn_id):
    rows = query("SELECT * FROM Transaction WHERE TransactionID = %s", (txn_id,))
    if not rows:
        return jsonify({"error": "Transaction not found"}), 404
    return jsonify(rows[0])


# ── POST /api/transactions ────────────────────────────────────────────────────
@transactions_bp.route("/", methods=["POST"])
def create_transaction():
    """
    Insert a new transaction.
    The DB trigger 'AfterFailedPayment' auto-creates an Alert if status=Failed.
    The trigger 'CheckUpcomingRenewals' auto-creates a renewal reminder if
    NextBillingDate is within 3 days.
    """
    data = request.get_json(force=True)
    required = ("subscription_id", "amount", "status")
    if not all(k in data for k in required):
        return jsonify({"error": f"Required fields: {', '.join(required)}"}), 400

    txn_id = execute(
        """INSERT INTO Transaction (SubscriptionID, Amount, Status, NextBillingDate)
           VALUES (%s, %s, %s, %s)""",
        (data["subscription_id"], data["amount"],
         data["status"], data.get("next_billing_date")),
    )
    return jsonify({"message": "Transaction recorded", "transaction_id": txn_id}), 201


# ── GET /api/transactions/failed ──────────────────────────────────────────────
@transactions_bp.route("/failed", methods=["GET"])
def failed_transactions():
    """Uses the FailedTransactions view."""
    rows = query("SELECT * FROM FailedTransactions ORDER BY TransactionDate DESC")
    return jsonify(rows)


# ── GET /api/transactions/history ─────────────────────────────────────────────
@transactions_bp.route("/history", methods=["GET"])
def payment_history():
    """
    Uses SubscriptionPaymentHistory view.
    Optionally filter by user_id.
    """
    user_id = request.args.get("user_id")
    limit   = int(request.args.get("limit", 50))
    if user_id:
        rows = query(
            "SELECT * FROM SubscriptionPaymentHistory WHERE UserID = %s LIMIT %s",
            (user_id, limit),
        )
    else:
        rows = query(
            "SELECT * FROM SubscriptionPaymentHistory LIMIT %s", (limit,)
        )
    return jsonify(rows)
