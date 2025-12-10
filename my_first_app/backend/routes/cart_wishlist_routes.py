# routes/cart_wishlist_routes.py

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from models import db, Cart, CartItem, Product, Retailer, Wholesaler, Wishlist, WishlistItem, get_indian_time, Category
from decimal import Decimal
from sqlalchemy.exc import IntegrityError 
from sqlalchemy import func, or_, asc, desc
from sqlalchemy.orm import joinedload, aliased

cart_wishlist_bp = Blueprint('cart_wishlist', __name__)

# --- Helper Functions ---

def get_retailer_info():
    """Extracts retailer_id from JWT token (assuming it's stored there after login)."""
  
    return None

def serialize_cart_item(item: CartItem):
    """Serializes a CartItem object for API response."""
    product = item.product
    #product_image = product.images[0].image_url if product.images else None
    
    product_image = None
    if product.images:
        # Assuming the first image is the primary one, or just picking the first available
        image_path = product.images[0].image_url
        if image_path:
            # The client side will handle prepending the base URL if needed, 
            # but we ensure the image_url comes from the DB
            product_image = image_path
    # Calculate line totals
    line_price = item.price_at_add * Decimal(item.quantity)
    line_gst = line_price * item.gst_percent_at_add / 100
    line_total = line_price + line_gst

    return {
        'cart_item_id': item.cart_item_id,
        'product_id': item.product_id,
        'quantity': item.quantity,
        'price_at_add': float(item.price_at_add), # Base/Sale Price
        'gst_percent_at_add': float(item.gst_percent_at_add),
        'product_name': product.name,
        'product_image_url': product_image,
        'line_total_amount': float(line_total), # Total price including GST for this line item
        'line_sub_total': float(line_price), # Subtotal price excluding GST for this line item
        'line_gst_total': float(line_gst), # GST amount for this line item
    }

def serialize_cart(cart: Cart):
    """Serializes a Cart object, including its items."""
    wholesaler = Wholesaler.query.get(cart.wholesaler_id)
    cart.calculate_cart_totals() # Ensure totals are up-to-date
    
    return {
        'cart_id': cart.cart_id,
        'wholesaler_id': cart.wholesaler_id,
        'wholesaler_name': wholesaler.business_name if wholesaler else 'N/A',
        'sub_total': float(cart.sub_total),
        'gst_total': float(cart.gst_total),
        'total_amount': float(cart.total_amount),
        'total_items': cart.total_items,
        'total_quantity': cart.total_quantity,
        'items': [serialize_cart_item(item) for item in cart.items],
        'created_at': cart.created_at.isoformat()
    }

# --- CART API ROUTES (retailer/cart) ---

# URL: /api/retailer/cart
@cart_wishlist_bp.route('/retailer/cart', methods=['POST'])
@jwt_required()
def add_to_cart():
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403
        
    data = request.get_json()
    retailer_id = current_retailer_id
    # data = request.get_json()
    #retailer_id = data.get('retailer_id')
    wholesaler_id = data.get('wholesaler_id')
    product_id = data.get('product_id')
    quantity = data.get('quantity', 1)

    if not all([retailer_id, wholesaler_id, product_id, quantity]):
        return jsonify({"message": "Missing required fields (retailer_id, wholesaler_id, product_id, quantity)", "success": False}), 400

    if quantity < 1:
        return jsonify({"message": "Quantity must be at least 1", "success": False}), 400

    retailer = Retailer.query.get(retailer_id)
    wholesaler = Wholesaler.query.get(wholesaler_id)
    product = Product.query.get(product_id)

    if not retailer or not wholesaler or not product:
        return jsonify({"message": "Retailer, Wholesaler, or Product not found", "success": False}), 404

    try:
        # 1. Get or Create Cart for this Retailer/Wholesaler pair
        cart = Cart.query.filter_by(retailer_id=retailer_id, wholesaler_id=wholesaler_id).first()
        if not cart:
            cart = Cart(retailer_id=retailer_id, wholesaler_id=wholesaler_id)
            db.session.add(cart)
            db.session.flush() # Flush to get cart_id

        # 2. Check if item already exists
        cart_item = CartItem.query.filter_by(cart_id=cart.cart_id, product_id=product_id).first()

        if cart_item:
            # Update quantity (add to existing)
            cart_item.quantity += quantity
            message = f"Updated quantity for product {product.name} in cart."
        else:
            # Add new item
            price = product.sale_price if product.sale_price else product.base_price
            if price is None:
                return jsonify({"message": f"Product {product.name} has no defined price.", "success": False}), 400
                
            cart_item = CartItem(
                cart_id=cart.cart_id,
                product_id=product_id,
                quantity=quantity,
                price_at_add=price,
                gst_percent_at_add=product.gst_percent,
                product_image_url=product.images[0].image_url if product.images else None
            )
            db.session.add(cart_item)
            message = f"Added product {product.name} to cart."

        # 3. Recalculate Cart Totals
        cart.calculate_cart_totals()
        
        db.session.commit()
        return jsonify({"message": message, "success": True, "cart": serialize_cart(cart)}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"An error occurred: {str(e)}", "success": False}), 500

