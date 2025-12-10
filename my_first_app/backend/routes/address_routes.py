# routes/address_routes.py
from flask import Blueprint, request, jsonify
from models import db, Retailer, Address, get_indian_time, Order
from sqlalchemy.exc import IntegrityError
from sqlalchemy import exc 
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt # <-- ADD get_jwt

address_bp = Blueprint('address', __name__)

# --- ADDRESS SERIALIZER (FINAL CONFIRMED FIX) ---
def serialize_address(address: Address):
    """
    Serializes an Address object for API response, using the confirmed primary key 'address_id'.
    """
    
    address_pk = address.address_id 
    
    print(f"DEBUG: Confirmed Address PK found: {address_pk}")

    return {
        'address_id': address_pk, 
        
        'full_name': address.full_name, 
        'phone': address.phone,
        'shop_name': address.shop_name,
        'address_line1': address.address_line1,
        'address_line2': address.address_line2,
        'city': address.city,
        'state': address.state,
        'pincode': address.pincode,
        'is_default': address.is_default,
    }


# URL: /api/retailer/address/<retailer_id>
@address_bp.route('/retailer/address/<int:retailer_id>', methods=['GET'])
@jwt_required()
def get_retailer_addresses(retailer_id):
    """Fetches all addresses for a specific retailer."""

    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # 1. Role Check
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required."}), 403

    # 2. Ownership Check (comparing JWT ID against URL ID)
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot manage another user's addresses."}), 403
    
    print(f"--- DEBUG: RETAILER ADDRESS ROUTE HIT for ID: {retailer_id} ---") 

    # 1. Check if retailer exists (Optional, but good practice)
    retailer = Retailer.query.get(retailer_id)
    if not retailer:
        return jsonify({"message": "Retailer not found.", "addresses": []}), 404 

    # 2. Filter addresses by user_id and user_type
    addresses = Address.query.filter_by(
        user_id=retailer_id, 
        user_type='RETAILER'
    ).order_by(Address.is_default.desc(), Address.created_at.asc()).all()
    
    # 3. Handle no addresses found (return 200 with empty list or 404 depending on preference)
    if not addresses:
        return jsonify({"message": "No saved addresses found.", "addresses": []}), 200

    return jsonify({
        "message": "Addresses fetched successfully",
        "addresses": [serialize_address(addr) for addr in addresses]
    }), 200


# ---------------------------------------------------------
# ✅ NEW ROUTE: Get Paginated Retailer Addresses
# Endpoint: /api/retailer/address/<retailer_id>/paged
# ---------------------------------------------------------
@address_bp.route('/retailer/address/<int:retailer_id>/paged', methods=['GET', 'OPTIONS'])
@jwt_required()
def get_retailer_addresses_paged(retailer_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # 1. Role Check
    if current_user_role != 'retailer':
        return jsonify({"success": False, "message": "Access denied. Retailer role required."}), 403

    # 2. Ownership Check
    if current_retailer_id != retailer_id:
        return jsonify({"success": False, "message": "Access denied. Cannot view another user's addresses."}), 403

    try:
        # 3. Parse Query Params
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 5, type=int)
        offset = (page - 1) * limit

        # 4. Build Query
        query = Address.query.filter_by(
            user_id=retailer_id, 
            user_type='RETAILER'
        )

        # 5. Get Total Count
        total_items = query.count()

        # 6. Fetch Paged Data
        # Sort by: Default address first, then newest created
        addresses = query.order_by(
            Address.is_default.desc(), 
            Address.created_at.desc()
        ).limit(limit).offset(offset).all()

        # 7. Serialize Data
        address_list = [serialize_address(addr) for addr in addresses]
        
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0

        return jsonify({
            "success": True,
            "data": address_list,
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page,
            "message": "Addresses fetched successfully"
        }), 200

    except Exception as e:
        print(f"❌ Error fetching paginated addresses: {str(e)}")
        return jsonify({
            "success": False, 
            "message": "Internal server error", 
            "error": str(e)
        }), 500
    

    
