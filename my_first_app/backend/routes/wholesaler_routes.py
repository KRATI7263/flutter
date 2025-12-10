# backend/routes/wholesaler_routes.py
from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
import os
from datetime import datetime 
from flask_cors import cross_origin
from sqlalchemy import func
from sqlalchemy.orm import joinedload
from models import db, Wholesaler, WholesalerDocument, Address, Product, Order, Retailer, OrderItem
from sqlalchemy import or_, func, asc, desc
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

wholesaler_bp = Blueprint('wholesaler', __name__)

UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads', 'wholesaler_docs')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

try:
    from models import get_indian_time
except ImportError:
    def get_indian_time():
        return datetime.utcnow()

def wholesaler_schema(wholesaler):
    """Serializes a Wholesaler object."""
    return {
        "wholesaler_id": wholesaler.wholesaler_id,
        "full_name": wholesaler.full_name,
        "business_name": wholesaler.business_name,
        "email": wholesaler.email,
        "phone": wholesaler.phone,
        "gst_number": wholesaler.gst_number,
        "business_type": wholesaler.business_type,
        "pan_number": wholesaler.pan_number,
        "status": wholesaler.status,
        "created_at": wholesaler.created_at.isoformat() if wholesaler.created_at else None,
    }


def serialize_address(address):
    if not address:
        return None
    return {
        "address_id": address.address_id,
        "full_name": address.full_name,
        "phone": address.phone,
        "shop_name": address.shop_name,
        "address_line1": address.address_line1,
        "address_line2": address.address_line2,
        "city": address.city,
        "state": address.state,
        "pincode": address.pincode,
        "is_default": address.is_default,
    }

def serialize_document(doc):
    return {
        "document_id": doc.document_id,
        "document_type": doc.document_type,
        "document_name": doc.document_name,
        "document_url": f'/wholesaler_docs/{doc.document_name}', # Assumes app.py route is correct
        "is_verified": doc.verified_by_admin_id is not None,
        "uploaded_at": doc.created_at.isoformat() if doc.created_at else None,
    }

def wholesaler_profile_schema(wholesaler):
    """Serializes a Wholesaler object for the Profile Page."""
    
    primary_address = next((addr for addr in wholesaler.addresses if addr.is_default), 
                           wholesaler.addresses[0] if wholesaler.addresses else None)
    
    return {
        "wholesaler_id": wholesaler.wholesaler_id,
        "full_name": wholesaler.full_name,
        "business_name": wholesaler.business_name,
        "email": wholesaler.email,
        "phone": wholesaler.phone,
        "profile_image_url": f'/wholesaler_docs/{wholesaler.profile_image}' if wholesaler.profile_image else None,
        "gst_number": wholesaler.gst_number,
        "business_type": wholesaler.business_type,
        "pan_number": wholesaler.pan_number,
        "status": wholesaler.status,
        "created_at": wholesaler.created_at.isoformat() if wholesaler.created_at else None,
        "updated_at": wholesaler.updated_at.isoformat() if wholesaler.updated_at else None,
        "status_updated_at": wholesaler.status_updated_at.isoformat() if wholesaler.status_updated_at else None,

        "address": serialize_address(primary_address),
        "documents": [serialize_document(doc) for doc in wholesaler.documents],
    }

def serialize_order_for_wholesaler(order):
    """Serializes an Order object, including customer name and item count."""
    
    # Map DB status enum to the simplified FE status strings
    status_map = {
        'PENDING': 'Pending',
        'CONFIRMED': 'Confirmed',
        'SHIPPED': 'Shipped',
        'PICK_UP_READY' :'Pick_up_ready',
        'OUT_FOR_DELIVERY': 'Out_of_delivery', 
        'DELIVERED': 'Delivered',
        'CANCELLED': 'Cancelled',
    }
    
    customer_name = order.retailer.shop_name if order.retailer and hasattr(order.retailer, 'shop_name') else 'Retailer N/A'

    # Calculate the number of items
    item_count = sum(item.quantity for item in order.items) if order.items else 0

    return {
        'id': str(order.order_id), 
        'customer': customer_name,
        'date': order.created_at.isoformat(), 
        'total': float(order.total_amount),
        'status': status_map.get(order.order_status, 'Pending'), 
        'items': item_count,
    }


