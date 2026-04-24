# Subscription Manager — Python Flask Backend

A fully-featured REST API that integrates with the `subscriptionmanager` MySQL database,
exposing all tables, views, stored procedures, triggers, and DB functions through clean HTTP endpoints.

---

## Project Structure

```
subscription_manager/
├── app.py                  # Flask application factory
├── config.py               # DB + Flask config (reads from env)
├── db.py                   # Connection pool, query/execute/call_proc helpers
├── requirements.txt
├── .env.example
└── routes/
    ├── users.py            # /api/users
    ├── subscriptions.py    # /api/subscriptions
    ├── transactions.py     # /api/transactions
    ├── alerts.py           # /api/alerts
    ├── budgets.py          # /api/budgets
    ├── payment_methods.py  # /api/payment-methods
    └── analytics.py        # /api/analytics
```

---

## Setup

```bash
# 1. Clone / copy files
cd subscription_manager

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure database
cp .env.example .env
# Edit .env with your MySQL credentials

# 4. Make sure the DB is running and the SQL script has been executed
#    mysql -u root -p < Complete_Database_Script.sql

# 5. Run the server
python app.py
# → http://127.0.0.1:5000
```

---

## API Reference

### Root
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check / version |

---

### Users  `/api/users`
| Method | Endpoint | Description | DB Object |
|--------|----------|-------------|-----------|
| GET | `/` | List all users | `User` table |
| GET | `/<id>` | Get single user | `User` table |
| POST | `/` | Create user | INSERT → `User` |
| PUT | `/<id>` | Update user fields | UPDATE `User` |
| DELETE | `/<id>` | Delete user | Trigger `PreventUserDeletion` fires |
| GET | `/<id>/summary` | Active subs summary | View `ActiveSubscriptionsSummary` |
| GET | `/<id>/alerts` | All alerts for user | `Alert` table |
| GET | `/<id>/total-spending` | Lifetime spend | DB Function `GetUserTotalSpending` |

**POST /api/users body:**
```json
{ "name": "Alice", "email": "alice@example.com", "phone": "123", "currency": "USD" }
```

---

### Subscriptions  `/api/subscriptions`
| Method | Endpoint | Description | DB Object |
|--------|----------|-------------|-----------|
| GET | `/` | List subscriptions (filter: `user_id`, `status`, `category`) | `Subscription` table |
| GET | `/<id>` | Get subscription | `Subscription` table |
| POST | `/` | Create subscription | Stored Proc `AddSubscription` |
| PUT | `/<id>` | Update subscription | UPDATE `Subscription` (trigger `UpdateSubscriptionTimestamp` fires) |
| DELETE | `/<id>` | Cancel subscription | Stored Proc `CancelSubscription` |
| GET | `/<id>/annual-cost` | Annual cost | DB Function `GetAnnualCost` |
| GET | `/summary` | All users summary | View `ActiveSubscriptionsSummary` |
| POST | `/process-renewals` | Run monthly renewals | Stored Proc `ProcessMonthlyRenewals` (cursor) |
| GET | `/unused?days=30` | Unused subscriptions | Stored Proc `FindUnusedSubscriptions` |
| GET | `/user/<id>/monthly-spending` | Spending by category | Stored Proc `GetUserMonthlySpending` |

**POST /api/subscriptions body:**
```json
{
  "user_id": 1,
  "provider_name": "Netflix",
  "subscription_name": "Netflix Premium",
  "category_name": "Entertainment",
  "amount": 15.99,
  "billing_cycle": "Monthly",
  "start_date": "2025-04-01"
}
```

---

### Transactions  `/api/transactions`
| Method | Endpoint | Description | DB Object |
|--------|----------|-------------|-----------|
| GET | `/` | List transactions (filter: `subscription_id`, `status`, `limit`) | `Transaction` table |
| GET | `/<id>` | Get transaction | `Transaction` table |
| POST | `/` | Record transaction | INSERT → `Transaction`; triggers `AfterFailedPayment`, `CheckUpcomingRenewals` |
| GET | `/failed` | All failed transactions | View `FailedTransactions` |
| GET | `/history?user_id=&limit=` | Payment history | View `SubscriptionPaymentHistory` |

**POST /api/transactions body:**
```json
{
  "subscription_id": 1,
  "amount": 15.99,
  "status": "Success",
  "next_billing_date": "2025-05-15"
}
```

> **Triggers fire automatically:**
> - `AfterFailedPayment` → creates Alert if `status = 'Failed'`
> - `CheckUpcomingRenewals` → creates reminder Alert if NextBillingDate ≤ 3 days away

