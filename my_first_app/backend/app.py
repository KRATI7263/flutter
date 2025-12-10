# backend/app.py
from models import db
from flask import Flask, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import Config
import os

migrate = Migrate()
jwt = JWTManager()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Configuration for file uploads (16 MB limit)
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
    app.config['JWT_SECRET_KEY'] = Config.JWT_SECRET_KEY or 'supersecretkey'
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = 3600  # 1 hour

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)

    # Enable CORS for all origins (works for dev & mobile apps)
    CORS(app, supports_credentials=True)

    # -----------------------------
    # FIX: Global OPTIONS handler for preflight requests
    # -----------------------------
    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        return response

    @app.route('/<path:path>', methods=['OPTIONS'])
    @app.route('/', methods=['OPTIONS'])
    def handle_preflight(path=None):
        return jsonify({"status": "ok"}), 200

    # -----------------------------
    # Blueprints
    # -----------------------------
    from routes.auth_routes import auth_bp
    from routes.admin_routes import admin_bp
    from routes.wholesaler_routes import wholesaler_bp
    from routes.retailer_routes import retailer_bp
    from routes.order_routes import order_bp
    # from routes.invoice_routes import invoice_bp
    # from routes.payment_routes import payment_bp
    from routes.product_routes import product_bp
    from routes.cart_wishlist_routes import cart_wishlist_bp
    from routes.address_routes import address_bp
    from routes.driver_routes import driver_bp
    from routes.review_routes import review_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(wholesaler_bp, url_prefix='/api/wholesaler')
    app.register_blueprint(retailer_bp, url_prefix='/api/retailer')
    app.register_blueprint(order_bp, url_prefix='/api/orders')
    # app.register_blueprint(invoice_bp, url_prefix='/api/invoices')
    # app.register_blueprint(payment_bp, url_prefix='/api/payments')
    app.register_blueprint(product_bp, url_prefix='/api/products')
    app.register_blueprint(cart_wishlist_bp, url_prefix='/api')
    app.register_blueprint(address_bp, url_prefix='/api')
    app.register_blueprint(driver_bp, url_prefix='/api/auth')
    app.register_blueprint(review_bp, url_prefix='/api')

    # -----------------------------
    # Basic routes
    # -----------------------------
    @app.route('/')
    def index():
        return jsonify({"message": "Welcome to MarketConnect Backend API"})

    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({"status": "OK", "message": "API is running"}), 200

    # -----------------------------
    # File download routes
    # -----------------------------
    BASE_DIR = os.path.abspath(os.path.dirname(__file__)) 
    DOCS_FOLDER = os.path.join(BASE_DIR, 'uploads', 'wholesaler_docs')
    PRODUCT_FOLDER = os.path.join(BASE_DIR, 'uploads', 'product_docs')
    REVIEW_FOLDER = os.path.join(BASE_DIR, 'uploads', 'review_docs')
    RETAILER_DOCS_FOLDER = os.path.join(BASE_DIR, 'uploads', 'retailer_docs')
    DRIVER_DOCS_FOLDER = os.path.join(BASE_DIR, 'uploads', 'driver_docs')
    DRIVER_INTEREST_DOCS_FOLDER = os.path.join(BASE_DIR, 'uploads', 'driver_interest_docs')
    
    @app.route('/wholesaler_docs/<path:filename>')
    def download_file(filename):
        return send_from_directory(DOCS_FOLDER, filename)
    
    @app.route('/uploads/product_docs/<filename>')
    def uploaded_file(filename):
        return send_from_directory(PRODUCT_FOLDER, filename)
    
    @app.route('/uploads/review_docs/<filename>')
    def uploaded_review_file(filename):
        return send_from_directory(REVIEW_FOLDER, filename)
    
    @app.route('/retailer_docs/<path:filename>')
    def retailer_uploaded_file(filename):
        return send_from_directory(RETAILER_DOCS_FOLDER, filename)
    
    @app.route('/driver_docs/<path:filename>')
    def driver_uploaded_file(filename):
        return send_from_directory(DRIVER_DOCS_FOLDER, filename)
    
    @app.route('/driver_interest_docs/<path:filename>')
    def driver_interest_uploaded_file(filename):
        return send_from_directory(DRIVER_INTEREST_DOCS_FOLDER, filename)
    
    return app

def init_db(app):
    """Creates all database tables based on models.py"""
    with app.app_context():
        db.create_all() 
        print("Database tables created!")

# -----------------------------
# Run the application
# -----------------------------
if __name__ == '__main__':
    app = create_app()
    # init_db(app)  # KEEP THIS COMMENTED OUT AFTER THE FIRST RUN

    flask_env = os.getenv('FLASK_ENV', 'development')

    if flask_env == 'development':
        port = 8001
    elif flask_env == 'qa':
        port = 8002
    elif flask_env == 'production':
        port = 8003
    else:
        raise ValueError(f"Unknown FLASK_ENV: {flask_env}")

    app.run(debug=True, host='0.0.0.0', port=port)
