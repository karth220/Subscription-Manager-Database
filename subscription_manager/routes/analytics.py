from flask import Blueprint, request, jsonify
from db import query

analytics_bp = Blueprint("analytics", __name__)


# ── GET /api/analytics/top-expensive ─────────────────────────────────────────
@analytics_bp.route("/top-expensive", methods=["GET"])
def top_expensive():
    """Top N most expensive active subscriptions by annual cost."""
    limit = int(request.args.get("limit", 5))
    rows = query(
        """SELECT
               U.Name,
               S.ProviderName,
               S.SubscriptionName,
               S.Amount,
               S.BillingCycle,
               CASE
                   WHEN S.BillingCycle = 'Monthly'   THEN S.Amount * 12
                   WHEN S.BillingCycle = 'Yearly'    THEN S.Amount
                   WHEN S.BillingCycle = 'Quarterly' THEN S.Amount * 4
               END AS AnnualCost
           FROM Subscription S
           JOIN User U ON S.UserID = U.UserID
           WHERE S.Status = 'Active'
           ORDER BY AnnualCost DESC
           LIMIT %s""",
        (limit,),
    )
    return jsonify(rows)


# ── GET /api/analytics/category-spending ─────────────────────────────────────
@analytics_bp.route("/category-spending", methods=["GET"])
def category_spending():
    """Monthly revenue & subscriber count per category (active only)."""
    rows = query(
        """SELECT
               CategoryName,
               COUNT(DISTINCT S.UserID)  AS Subscribers,
               SUM(CASE WHEN BillingCycle = 'Monthly' THEN Amount ELSE 0 END) AS MonthlyRevenue
           FROM Subscription S
           WHERE Status = 'Active'
           GROUP BY CategoryName
           ORDER BY MonthlyRevenue DESC"""
    )
    return jsonify(rows)


# ── GET /api/analytics/category-detail ───────────────────────────────────────
@analytics_bp.route("/category-detail", methods=["GET"])
def category_detail():
    """Per-user category spending from the CategorySpending view."""
    user_id = request.args.get("user_id")
    sql     = "SELECT * FROM CategorySpending"
    params  = []
    if user_id:
        sql += " WHERE UserID = %s"; params.append(user_id)
    return jsonify(query(sql, params))


# ── GET /api/analytics/payment-success-rate ───────────────────────────────────
@analytics_bp.route("/payment-success-rate", methods=["GET"])
def payment_success_rate():
    """Success-rate breakdown per provider."""
    rows = query(
        """SELECT
               S.ProviderName,
               COUNT(*)  AS TotalTransactions,
               SUM(CASE WHEN T.Status = 'Success' THEN 1 ELSE 0 END) AS SuccessfulTransactions,
               ROUND(
                   SUM(CASE WHEN T.Status = 'Success' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
                   2
               ) AS SuccessRate
           FROM Transaction T
           JOIN Subscription S ON T.SubscriptionID = S.SubscriptionID
           GROUP BY S.ProviderName
           ORDER BY SuccessRate DESC"""
    )
    return jsonify(rows)


# ── GET /api/analytics/monthly-trends ─────────────────────────────────────────
@analytics_bp.route("/monthly-trends", methods=["GET"])
def monthly_trends():
    """Month-over-month revenue and distinct active subscriptions."""
    rows = query(
        """SELECT
               DATE_FORMAT(T.TransactionDate, '%Y-%m') AS Month,
               COUNT(DISTINCT S.SubscriptionID) AS ActiveSubscriptions,
               SUM(T.Amount)                    AS TotalRevenue
           FROM Transaction T
           JOIN Subscription S ON T.SubscriptionID = S.SubscriptionID
           WHERE T.Status = 'Success'
           GROUP BY DATE_FORMAT(T.TransactionDate, '%Y-%m')
           ORDER BY Month"""
    )
    return jsonify(rows)


# ── GET /api/analytics/budget-status ─────────────────────────────────────────
@analytics_bp.route("/budget-status", methods=["GET"])
def budget_status():
    """Over / At / Under budget counts from the BudgetVsActual view."""
    rows = query(
        """SELECT BudgetStatus, COUNT(*) AS Count
           FROM BudgetVsActual
           GROUP BY BudgetStatus"""
    )
    return jsonify(rows)


# ── GET /api/analytics/overview ───────────────────────────────────────────────
@analytics_bp.route("/overview", methods=["GET"])
def overview():
    """Quick dashboard numbers."""
    totals = query(
        """SELECT
               COUNT(*) AS total_subscriptions,
               SUM(CASE WHEN Status = 'Active'    THEN 1 ELSE 0 END) AS active,
               SUM(CASE WHEN Status = 'Paused'    THEN 1 ELSE 0 END) AS paused,
               SUM(CASE WHEN Status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled,
               SUM(CASE WHEN Status = 'Active' AND BillingCycle = 'Monthly'
                        THEN Amount ELSE 0 END) AS total_monthly_spend
           FROM Subscription"""
    )
    users = query("SELECT COUNT(*) AS total_users FROM User")
    txns  = query(
        """SELECT
               COUNT(*) AS total_transactions,
               SUM(CASE WHEN Status = 'Failed' THEN 1 ELSE 0 END) AS failed_transactions
           FROM Transaction"""
    )
    alerts = query(
        "SELECT COUNT(*) AS unread_alerts FROM Alert WHERE IsRead = FALSE"
    )
    return jsonify({
        **totals[0],
        **users[0],
        **txns[0],
        **alerts[0],
    })