# URL: /api/retailer/cart/<retailer_id> (GET all carts for a retailer)
@cart_wishlist_bp.route('/retailer/cart/<int:retailer_id>', methods=['GET'])
@jwt_required()
def get_retailer_carts(retailer_id):
    """Fetches all carts associated with a single retailer."""
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403

    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot manage another user's cart/wishlist.", "success": False}), 403
    
    carts = Cart.query.filter_by(retailer_id=retailer_id).all()
    
    if not carts:
        return jsonify({"message": "No carts found for this retailer", "success": True, "cart": []}), 200

    serialized_carts = [serialize_cart(cart) for cart in carts]
    
    return jsonify({"message": "Carts fetched successfully", "success": True, "cart": serialized_carts}), 200

# URL: /api/retailer/cart/item/<cart_item_id> (UPDATE quantity)
@cart_wishlist_bp.route('/retailer/cart/item/<int:cart_item_id>', methods=['PUT'])
@jwt_required()
def update_cart_item_quantity(cart_item_id):
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    cart_item = CartItem.query.get(cart_item_id)
    if not cart_item:
        return jsonify({"message": "Cart item not found", "success": False}), 404
        
    # Ownership Check based on the item's cart's retailer ID
    if cart_item.cart.retailer_id != current_retailer_id or current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Item does not belong to this retailer.", "success": False}), 403
    
    data = request.get_json()
    new_quantity = data.get('quantity')

    if new_quantity is None or new_quantity < 1:
        return jsonify({"message": "Invalid quantity", "success": False}), 400

    cart_item = CartItem.query.get(cart_item_id)
    if not cart_item:
        return jsonify({"message": "Cart item not found", "success": False}), 404

    try:
        cart_item.quantity = new_quantity
        
        # Recalculate Cart Totals
        cart = cart_item.cart
        cart.calculate_cart_totals()
        
        db.session.commit()
        return jsonify({"message": "Cart item updated successfully", "success": True, "cart": serialize_cart(cart)}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"An error occurred: {str(e)}", "success": False}), 500

# URL: /api/retailer/cart/item/<cart_item_id> (DELETE item)
@cart_wishlist_bp.route('/retailer/cart/item/<int:cart_item_id>', methods=['DELETE'])
@jwt_required()
def remove_from_cart(cart_item_id):
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')
    
    cart_item = CartItem.query.get(cart_item_id)
    if not cart_item:
        return jsonify({"message": "Cart item not found", "success": False}), 404

    # Ownership Check based on the item's cart's retailer ID
    if cart_item.cart.retailer_id != current_retailer_id or current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Item does not belong to this retailer.", "success": False}), 403
    
    try:
        cart = cart_item.cart
        db.session.delete(cart_item)
        
        # Recalculate Cart Totals after deletion
        db.session.flush() # Ensure deletion is registered before calculation
        cart.calculate_cart_totals()
        
        # If the cart is empty after removal, delete the Cart itself
        if cart.total_items == 0:
            db.session.delete(cart)
            message = "Cart item removed and cart cleared successfully."
        else:
             message = "Cart item removed successfully."

        db.session.commit()
        return jsonify({"message": message, "success": True}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"An error occurred: {str(e)}", "success": False}), 500

# URL: /api/retailer/cart/clear/<retailer_id>/<wholesaler_id> (CLEAR a single cart)
@cart_wishlist_bp.route('/retailer/cart/clear/<int:retailer_id>/<int:wholesaler_id>', methods=['DELETE'])
@jwt_required()
def clear_cart(retailer_id, wholesaler_id):
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # Security Check: Role and Ownership
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot clear another user's cart.", "success": False}), 403
    
    cart = Cart.query.filter_by(retailer_id=retailer_id, wholesaler_id=wholesaler_id).first()
    
    if not cart:
        return jsonify({"message": "Cart not found", "success": False}), 404

    try:
        # Delete all cart items linked to this cart
        CartItem.query.filter_by(cart_id=cart.cart_id).delete()
        
        # Delete the cart itself
        db.session.delete(cart)
        
        db.session.commit()
        return jsonify({"message": "Cart cleared successfully", "success": True}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"An error occurred: {str(e)}", "success": False}), 500


