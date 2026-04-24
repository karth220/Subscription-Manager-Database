from flask import Blueprint, request, jsonify
from db import query, execute, call_proc

subscriptions_bp = Blueprint("subscriptions", __name__)


# ── GET /api/subscriptions ────────────────────────────────────────────────────
@subscriptions_bp.route("/", methods=["GET"])
def list_subscriptions():
    user_id  = request.args.get("user_id")
    status   = request.args.get("status")
    category = request.args.get("category")

    sql    = "SELECT * FROM Subscription WHERE 1=1"
    params = []
    if user_id:
        sql += " AND UserID = %s";  params.append(user_id)
    if status:
        sql += " AND Status = %s";  params.append(status)
    if category:
        sql += " AND CategoryName = %s"; params.append(category)
    sql += " ORDER BY SubscriptionID"

    return jsonify(query(sql, params))


# ── GET /api/subscriptions/<id> ───────────────────────────────────────────────
@subscriptions_bp.route("/<int:sub_id>", methods=["GET"])
def get_subscription(sub_id):
    rows = query("SELECT * FROM Subscription WHERE SubscriptionID = %s", (sub_id,))
    if not rows:
        return jsonify({"error": "Subscription not found"}), 404
    return jsonify(rows[0])


# ── POST /api/subscriptions ───────────────────────────────────────────────────
@subscriptions_bp.route("/", methods=["POST"])
def create_subscription():
    """Calls the stored procedure AddSubscription."""
    data = request.get_json(force=True)
    required = ("user_id", "provider_name", "subscription_name",
                 "category_name", "amount", "billing_cycle", "start_date")
    if not all(k in data for k in required):
        return jsonify({"error": f"Required fields: {', '.join(required)}"}), 400

    result = call_proc("AddSubscription", [
        data["user_id"], data["provider_name"], data["subscription_name"],
        data["category_name"], data["amount"], data["billing_cycle"], data["start_date"],
    ])
    sub_id = result[0]["SubscriptionID"] if result else None
    return jsonify({"message": "Subscription created", "subscription_id": sub_id}), 201


# ── PUT /api/subscriptions/<id> ───────────────────────────────────────────────
@subscriptions_bp.route("/<int:sub_id>", methods=["PUT"])
def update_subscription(sub_id):
    data = request.get_json(force=True)
    execute(
        """UPDATE Subscription
              SET ProviderName      = COALESCE(%s, ProviderName),
                  SubscriptionName  = COALESCE(%s, SubscriptionName),
                  CategoryName      = COALESCE(%s, CategoryName),
                  Amount            = COALESCE(%s, Amount),
                  BillingCycle      = COALESCE(%s, BillingCycle),
                  Status            = COALESCE(%s, Status)
            WHERE SubscriptionID = %s""",
        (
            data.get("provider_name"), data.get("subscription_name"),
            data.get("category_name"), data.get("amount"),
            data.get("billing_cycle"), data.get("status"), sub_id,
        ),
    )
    return jsonify({"message": "Subscription updated"})


# ── DELETE /api/subscriptions/<id>  (cancel via stored proc) ─────────────────
@subscriptions_bp.route("/<int:sub_id>", methods=["DELETE"])
def cancel_subscription(sub_id):
    result = call_proc("CancelSubscription", [sub_id])
    return jsonify({"message": result[0]["Result"] if result else "Cancelled"})


# ── GET /api/subscriptions/<id>/annual-cost ───────────────────────────────────
@subscriptions_bp.route("/<int:sub_id>/annual-cost", methods=["GET"])
def annual_cost(sub_id):
    rows = query("SELECT GetAnnualCost(%s) AS annual_cost", (sub_id,))
    return jsonify(rows[0])


# ── GET /api/subscriptions/summary ───────────────────────────────────────────
@subscriptions_bp.route("/summary", methods=["GET"])
def summary():
    """ActiveSubscriptionsSummary view."""
    rows = query("SELECT * FROM ActiveSubscriptionsSummary")
    return jsonify(rows)


# ── POST /api/subscriptions/process-renewals ─────────────────────────────────
@subscriptions_bp.route("/process-renewals", methods=["POST"])
def process_renewals():
    result = call_proc("ProcessMonthlyRenewals", [])
    return jsonify({"message": result[0]["Result"] if result else "Processed"})


# ── GET /api/subscriptions/unused ────────────────────────────────────────────
@subscriptions_bp.route("/unused", methods=["GET"])
def unused_subscriptions():
    days = int(request.args.get("days", 30))
    result = call_proc("FindUnusedSubscriptions", [days])
    return jsonify(result)


# ── GET /api/subscriptions/user/<user_id>/monthly-spending ───────────────────
@subscriptions_bp.route("/user/<int:user_id>/monthly-spending", methods=["GET"])
def monthly_spending(user_id):
    result = call_proc("GetUserMonthlySpending", [user_id])
    return jsonify(result)