# Helper function to serialize Order Details (VITAL CORRECTION)
def serialize_order_details(order):
    """Serializes a detailed Order object for the Order Details page."""
    
    status_map = {
        'PENDING': 'PENDING', 'CONFIRMED': 'CONFIRMED', 'SHIPPED': 'SHIPPED', 
        'OUT_FOR_DELIVERY': 'OUT_FOR_DELIVERY', 'DELIVERED': 'DELIVERED', 
        'CANCELLED': 'CANCELLED', 'PICK_UP_READY':'PICK_UP_READY'
    }

    shipping_address = order.delivery_address 
    
    retailer = order.retailer 
    customer_details = {
        'full_name': retailer.full_name if retailer and retailer.full_name else 'N/A',
        'email': retailer.email if retailer and retailer.email else 'N/A',
        'phone': retailer.phone if retailer and retailer.phone else 'N/A',
    }

    wholesaler = order.wholesaler
    wholesaler_details = {
        'wholesaler_id': wholesaler.wholesaler_id if wholesaler else None,
        'business_name': wholesaler.business_name if wholesaler and wholesaler.business_name else 'N/A',
        'full_name': wholesaler.full_name if wholesaler and wholesaler.full_name else 'N/A',
        'email': wholesaler.email if wholesaler and wholesaler.email else 'N/A',
        'phone': wholesaler.phone if wholesaler and wholesaler.phone else 'N/A',
    }

    
    subtotal = round(float(order.sub_total) if order.sub_total is not None else 0.00, 2)
    gst_total_value = round(float(order.gst_total) if order.gst_total is not None else 0.00, 2)
    total_amount = round(float(order.total_amount) if order.total_amount is not None else 0.00, 2)
    
    shipping = 0.00
    
    calculated_discount_raw = subtotal + shipping + gst_total_value - total_amount
    total_discount = max(0.00, calculated_discount_raw)

    return {
        'order_id': order.order_id,
        'order_date': order.created_at.isoformat() if order.created_at else None, 
        'order_status': status_map.get(order.order_status, 'PENDING'),
        'payment_method': str(order.payment_method), 
        'payment_status': 'PAID' if str(order.payment_method) != 'COD' else 'PENDING', 
        'subtotal': subtotal,
        'shipping': shipping, 
        'total_amount': total_amount,
        'total_discount': round(total_discount, 2), 
        'gst_total': gst_total_value,  
        'customer_details': customer_details, 
        'wholesaler_details': wholesaler_details,
        'delivery_address': {
            'full_name': shipping_address.full_name,
            'address_line1': shipping_address.address_line1,
            'address_line2': shipping_address.address_line2,
            'city': shipping_address.city,
            'state': shipping_address.state,
            'pincode': shipping_address.pincode,
            'country': 'India', 
        } if shipping_address else {},
        'items': [
            {
                'product_name': item.product.name,
                'quantity': item.quantity,
                'total_price': float(item.total_price) if item.total_price is not None else 0.00,
                'product_image_url': (
                    item.product.images[0].image_url 
                    if item.product.images and len(item.product.images) > 0 
                    else None 
                ),
            } for item in order.items
        ],
    }

# Get all active wholesalers with their product count and address
@wholesaler_bp.route('/all', methods=['GET', 'OPTIONS'])
@cross_origin(supports_credentials=True)
def get_all_wholesalers():
    if request.method == 'OPTIONS':
        return '', 200
        
    try: 
        print("Fetching wholesalers from database with address data...")
        
        wholesalers = Wholesaler.query.filter_by(status='ACTIVE').options(
            joinedload(Wholesaler.addresses) 
        ).all()
        
        print(f"Found {len(wholesalers)} active wholesalers")
        
        wholesalers_list = []
        for wholesaler in wholesalers:
            try:
                product_count = Product.query.filter_by(
                    wholesaler_id=wholesaler.wholesaler_id,
                    status='ACTIVE'
                ).count()
                
                business_name = wholesaler.business_name or 'Unknown'
                logo = business_name[0].upper() if business_name else 'W'
                
                address_city = 'N/A'
                address_state = 'N/A'
                address_line1 = 'N/A'
                address_line2 = 'N/A'
                address_pincode = 'N/A' 

                # Check if the wholesaler has at least one address
                if wholesaler.addresses and len(wholesaler.addresses) > 0:
                    first_address = wholesaler.addresses[0]
                    address_city = first_address.city or 'N/A'
                    address_state = first_address.state or 'N/A'
                    address_line1 = first_address.address_line1 or 'N/A' 
                    address_line2 = first_address.address_line2 or 'N/A'
                    address_pincode = first_address.pincode or 'N/A'
                    
                wholesaler_full_name = wholesaler.full_name or 'N/A'
                description = wholesaler_full_name

                profile_image = wholesaler.profile_image

                wholesalers_list.append({
                    'id': wholesaler.wholesaler_id,
                    'name': business_name,
                    'logo': logo,
                    'description': description,
                    'product_count': product_count,
                    'email': wholesaler.email or 'N/A',
                    'phone': wholesaler.phone or 'N/A',
                    'city': address_city,
                    'state': address_state,
                    'address_line1': address_line1,
                    'address_line2': address_line2,
                    'pincode': address_pincode,
                    'phone': wholesaler.phone or 'N/A',
                    'profile_image': profile_image
                })
                
                # print(f"Added wholesaler: {business_name}, Location: {address_city}, {address_state}")
                
            except Exception as e:
                # print(f"Error processing wholesaler {wholesaler.wholesaler_id}: {str(e)}")
                 continue
            
        # print(f"Returning {len(wholesalers_list)} wholesalers")
        return jsonify({
            'wholesalers': wholesalers_list,
            'success': True,
            'count': len(wholesalers_list)
        }), 200
        
    except Exception as e:
        print(f"ERROR in get_all_wholesalers: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'error': 'Failed to fetch wholesalers',
            'message': str(e),
            'details': 'Check backend console for full error'
        }), 500
    
# Add this to backend/routes/wholesaler_routes.py