---

### Alerts  `/api/alerts`
| Method | Endpoint | Description | DB Object |
|--------|----------|-------------|-----------|
| GET | `/` | List alerts (filter: `user_id`, `is_read`, `alert_type`) | `Alert` table |
| GET | `/<id>` | Get alert | `Alert` table |
| POST | `/` | Create alert | INSERT → `Alert` |
| PATCH | `/<id>/read` | Mark alert read | UPDATE `Alert` |
| PATCH | `/user/<id>/read-all` | Mark all read for user | UPDATE `Alert` |
| DELETE | `/<id>` | Delete alert | DELETE `Alert` |

---

### Budgets  `/api/budgets`
| Method | Endpoint | Description | DB Object |
|--------|----------|-------------|-----------|
| GET | `/` | List budgets (filter: `user_id`, `month`) | `Budget` table |
| GET | `/<id>` | Get budget | `Budget` table |
| POST | `/` | Create budget | INSERT → `Budget` |
| PUT | `/<id>` | Update budget | UPDATE `Budget` |
| DELETE | `/<id>` | Delete budget | DELETE `Budget` |
| GET | `/report?user_id=&month=` | Budget report | Stored Proc `GetBudgetReport` |
| GET | `/vs-actual?user_id=` | Budget vs actual spend | View `BudgetVsActual` |

**POST /api/budgets body:**
```json
{ "user_id": 1, "category_name": "Entertainment", "monthly_limit": 50.00, "month": "2025-04" }
```

---

### Payment Methods  `/api/payment-methods`
| Method | Endpoint | Description | DB Object |
|--------|----------|-------------|-----------|
| GET | `/` | List payment methods (filter: `user_id`) | `PaymentMethod` table |
| GET | `/<id>` | Get payment method | `PaymentMethod` table |
| POST | `/` | Add payment method | INSERT → `PaymentMethod` |
| PATCH | `/<id>/set-default` | Set as default | UPDATE `PaymentMethod` |
| DELETE | `/<id>` | Delete payment method | DELETE `PaymentMethod` |

---

### Analytics  `/api/analytics`
| Method | Endpoint | Description | DB Object |
|--------|----------|-------------|-----------|
| GET | `/overview` | Dashboard totals | Multiple tables |
| GET | `/top-expensive?limit=5` | Most expensive subs | Analytical query |
| GET | `/category-spending` | Revenue per category | Analytical query |
| GET | `/category-detail?user_id=` | Per-user category spend | View `CategorySpending` |
| GET | `/payment-success-rate` | Success rate by provider | Analytical query |
| GET | `/monthly-trends` | Month-over-month revenue | Analytical query |
| GET | `/budget-status` | Over/Under budget counts | View `BudgetVsActual` |

---

## Database Objects Used

| Type | Name | Endpoint(s) |
|------|------|-------------|
| View | `ActiveSubscriptionsSummary` | `GET /api/users/<id>/summary`, `GET /api/subscriptions/summary` |
| View | `CategorySpending` | `GET /api/analytics/category-detail` |
| View | `BudgetVsActual` | `GET /api/budgets/vs-actual`, `GET /api/analytics/budget-status` |
| View | `SubscriptionPaymentHistory` | `GET /api/transactions/history` |
| View | `FailedTransactions` | `GET /api/transactions/failed` |
| Procedure | `AddSubscription` | `POST /api/subscriptions/` |
| Procedure | `CancelSubscription` | `DELETE /api/subscriptions/<id>` |
| Procedure | `GetUserMonthlySpending` | `GET /api/subscriptions/user/<id>/monthly-spending` |
| Procedure | `ProcessMonthlyRenewals` | `POST /api/subscriptions/process-renewals` |
| Procedure | `GetBudgetReport` | `GET /api/budgets/report` |
| Procedure | `FindUnusedSubscriptions` | `GET /api/subscriptions/unused` |
| Function | `GetAnnualCost` | `GET /api/subscriptions/<id>/annual-cost` |
| Function | `GetUserTotalSpending` | `GET /api/users/<id>/total-spending` |
| Trigger | `AfterFailedPayment` | `POST /api/transactions/` (auto) |
| Trigger | `CheckUpcomingRenewals` | `POST /api/transactions/` (auto) |
| Trigger | `UpdateSubscriptionTimestamp` | `PUT /api/subscriptions/<id>` (auto) |
| Trigger | `PreventUserDeletion` | `DELETE /api/users/<id>` (auto) |