# URL: /api/wishlist
@cart_wishlist_bp.route('/wishlist', methods=['POST'])
@jwt_required()
def add_to_wishlist():
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403

    data = request.get_json()
    retailer_id = current_retailer_id

    # retailer_id = data.get('retailer_id')
    wholesaler_id = data.get('wholesaler_id')
    product_id = data.get('product_id')

    if not all([retailer_id, wholesaler_id, product_id]):
        return jsonify({"message": "Missing required fields", "success": False}), 400

    product = Product.query.get(product_id)
    if not product:
        return jsonify({"message": "Product not found", "success": False}), 404

    try:
        # 1. Get or Create Wishlist for this Retailer/Wholesaler pair
        wishlist = Wishlist.query.filter_by(retailer_id=retailer_id, wholesaler_id=wholesaler_id).first()
        if not wishlist:
            wishlist = Wishlist(retailer_id=retailer_id, wholesaler_id=wholesaler_id)
            db.session.add(wishlist)
            db.session.flush()

        # 2. Check if item already exists (This check is optional but provides an explicit message)
        wishlist_item = WishlistItem.query.filter_by(wishlist_id=wishlist.wishlist_id, product_id=product_id).first()

        if wishlist_item:
            # Explicitly return 409 if found, before relying on IntegrityError
            return jsonify({"message": "Product already in wishlist.", "success": False}), 409

        # 3. Add new item
        price = product.sale_price if product.sale_price else product.base_price
        
        item = WishlistItem(
            wishlist_id=wishlist.wishlist_id,
            product_id=product_id,
            product_name=product.name,
            price_at_add=price,
            gst_percent_at_add=product.gst_percent,
            product_image_url=product.images[0].image_url if product.images else None,
            target_quantity=data.get('target_quantity', 1)
        )
        db.session.add(item)
        db.session.commit()

        return jsonify({"message": f"Product {product.name} added to wishlist.", "success": True}), 200

    except IntegrityError:
        # Handle the case where a race condition causes a duplicate entry (shouldn't happen with the check above, but for safety)
        db.session.rollback()
        return jsonify({"message": "Product already exists in the wishlist.", "success": False}), 409

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"An unexpected error occurred: {str(e)}", "success": False}), 500
    

# URL: /api/wishlist
@cart_wishlist_bp.route('/wishlist', methods=['DELETE'])
@jwt_required()
def remove_from_wishlist():
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403

    data = request.get_json()
    retailer_id = current_retailer_id
    
    # retailer_id = data.get('retailer_id')
    wholesaler_id = data.get('wholesaler_id')
    product_id = data.get('product_id')

    if not all([retailer_id, wholesaler_id, product_id]):
        return jsonify({"message": "Missing required fields", "success": False}), 400

    try:
        wishlist = Wishlist.query.filter_by(retailer_id=retailer_id, wholesaler_id=wholesaler_id).first()
        if not wishlist:
            return jsonify({"message": "Wishlist not found", "success": False}), 404

        item = WishlistItem.query.filter_by(wishlist_id=wishlist.wishlist_id, product_id=product_id).first()
        if not item:
            return jsonify({"message": "Product not found in wishlist", "success": False}), 404

        db.session.delete(item)
        db.session.commit()
        
        # Optional: Delete the Wishlist if it becomes empty
        if not wishlist.items:
             db.session.delete(wishlist)
             db.session.commit()

        return jsonify({"message": "Product removed from wishlist.", "success": True}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"An error occurred: {str(e)}", "success": False}), 500