# ---------------------------------------------------------
# ✅ NEW ROUTE: Get Paginated Active Wholesalers (Public)
# Endpoint: /api/wholesaler/all/paged
# ---------------------------------------------------------
@wholesaler_bp.route('/all/paged', methods=['GET', 'OPTIONS'])
@cross_origin(supports_credentials=True)
def get_all_wholesalers_paged():
    if request.method == 'OPTIONS':
        return '', 200
        
    try: 
        # 1. Parse Query Params
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 12, type=int) # Default 12 cards
        search_term = request.args.get('search', '').strip() # ✅ New param
        offset = (page - 1) * limit

        # 2. Build Query
        base_query = Wholesaler.query.filter_by(status='ACTIVE').options(
            joinedload(Wholesaler.addresses) 
        )
        
        if search_term:
            search_pattern = f"%{search_term}%"
            # Join Address table to search city/state
            # distinct() prevents duplicate wholesalers if matches multiple criteria
            base_query = base_query.join(Address, Wholesaler.wholesaler_id == Address.user_id).filter(
                or_(
                    Wholesaler.business_name.ilike(search_pattern),
                    Wholesaler.full_name.ilike(search_pattern),
                
                    Address.state.ilike(search_pattern)
                )
            ).distinct()

        # 3. Get Total Count
        total_items = base_query.count()
        
        # 4. Apply Pagination
        wholesalers = base_query.order_by(Wholesaler.created_at.desc()).limit(limit).offset(offset).all()
        
        wholesalers_list = []
        
        # 5. Process Data
        for wholesaler in wholesalers:
            try:
                product_count = Product.query.filter_by(
                    wholesaler_id=wholesaler.wholesaler_id,
                    status='ACTIVE'
                ).count()
                
                business_name = wholesaler.business_name or 'Unknown'
                logo = business_name[0].upper() if business_name else 'W'
                
                address_city = 'N/A'
                address_state = 'N/A'
                
                if wholesaler.addresses and len(wholesaler.addresses) > 0:
                    first_address = wholesaler.addresses[0]
                    address_city = first_address.city or 'N/A'
                    address_state = first_address.state or 'N/A'
                
                wholesalers_list.append({
                    'id': wholesaler.wholesaler_id,
                    'name': business_name,
                    'logo': logo,
                    'description': wholesaler.full_name or 'N/A',
                    'product_count': product_count,
                    'profile_image': wholesaler.profile_image,
                    'city': address_city,
                    'state': address_state,
                })
                
            except Exception as e:
                 continue
            
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0

        return jsonify({
            'success': True,
            'data': wholesalers_list,
            'totalItems': total_items,
            'totalPages': total_pages,
            'currentPage': page
        }), 200
        
    except Exception as e:
        print(f"ERROR in get_all_wholesalers_paged: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Failed to fetch wholesalers',
            'message': str(e)
        }), 500
    
# Get wholesaler details by ID
@wholesaler_bp.route('/<int:wholesaler_id>', methods=['GET', 'OPTIONS'])
@cross_origin(supports_credentials=True)
def get_wholesaler(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        # print(f"Fetching wholesaler with ID: {wholesaler_id}")
        
        wholesaler = Wholesaler.query.filter_by(
            wholesaler_id=wholesaler_id, 
            status='ACTIVE'
        ).first()
        
        if not wholesaler:
            return jsonify({
                'error': 'Wholesaler not found'
            }), 404
            
        # Count active products
        product_count = Product.query.filter_by(
            wholesaler_id=wholesaler_id,
            status='ACTIVE'
        ).count()
        
        wholesaler_data = {
            'id': wholesaler.wholesaler_id,
            'name': wholesaler.business_name,
            'logo': (wholesaler.business_name or 'Unknown')[0].upper(),
            'description': f"{product_count} products available",
            'product_count': product_count,
            'email': wholesaler.email,
            'phone': wholesaler.phone,
            'address_line1': getattr(wholesaler, 'address_line1', ''),
            'address_line2': getattr(wholesaler, 'address_line2', ''),
            'city': getattr(wholesaler, 'city', ''),
            'state': getattr(wholesaler, 'state', ''),
            'pincode': getattr(wholesaler, 'pincode', ''),
            'gst_number': wholesaler.gst_number,
            'created_at': wholesaler.created_at.isoformat() if wholesaler.created_at else None
        }
            
        return jsonify({
            'wholesaler': wholesaler_data,
            'success': True
        }), 200
        
    except Exception as e:
        print(f"ERROR in get_wholesaler: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'error': 'Failed to fetch wholesaler',
            'message': str(e)
        }), 500


