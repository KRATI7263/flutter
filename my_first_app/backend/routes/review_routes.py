from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt # Uncomment when using JWT
from models import db, ProductReview, Retailer, Product, ProductReviewImage, Order, OrderItem, get_indian_time
from werkzeug.utils import secure_filename
from sqlalchemy.orm import joinedload
import os
from decimal import Decimal

# --- Configuration ---
# Ensure you have a matching path in app.py for serving these files
UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), '..', 'uploads', 'review_docs')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

review_bp = Blueprint('reviews', __name__)

# --- Utility Functions ---

def allowed_file(filename):
    """Checks if a file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def serialize_review(review):
    """Helper to serialize a ProductReview object."""
    retailer = db.session.get(Retailer, review.retailer_id)
    # Fetch images for the review
    images = db.session.query(ProductReviewImage).filter_by(review_id=review.review_id).all()
    
    return {
        'id': review.review_id,
        'product_id': review.product_id,
        'retailer_id': review.retailer_id,
        # Use shop_name or fallback
        'retailer_name': retailer.shop_name if retailer and retailer.shop_name else (retailer.full_name if retailer else 'Anonymous Retailer'), 
        'rating': review.rating,
        'comment': review.review_text,
        'date': review.created_at.strftime("%Y-%m-%d %H:%M:%S") if review.created_at else None,
        'status': review.status,
        'images': [img.image_url for img in images]
    }

# --- Routes ---

@review_bp.route('/products/<int:product_id>/reviews', methods=['POST'])
@jwt_required() # Uncomment this line in production/testing
def submit_product_review(product_id):
    """
    Handles submission of a new product review.
    REQUIRES: Retailer to have a DELIVERED order for this product.
    """
    try:
        current_retailer_id_str = get_jwt_identity()
        current_retailer_id = int(current_retailer_id_str)
        current_user_role = get_jwt().get('role')
        
        # 1. Role Check
        if current_user_role != 'retailer':
            return jsonify({"message": "Access denied. Retailer role required."}), 403
        # current_retailer_id = request.form.get('retailer_id')
        # if not current_retailer_id:
        #     return jsonify({"message": "Retailer ID required for review submission."}), 400
        # current_retailer_id = int(current_retailer_id)
        
        retailer = db.session.get(Retailer, current_retailer_id)
        product = db.session.get(Product, product_id)

        if not retailer or not product:
            return jsonify({"message": "Retailer or Product not found."}), 404

        # ----------------------------------------------------------------
        # ⭐ CORE LOGIC: CHECK FOR DELIVERED ORDER
        # ----------------------------------------------------------------
        
        # Check if the retailer has a DELIVERED order containing this product
        has_delivered_order = db.session.query(Order).options(
            joinedload(Order.items)
        ).filter(
            Order.retailer_id == current_retailer_id,
            Order.order_status == 'DELIVERED',
            Order.items.any(product_id=product_id) # Check if any item in the order matches the product_id
        ).first()

        if not has_delivered_order:
            return jsonify({
                "message": "Review submission failed. You can only review products you have successfully ordered and received."
            }), 403 # Forbidden: User must have purchased the item
        
        # ----------------------------------------------------------------
        # 1. Check if retailer has ALREADY reviewed this product
        # ----------------------------------------------------------------
        existing_review = db.session.query(ProductReview).filter_by(
            product_id=product_id, 
            retailer_id=current_retailer_id
        ).first()

        if existing_review:
            return jsonify({"message": "You have already submitted a review for this product."}), 409 # Conflict
        
        # 2. Parse and validate form data
        rating_str = request.form.get('rating')
        review_text = request.form.get('review_text', '').strip() # NEW: Use 'review_text'

        if not rating_str or not review_text:
            return jsonify({"message": "Rating and comment are required."}), 400
        
        rating = int(rating_str)
        if not 1 <= rating <= 5:
            return jsonify({"message": "Rating must be between 1 and 5."}), 400

        # 3. Create the new ProductReview entry
        new_review = ProductReview(
            product_id=product_id,
            retailer_id=current_retailer_id,
            rating=rating,
            review_text=review_text,
            status='APPROVED' # Set to PENDING if moderation is required
        )
        db.session.add(new_review)
        db.session.flush() # Flushes to get the new review_id

        # 4. Handle image uploads
        uploaded_files = request.files.getlist('images')
        image_urls = []
        for file in uploaded_files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                # Create a unique filename (e.g., prepend review_id and timestamp)
                unique_filename = f"{new_review.review_id}_{get_indian_time().timestamp()}_{filename}"
                file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                
                try:
                    file.save(file_path)
                except Exception as e:
                    print(f"File saving error: {e}")
                    continue
                
                # Construct URL (must match the route defined in app.py)
                image_url = f"/uploads/review_docs/{unique_filename}"
                image_urls.append(image_url)

                # Save image record to database
                review_image = ProductReviewImage(
                    review_id=new_review.review_id,
                    image_url=image_url,
                    is_primary=(len(image_urls) == 1)
                )
                db.session.add(review_image)

        db.session.commit()
        
        # 5. Return success
        return jsonify({
            "message": "Review submitted successfully.", 
            "review": serialize_review(new_review)
        }), 201

    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({"message": f"An unexpected error occurred while submitting the review: {str(e)}"}), 500


@review_bp.route('/products/<int:product_id>/reviews', methods=['GET'])
def get_product_reviews(product_id):
    """
    Fetches all approved reviews for a given product and calculates the average rating.
    """
    try:
        reviews = db.session.query(ProductReview).filter(
            ProductReview.product_id == product_id,
            ProductReview.status == 'APPROVED' # Only show approved reviews
        ).order_by(ProductReview.created_at.desc()).all() # Show newest first

        if not reviews:
            return jsonify({"reviews": [], "average_rating": 0.0, "total_reviews": 0}), 200

        serialized_reviews = [serialize_review(r) for r in reviews]
        
        # Calculate average rating
        total_rating = sum(r.rating for r in reviews)
        average_rating = round(total_rating / len(reviews), 1)

        return jsonify({
            "reviews": serialized_reviews, 
            "average_rating": average_rating, 
            "total_reviews": len(reviews)
        }), 200

    except Exception as e:
        print(f"Error fetching product reviews: {str(e)}")
        return jsonify({"message": f"Failed to fetch reviews: {str(e)}"}), 500
    

@review_bp.route('/retailers/<int:retailer_id>/products/<int:product_id>/review-eligibility', methods=['GET'])
@jwt_required() # Uncomment this line in production/testing
def check_review_eligibility(retailer_id, product_id):
    """
    Checks if a retailer is eligible to submit a review for a specific product.
    Eligibility is based on having a 'DELIVERED' order containing the product.
    """
    try:
        current_user_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        # 1. Role Check
        if current_user_role != 'retailer':
            return jsonify({"can_review": False, "message": "Access denied. Retailer role required."}), 403
        
        # 2. Ownership Check (Crucial)
        if current_user_id != retailer_id:
            return jsonify({"can_review": False, "message": "Access denied. Cannot check eligibility for another user."}), 403
        
        # current_user_id = retailer_id
        
        # 1. Check for a DELIVERED order containing this product by this retailer
        has_delivered_order = db.session.query(Order).options(
            joinedload(Order.items)
        ).filter(
            Order.retailer_id == current_user_id,
            Order.order_status == 'DELIVERED',
            Order.items.any(product_id=product_id)
        ).first()

        can_review = has_delivered_order is not None

        # 2. If eligible to purchase, check if they have ALREADY reviewed it
        if can_review:
            existing_review = db.session.query(ProductReview).filter_by(
                product_id=product_id, 
                retailer_id=current_user_id
            ).first()
            
            # If a review exists, they cannot submit a new one, so set can_review to False
            if existing_review:
                can_review = False

        return jsonify({"can_review": can_review}), 200

    except Exception as e:
        print(f"Error checking review eligibility for R{retailer_id}/P{product_id}: {str(e)}")
        # On error, deny permission by default for security
        return jsonify({"can_review": False, "message": f"Server error: {str(e)}"}), 500