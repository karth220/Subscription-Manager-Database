from flask import Blueprint, request, jsonify
from db import query, execute, call_proc

budgets_bp = Blueprint("budgets", __name__)


# ── GET /api/budgets ──────────────────────────────────────────────────────────
@budgets_bp.route("/", methods=["GET"])
def list_budgets():
    user_id = request.args.get("user_id")
    month   = request.args.get("month")   # e.g. "2025-03"

    sql    = "SELECT * FROM Budget WHERE 1=1"
    params = []
    if user_id:
        sql += " AND UserID = %s"; params.append(user_id)
    if month:
        sql += " AND Month = %s";  params.append(month)
    sql += " ORDER BY BudgetID"

    return jsonify(query(sql, params))


# ── GET /api/budgets/<id> ─────────────────────────────────────────────────────
@budgets_bp.route("/<int:budget_id>", methods=["GET"])
def get_budget(budget_id):
    rows = query("SELECT * FROM Budget WHERE BudgetID = %s", (budget_id,))
    if not rows:
        return jsonify({"error": "Budget not found"}), 404
    return jsonify(rows[0])


# ── POST /api/budgets ─────────────────────────────────────────────────────────
@budgets_bp.route("/", methods=["POST"])
def create_budget():
    data = request.get_json(force=True)
    required = ("user_id", "category_name", "monthly_limit", "month")
    if not all(k in data for k in required):
        return jsonify({"error": f"Required fields: {', '.join(required)}"}), 400

    try:
        bid = execute(
            """INSERT INTO Budget (UserID, CategoryName, MonthlyLimit, Month)
               VALUES (%s, %s, %s, %s)""",
            (data["user_id"], data["category_name"],
             data["monthly_limit"], data["month"]),
        )
    except Exception as exc:
        # Unique constraint: one budget per user/category/month
        return jsonify({"error": str(exc)}), 409

    return jsonify({"message": "Budget created", "budget_id": bid}), 201


# ── PUT /api/budgets/<id> ─────────────────────────────────────────────────────
@budgets_bp.route("/<int:budget_id>", methods=["PUT"])
def update_budget(budget_id):
    data = request.get_json(force=True)
    execute(
        """UPDATE Budget
              SET MonthlyLimit = COALESCE(%s, MonthlyLimit),
                  Month        = COALESCE(%s, Month)
            WHERE BudgetID = %s""",
        (data.get("monthly_limit"), data.get("month"), budget_id),
    )
    return jsonify({"message": "Budget updated"})


# ── DELETE /api/budgets/<id> ──────────────────────────────────────────────────
@budgets_bp.route("/<int:budget_id>", methods=["DELETE"])
def delete_budget(budget_id):
    execute("DELETE FROM Budget WHERE BudgetID = %s", (budget_id,))
    return jsonify({"message": "Budget deleted"})


# ── GET /api/budgets/report ───────────────────────────────────────────────────
@budgets_bp.route("/report", methods=["GET"])
def budget_report():
    """
    Uses stored procedure GetBudgetReport(user_id, month).
    Also queries the BudgetVsActual view directly for more detail.
    """
    user_id = request.args.get("user_id")
    month   = request.args.get("month", "2025-03")
    if not user_id:
        return jsonify({"error": "user_id is required"}), 400

    result = call_proc("GetBudgetReport", [int(user_id), month])
    return jsonify(result)


# ── GET /api/budgets/vs-actual ────────────────────────────────────────────────
@budgets_bp.route("/vs-actual", methods=["GET"])
def budget_vs_actual():
    user_id = request.args.get("user_id")
    sql    = "SELECT * FROM BudgetVsActual"
    params = []
    if user_id:
        sql += " WHERE UserID = %s"; params.append(user_id)
    return jsonify(query(sql, params))