# ---------------------------------------------------------------------
# ✅ NEW ROUTE: Get Single Product Details (Secure Wholesaler View)
# Endpoint: /api/wholesaler/products/<product_id>
# ---------------------------------------------------------------------
@wholesaler_bp.route('/products/<int:product_id>', methods=['GET', 'OPTIONS'])
@cross_origin(supports_credentials=True)
@jwt_required()
def get_wholesaler_single_product(product_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        # 1. Security & Auth Checks
        current_wholesaler_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        if current_user_role != 'wholesaler':
            return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403
            
        # 2. Fetch Product
        product = Product.query.filter_by(product_id=product_id).first()
        
        if not product:
            return jsonify({
                'success': False,
                'error': 'Product not found'
            }), 404
            
        # 3. Ownership Check (Crucial)
        # Ensure the logged-in wholesaler actually owns this product
        if product.wholesaler_id != current_wholesaler_id:
            return jsonify({
                "success": False,
                "message": "Access denied. This product belongs to another wholesaler."
            }), 403
            
        # 4. Image Logic (Get primary or fallback)
        primary_image = None
        for image in product.images:
            if image.is_primary:
                primary_image = image.image_url
                break
        if not primary_image and product.images:
            primary_image = product.images[0].image_url
            
        # 5. Prepare Response Data
        product_data = {
            'id': product.product_id,
            'name': product.name,
            'description': product.description,
            # Ensure numeric values are returned as floats
            'base_price': float(product.base_price) if product.base_price is not None else 0.0, 
            'sale_price': float(product.sale_price) if product.sale_price is not None else 0.0,
            'price': float(product.sale_price or product.base_price or 0), # Convenience field for display
            'gst_percent': float(product.gst_percent or 0),
            'stock_qty': product.stock_qty,
            'unit': product.unit,
            'category': product.category.name if product.category else '',
            'category_id': product.category_id, # Useful for edit forms
            'image': primary_image or 'https://via.placeholder.com/150',
            'status': product.status,
            'wholesaler_id': product.wholesaler_id,
            'created_at': product.created_at.isoformat() if product.created_at else None,
            'expiry_date': product.expiry_date.isoformat() if product.expiry_date else None,
            'sku': f"SKU{product.product_id:06d}"
        }
            
        return jsonify({
            'product': product_data,
            'success': True
        }), 200
        
    except Exception as e:
        print(f"❌ Error fetching single product for wholesaler: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': 'Failed to fetch product details',
            'message': str(e)
        }), 500
 