# URL: /api/wishlist/<retailer_id>
@cart_wishlist_bp.route('/wishlist/<int:retailer_id>', methods=['GET'])
@jwt_required()
def get_retailer_wishlist(retailer_id):
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # Security Check: Role and Ownership
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot view another user's wishlist.", "success": False}), 403
    
    """Fetches all wishlist items for a single retailer, grouped by wholesaler."""
    
    # Fetch all Wishlist headers for the retailer
    wishlists = Wishlist.query.filter_by(retailer_id=retailer_id).all()
    
    serialized_wishlists = []
    for wishlist in wishlists:
        wholesaler = Wholesaler.query.get(wishlist.wholesaler_id)
        serialized_items = []
        for item in wishlist.items:
            # We need to map the WishlistItem to the format expected by the frontend
            product = item.product
            # A simplified Product object for the frontend structure
            product_data = {
                'id': str(product.product_id),
                'name': product.name,
                'description': product.description,
                'price': float(product.sale_price if product.sale_price else product.base_price),
                'stock': product.stock_qty,
                'category': product.category.name if product.category else 'N/A',
                'brand': 'N/A', # Add logic to fetch brand if available
                'weight': 'N/A',
                'dimensions': 'N/A',
                'image': item.product_image_url,
                'status': product.status,
                'created_at': product.created_at.isoformat() if product.created_at else None,
                'sku': 'N/A',
                'sold': 0
            }
            
            serialized_items.append({
                'id': str(item.wishlist_item_id),
                'product_id': item.product_id,
                'retailer_id': retailer_id,
                'added_date': item.created_at.isoformat() if item.created_at else None,
                'product': product_data,
                'wholesaler_id': wishlist.wholesaler_id,
                'wholesaler_name': wholesaler.business_name if wholesaler else 'N/A',
            })
            
        serialized_wishlists.extend(serialized_items) # Flatten the list for easier client-side handling

    return jsonify({"message": "Wishlist fetched successfully", "success": True, "wishlist": serialized_wishlists}), 200

# URL: /api/wishlist/check/<retailer_id>/<product_id>
@cart_wishlist_bp.route('/wishlist/check/<int:retailer_id>/<int:product_id>', methods=['GET'])
@jwt_required()
def check_wishlist(retailer_id, product_id):
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # Security Check: Role and Ownership
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot check another user's wishlist status.", "success": False}), 403
    
    """Checks if a product is in any of the retailer's wishlists."""
    
    # 1. Find all wishlists for the retailer
    wishlists = Wishlist.query.filter_by(retailer_id=retailer_id).all()
    
    if not wishlists:
        return jsonify({"message": "No wishlists found", "success": True, "in_wishlist": False}), 200
    
    # 2. Check all wishlist items for the product
    wishlist_ids = [w.wishlist_id for w in wishlists]
    is_in_wishlist = WishlistItem.query.filter(
        WishlistItem.wishlist_id.in_(wishlist_ids),
        WishlistItem.product_id == product_id
    ).first() is not None
    
    return jsonify({"message": "Wishlist checked", "success": True, "in_wishlist": is_in_wishlist}), 200

# --- Helper Route for Cart Summary (Optional, but often useful) ---

# URL: /api/retailer/cart/summary/<retailer_id>
@cart_wishlist_bp.route('/retailer/cart/summary/<int:retailer_id>', methods=['GET'])
@jwt_required()
def get_cart_summary(retailer_id):
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # Security Check: Role and Ownership
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot view another user's cart summary.", "success": False}), 403
    
    """Calculates total items and total amount across ALL carts for a retailer."""
      
    carts = Cart.query.filter_by(retailer_id=retailer_id).all()
    
    total_amount = Decimal('0.00')
    total_item_count = 0
    
    for cart in carts:
        cart.calculate_cart_totals()
        total_amount += cart.total_amount
        total_item_count += cart.total_items
        
    return jsonify({
        "message": "Cart summary fetched successfully", 
        "success": True, 
        "total": float(total_amount.quantize(Decimal('0.01'))), 
        "item_count": total_item_count
    }), 200


# URL: /api/summary/<retailer_id>
@cart_wishlist_bp.route('/summary/<int:retailer_id>', methods=['GET'])
@jwt_required()
def get_retailer_summary(retailer_id):
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # Security Check: Role and Ownership
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot view another user's summary.", "success": False}), 403
    
    """Calculates total cart items and total wishlist items for a retailer."""
    
    # 1. Calculate Total Cart Items (Sum of total_items across all carts)
    carts = Cart.query.filter_by(retailer_id=retailer_id).all()
    total_cart_items = 0
    for cart in carts:
        # We need to ensure totals are calculated, though it happens on update/add/remove
        cart.calculate_cart_totals() 
        total_cart_items += cart.total_items
        
    # 2. Calculate Total Wishlist Items (Count of all rows in all wishlists)
    # This efficiently counts all WishlistItem rows linked to the retailer's wishlists.
    wishlist_count = db.session.query(WishlistItem).join(Wishlist).filter(
        Wishlist.retailer_id == retailer_id
    ).count()

    return jsonify({
        "message": "Retailer summary fetched successfully", 
        "success": True, 
        "cart_count": total_cart_items, 
        "wishlist_count": wishlist_count
    }), 200