# --- 2. ADD RETAILER ADDRESS (POST) ---
# URL: /api/retailer/address/<retailer_id>
@address_bp.route('/retailer/address/<int:retailer_id>', methods=['POST'])
@jwt_required()
def add_retailer_address(retailer_id):
    """Adds a new address for a retailer. Automatically handles setting it as default if it's the first address."""

    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # 1. Role Check
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required."}), 403

    # 2. Ownership Check (comparing JWT ID against URL ID)
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot manage another user's addresses."}), 403
    
    data = request.get_json()
    
    if not Retailer.query.get(retailer_id):
        return jsonify({"message": "Retailer not found."}), 404
    
    # Check if this is the first address (if no other addresses exist, this one becomes default)
    is_first_address = Address.query.filter_by(user_id=retailer_id, user_type='RETAILER').count() == 0
    
    # Explicit check for required fields
    required_fields = ['full_name', 'phone', 'address_line1', 'city', 'state', 'pincode']
    if not all(data.get(field) for field in required_fields):
        return jsonify({"message": "Missing required address fields."}), 400

    try:
        is_default = data.get('is_default', False) or is_first_address
        
        if is_default:
            # Clear any existing default address for this retailer
            Address.query.filter_by(user_id=retailer_id, user_type='RETAILER', is_default=True).update(
                {Address.is_default: False}, synchronize_session=False
            )
            # Commit the update before adding the new one to avoid race conditions/errors
            db.session.commit()

        new_address = Address(
            user_type='RETAILER',
            user_id=retailer_id,
            shop_name=data.get('shop_name'),
            full_name=data.get('full_name'),
            phone=data.get('phone'),
            address_line1=data.get('address_line1'),
            address_line2=data.get('address_line2'),
            city=data.get('city'),
            state=data.get('state'),
            pincode=data.get('pincode'),
            is_default=is_default,
            # Assign other optional fields like latitude/longitude if your model supports them
            latitude=data.get('latitude'),
            longitude=data.get('longitude')
        )
        db.session.add(new_address)
        db.session.commit()
        
        return jsonify({
            "message": "Address added successfully",
            "address": serialize_address(new_address)
        }), 201

    except IntegrityError as e:
        db.session.rollback()
        return jsonify({"message": f"Database constraint violation: {str(e)}"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"An error occurred: {str(e)}"}), 500


# --- 3. UPDATE RETAILER ADDRESS (PUT) ---
# URL: /api/retailer/address/<retailer_id>/<address_id>
@address_bp.route('/retailer/address/<int:retailer_id>/<int:address_id>', methods=['PUT'])
@jwt_required()
def update_retailer_address(retailer_id, address_id):
    """Updates an existing address for a retailer."""
    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # 1. Role Check
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required."}), 403

    # 2. Ownership Check (comparing JWT ID against URL ID)
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot manage another user's addresses."}), 403
    
    data = request.get_json()
    
    if not Retailer.query.get(retailer_id):
        return jsonify({"message": "Retailer not found."}), 404

    address = Address.query.filter_by(
        address_id=address_id,
        user_id=retailer_id,
        user_type='RETAILER'
    ).first()

    if not address:
        return jsonify({"message": "Address not found or does not belong to this retailer."}), 404

    try:
        is_default_in_data = data.get('is_default', address.is_default)
        
        # If the request attempts to make this the default AND it wasn't already the default
        if is_default_in_data and not address.is_default:
            Address.query.filter_by(
                user_id=retailer_id, 
                user_type='RETAILER', 
                is_default=True
            ).update({Address.is_default: False}, synchronize_session=False)

        address.shop_name = data.get('shop_name', address.shop_name)
        address.full_name = data.get('full_name', address.full_name)
        address.phone = data.get('phone', address.phone)
        address.address_line1 = data.get('address_line1', address.address_line1)
        address.address_line2 = data.get('address_line2', address.address_line2)
        address.city = data.get('city', address.city)
        address.state = data.get('state', address.state)
        address.pincode = data.get('pincode', address.pincode)
        address.is_default = is_default_in_data
        address.updated_at = get_indian_time()

        db.session.commit()
        
        return jsonify({
            "message": "Address updated successfully",
            "address": serialize_address(address)
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"An error occurred: {str(e)}"}), 500


