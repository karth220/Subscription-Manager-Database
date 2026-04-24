from flask import Flask, send_from_directory
from flask_cors import CORS
from config import Config
from db import init_db
from routes.users import users_bp
from routes.subscriptions import subscriptions_bp
from routes.transactions import transactions_bp
from routes.alerts import alerts_bp
from routes.budgets import budgets_bp
from routes.analytics import analytics_bp
from routes.payment_methods import payment_methods_bp
import os

def create_app():
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config.from_object(Config)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    init_db(app)

    app.register_blueprint(users_bp,           url_prefix="/api/users")
    app.register_blueprint(subscriptions_bp,   url_prefix="/api/subscriptions")
    app.register_blueprint(transactions_bp,    url_prefix="/api/transactions")
    app.register_blueprint(alerts_bp,          url_prefix="/api/alerts")
    app.register_blueprint(budgets_bp,         url_prefix="/api/budgets")
    app.register_blueprint(analytics_bp,       url_prefix="/api/analytics")
    app.register_blueprint(payment_methods_bp, url_prefix="/api/payment-methods")

    @app.route("/")
    @app.route("/<path:path>")
    def frontend(path=""):
        static_dir = os.path.join(app.root_path, "static")
        if path and os.path.exists(os.path.join(static_dir, path)):
            return send_from_directory(static_dir, path)
        return send_from_directory(static_dir, "index.html")

    @app.errorhandler(404)
    def not_found(e):
        return {"error": "Not found"}, 404

    @app.errorhandler(500)
    def server_error(e):
        return {"error": "Internal server error"}, 500

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000)