@wholesaler_bp.route('/orders', methods=['GET', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def get_wholesaler_orders():
    if request.method == 'OPTIONS':
        return '', 200
     
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')
    wholesaler_id = request.args.get('wholesaler_id', type=int) # From query params
    
    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

    # Check the ID from the URL against the secure ID
    if not wholesaler_id or current_wholesaler_id != wholesaler_id:
        return jsonify({"success": False, "message": "Access denied. Invalid or missing Wholesaler ID."}), 403
    
    
    wholesaler_id = request.args.get('wholesaler_id', type=int)

    if not wholesaler_id:
        return jsonify({"success": False, "message": "Wholesaler ID is missing."}), 400

    try:
        # Query orders for the wholesaler, EAGER-LOADING (joinedload) necessary relationships
        orders_query = db.session.query(Order).options(
            joinedload(Order.retailer), 
            joinedload(Order.items)
        ).filter(
            Order.wholesaler_id == wholesaler_id
        ).order_by(Order.created_at.desc())

        # Get query parameters for filtering and searching
        search_term = request.args.get('search', '').lower()
        status_filter = request.args.get('status', 'all').upper()

        status_db_map = {
            'CONFIRMED': 'CONFIRMED',
            'PENDING': 'PENDING',
            'SHIPPED': 'SHIPPED',
           'PICK_UP_READY' :'Pick_up_ready',
            'OUT_FOR_DELIVERY' : 'OUT_FOR_DELIVERY',
            'DELIVERED': 'DELIVERED',
            'CANCELLED': 'CANCELLED',
        }
        
        if status_filter != 'ALL':
             db_status = status_db_map.get(status_filter)
             if db_status:
                orders_query = orders_query.filter(Order.order_status == db_status)

        if search_term:
            orders_query = orders_query.join(Order.retailer).filter(
                (func.lower(Retailer.shop_name).like(f'%{search_term}%')) |
                (func.cast(Order.order_id, db.String).like(f'%{search_term}%')) 
)

        orders = orders_query.all()
        
        serialized_orders = [serialize_order_for_wholesaler(order) for order in orders]
        
        return jsonify({
            "success": True,
            "orders": serialized_orders
        }), 200

    except Exception as e:
        print(f"Error fetching wholesaler orders: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": "Internal server error", "details": str(e)}), 500
    

# -----------------------------
# 6. ORDER STATUS UPDATE API
# -----------------------------
@wholesaler_bp.route('/orders/<int:order_id>/status', methods=['PUT', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True) 
def update_order_status(order_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

    data = request.get_json()
    fe_status = data.get('status') 

    if not fe_status:
        return jsonify({"success": False, "message": "New status is missing."}), 400

    # Map Frontend status to Database Enum status
    fe_to_db_status_map = {
        'CONFIRMED': 'CONFIRMED', 
        'SHIPPED': 'SHIPPED',
        'DELIVERED': 'DELIVERED',
        'CANCELLED': 'CANCELLED',
        'OUT_FOR_DELIVERY': 'OUT_FOR_DELIVERY',
        'PENDING' : 'PENDING',
        'PICK_UP_READY' : 'PICK_UP_READY',
    }
    
    db_status = fe_to_db_status_map.get(fe_status.upper())

    if not db_status:
        return jsonify({"success": False, "message": f"Invalid status: {fe_status}"}), 400

    try:
        order = Order.query.filter_by(order_id=order_id).first()
        
        if not order:
            return jsonify({"success": False, "message": "Order not found."}), 404
        
        if order.wholesaler_id != current_wholesaler_id:
            return jsonify({"success": False, "message": "Access denied. This order does not belong to your account."}), 403
        
        order.order_status = db_status
        order.updated_at = get_indian_time() # Assuming you have this field and function

        if db_status == 'CANCELLED':
            print(f"Order {order_id} cancelled. Restocking items (if implemented)...")
           

        db.session.commit()
        
        print(f"Order {order_id} status updated to {db_status}")
        return jsonify({
            "success": True, 
            "message": f"Order status updated to {fe_status}"
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"Error updating order status: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": "Internal server error", "details": str(e)}), 500
    

# NEW ROUTE: Get Order Details
@wholesaler_bp.route('/orders/<int:order_id>', methods=['GET', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def get_order_details(order_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')
    
    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

    try:
        order = db.session.query(Order).options(
            joinedload(Order.items).joinedload(OrderItem.product).joinedload(Product.images),
            joinedload(Order.delivery_address),
            joinedload(Order.retailer),
            joinedload(Order.wholesaler)
        ).filter(Order.order_id == order_id).first()

        if not order:
            return jsonify({"success": False, "message": "Order not found."}), 404
        
        if order.wholesaler_id != current_wholesaler_id:
            return jsonify({"success": False, "message": "Access denied. This order does not belong to your account."}), 403
        
        serialized_details = serialize_order_details(order)
        
        return jsonify(serialized_details), 200

    except Exception as e:
        print(f"Error fetching order details: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": "Internal server error", "details": str(e)}), 500
    
# ----------------------------------------
# 9. WHOLESALER PROFILE MANAGEMENT API (NEW)
# ----------------------------------------
@wholesaler_bp.route('/<int:wholesaler_id>/profile', methods=['GET', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def get_wholesaler_profile(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

    if current_wholesaler_id != wholesaler_id:
        return jsonify({"success": False, "message": "Access denied. Cannot view another user's profile."}), 403
        
    try:
        wholesaler = Wholesaler.query.options(
            joinedload(Wholesaler.addresses),
            joinedload(Wholesaler.documents)
        ).filter_by(wholesaler_id=wholesaler_id).first()
        
        if not wholesaler:
            return jsonify({
                'success': False,
                'message': 'Wholesaler not found'
            }), 404
            
        return jsonify({
            'success': True,
            'profile': wholesaler_profile_schema(wholesaler)
        }), 200
        
    except Exception as e:
        return jsonify({'success': False, 'message': 'Failed to fetch profile data'}), 500


@wholesaler_bp.route('/<int:wholesaler_id>/profile', methods=['PUT', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def update_wholesaler_profile(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

    if current_wholesaler_id != wholesaler_id:
        return jsonify({"success": False, "message": "Access denied. Cannot manage another user's profile."}), 403
        
    data = request.get_json()
    wholesaler = Wholesaler.query.filter_by(wholesaler_id=wholesaler_id).first()
    if not wholesaler:
        return jsonify({"success": False, "message": "Wholesaler not found."}), 404

    primary_address = next((addr for addr in wholesaler.addresses if addr.is_default), 
                           wholesaler.addresses[0] if wholesaler.addresses else None)
    
    try:
        # Update Wholesaler Model Fields
        wholesaler.full_name = data.get('full_name', wholesaler.full_name)
        wholesaler.business_name = data.get('business_name', wholesaler.business_name)
        wholesaler.email = data.get('email', wholesaler.email)
        wholesaler.phone = data.get('phone', wholesaler.phone)
        wholesaler.gst_number = data.get('gst_number', wholesaler.gst_number)
        wholesaler.business_type = data.get('business_type', wholesaler.business_type)
        wholesaler.pan_number = data.get('pan_number', wholesaler.pan_number)
        
        # Update Address Model Fields
        address_data = data.get('address', {})
        if primary_address:
            primary_address.full_name = data.get('full_name', primary_address.full_name) 
            primary_address.phone = data.get('phone', primary_address.phone) 
            primary_address.address_line1 = address_data.get('address_line1', primary_address.address_line1)
            primary_address.address_line2 = address_data.get('address_line2', primary_address.address_line2)
            primary_address.city = address_data.get('city', primary_address.city)
            primary_address.state = address_data.get('state', primary_address.state)
            primary_address.pincode = address_data.get('pincode', primary_address.pincode)
        elif address_data:
             new_address = Address(user_type='WHOLESALER', user_id=wholesaler_id, is_default=True, **address_data)
             db.session.add(new_address)

        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Profile updated successfully',
            'updated_profile': wholesaler_profile_schema(wholesaler) 
        }), 200

    except Exception as e:
        db.session.rollback()
        # Error handling code omitted for brevity
        return jsonify({'success': False, 'message': 'Failed to update profile data'}), 500


# ----------------------------------------
# 10. WHOLESALER DOCUMENT UPLOAD API (NEW)
# ----------------------------------------
@wholesaler_bp.route('/<int:wholesaler_id>/document', methods=['POST', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def upload_wholesaler_document(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

    if current_wholesaler_id != wholesaler_id:
        return jsonify({"success": False, "message": "Access denied. Cannot manage another user's documents."}), 403

    if 'document_file' not in request.files or 'document_type' not in request.form:
        return jsonify({"success": False, "message": "File or document type missing"}), 400

    document_file = request.files['document_file']
    doc_type = request.form.get('document_type')
    
    # Validation logic omitted for brevity, ensure doc_type is valid (e.g., 'BUSINESS_LICENSE')

    try:
        filename = secure_filename(f'{wholesaler_id}_{doc_type}_{document_file.filename}')
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        document_file.save(filepath)
        
        # Check and update/create document record
        existing_doc = WholesalerDocument.query.filter_by(wholesaler_id=wholesaler_id, document_type=doc_type).first()

        if existing_doc:
            existing_doc.document_name = filename
            existing_doc.document_url = f'/wholesaler_docs/{filename}'
            existing_doc.verified_by_admin_id = None # Requires re-verification
            db.session.commit()
            new_doc = existing_doc
        else:
            new_doc = WholesalerDocument(wholesaler_id=wholesaler_id, document_type=doc_type, document_name=filename, document_url=f'/wholesaler_docs/{filename}', verified_by_admin_id=None)
            db.session.add(new_doc)
            db.session.commit()

        return jsonify({
            "success": True, 
            "message": "Document processed successfully. Awaiting verification.",
            "document": serialize_document(new_doc)
        }), 200

    except Exception as e:
        db.session.rollback()
        # Error handling code omitted for brevity
        return jsonify({"success": False, "message": "Failed to upload document"}), 500
    

# backend/routes/wholesaler_routes.py (Add this route)

# ----------------------------------------
# 11. WHOLESALER STATUS UPDATE API (NEW)
# ----------------------------------------

@wholesaler_bp.route('/<int:wholesaler_id>/status', methods=['PUT', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def update_wholesaler_status(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

    if current_wholesaler_id != wholesaler_id:
        return jsonify({"success": False, "message": "Access denied. Cannot change another user's status."}), 403

    data = request.get_json()
    new_status = data.get('status')
    
    if new_status not in ['ACTIVE', 'INACTIVE']:
        return jsonify({"success": False, "message": "Invalid status value. Must be ACTIVE or INACTIVE."}), 400

    try:
        wholesaler = Wholesaler.query.filter_by(wholesaler_id=wholesaler_id).first()
        
        if not wholesaler:
            return jsonify({"success": False, "message": "Wholesaler not found."}), 404

        wholesaler.status = new_status
        wholesaler.status_updated_at = get_indian_time()
        
        db.session.commit()
        
        return jsonify({
            "success": True, 
            "message": f"Wholesaler status updated to {new_status}",
            "new_status": new_status,
            "status_updated_at": wholesaler.status_updated_at.isoformat()
        }), 200

    except Exception as e:
        db.session.rollback()
        # Error handling omitted for brevity
        return jsonify({"success": False, "message": "Internal server error"}), 500
    

@wholesaler_bp.route('/<int:wholesaler_id>/profile-image', methods=['POST', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def upload_profile_image(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

    if current_wholesaler_id != wholesaler_id:
        return jsonify({"success": False, "message": "Access denied. Cannot manage another user's images."}), 403

    if 'profile_image' not in request.files:
        return jsonify({"success": False, "message": "No profile image file part in the request"}), 400

    image_file = request.files['profile_image']
    
    if image_file.filename == '':
        return jsonify({"success": False, "message": "No selected file"}), 400

    wholesaler = Wholesaler.query.filter_by(wholesaler_id=wholesaler_id).first()
    if not wholesaler:
        return jsonify({"success": False, "message": "Wholesaler not found."}), 404

    try:
        # Create a unique filename (e.g., ID_profile.jpg)
        file_extension = os.path.splitext(image_file.filename)[1]
        filename = secure_filename(f'{wholesaler_id}_profile{file_extension}')
        filepath = os.path.join(UPLOAD_FOLDER, filename)

        # Save the file to the upload directory
        image_file.save(filepath)
        
        # Update the wholesaler database record
        wholesaler.profile_image = filename # Save the filename/path relative to the UPLOAD_FOLDER
        db.session.commit()

        return jsonify({
            "success": True, 
            "message": "Profile image updated successfully",
            "image_url": f'/wholesaler_docs/{filename}' # Return the accessible URL path
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"ERROR uploading profile image: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False, 
            "message": "Failed to upload image",
            "details": str(e)
        }), 500
    

# ----------------------------------------
# 12. WHOLESALER PROFILE IMAGE REMOVAL API (NEW)
# ----------------------------------------

@wholesaler_bp.route('/<int:wholesaler_id>/profile-image', methods=['DELETE', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def delete_profile_image(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

    if current_wholesaler_id != wholesaler_id:
        return jsonify({"success": False, "message": "Access denied. Cannot manage another user's images."}), 403

    wholesaler = Wholesaler.query.filter_by(wholesaler_id=wholesaler_id).first()
    if not wholesaler:
        return jsonify({"success": False, "message": "Wholesaler not found."}), 404

    try:
        # Optionally, delete the old file from the file system first (omitted for safety, but recommended)
        
        # 1. Update the wholesaler database record by setting the column to NULL
        wholesaler.profile_image = None
        db.session.commit()

        return jsonify({
            "success": True, 
            "message": "Profile image removed successfully.",
            "image_url": None # No image URL returned
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"ERROR deleting profile image: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False, 
            "message": "Failed to remove image reference",
            "details": str(e)
        }), 500
    
# wholesaler_routes.py (Add this new route at the end or in the relevant section)

# ----------------------------------------
# 13. WHOLESALER PASSWORD UPDATE API (NEW)
# ----------------------------------------

@wholesaler_bp.route('/<int:wholesaler_id>/update-password', methods=['PUT', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def update_wholesaler_password(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

    if current_wholesaler_id != wholesaler_id:
        return jsonify({"success": False, "message": "Access denied. Cannot change another user's password."}), 403

    data = request.get_json()
    current_password = data.get('current_password')
    new_password = data.get('new_password')
    
    if not all([current_password, new_password]):
        return jsonify({"success": False, "message": "Missing current password or new password."}), 400

    try:
        wholesaler = Wholesaler.query.filter_by(wholesaler_id=wholesaler_id).first()
        
        if not wholesaler:
            return jsonify({"success": False, "message": "Wholesaler not found."}), 404

        # 1. Check current password
        if not wholesaler.check_password(current_password):
            return jsonify({"success": False, "message": "Incorrect current password."}), 401

        # 2. Update to new password
        wholesaler.set_password(new_password)
        wholesaler.updated_at = get_indian_time() # Update 'updated_at' column
        
        db.session.commit()
        
        return jsonify({
            "success": True, 
            "message": "Password updated successfully."
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"ERROR updating wholesaler password: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": "Internal server error"}), 500
    

# -----------------------------
# 7. WHOLESALER PAGINATED ORDER API (NEW)
# -----------------------------
@wholesaler_bp.route('/orders/<int:wholesaler_id>/paged', methods=['GET', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def get_wholesaler_orders_paged(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # Security Check: Role and Ownership
    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required.", "data": []}), 403
    if current_wholesaler_id != wholesaler_id:
        return jsonify({"success": False, "message": "Access denied. Cannot view another user's orders.", "data": []}), 403
        
    try:
        # 1. PARSE QUERY PARAMETERS
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        search_term = request.args.get('search', '').strip().lower()
        status_filter = request.args.get('status', 'all').upper() # PENDING, CONFIRMED, etc., or ALL
        
        # Sort Params
        sort_by = request.args.get('sortBy', 'id') # e.g., 'id', 'customer', 'total'
        sort_direction = request.args.get('sortDirection', 'descending')
        
        offset = (page - 1) * limit
        
        # 2. BUILD BASE QUERY with JOIN
        base_query = db.session.query(Order).options(
             joinedload(Order.retailer), 
             joinedload(Order.items)
        ).filter(Order.wholesaler_id == wholesaler_id)
        
        # 3. APPLY FILTERING
        
        # 3a. Status Filter
        status_db_map = {
             'CONFIRMED': 'CONFIRMED', 'PENDING': 'PENDING', 'SHIPPED': 'SHIPPED', 
             'OUT_FOR_DELIVERY': 'OUT_FOR_DELIVERY', 'DELIVERED': 'DELIVERED', 
             'CANCELLED': 'CANCELLED', 'PICK_UP_READY' :'PICK_UP_READY'
        }

        if status_filter != 'ALL':
             db_status = status_db_map.get(status_filter)
             if db_status:
                 base_query = base_query.filter(Order.order_status == db_status)

        # 3b. Search Term Filter (by Order ID or Retailer Shop Name)
        if search_term:
             # Need to join Retailer table for name search
             base_query = base_query.join(Retailer, Order.retailer_id == Retailer.retailer_id).filter(
                (func.lower(Retailer.shop_name).like(f'%{search_term}%')) |
                (func.cast(Order.order_id, db.String).like(f'%{search_term}%')) 
             )
        
        # 4. GET TOTAL COUNT
        total_items = db.session.query(func.count()).select_from(base_query.subquery()).scalar() or 0

        # 5. APPLY SORTING
        sort_column = None
        if sort_by == 'customer':
            sort_column = Retailer.shop_name
            # Ensure Retailer is joined if sorting by name
            base_query = base_query.outerjoin(Retailer, Order.retailer_id == Retailer.retailer_id) 
        elif sort_by == 'total':
            sort_column = Order.total_amount
        # 'id' and 'date' typically map to Order.order_id and Order.created_at
        elif sort_by == 'id' or sort_by == 'date': 
            sort_column = Order.order_id

        if sort_column:
            direction_func = desc if sort_direction == 'descending' else asc
            base_query = base_query.order_by(direction_func(sort_column))
        else:
            # Default sort (newest first)
            base_query = base_query.order_by(Order.created_at.desc())
            
        # 6. APPLY LIMIT AND OFFSET
        orders = base_query.limit(limit).offset(offset).all()
        
        # 7. FORMAT RESULTS
        orders_list = [serialize_order_for_wholesaler(order) for order in orders]
        
        # 8. RETURN FINAL PAGINATED RESPONSE
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0
        
        return jsonify({
            "success": True,
            "data": orders_list, # Renamed 'orders' to 'data' for pagination standard
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page,
            "message": "Orders fetched successfully"
        }), 200
        
    except Exception as e:
        print(f"❌ Error fetching paginated wholesaler orders: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "message": "Internal server error while fetching orders",
            "error": str(e),
            "success": False
        }), 500
    
# ----------------------------------------
# 14. WHOLESALER DASHBOARD SUMMARY API (NEW)
# ----------------------------------------
@wholesaler_bp.route('/<int:wholesaler_id>/dashboard-summary', methods=['GET', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def get_wholesaler_dashboard_summary(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # Security Check: Role and Ownership
    if current_user_role != 'wholesaler':
        return jsonify({"success": False, "message": "Access denied. Wholesaler role required.", "summary": None}), 403
    if current_wholesaler_id != wholesaler_id:
        return jsonify({"success": False, "message": "Access denied. Cannot view another user's dashboard.", "summary": None}), 403
    
    try:
        all_orders = db.session.query(Order).options(
            joinedload(Order.retailer),
            joinedload(Order.items)
            ).filter(Order.wholesaler_id == wholesaler_id).order_by(Order.created_at.desc()).all()
        
        total_orders = len(all_orders)
        
        total_revenue = sum(float(order.total_amount) for order in all_orders 
                            if order.order_status in ['DELIVERED', 'CONFIRMED', 'SHIPPED', 'OUT_FOR_DELIVERY']
)
         
        active_products = Product.query.filter_by(wholesaler_id=wholesaler_id,status='ACTIVE').count()
        
        active_retailers_count = db.session.query(func.count(Order.retailer_id.distinct())).filter(Order.wholesaler_id == wholesaler_id).scalar() or 0
        
        recent_orders_db = all_orders[:5]
        recent_orders_serialized = [serialize_order_for_wholesaler(order) for order in recent_orders_db]
        
        summary_data = {
            "total_revenue": round(total_revenue, 2),
            "total_orders": total_orders,
            "active_products": active_products,
            "active_retailers": active_retailers_count,
            "recent_orders": recent_orders_serialized
            }
        
        return jsonify({
            "success": True,
            "summary": summary_data
            }), 200
    
    except Exception as e:
        print(f"❌ Error fetching wholesaler dashboard summary: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": "Internal server error", "details": str(e)}), 500
    

# ... (existing imports and helper functions) ...

# ---------------------------------------------------------------------
# ✅ NEW ROUTE: Update Product Stock and Expiry (Dedicated Endpoint)
# Endpoint: /api/wholesaler/products/<product_id>/stock-expiry
# ---------------------------------------------------------------------
@wholesaler_bp.route('/products/<int:product_id>/stock-expiry', methods=['PUT', 'OPTIONS'])
@cross_origin(supports_credentials=True)
@jwt_required()
def update_product_stock_expiry(product_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        current_wholesaler_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        if current_user_role != 'wholesaler':
            return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403
            
        data = request.get_json()
        stock_qty = data.get('stock_qty')
        expiry_date_str = data.get('expiry_date') # Can be a date string or null/empty string
        
        # 1. Input Validation
        if stock_qty is None:
            return jsonify({"success": False, "message": "Missing 'stock_qty' in request body."}), 400
        
        try:
            stock_qty = int(stock_qty)
            if stock_qty < 0:
                raise ValueError
        except ValueError:
            return jsonify({"success": False, "message": "Invalid stock quantity. Must be a non-negative integer."}), 400
        
        # Parse expiry date
        expiry_date = None
        if expiry_date_str:
            try:
                # Expects 'YYYY-MM-DD' format from frontend
                expiry_date = datetime.strptime(expiry_date_str, '%Y-%m-%d').date()
            except ValueError:
                return jsonify({"success": False, "message": "Invalid expiry date format. Use YYYY-MM-DD."}), 400
        
        # 2. Fetch Product & Ownership Check
        product = Product.query.filter_by(product_id=product_id).first()
        
        if not product:
            return jsonify({
                'success': False,
                'error': 'Product not found'
            }), 404
            
        if product.wholesaler_id != current_wholesaler_id:
            return jsonify({
                "success": False,
                "message": "Access denied. This product belongs to another wholesaler."
            }), 403
            
        # 3. Update Fields
        product.stock_qty = stock_qty
        
        # IMPORTANT: Setting expiry_date to None allows clearing the date in the DB
        product.expiry_date = expiry_date
        product.updated_at = get_indian_time()
        
        db.session.commit()
            
        return jsonify({
            'success': True,
            'message': f'Stock and expiry date for {product.name} updated successfully.',
            'product_id': product.product_id
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"❌ Error updating product stock/expiry: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': 'Failed to update product stock and expiry',
            'message': str(e)
        }), 500

# ... (existing routes follow) ...
# @wholesaler_bp.route('/orders', methods=['GET', 'OPTIONS'])
# ...