# --- 4. SET DEFAULT ADDRESS (PUT - dedicated endpoint) ---
# URL: /api/retailer/address/<retailer_id>/<address_id>/default
@address_bp.route('/retailer/address/<int:retailer_id>/<int:address_id>/default', methods=['PUT'])
@jwt_required()
def set_default_address(retailer_id, address_id):
    """Sets a specific address as the default for the retailer."""

    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # 1. Role Check
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required."}), 403

    # 2. Ownership Check (comparing JWT ID against URL ID)
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot manage another user's addresses."}), 403
    
    
    if not Retailer.query.get(retailer_id):
        return jsonify({"message": "Retailer not found."}), 404

    address_to_set = Address.query.filter_by(
        address_id=address_id,
        user_id=retailer_id,
        user_type='RETAILER'
    ).first()

    if not address_to_set:
        return jsonify({"message": "Address not found or does not belong to this retailer."}), 404
        
    if address_to_set.is_default:
        return jsonify({"message": "Address is already the default address."}), 200


    try:
        # Clear existing default in a single query (more efficient than fetching all)
        Address.query.filter_by(
            user_id=retailer_id, 
            user_type='RETAILER', 
            is_default=True
        ).update({Address.is_default: False}, synchronize_session=False)

        # Set the new default
        address_to_set.is_default = True
        address_to_set.updated_at = get_indian_time()

        db.session.commit()
        
        return jsonify({
            "message": "Default address set successfully",
            "address": serialize_address(address_to_set)
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"message": f"An error occurred: {str(e)}"}), 500


# --- 5. DELETE RETAILER ADDRESS ---
# URL: /api/retailer/address/<retailer_id>/<address_id>
@address_bp.route('/retailer/address/<int:retailer_id>/<int:address_id>', methods=['DELETE'])
@jwt_required()
def delete_retailer_address(retailer_id, address_id):
    """Deletes a specific address for a retailer, including checks for default status and linked orders."""

    current_retailer_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # 1. Role Check
    if current_user_role != 'retailer':
        return jsonify({"message": "Access denied. Retailer role required."}), 403

    # 2. Ownership Check (comparing JWT ID against URL ID)
    if current_retailer_id != retailer_id:
        return jsonify({"message": "Access denied. Cannot manage another user's addresses."}), 403
    
    
    if not Retailer.query.get(retailer_id):
        return jsonify({"message": "Retailer not found."}), 404

    address = Address.query.filter_by(
        address_id=address_id,
        user_id=retailer_id,
        user_type='RETAILER'
    ).first()

    if not address:
        return jsonify({"message": "Address not found or does not belong to this retailer."}), 404
    
    # 1. LINKED ORDER CHECK
    try:
        # Assuming 'Order' model has a foreign key 'delivery_address_id'
        order_count = Order.query.filter_by(delivery_address_id=address_id).count()
        if order_count > 0:
            return jsonify({
                "message": f"Cannot delete address. It is linked to {order_count} existing order(s).",
                "error_code": "LINKED_ORDER_VIOLATION" 
            }), 400 
    except exc.SQLAlchemyError as e:
        # Handle cases where the Order model or table might not be correctly linked/present
        print(f"Warning: Failed to check for linked orders: {e}")
        pass

    try:
        was_default = address.is_default
        
        # Delete the address
        db.session.delete(address)
        db.session.commit()

        # 2. DEFAULT ADDRESS REASSIGNMENT
        if was_default:
            # Find the oldest remaining address to set as the new default
            remaining_addresses = Address.query.filter_by(
                user_id=retailer_id, 
                user_type='RETAILER'
            ).order_by(Address.created_at.asc()).first() # Get the oldest one
            
            if remaining_addresses:
                remaining_addresses.is_default = True
                db.session.commit()
                
        return jsonify({"message": "Address deleted successfully"}), 200

    except Exception as e:
        db.session.rollback()
        print(f"Final Server Error during address deletion: {e}") 
        return jsonify({"message": f"Database operation failed: {str(e)}"}), 500