# URL: /api/wishlist/<retailer_id>/paged
@cart_wishlist_bp.route('/wishlist/<int:retailer_id>/paged', methods=['GET'])
@jwt_required()
def get_retailer_wishlist_paged(retailer_id):
    """
    Fetches paginated wishlist items for a single retailer with search, category filter, and sorting.
    Expected Query Params: page, limit, category, search, sortKey, sortDirection
    """
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # Security Check: Role and Ownership
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot view another user's wishlist.", "success": False}), 403
    
    try:
        # 1. Parse Query Parameters
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 12, type=int)
        search_term = request.args.get('search', '').strip().lower()
        # Expecting empty string '' or 'All' from frontend, handles both for simplicity
        category_filter = request.args.get('category', '').strip() 
        sort_key = request.args.get('sortKey', 'added_date').strip()
        sort_direction = request.args.get('sortDirection', 'descending').strip()

        offset = (page - 1) * limit

        # 2. Build Base Query and apply necessary joins
        # Explicitly join Category model to enable filtering on Category.name
        base_query = db.session.query(WishlistItem)\
            .join(Wishlist)\
            .join(Product)\
            .join(Wholesaler)\
            .join(Category) # 🎯 FIX 1: Explicitly join Category

        
        # Apply retailer filter first
        base_query = base_query.filter(Wishlist.retailer_id == retailer_id)

        # 3. Apply Filtering
        if search_term:
            # Search by Product Name or Wholesaler Name
            base_query = base_query.filter(or_(
                Product.name.ilike(f'%{search_term}%'),
                Wholesaler.business_name.ilike(f'%{search_term}%')
            ))
        
        # Apply CATEGORY filter (FIXED: Filter using the Category model's name column)
        if category_filter and category_filter.lower() != 'all':
            # 🎯 FIX 2: Filter on the string column (Category.name)
            base_query = base_query.filter(Category.name.ilike(f'%{category_filter}%'))


        # 4. Get Total Count
        total_items = base_query.count()

        # 5. Apply Sorting (FIXED)
        sort_column = WishlistItem.created_at # Default sort key
        
        if sort_key == 'product_name':
            sort_column = Product.name
        elif sort_key == 'price':
            # Sort by sale_price if available, otherwise base_price
            sort_column = Product.sale_price if hasattr(Product, 'sale_price') else Product.base_price
        elif sort_key == 'wholesaler_name':
            sort_column = Wholesaler.business_name
        else: # Default to added_date
            sort_column = WishlistItem.created_at


        if sort_direction == 'ascending':
            base_query = base_query.order_by(asc(sort_column))
        else:
            base_query = base_query.order_by(desc(sort_column))

        # 6. Apply Pagination
        paginated_items = base_query.limit(limit).offset(offset).all()
        
        # 7. Format Results
        serialized_items = []
        for item in paginated_items:
            product = item.product
            wholesaler = Wholesaler.query.get(item.wishlist.wholesaler_id)
            
            # --- START JSON SERIALIZATION FIX ---
            # Ensure we pull the name attribute, not the object
            category_name = 'N/A'
            if hasattr(product, 'category') and product.category:
                if hasattr(product.category, 'name'):
                    category_name = product.category.name 
                else:
                    # Fallback for string field, though relationship should have been fixed above
                    category_name = product.category

            product_data = {
                'id': str(product.product_id),
                'name': product.name,
                'price': float(product.sale_price if product.sale_price else product.base_price or 0.0),
                'stock': product.stock_qty,
                'category': category_name,  # FIXED: Pass the extracted string
                'image': item.product_image_url,
                'min_order_quantity': getattr(product, 'min_order_quantity', 1)
            }
            # --- END JSON SERIALIZATION FIX ---
            
            serialized_items.append({
                'id': str(item.wishlist_item_id),
                'product_id': item.product_id,
                'retailer_id': retailer_id,
                'added_date': item.created_at.isoformat() if item.created_at else None,
                'product': product_data,
                'wholesaler_id': item.wishlist.wholesaler_id,
                'wholesaler_name': wholesaler.business_name if wholesaler else 'N/A',
            })
            
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0

        return jsonify({
            "message": "Paginated Wishlist fetched successfully", 
            "success": True, 
            "data": serialized_items, 
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page
        }), 200

    except Exception as e:
        db.session.rollback() 
        import traceback
        traceback.print_exc()
        return jsonify({
            "message": f"An unexpected server error occurred: {str(e)}", 
            "success": False
        }), 500