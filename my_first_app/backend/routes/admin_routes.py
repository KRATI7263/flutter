from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request
from models import db, SuperAdmin , Wholesaler,Retailer, Address, get_indian_time, WholesalerDocument, RetailerDocument, Product, ProductImage, Category, Order, OrderItem, DriverInterest, DeliveryDocuments, DeliveryPartner
from sqlalchemy import or_, func, literal_column, asc, desc 
from sqlalchemy.orm import joinedload
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from decimal import Decimal

admin_bp = Blueprint('admin', __name__) 
 
# --- Utility Functions ---

def get_wholesaler_status_text(status):
    """Utility function, currently just returns the status string."""
#     status_map = {
#         'PENDING': 'Pending Approval',
#         'ACTIVE': 'Active',
#         'REJECTED': 'Rejected',
#           'SUSPENDED': 'Suspended',
#             'INACTIVE': 'Inactive'
#  }
    return status

def map_user_to_record(user, user_type):
    """Utility function to map Wholesaler or Retailer objects to the expected UserRecord format."""
    
    # 1. Determine ID and Name fields based on user type
    if user_type == 'Wholesaler':
        user_id = user.wholesaler_id
        name = user.business_name
        contact_person = user.full_name
        prefix = 'W-'
    else: # Retailer
        user_id = user.retailer_id
        name = user.shop_name
        contact_person = user.full_name
        prefix = 'R-'
        
    # 2. Return standardized UserRecord format
    return {
        'id': f"{prefix}{user_id}",
        'name': name,
        'type': user_type,
        'contactPerson': contact_person,
        'emailId': user.email,
        'phoneNumber': user.phone or 'N/A', 
        'status': user.status, 
        
        'registrationDate': user.created_at.strftime('%Y-%m-%d %H:%M:%S'), 
    }

def get_date_range_for_preset(preset: str) -> (datetime | None):
    """Calculates the start of the time range for a given createdPreset."""
    try:
        now = get_indian_time()
        today = datetime.combine(now.date(), datetime.min.time())
    except Exception:
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        now = datetime.now()
        
    if preset == 'Today':
        return today
    elif preset == 'This week':
        start_of_week = today - timedelta(days=today.weekday())
        return start_of_week
    elif preset == 'This month':
        return today.replace(day=1)
    elif preset == 'This quarter':
        current_month = now.month
        current_year = now.year
        
        if current_month in [1, 2, 3]: start_month = 1
        elif current_month in [4, 5, 6]: start_month = 4
        elif current_month in [7, 8, 9]: start_month = 7
        else: start_month = 10
        
        # Start of the current quarter
        return today.replace(year=current_year, month=start_month, day=1)
    
    return None # For 'All' or unknown presets


# Helper function to serialize an Order object for the Admin All Orders View
def serialize_order_for_admin(order):
    """Serializes an Order object for the Admin All Orders list."""
    
    # Map DB status enum to the simplified FE status strings
    status_map = {
        'PENDING': 'PENDING',
        'CONFIRMED': 'CONFIRMED',
        'SHIPPED': 'SHIPPED',
        'PICK_UP_READY':'PICK_UP_READY',
        'OUT_FOR_DELIVERY': 'OUT_FOR_DELIVERY',
        'DELIVERED': 'DELIVERED',
        'CANCELLED': 'CANCELLED',
    }
    
    wholesaler_name = order.wholesaler.business_name if order.wholesaler and hasattr(order.wholesaler, 'business_name') else 'Wholesaler N/A'
    retailer_name = order.retailer.shop_name if order.retailer and hasattr(order.retailer, 'shop_name') else 'Retailer N/A'

    # Calculate the number of items
    item_count = sum(item.quantity for item in order.items) if order.items else 0
    total_amount = round(float(order.total_amount) if order.total_amount is not None else 0.00, 2)

    return {
        'id': str(order.order_id), 
        'wholesalerBusinessName': wholesaler_name,
        'retailerShopName': retailer_name,
        'orderDate': order.created_at.isoformat() if order.created_at else None, 
        'itemsCount': item_count,
        'totalAmount': total_amount,
        'status': status_map.get(order.order_status, 'PENDING'), 
    }

  
# Helper function to serialize an Order object for the Admin Dashboard (simplified)
def serialize_order_for_dashboard(order):
    """Serializes an Order object for the Admin Dashboard Recent Orders list."""
    status_map = {
        'PENDING': 'Pending',
        'CONFIRMED': 'Confirmed',
        'SHIPPED': 'Shipped',
         'PICK_UP_READY':'PICK_UP_READY',
        'OUT_FOR_DELIVERY': 'Out_for_delivery',
        'DELIVERED': 'Delivered',
        'CANCELLED': 'Cancelled',
    }
    retailer_name = order.retailer.shop_name if order.retailer else 'N/A'
    
    return {
        'id': f"ORD-{order.order_id}",  # Format the ID for display
        'customer': retailer_name,
        'status': status_map.get(order.order_status, 'Pending'),
        'price': float(order.total_amount) if order.total_amount is not None else 0.00,
    }

# Helper function to serialize recent users - MODIFIED to include created_at
def serialize_recent_user(user, user_type):
    if user_type == 'Retailer':
        name = user.shop_name
        email = user.email
    elif user_type == 'Wholesaler':
        name = user.business_name
        email = user.email
    else:
        return None

    return {
        'name': name,
        'email': email,
        'role': user_type,
        'created_at': user.created_at # ADD created_at for sorting
    }

# -----------------------------------------------------------
# 🚨 MODIFIED UNIFIED USER ROUTE WITH SERVER-SIDE PAGINATION 🚨
# -----------------------------------------------------------

@admin_bp.route('/users/all', methods=['GET'])
@jwt_required() 
def get_all_users():
    """
    Fetches users with server-side filtering, sorting, and pagination.
    
    Expected Query Params: page, limit, search, type, status, createdPreset, sortBy, sortDirection
    """
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    try:
        # 1. PARSE QUERY PARAMETERS
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit',10, type=int)
        search_term = request.args.get('search', '').strip().lower()
        user_type_filter = request.args.get('type', 'All') 
        status_filter = request.args.get('status', 'All') 
        created_preset_filter = request.args.get('createdPreset', 'All')
        
        sort_by = request.args.get('sortBy', 'id')
        sort_direction = request.args.get('sortDirection', 'descending')
        
        offset = (page - 1) * limit
        
        # Calculate the start date for the filter
        min_created_at_date = get_date_range_for_preset(created_preset_filter) 
        
        # 2. SELECT MODELS BASED ON TYPE FILTER
        models_to_query = []
        if user_type_filter in ['All', 'Wholesaler']:
            models_to_query.append((Wholesaler, 'Wholesaler'))
        if user_type_filter in ['All', 'Retailer']:
            models_to_query.append((Retailer, 'Retailer'))
            
        if not models_to_query:
            return jsonify({
                "data": [],
                "totalItems": 0,
                "totalPages": 0,
                "currentPage": page
            }), 200

        all_users_combined = []
        total_items = 0

        for Model, type_str in models_to_query:
            
            # --- BASE QUERY AND FILTERING ---
            base_query = db.select(Model)
            
            # 2a. Apply Status Filter
            if status_filter != 'All':
                base_query = base_query.filter(Model.status == status_filter)

            # 2b. Apply Created At Filter
            if min_created_at_date:
                # Filter by created_at >= start_of_time_range
                base_query = base_query.filter(Model.created_at >= min_created_at_date)
            
            # 2c. Apply Search Term Filter
            if search_term:
                search_fields = [Model.email, Model.phone, Model.full_name]
                if Model is Wholesaler:
                    search_fields.append(Model.business_name)
                    # Include the prefixed ID in search
                    search_fields.append(func.concat(literal_column("'W-'"), Model.wholesaler_id.cast(db.String)))
                else: # Retailer
                    search_fields.append(Model.shop_name)
                    # Include the prefixed ID in search
                    search_fields.append(func.concat(literal_column("'R-'"), Model.retailer_id.cast(db.String)))
                    
                # Build OR clauses for search
                search_conditions = [func.lower(field).like(f'%{search_term}%') for field in search_fields]
                base_query = base_query.filter(or_(*search_conditions))
            
            # 3. GET TOTAL COUNT (Crucial for pagination metadata)
            count_stmt = db.select(func.count()).select_from(base_query.subquery())
            model_count = db.session.scalar(count_stmt) or 0
            total_items += model_count

            # 4. APPLY SORTING, LIMIT, AND OFFSET
            
            sort_column = None
            if sort_by == 'name':
                sort_column = Model.business_name if Model is Wholesaler else Model.shop_name
            # elif sort_by == 'status':
            #     sort_column = Model.status
            elif sort_by == 'id':
                # Use the unique ID column for 'id' sort
                sort_column = Model.wholesaler_id if Model is Wholesaler else Model.retailer_id
            elif sort_by == 'contactPerson':
                sort_column = Model.full_name
            elif sort_by == 'emailId':
                sort_column = Model.email
            
            # Apply sorting direction
            if sort_column:
                # Default to ASC if direction is not specified or recognized
                direction = desc if sort_direction == 'descending' else asc
                base_query = base_query.order_by(direction(sort_column))
                
            # 5. EXECUTE PAGINATED QUERY
            
            # Apply limit and offset for slicing
            base_query = base_query.limit(limit).offset(offset)
            
            users_on_page = db.session.execute(base_query).scalars().all()
            
            # Map the results to the standard format
            all_users_combined.extend([map_user_to_record(u, type_str) for u in users_on_page])
            

        # 6. RETURN FINAL RESPONSE
        
        # Calculate total pages based on the combined count
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0
        
        return jsonify({
            "data": all_users_combined,
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page
        }), 200

    except Exception as e:
        print(f"Error fetching all users with pagination: {e}")
        return jsonify({"message": "Server error while fetching all users with pagination", "error": str(e)}), 500


# -----------------------------------------------------------
# 🚨 PAGINATED PENDING WHOLESALERS ROUTE 🚨
# -----------------------------------------------------------
@admin_bp.route('/pending-wholesalers', methods=['GET'])
@jwt_required() 
def get_pending_wholesalers():
    """Fetches paginated pending wholesalers for admin review."""
    
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    try:
        # 1. Parse Pagination Params
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int) # Default 10
        offset = (page - 1) * limit
        
        # 2. Build Base Query
        base_query = db.select(Wholesaler).filter_by(status='PENDING')
        
        # 3. Get Total Count (For pagination UI)
        count_stmt = db.select(func.count()).select_from(base_query.subquery())
        total_items = db.session.scalar(count_stmt) or 0

        # 4. Apply Pagination & Sorting
        # Sort by oldest created first (FIFO queue style for approvals)
        paginated_query = base_query.order_by(Wholesaler.created_at.asc()).limit(limit).offset(offset)
        
        # 5. Execute Query
        pending_wholesalers = db.session.execute(paginated_query).scalars().all()

        wholesalers_list = []
        for w in pending_wholesalers:
            # Fetch latest address for this wholesaler
            latest_address = db.session.execute(
                db.select(Address)
                .filter_by(user_type='WHOLESALER', user_id=w.wholesaler_id)
                .order_by(Address.created_at.desc())
            ).scalars().first()
            
            address_line = "N/A"
            if latest_address:
                address_line = f"{latest_address.address_line1 or ''}, {latest_address.city or ''}, {latest_address.state or ''}".strip(', ')
                if not address_line:
                    address_line = "Address available but incomplete"
                
            wholesalers_list.append({
                'id': w.wholesaler_id,
                'businessName': w.business_name,
                'contactPerson': w.full_name, 
                'email': w.email,
                'phone': w.phone,
                'status': w.status, 
                'registrationDate': w.created_at.strftime('%Y-%m-%d %H:%M:%S'), 
                'addressSummary': address_line
            })

        # 6. Calculate Metadata
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0

        # 7. Return Paginated Response
        return jsonify({
            'data': wholesalers_list,
            'totalItems': total_items,
            'totalPages': total_pages,
            'currentPage': page,
            'success': True
        }), 200

    except Exception as e:
        print(f"Error fetching pending wholesalers: {e}")
        return jsonify({
            "message": "Server error while fetching pending wholesalers", 
            "error": str(e)
        }), 500
    
    
@admin_bp.route('/wholesaler/<int:wholesaler_id>/status', methods=['PUT'])
@jwt_required() # IMPORTANT: Add SuperAdmin authentication here
def update_wholesaler_status(wholesaler_id):
    """Updates the status (ACTIVE/REJECTED/SUSPENDED) of a Wholesaler."""
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    data = request.get_json()
    new_status = data.get('status') 
    rejection_remark = data.get('remark') 

    if new_status not in ['ACTIVE', 'REJECTED', 'SUSPENDED', 'INACTIVE', 'TERMINATED']:
        return jsonify({"message": "Invalid status provided"}), 400

    wholesaler = db.session.get(Wholesaler, wholesaler_id)

    if not wholesaler:
        return jsonify({"message": "Wholesaler not found"}), 404
    
    wholesaler.status = new_status
    wholesaler.status_updated_at = get_indian_time()
    
    if new_status in ['REJECTED', 'SUSPENDED', 'TERMINATED']:
        wholesaler.rejection_remark = rejection_remark
    else:
        wholesaler.rejection_remark = None 

    try:
        db.session.commit()
        return jsonify({"message": f"Wholesaler {wholesaler_id} status updated to {new_status}"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Database error", "error": str(e)}), 500
    

# @admin_bp.route('/wholesaler/<int:wholesaler_id>', methods=['DELETE'])
# # @jwt_required()
# def delete_wholesaler(wholesaler_id):
#     """Permanently deletes a Wholesaler record."""
#     wholesaler = db.session.get(Wholesaler, wholesaler_id)

#     if not wholesaler:
#         return jsonify({"message": "Wholesaler not found"}), 404

#     try:
#         db.session.delete(wholesaler)
#         db.session.commit()
        
#         return jsonify({"message": f"Wholesaler ID {wholesaler_id} permanently deleted"}), 200
        
#     except Exception as e:
#         db.session.rollback()
#         print(f"Error during wholesaler deletion: {e}") 
#         return jsonify({"message": "Database error during deletion"}), 500
    
@admin_bp.route('/pending-retailers', methods=['GET'])
@jwt_required() 
def get_pending_retailers():
    """Fetches paginated pending retailers for admin review."""
    
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    try:
        # 1. Parse Pagination Params
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int) # Default 10 as requested
        offset = (page - 1) * limit
        
        # 2. Build Query
        base_query = db.select(Retailer).filter_by(status='PENDING')
        
        # 3. Get Total Count
        # Create a count query from the base query
        count_stmt = db.select(func.count()).select_from(base_query.subquery())
        total_items = db.session.scalar(count_stmt) or 0

        # 4. Apply Sorting and Pagination
        # Sort by oldest created first (FIFO for review queue)
        query = base_query.order_by(Retailer.created_at.asc()).limit(limit).offset(offset)
        
        # 5. Execute Query
        pending_retailers = db.session.execute(query).scalars().all()

        retailers_list = []
        for r in pending_retailers:
            # Fetch latest address (efficiently done per retailer, or could use joinedload if model supports it)
            latest_address = db.session.execute(
                db.select(Address)
                .filter_by(user_type='RETAILER', user_id=r.retailer_id)
                .order_by(Address.created_at.desc())
            ).scalars().first()
            
            address_line = "N/A"
            if latest_address:
                address_line = f"{latest_address.address_line1 or ''}, {latest_address.city or ''}, {latest_address.state or ''}".strip(', ')
                if not address_line:
                    address_line = "Address available but incomplete"
                    
            retailers_list.append({
                'id': r.retailer_id,
                'businessName': r.shop_name, 
                'contactPerson': r.full_name, 
                'email': r.email,
                'phone': r.phone,
                'status': r.status, 
                'registrationDate': r.created_at.strftime('%Y-%m-%d %H:%M:%S'), 
                'addressSummary': address_line
            })

        # 6. Calculate Total Pages
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0

        # 7. Return Paginated Response
        return jsonify({
            'data': retailers_list,
            'totalItems': total_items,
            'totalPages': total_pages,
            'currentPage': page,
            'success': True
        }), 200

    except Exception as e:
        print(f"Error fetching pending retailers: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Failed to fetch pending retailers',
            'message': str(e)
        }), 500

@admin_bp.route('/retailer/<int:retailer_id>/status', methods=['PUT'])
@jwt_required()
def update_retailer_status(retailer_id):
    """Updates the status (ACTIVE/REJECTED/SUSPENDED) of a Retailer."""
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    

    data = request.get_json()
    new_status = data.get('status') 
    rejection_remark = data.get('remark') 

    if new_status not in ['ACTIVE', 'REJECTED', 'SUSPENDED', 'INACTIVE', 'TERMINATED']:
        return jsonify({"message": "Invalid status provided"}), 400

    retailer = db.session.get(Retailer, retailer_id)

    if not retailer:
        return jsonify({"message": "Retailer not found"}), 404
    
    retailer.status = new_status
    retailer.status_updated_at = get_indian_time()
    
    if new_status in ['REJECTED', 'SUSPENDED', 'TERMINATED']:
        retailer.rejection_remark = rejection_remark
    else:
        retailer.rejection_remark = None

    try:
        db.session.commit()
        return jsonify({"message": f"Retailer {retailer_id} status updated to {new_status}"}), 200
    except Exception as e:
        db.session.rollback()
        print(f"Error during retailer status update: {e}")
        return jsonify({"message": "Database error", "error": str(e)}), 500

# @admin_bp.route('/retailer/<int:retailer_id>', methods=['DELETE'])
# # @jwt_required() 
# def delete_retailer(retailer_id):
#     """Permanently deletes a Retailer record."""
#     retailer = db.session.get(Retailer, retailer_id)

#     if not retailer:
#         return jsonify({"message": "Retailer not found"}), 404

#     try:
#         db.session.delete(retailer)
#         db.session.commit()
#         return jsonify({"message": f"Retailer ID {retailer_id} permanently deleted"}), 200
        
#     except Exception as e:
#         db.session.rollback()
#         print(f"Error during retailer deletion: {e}") 
#         return jsonify({"message": "Database error during deletion"}), 500

    
@admin_bp.route('/users/<string:user_id>', methods=['GET'])
@jwt_required() 
def get_user_by_id(user_id):
    """Fetches a single user (Wholesaler or Retailer) by their prefixed ID (e.g., W-1001)."""
    
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
        
    Model = None
    db_id = None
    user_type = None

    if user_id.startswith('W-'):
        Model = Wholesaler
        user_type = 'Wholesaler'
        try:
            db_id = int(user_id[2:]) 
        except ValueError:
            return jsonify({"message": "Invalid Wholesaler ID format"}), 400
        
    elif user_id.startswith('R-'):
        Model = Retailer
        user_type = 'Retailer'
        try:
            db_id = int(user_id[2:]) 
        except ValueError:
            return jsonify({"message": "Invalid Retailer ID format"}), 400
    
    if Model is None:
        return jsonify({"message": "Invalid user ID prefix. Must start with W- or R-"}), 400
    
    user = db.session.get(Model, db_id)
    
    if not user:
        return jsonify({"message": f"{user_type} with ID {user_id} not found"}), 404
    
    user_record = map_user_to_record(user, user_type)
    
    return jsonify(user_record), 200


@admin_bp.route('/users/status/<string:user_id>', methods=['PUT'])
@jwt_required()
def update_user_status(user_id):
    """Updates the status of a user (Wholesaler or Retailer) by their prefixed ID."""
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        # Unauthorized, Forbidden (403) access
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    data = request.get_json()
    new_status = data.get('status') 
    rejection_remark = data.get('remark') 

    if new_status not in ['ACTIVE', 'REJECTED', 'SUSPENDED', 'INACTIVE', 'TERMINATED' ]:
        return jsonify({"message": "Invalid status provided"}), 400

    Model = None
    db_id = None
    user_type = None

    if user_id.startswith('W-'):
        Model = Wholesaler
        user_type = 'Wholesaler'
        try:
            db_id = int(user_id[2:]) 
        except ValueError:
            return jsonify({"message": "Invalid Wholesaler ID format"}), 400
        
    elif user_id.startswith('R-'):
        Model = Retailer
        user_type = 'Retailer'
        try:
            db_id = int(user_id[2:]) 
        except ValueError:
            return jsonify({"message": "Invalid Retailer ID format"}), 400
    
    if Model is None:
        return jsonify({"message": "Invalid user ID prefix. Must start with W- or R-"}), 400

    user = db.session.get(Model, db_id)

    if not user:
        return jsonify({"message": f"{user_type} not found with ID {user_id}"}), 404
    
    # Update status fields
    user.status = new_status
    user.status_updated_at = get_indian_time()
    
    if new_status in ['REJECTED', 'SUSPENDED', 'TERMINATED']:
        user.rejection_remark = rejection_remark
    else:
        user.rejection_remark = None 

    try:
        db.session.commit()
        # Returns 200 with a success message, which the frontend API fetcher will handle
        return jsonify({"message": f"{user_type} {user_id} status updated to {new_status}"}), 200
    except Exception as e:
        db.session.rollback()
        print(f"Error during status update for {user_type}: {e}")
        return jsonify({"message": "Database error", "error": str(e)}), 500



@admin_bp.route('/users/<string:user_id>/details', methods=['GET'])
@jwt_required() 
def get_user_details_by_id(user_id):
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        # Unauthorized, Forbidden (403) access
        return jsonify({"message": "Access denied. Admin role required."}), 403
        
    Model = None
    db_id = None
    user_type_str = None
    user_type_db = None 
    DocumentModel = None
    if user_id.startswith('W-'):
        Model = Wholesaler
        user_type_str = 'Wholesaler'
        user_type_db = 'WHOLESALER'
        DocumentModel = WholesalerDocument

        try:
            db_id = int(user_id[2:]) 
        except ValueError:
            return jsonify({"message": "Invalid Wholesaler ID format"}), 400
    elif user_id.startswith('R-'):
        Model = Retailer
        user_type_str = 'Retailer'
        user_type_db = 'RETAILER'
        DocumentModel = RetailerDocument
        
        try:
            db_id = int(user_id[2:]) 
        except ValueError:
            return jsonify({"message": "Invalid Retailer ID format"}), 400
        
    if Model is None:
        return jsonify({"message": "Invalid user ID prefix. Must start with W- or R-"}), 400
        
    user = db.session.get(Model, db_id)
    
    if not user:
        return jsonify({"message": f"{user_type_str} with ID {user_id} not found"}), 404
    
    latest_address = db.session.execute( db.select(Address).filter_by(user_type=user_type_db, user_id=db_id).order_by(Address.created_at.desc())).scalars().first()
    full_address = "N/A"
    if latest_address:
        parts = [
            latest_address.address_line1,
            latest_address.address_line2,
            latest_address.city, 
            latest_address.state,
            latest_address.pincode]
 
    full_address = ", ".join([p for p in parts if p])
    
    if not full_address:
        full_address = "Address available but incomplete"
        
    documents_list = []
    if DocumentModel: 
        try:
            foreign_key_column = getattr(DocumentModel, f'{user_type_str.lower()}_id')
            
            if DocumentModel is WholesalerDocument:
                documents_query = (
                    db.select(DocumentModel, SuperAdmin.full_name.label('admin_name'))
                    .join(SuperAdmin, DocumentModel.verified_by_admin_id == SuperAdmin.admin_id, isouter=True) 
                    .filter(foreign_key_column == db_id)
                    .order_by(DocumentModel.document_id.asc())
                )
                raw_results = db.session.execute(documents_query).all()
            else:
                documents_query = (
                    db.select(DocumentModel, SuperAdmin.full_name.label('admin_name'))
                    .join(SuperAdmin, DocumentModel.verified_by_admin_id == SuperAdmin.admin_id, isouter=True)
                    .filter(foreign_key_column == db_id)
                    .order_by(DocumentModel.document_id.asc())
                    )
                
                raw_results = db.session.execute(documents_query).all() # ✅ CORRECT EXECUTION
            
            documents_list = []
            for doc, admin_name in raw_results:
                doc_record = {
                    'document_id': doc.document_id,
                    'document_type': doc.document_type,
                    'document_name': doc.document_name,
                    'document_url': doc.document_url,
                    'verified_by_admin_id': getattr(doc, 'verified_by_admin_id', None), 
                    'verified_by_admin_name': admin_name
                }
                documents_list.append(doc_record)
                
        except Exception as e:
            print(f"Warning: Failed to fetch {user_type_str} documents with admin info: {e}")
            documents_list = []

    profile_image_url = getattr(user, 'profile_image', None)

    pan_number = getattr(user, 'pan_number', 'N/A')
    
    # Wholesaler-specific fields (assuming these exist on Wholesaler model)
    business_type_wholesaler = getattr(user, 'business_type', 'N/A')
    
    # Retailer-specific fields (assuming these exist on Retailer model)
    business_type_retailer = getattr(user, 'business_type', 'N/A')
    category_preference = getattr(user, 'category_preference', 'N/A') # Assuming a field for this


    user_details = {
     'id': user_id,
       'name': user.business_name if Model is Wholesaler else user.shop_name,
         'type': user_type_str,
           'contactPerson': user.full_name,
           'emailId': user.email,
             'phoneNumber': user.phone or 'N/A', 
               'status': user.status, 
                 'gstin': getattr(user, 'gst_number', 'N/A'), 
                 'address': full_address,
                   'rejectionRemark': getattr(user, 'rejection_remark', None) or None,
                   'documents': documents_list ,
                   'profileImageUrl': profile_image_url,
                   'panNumber': pan_number,
        # Conditionally include businessType and categoryPreference
        'businessType': business_type_wholesaler if Model is Wholesaler else business_type_retailer,
        'categoryPreference': category_preference if Model is Retailer else 'N/A',
                   }
    
    return jsonify(user_details), 200


@admin_bp.route('/users/documents/<int:document_id>/verify', methods=['PUT'])
@jwt_required() 
def verify_document(document_id):
    current_admin_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403

    data = request.get_json()
    admin_id_in_body = data.get('admin_id') 
    
    if current_admin_id != admin_id_in_body:
        return jsonify({"message": "Security error: Admin ID mismatch. Please ensure the correct Admin ID is being sent."}), 403
    
    admin_id = current_admin_id

    doc_user_type = data.get('doc_user_type') 

    if doc_user_type == 'Wholesaler':
        doc = db.session.get(WholesalerDocument, document_id)
    elif doc_user_type == 'Retailer':
        doc = db.session.get(RetailerDocument, document_id)

    if not admin_id:
        return jsonify({"message": "Authenticated Admin ID is required for verification"}), 400

    admin_user = db.session.get(SuperAdmin, admin_id)
    if not admin_user:
        return jsonify({"message": f"SuperAdmin with ID {admin_id} not found in database."}), 404
    
    doc = None
    user_type = None

    # 🛑 FIX START: Use doc_user_type to find the correct document model immediately
    if doc_user_type == 'Wholesaler':
        doc = db.session.get(WholesalerDocument, document_id)
        user_type = 'Wholesaler'
    elif doc_user_type == 'Retailer':
        doc = db.session.get(RetailerDocument, document_id)
        user_type = 'Retailer'
    else:
         return jsonify({"message": "Invalid document user type provided."}), 400
    
    if not doc:
        # This will now correctly state if a RetailerDocument was not found in the Retailer table
        return jsonify({"message": f"{user_type} Document ID {document_id} not found"}), 404
    # 🛑 FIX END
    if getattr(doc, 'verified_by_admin_id', None) == admin_id:
        return jsonify({"message": f"{user_type} Document {document_id} is already verified by this admin."}), 200

    try:
        doc.verified_by_admin_id = admin_id
        
        db.session.commit()
        return jsonify({
            "message": f"{user_type} Document ID {document_id} ({doc.document_type}) verified successfully.", 
        "verified_by_admin_name": admin_user.full_name  # <-- This is the key field
        }), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"Error during document verification: {e}") 
        return jsonify({"message": "Database error during document verification", "error": str(e)}), 500
   

   
# --- 🚨 NEW PRODUCT ROUTE FOR ADMIN DASHBOARD 🚨 ---
@admin_bp.route('/products/all', methods=['GET', 'OPTIONS'])
@jwt_required() # Secure this route with admin JWT authentication
def get_all_products_admin():
    if request.method == 'OPTIONS':
        return '', 200
        
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    try:
        # 1. Parse Query Parameters
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        search_term = request.args.get('searchTerm', '').strip()
        category_filter = request.args.get('category', 'All', type=str)
        status_filter = request.args.get('status', 'All', type=str)
        stock_status_filter = request.args.get('stockStatus', 'All')
        sort_key = request.args.get('sortKey', 'id', type=str)
        sort_direction = request.args.get('sortDirection', 'descending', type=str)

        # 2. Build Base Query with Joins and eager loading (DEFINED ONCE, UNCONDITIONALLY)
        base_query = Product.query.join(Wholesaler).join(Category).options(
            joinedload(Product.wholesaler), 
            joinedload(Product.category),
            joinedload(Product.images)
        )
        
        # 3. Filtering Logic (Sequential application)
        
        # 3a. Apply Search Filter
        if search_term:
            search_pattern = f"%{search_term}%"
            base_query = base_query.filter(
                (Product.name.ilike(search_pattern)) |
                (Wholesaler.business_name.ilike(search_pattern)) |
                (Category.name.ilike(search_pattern))
            )

        # 3b. Status Filter
        if status_filter != 'All':
            base_query = base_query.filter(Product.status == status_filter.upper())
            
        # 3c. Category Filter
        if category_filter != 'All':
            base_query = base_query.filter(Category.name == category_filter)
            
        # 3d. ✅ STOCK STATUS FILTER (FIXED LOGIC)
        if stock_status_filter == 'Out of Stock':
            # Stock is 0
            base_query = base_query.filter(Product.stock_qty == 0)
        elif stock_status_filter == 'Low Stock':
            # Stock is > 0 and < 10 (Using 10 as the threshold)
            base_query = base_query.filter(Product.stock_qty > 0, Product.stock_qty < 10)
        elif stock_status_filter == 'In Stock':
            # Stock is >= 10
            base_query = base_query.filter(Product.stock_qty >= 10)
            
        # 4. Sorting Logic
        sort_column_map = {
            'id': Product.product_id,
            'name': Product.name,
            'wholesalerName': Wholesaler.business_name,
            'basePrice': Product.base_price,
            'stockQuantity': Product.stock_qty,
        }
        
        sort_column = sort_column_map.get(sort_key, Product.product_id)
        
        # NOTE: Using the defined base_query
        if sort_direction == 'descending':
            base_query = base_query.order_by(sort_column.desc())
        else:
            base_query = base_query.order_by(sort_column.asc())

        # 5. Pagination
        # NOTE: Using the defined base_query
        pagination = base_query.paginate(page=page, per_page=limit, error_out=False)
        
        # 6. Serialization (rest of the function remains the same as it correctly uses pagination.items)
        products_list = []
        for product in pagination.items:
            # Get primary image 
            primary_image = next((img.image_url for img in product.images if getattr(img, 'is_primary', False)), 
                                 product.images[0].image_url if product.images else None)
                                     
            products_list.append({
                'id': str(product.product_id), 
                'name': product.name,
                'wholesalerName': product.wholesaler.business_name if product.wholesaler else 'N/A',
                'category': product.category.name if product.category else 'Other',
                'basePrice': float(product.base_price) if product.base_price is not None else 0.0,
                'unit': product.unit,
                'salePrice': float(product.sale_price) if product.sale_price is not None else float(product.base_price or 0.0),
                'stockQuantity': product.stock_qty,
                'status': product.status,
                'expiry_date': product.expiry_date.isoformat() if product.expiry_date else None,
            })
            
        return jsonify({
            'data': products_list,
            'totalItems': pagination.total,
            'success': True
        }), 200
        
    except Exception as e:
        print("Admin Products Fetch Error:", str(e))
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Failed to fetch all products for admin',
            'message': str(e)
        }), 500
    

# -----------------------------------------------------------
# 🚨 GET SINGLE PRODUCT DETAILS FOR ADMIN 🚨
# -----------------------------------------------------------
@admin_bp.route('/products/<int:product_id>', methods=['GET', 'OPTIONS'])
@jwt_required()
def get_admin_product_details(product_id):
    """
    Fetches full details of a single product for the Admin View.
    """
    if request.method == 'OPTIONS':
        return '', 200
        
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
        
    try:
        # 1. Fetch Product with Eager Loading of Relations
        product = db.session.query(Product).options(
            joinedload(Product.wholesaler),
            joinedload(Product.category),
            joinedload(Product.images)
        ).filter(Product.product_id == product_id).first()
        
        if not product:
            return jsonify({"success": False, "message": "Product not found"}), 404

        # 2. Process Images
        images_list = []
        primary_image = None
        
        if product.images:
            for img in product.images:
                img_data = {
                    "id": img.image_id,
                    "url": img.image_url,
                    "is_primary": img.is_primary
                }
                images_list.append(img_data)
                if img.is_primary:
                    primary_image = img.image_url
            
            # Fallback if no primary set
            if not primary_image and len(images_list) > 0:
                primary_image = images_list[0]['url']

        # 3. Serialize Data
        product_details = {
            'id': product.product_id,
            'name': product.name,
            'description': product.description,
            'base_price': float(product.base_price) if product.base_price is not None else 0.0,
            'sale_price': float(product.sale_price) if product.sale_price is not None else 0.0,
            'gst_percent': float(product.gst_percent) if product.gst_percent is not None else 0.0,
            'stock_qty': product.stock_qty,
            'unit': product.unit,
            'status': product.status,
            'sku': f"SKU{product.product_id:06d}", # Example SKU generation
            'created_at': product.created_at.isoformat() if product.created_at else None,
            'expiry_date': product.expiry_date.isoformat() if product.expiry_date else None,
            
            # Relations
            'category': {
                'id': product.category.category_id if product.category else None,
                'name': product.category.name if product.category else 'Uncategorized'
            },
            'wholesaler': {
                'id': product.wholesaler.wholesaler_id if product.wholesaler else None,
                'name': product.wholesaler.business_name if product.wholesaler else 'Unknown',
                'contact': product.wholesaler.full_name if product.wholesaler else 'N/A'
            },
            
            # Images
            'primary_image': primary_image or 'https://via.placeholder.com/150',
            'images': images_list
        }
            
        return jsonify({
            'success': True,
            'data': product_details
        }), 200
        
    except Exception as e:
        print(f"❌ Error fetching product details for admin: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': 'Failed to fetch product details',
            'message': str(e)
        }), 500
    
    
# -----------------------------------------------------------
# 🚨 COMPLETE CATEGORY MANAGEMENT ROUTES 🚨
# -----------------------------------------------------------
@admin_bp.route('/categories/all', methods=['GET', 'OPTIONS'])
@jwt_required() # Secure this route with admin JWT authentication
def get_admin_all_categories():
    """
    Fetches categories with server-side filtering, searching, and pagination.
    Expected Query Params: page, limit, searchTerm, statusFilter
    """
    if request.method == 'OPTIONS':
        return '', 200
    
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
        
    try:
        # 1. PARSE QUERY PARAMETERS
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        search_term = request.args.get('searchTerm', '').strip()
        status_filter = request.args.get('statusFilter', 'All', type=str).upper()
        
        offset = (page - 1) * limit
        
        # 2. Build Base Query 
        # Select Category and an aggregated count of associated products
        query = db.session.query(
            Category, 
            func.count(Product.product_id).label('product_count')
        ).outerjoin(Product, Product.category_id == Category.category_id)
        
        # 3. Filtering Logic
        count_query = db.session.query(func.count(Category.category_id)).select_from(Category)

        # Apply Status Filter to both queries
        if status_filter in ['ACTIVE', 'INACTIVE']:
            query = query.filter(Category.status == status_filter)
            count_query = count_query.filter(Category.status == status_filter)

        # Apply Search Term Filter (on name and ID)
        if search_term:
            search_conditions = [Category.name.ilike(f"%{search_term}%")]
            try:
                search_id = int(search_term)
                search_conditions.append(Category.category_id == search_id)
            except ValueError:
                pass
            
            query = query.filter(or_(*search_conditions))
            count_query = count_query.filter(or_(*search_conditions))

        # 4. Group by Category fields
        query = query.group_by(Category.category_id)

        # 5. Get Total Count
        total_items = count_query.scalar() or 0

        # 6. Apply Sorting, Limit, and Offset
        query = query.order_by(Category.category_id.desc())
        query = query.limit(limit).offset(offset)
        
        # 7. Execute Query & Format Results
        results = query.all()
        categories_list = []
        for category, product_count in results:
            categories_list.append({
                'id': str(category.category_id),
                'name': category.name,
                'description': category.description,
                'status': category.status,
                'productCount': product_count, 
                'created_at': category.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
            
        # 8. Return Final Response
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0
        
        return jsonify({
            "data": categories_list,
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page,
            "success": True
        }), 200

    except Exception as e:
        print(f"Error fetching categories for admin: {e}")
        return jsonify({
            "message": "Server error while fetching categories", 
            "error": str(e)
        }), 500


@admin_bp.route('/categories', methods=['POST'])
@jwt_required() 
def create_category():
    """Handles creating a new category."""
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    try:
        
        data = request.get_json()
        name = data.get('name')
        description = data.get('description')
        status = data.get('status', 'ACTIVE').upper() 
        
        if not name or not name.strip():
            return jsonify({"message": "Category name is required"}), 400

        # Check for existing category name (case-insensitive)
        existing_category = db.session.scalar(db.select(Category).filter(func.lower(Category.name) == func.lower(name)))
        if existing_category:
            return jsonify({"message": f"Category name '{name}' already exists."}), 409
            
        # Create new Category object
        new_category = Category(
            name=name.strip(),
            description=description.strip() if description else None,
            status=status,
            created_at=get_indian_time(),
            #updated_at=get_indian_time()
        )
        
        db.session.add(new_category)
        db.session.commit()
        
        # Return the created record
        return jsonify({
            'id': str(new_category.category_id),
            'name': new_category.name,
            'description': new_category.description,
            'status': new_category.status,
            'productCount': 0, 
            'created_at': new_category.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            "message": "Category created successfully"
        }), 201

    except Exception as e:
        db.session.rollback()
        print(f"Error creating category: {e}")
        return jsonify({"message": "Server error while creating category", "error": str(e)}), 500


@admin_bp.route('/categories/<int:category_id>', methods=['PUT'])
@jwt_required() 
def update_category(category_id):
    """Handles updating an existing category by ID."""
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    try:
        data = request.get_json()
        name = data.get('name')
        description = data.get('description')
        status = data.get('status')
        
        category = db.session.get(Category, category_id)

        if not category:
            return jsonify({"message": f"Category ID {category_id} not found"}), 404

        # Check for existing category name conflict
        if name and name.strip() != category.name:
            existing_category = db.session.scalar(
                db.select(Category)
                .filter(func.lower(Category.name) == func.lower(name.strip()))
                .filter(Category.category_id != category_id)
            )
            if existing_category:
                return jsonify({"message": f"Category name '{name}' already used by another category."}), 409
        
        # Apply updates
        if name:
            category.name = name.strip()
        if description is not None:
            category.description = description.strip() if description else None
        if status:
            category.status = status.upper()

        category.updated_at = get_indian_time()
        
        db.session.commit()
        
        # Re-fetch with product count to return the full CategoryRecord
        category_with_count = db.session.query(
            Category, 
            func.count(Product.product_id).label('product_count')
        ).outerjoin(Product, Product.category_id == Category.category_id)\
        .filter(Category.category_id == category_id)\
        .group_by(Category.category_id)\
        .first()
        
        # Return the updated record
        return jsonify({
            'id': str(category.category_id),
            'name': category.name,
            'description': category.description,
            'status': category.status,
            'productCount': category_with_count[1] if category_with_count else 0,
            'created_at': category.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            "message": "Category updated successfully"
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"Error updating category {category_id}: {e}")
        return jsonify({"message": "Server error while updating category", "error": str(e)}), 500
 
# -----------------------------------------------------------
# 🚨 ADD NEW DELETE CATEGORY ROUTE 🚨
# -----------------------------------------------------------
@admin_bp.route('/categories/<int:category_id>', methods=['DELETE'])
@jwt_required() 
def delete_category(category_id):
    """Handles deleting a category by ID."""
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    try:
        category = db.session.get(Category, category_id)

        if not category:
            return jsonify({"message": f"Category ID {category_id} not found"}), 404

        # Optional: Prevent deletion if products are linked (recommended for data integrity)
        product_count = db.session.scalar(db.select(func.count(Product.product_id)).filter(Product.category_id == category_id))
        if product_count > 0:
            return jsonify({
                "message": f"Cannot delete category ID {category_id}. It is linked to {product_count} product(s). Please move or delete the products first.",
                "linked_products": product_count
            }), 409 # Conflict

        db.session.delete(category)
        db.session.commit()

        return jsonify({"message": f"Category ID {category_id} permanently deleted", "success": True}), 200

    except Exception as e:
        db.session.rollback()
        print(f"Error deleting category {category_id}: {e}")
        return jsonify({"message": "Server error while deleting category", "error": str(e)}), 500
    

# Helper function to serialize Order Details (Identical to wholesaler_routes version)
def serialize_order_details(order):
    """Serializes a detailed Order object for the Order Details page."""
    
    status_map = {
        'PENDING': 'PENDING', 'CONFIRMED': 'CONFIRMED', 'SHIPPED': 'SHIPPED', 
        'OUT_FOR_DELIVERY': 'OUT_FOR_DELIVERY', 'DELIVERED': 'DELIVERED', 
        'CANCELLED': 'CANCELLED', 'PICK_UP_READY':'PICK_UP_READY'
    }

    # Order.delivery_address is the Address object
    shipping_address = order.delivery_address 
    
    # Fetch Customer Information (full_name, email, phone) from the linked Retailer object
    retailer = order.retailer 
    customer_details = {
        'full_name': retailer.full_name if retailer and retailer.full_name else 'N/A',
        'email': retailer.email if retailer and retailer.email else 'N/A',
        'phone': retailer.phone if retailer and retailer.phone else 'N/A',
        'shop_name': retailer.shop_name if retailer and retailer.shop_name else 'N/A',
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
    
    shipping = 0.00 # Assuming shipping is always 0.00 in the current logic
    
    # Recalculate discount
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

# -----------------------------------------------------------
# 🚨 CORRECTED ADMIN ALL ORDERS ROUTE WITH RANGE FILTER 🚨
# -----------------------------------------------------------

@admin_bp.route('/orders/all', methods=['GET', 'OPTIONS'])
@jwt_required() # Secure this route with admin JWT authentication
def get_admin_all_orders():
    if request.method == 'OPTIONS':
        return '', 200
    
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
        
    try:
        # 1. Parse Query Parameters
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        search_term = request.args.get('searchTerm', '').strip().lower()
        status_filter = request.args.get('status', 'All', type=str).upper()
        date_preset = request.args.get('datePreset', 'All', type=str)
        
        # ✅ NEW: Parse Min/Max Total for Amount Range Filtering
        min_total_str = request.args.get('minTotal', '').strip()
        max_total_str = request.args.get('maxTotal', '').strip()
        
        sort_key = request.args.get('sortKey', 'id', type=str)
        sort_direction = request.args.get('sortDirection', 'descending', type=str)

        # 2. Build Base Query with Joins 
        query = db.session.query(Order)
        
        # Ensure joins are present for filtering/sorting on related columns (Wholesaler/Retailer names)
        query = query.outerjoin(Order.wholesaler).outerjoin(Order.retailer)

        # 3. Filtering Logic
        
        # 3a. Status Filter
        if status_filter != 'ALL':
            query = query.filter(Order.order_status == status_filter)
        
        # 3b. Date Filter
        min_created_at_date = get_date_range_for_preset(date_preset)
        if min_created_at_date:
            query = query.filter(Order.created_at >= min_created_at_date)
       
        # 3c. Amount Range Filter (CORRECTED LOGIC)
        if min_total_str:
            try:
                min_total = Decimal(min_total_str)
                # Apply filter only if min_total is a valid non-negative number
                if min_total >= 0: 
                    query = query.filter(Order.total_amount >= min_total)
            except Exception as e:
                print(f"Warning: Could not convert minTotal '{min_total_str}' to Decimal: {e}")
                pass 

        if max_total_str:
            try:
                max_total = Decimal(max_total_str)
                # Apply filter only if max_total is a valid non-negative number
                if max_total >= 0:
                    query = query.filter(Order.total_amount <= max_total)
            except Exception as e:
                print(f"Warning: Could not convert maxTotal '{max_total_str}' to Decimal: {e}")
                pass 
        
        if search_term:
            search_conditions = [
                # Search by Order ID (cast to string)
                func.cast(Order.order_id, db.String).like(f'%{search_term}%'),
                # Search by Wholesaler Business Name
                func.lower(Wholesaler.business_name).like(f'%{search_term}%'),
                # Search by Retailer Shop Name
                func.lower(Retailer.shop_name).like(f'%{search_term}%'),
            ]
            query = query.filter(or_(*search_conditions))


        # 4. Sorting Logic
        sort_column_map = {
            'id': Order.order_id,
            'wholesalerBusinessName': Wholesaler.business_name,
            'retailerShopName': Retailer.shop_name,
            'orderDate': Order.created_at,
            'totalAmount': Order.total_amount,
        }
        
        sort_column = sort_column_map.get(sort_key, Order.order_id)
        
        if sort_direction == 'descending':
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

        # 5. Pagination
        query_for_count = query.statement.with_only_columns(func.count()).order_by(None)
        total_items = db.session.execute(query_for_count).scalar() or 0
        
        # 6. Execute Paginated Query with Eager Loading
        query = query.options(
            joinedload(Order.wholesaler),  
            joinedload(Order.retailer),  
            joinedload(Order.items) 
        )
        
        # Apply limit and offset for the results on the current page
        offset = (page - 1) * limit
        orders = query.limit(limit).offset(offset).all()
            
        # 7. Format Results
        orders_list = [serialize_order_for_admin(order) for order in orders]
            
        # 8. Return Final Response
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0
        
        return jsonify({
            'data': orders_list,
            'totalItems': total_items,
            'totalPages': total_pages,
            'currentPage': page,
            'success': True
        }), 200
        
    except Exception as e:
        print("Admin All Orders Fetch Error:", str(e))
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Failed to fetch all orders for admin',
            'message': str(e)
        }), 500
    

    # -----------------------------
# 🚨 NEW ADMIN ORDER DETAILS API 🚨
# -----------------------------
@admin_bp.route('/orders/<int:order_id>', methods=['GET', 'OPTIONS'])
@jwt_required()
def get_admin_order_details(order_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_user_role = get_jwt().get('role')
    
    # 1. AUTHENTICATION CHECK
    if current_user_role != 'admin':
        return jsonify({"success": False, "message": "Access denied. Admin role required."}), 403

    try:
        # 2. EAGER LOADING QUERY
        # CRITICAL: Eager load all related objects needed for serialization (items, product, images, addresses, retailer, wholesaler)
        order = db.session.query(Order).options(
            joinedload(Order.items).joinedload(OrderItem.product).joinedload(Product.images),
            joinedload(Order.delivery_address),
            joinedload(Order.retailer), # Needed for customer_details
            joinedload(Order.wholesaler) # Needed for wholesaler_details
        ).filter(Order.order_id == order_id).first()

        # 3. EXISTENCE CHECK
        if not order:
            return jsonify({"success": False, "message": "Order not found."}), 404
        
        # 4. SERIALIZATION
        # Use the helper function defined above
        serialized_details = serialize_order_details(order)
        
        # 5. RETURN SUCCESS
        return jsonify(serialized_details), 200

    except Exception as e:
        print(f"Error fetching admin order details: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": "Internal server error", "details": str(e)}), 500
# -----------------------------
# 🚨 NEW ADMIN ORDER STATUS UPDATE API 🚨
# -----------------------------
@admin_bp.route('/orders/<int:order_id>/status', methods=['PUT', 'OPTIONS'])
@jwt_required() # Secure this route with Admin JWT authentication
def admin_update_order_status(order_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403

    data = request.get_json()
    fe_status = data.get('status') 

    if not fe_status:
        return jsonify({"success": False, "message": "New status is missing."}), 400

    # Map Frontend status to Database Enum status (Ensure 'Out_for_delivery' maps correctly)
    fe_to_db_status_map = {
        'CONFIRMED': 'CONFIRMED', 
        'SHIPPED': 'SHIPPED',
         'PICK_UP_READY':'PICK_UP_READY',
        'DELIVERED': 'DELIVERED',
        'CANCELLED': 'CANCELLED',
        'OUT_FOR_DELIVERY': 'OUT_FOR_DELIVERY',
        'PENDING': 'PENDING', # Allow Admin to revert to Pending
    }
    
    db_status = fe_to_db_status_map.get(fe_status.upper())

    if not db_status:
        return jsonify({"success": False, "message": f"Invalid status: {fe_status}"}), 400

    try:
        # Use existing Order model
        order = db.session.get(Order, order_id)
        
        if not order:
            return jsonify({"success": False, "message": "Order not found."}), 404

       
        order.order_status = db_status
        order.updated_at = get_indian_time() 

        db.session.commit()
        
        print(f"[ADMIN] Order {order_id} status updated to {db_status}")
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


# ✅ Update SuperAdmin Profile
@admin_bp.route("/settings/update", methods=["PUT"])
@jwt_required()
def update_admin_profile():

    current_admin_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"success": False, "message": "Access denied. Admin role required."}), 403
    
    try:
        data = request.get_json()
        admin_id_from_body = data.get("admin_id")

        if admin_id_from_body is None:
             return jsonify({"success": False, "message": "Missing admin_id in request body."}), 400
        
        admin_id = int(admin_id_from_body) 
        
        if current_admin_id != admin_id:
            return jsonify({"success": False, "message": "Access denied. Cannot update another admin's profile."}), 403
        
        full_name = data.get("full_name")
        email = data.get("email")
        phone = data.get("phone")
        password = data.get("password")

        # ✅ Fetch SuperAdmin by primary key
        admin = SuperAdmin.query.get(current_admin_id) 
        if not admin:
             return jsonify({"success": False, "message": "Admin not found"}), 404
        
        # ✅ Update fields only if provided
        if full_name:
            admin.full_name = full_name
        if email:
            admin.email = email
        if phone:
            admin.phone = phone
        if password:
            admin.set_password(password)  # 🔒 securely hash new password

        # ✅ Commit changes
        db.session.commit()

        # ✅ Return updated profile data
        return jsonify({
            "success": True,
            "message": "Profile updated successfully",
            "data": {
                "admin_id": admin.admin_id,
                "full_name": admin.full_name,
                "email": admin.email,
                "phone": admin.phone,
            }
        }), 200

    except Exception as e:
        print("❌ Error updating admin profile:", e)
        db.session.rollback()
        return jsonify({"success": False, "message": f"Server error: {e}"}), 500

# -----------------------------------------------------------
# 🚨 ADD NEW GET ADMIN PROFILE ROUTE 🚨
# -----------------------------------------------------------
@admin_bp.route("/settings/profile/<int:admin_id>", methods=["GET"])
@jwt_required()
def get_admin_profile(admin_id):
    """Fetches the current SuperAdmin's detailed profile."""
    current_admin_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"success": False, "message": "Access denied. Admin role required."}), 403
        
    # 🛑 OWNERSHIP CHECK
    if current_admin_id != admin_id:
        return jsonify({"success": False, "message": "Access denied. Cannot view another admin's profile."}), 403
    
    try:
        admin = SuperAdmin.query.get(admin_id)
        if not admin:
            return jsonify({"success": False, "message": "Admin not found"}), 404

        return jsonify({
            "success": True,
            "data": {
                "admin_id": admin.admin_id,
                "name": admin.full_name, # Map to 'name' for frontend state
                "email": admin.email,
                "phone": admin.phone,
                "status": admin.status, # ✅ NEW FIELD
                "created_at": admin.created_at.strftime('%Y-%m-%d %H:%M:%S') if admin.created_at else None, # ✅ NEW FIELD
                "updated_at": admin.updated_at.strftime('%Y-%m-%d %H:%M:%S') if admin.updated_at else None, # ✅ NEW FIELD
            }
        }), 200

    except Exception as e:
        print("❌ Error fetching admin profile:", e)
        return jsonify({"success": False, "message": f"Server error: {e}"}), 500


# ✅ Update SuperAdmin Password
@admin_bp.route("/settings/update-password", methods=["PUT"])
@jwt_required()
def update_admin_password():
    current_admin_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # 1. ROLE CHECK
    if current_user_role != 'admin':
        return jsonify({"success": False, "message": "Access denied. Admin role required."}), 403
    
    try:
        data = request.get_json()
        admin_id_from_body = data.get("admin_id")
        current_password = data.get("current_password")
        new_password = data.get("new_password")
        
        if admin_id_from_body is None:
             return jsonify({"success": False, "message": "Missing admin_id in request body."}), 400
        
        # Ensure the body ID is cast to the same type as the JWT ID (int)
        admin_id = int(admin_id_from_body)
        
        if not all([current_password, new_password]):
            return jsonify({"success": False, "message": "Missing current password or new password."}), 400

        # 3. OWNERSHIP CHECK (JWT ID vs. Body ID)
        if current_admin_id != admin_id:
            return jsonify({"success": False, "message": "Access denied. Cannot update another admin's password."}), 403

        # 4. FETCH USER using the secure ID from JWT
        admin = SuperAdmin.query.get(current_admin_id)
        if not admin:
            return jsonify({"success": False, "message": "Admin not found"}), 404

        # ✅ Check current password (SERVER-SIDE CHECK)
        # Assuming admin.check_password is a method on your model that hashes and compares
        if not admin.check_password(current_password):
            # 🚨 RETURN SPECIFIC MESSAGE FOR FRONTEND TO CATCH 🚨
            return jsonify({
                "success": False, 
                "message": "Incorrect current password"
            }), 400

        # ✅ Update password
        admin.set_password(new_password)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Password updated successfully"
        }), 200

    except Exception as e:
        print("❌ Error updating admin password:", e)
        db.session.rollback()
        return jsonify({"success": False, "message": f"Server error: {e}"}), 500


# -----------------------------------------------------------
# 🚨 NEW DRIVER INTEREST ROUTES (LEAD MANAGEMENT) 🚨
# -----------------------------------------------------------
@admin_bp.route('/driver-interests/all', methods=['GET'])
@jwt_required() # Secure this route with admin JWT authentication
def get_all_driver_interests():
    """
    Fetches driver interest leads with server-side filtering, sorting, and pagination.
    
    Expected Query Params: page, limit, searchTerm, status
    """
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    try:
        # 1. PARSE QUERY PARAMETERS
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        search_term = request.args.get('searchTerm', '').strip().lower()
        status_filter = request.args.get('status', 'All', type=str).upper() # NEW, CONTACTED, APPROVED, REJECTED, ALL
        
        sort_key = request.args.get('sortBy', 'id')
        sort_direction = request.args.get('sortDirection', 'descending')
        
        offset = (page - 1) * limit
        
        # 2. Build Base Query
        base_query = db.select(DriverInterest)
        
        # 2a. Apply Status Filter
        if status_filter != 'ALL':
            # Check if the status is valid for the Enum before applying
            if status_filter in ['NEW', 'CONTACTED', 'APPROVED', 'REJECTED']:
                base_query = base_query.filter(DriverInterest.status == status_filter)

        # 2b. Apply Search Term Filter
        if search_term:
            search_fields = [
                DriverInterest.full_name, 
                DriverInterest.email, 
                DriverInterest.phone,
                DriverInterest.license_number
            ]
            search_conditions = [func.lower(field).like(f'%{search_term}%') for field in search_fields]
            # Include search by ID (cast to string)
            try:
                search_id = int(search_term)
                search_conditions.append(DriverInterest.id == search_id)
            except ValueError:
                pass 

            base_query = base_query.filter(or_(*search_conditions))
            
        # 3. GET TOTAL COUNT
        count_stmt = db.select(func.count()).select_from(base_query.subquery())
        total_items = db.session.scalar(count_stmt) or 0

        # 4. Apply Sorting, Limit, and Offset
        sort_column_map = {
            'id': DriverInterest.id,
            'full_name': DriverInterest.full_name,
            'email': DriverInterest.email,
            'phone': DriverInterest.phone,
            'created_at': DriverInterest.created_at,
            'status': DriverInterest.status,
        }
        
        sort_column = sort_column_map.get(sort_key, DriverInterest.id)
        
        # Apply sorting direction
        direction = desc if sort_direction == 'descending' else asc
        base_query = base_query.order_by(direction(sort_column))
            
        # 5. EXECUTE PAGINATED QUERY
        final_query = base_query.limit(limit).offset(offset)
        
        interests = db.session.execute(final_query).scalars().all()
        
        # 6. Format Results
        interests_list = []
        for interest in interests:
            interests_list.append({
                'id': interest.id,
                'fullName': interest.full_name,
                'email': interest.email,
                'phone': interest.phone,
                'vehicleName': interest.vehicle_name,
                'vehicleNumber': interest.vehicle_number,
                'licenseNumber': interest.license_number,
                'status': interest.status,
                'createdAt': interest.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            })

        # 7. RETURN FINAL RESPONSE
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0
        
        return jsonify({
            "data": interests_list,
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page,
            "success": True
        }), 200

    except Exception as e:
        print(f"Error fetching driver interests: {e}")
        return jsonify({
            "message": "Server error while fetching driver interests", 
            "error": str(e)
        }), 500


@admin_bp.route('/driver-interests/<int:interest_id>', methods=['GET'])
@jwt_required()
def get_driver_interest_details(interest_id):
    """Fetches a single driver interest lead by ID."""
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    try:
        interest = db.session.get(DriverInterest, interest_id)
        
        if not interest:
            return jsonify({"message": f"Driver Interest ID {interest_id} not found"}), 404
        
        doc_url_path = interest.document_url
        if doc_url_path:
            
            doc_url_path = doc_url_path.replace('driver_docs/', '')
            
            # 2. Add the correct, explicit file serving prefix
            if not doc_url_path.startswith('driver_interest_docs/'):
                 doc_url_path = f"driver_interest_docs/{doc_url_path}"
                 
        details = {
            'id': interest.id,
            'fullName': interest.full_name,
            'email': interest.email,
            'phone': interest.phone,
            'vehicleName': interest.vehicle_name,
            'vehicleNumber': interest.vehicle_number,
            'licenseNumber': interest.license_number,
            'description': interest.description,
            'documentType': interest.document_type,
            'documentName': interest.document_name,
            'documentUrl': doc_url_path,'status': interest.status,
            'rejectionRemark': interest.rejection_remark,
            'createdAt': interest.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        }

        return jsonify({"success": True, "data": details}), 200

    except Exception as e:
        print(f"Error fetching driver interest details: {e}")
        return jsonify({"message": "Server error", "error": str(e)}), 500


@admin_bp.route('/driver-interests/<int:interest_id>/status', methods=['PUT'])
@jwt_required() 
def update_driver_interest_status(interest_id):
    """Updates the status of a driver interest lead."""
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    data = request.get_json()
    new_status = data.get('status') 
    remark = data.get('remark') 

    if new_status not in ['NEW', 'CONTACTED', 'APPROVED', 'REJECTED']:
        return jsonify({"message": "Invalid status provided"}), 400

    interest = db.session.get(DriverInterest, interest_id)

    if not interest:
        return jsonify({"message": "Driver Interest not found"}), 404
    
    interest.status = new_status
    interest.rejection_remark = remark
    interest.updated_at = get_indian_time() 

    try:
        db.session.commit()
        return jsonify({"success": True, "message": f"Driver Interest {interest_id} status updated to {new_status}"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"message": "Database error", "error": str(e)}), 500


@admin_bp.route('/driver-interests/<int:interest_id>', methods=['DELETE'])
@jwt_required()
def delete_driver_interest(interest_id):
    """Permanently deletes a driver interest lead."""
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    interest = db.session.get(DriverInterest, interest_id)

    if not interest:
        return jsonify({"message": "Driver Interest not found"}), 404

    try:
        db.session.delete(interest)
        db.session.commit()
        
        return jsonify({"success": True, "message": f"Driver Interest ID {interest_id} permanently deleted"}), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"Error during driver interest deletion: {e}") 
        return jsonify({"message": "Database error during deletion"}), 500
    

# 🚨 MODIFIED DELIVERY PARTNER ROUTES (LOGISTIC PARTNER MANAGEMENT) 🚨
# -----------------------------------------------------------

@admin_bp.route('/delivery-partners', methods=['GET'])
@jwt_required() # Secure this route with admin JWT authentication
def get_all_delivery_partners():
    """
    Fetches delivery partners with server-side filtering, sorting, and pagination.
    
    Expected Query Params: page, limit, searchTerm, status, sortBy, sortDirection
    """

    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403
    
    try:
        # 1. PARSE QUERY PARAMETERS
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int) # Defaulting to 10 for consistency
        search_term = request.args.get('searchTerm', '').strip().lower()
        # Status filter uses DB values: PENDING, ACTIVE, INACTIVE, REJECTED, ALL
        status_filter = request.args.get('status', 'All', type=str).upper() 
        
        # Use keys matching the database columns
        sort_key = request.args.get('sortBy', 'created_at') 
        sort_direction = request.args.get('sortDirection', 'descending')
        
        offset = (page - 1) * limit
        
        # 2. Build Base Query
        base_query = db.select(DeliveryPartner)
        
        # 2a. Apply Status Filter
        if status_filter != 'ALL':
            if status_filter in ['PENDING', 'ACTIVE', 'INACTIVE', 'REJECTED']:
                base_query = base_query.filter(DeliveryPartner.status == status_filter)

        # 2b. Apply Search Term Filter
        if search_term:
            search_fields = [
                DeliveryPartner.full_name, 
                DeliveryPartner.email, 
                DeliveryPartner.phone,
                DeliveryPartner.vehicle_number,
                DeliveryPartner.license_number
            ]
            search_conditions = [func.lower(field).like(f'%{search_term}%') for field in search_fields]
            # Include search by ID (cast to string)
            try:
                search_id = int(search_term)
                search_conditions.append(DeliveryPartner.driver_id == search_id)
            except ValueError:
                pass 

            base_query = base_query.filter(or_(*search_conditions))
            
        # 3. GET TOTAL COUNT
        count_stmt = db.select(func.count()).select_from(base_query.subquery())
        total_items = db.session.scalar(count_stmt) or 0

        # 4. Apply Sorting, Limit, and Offset
        sort_column_map = {
            'id': DeliveryPartner.driver_id,
            'full_name': DeliveryPartner.full_name,
            'email': DeliveryPartner.email,
            'phone': DeliveryPartner.phone,
            'vehicle_number': DeliveryPartner.vehicle_number,
            'status': DeliveryPartner.status,
            'created_at': DeliveryPartner.created_at,
        }
        
        # Default to driver_id if sort_key is invalid or not found in the map
        sort_column = sort_column_map.get(sort_key, DeliveryPartner.driver_id)
        
        # Apply sorting direction
        direction = desc if sort_direction == 'descending' else asc
        base_query = base_query.order_by(direction(sort_column))
            
        # 5. EXECUTE PAGINATED QUERY
        final_query = base_query.limit(limit).offset(offset)
        
        partners = db.session.execute(final_query).scalars().all()
        
        # 6. Format Results
        partners_list = []
        for partner in partners:
            partners_list.append({
                'id': partner.driver_id,
                'full_name': partner.full_name,
                'email': partner.email,
                'phone': partner.phone,
                'vehicle_number': partner.vehicle_number,
                'status': partner.status,
                'created_at': partner.created_at.strftime('%Y-%m-%d %H:%M:%S') if partner.created_at else 'N/A 00:00:00',
                # Add a dummy address/N/A, or remove if no logical address exists.
                # Keeping for frontend compatibility, but value is constant 'N/A' as there's no address table/field for drivers in models.py
                'address': 'N/A', 
            })

        # 7. RETURN FINAL RESPONSE
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0
        
        return jsonify({
            "data": partners_list,
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page,
            "success": True
        }), 200

    except Exception as e:
        print(f"Error fetching delivery partners: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "message": "Server error while fetching delivery partners", 
            "error": str(e)
        }), 500

# Update the delete route to use the correct model and ID
@admin_bp.route('/delivery-partners/<int:partner_id>', methods=['DELETE'])
@jwt_required()
def delete_delivery_partner(partner_id):
    """Permanently deletes a delivery partner record."""

    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403 
    
    partner = db.session.get(DeliveryPartner, partner_id)

    if not partner:
        return jsonify({"message": "Delivery Partner not found"}), 404

    try:
        db.session.delete(partner)
        db.session.commit()
        
        return jsonify({"success": True, "message": f"Delivery Partner ID {partner_id} permanently deleted"}), 200
        
    except Exception as e:
        db.session.rollback()
        print(f"Error during delivery partner deletion: {e}") 
        return jsonify({"message": "Database error during deletion"}), 500

        
# Helper function to serialize a DeliveryPartner for detail view (Copy from driver_routes.py)
def serialize_driver_detail(driver):
    """Full info including profile image & documents"""
    documents = []
    if hasattr(driver, "documents") and driver.documents:
        for doc in driver.documents:
            # 💡 Query the admin name for verification status
            admin_name = db.session.scalar(
                db.select(SuperAdmin.full_name)
                .filter(SuperAdmin.admin_id == doc.verified_by_admin_id)
            ) if doc.verified_by_admin_id else None

            doc_url_path = doc.document_url.replace('\\', '/') # Normalize backslashes (e.g., in uploads\driver_docs\)
            doc_url_path = doc_url_path.replace('uploads/', '') # Remove redundant 'uploads/' prefix
            
            documents.append({
                "document_id": doc.document_id, 
                "document_name": doc.document_name, 
                "document_url": doc_url_path, # Use the cleaned path (e.g., 'driver_docs/filename.jpg')
                "document_type": doc.document_type, 
                "verified_by_admin_id": doc.verified_by_admin_id,
                "verified_by_admin_name": admin_name,
            })
    
    profile_img_path = driver.profile_image
    if profile_img_path:
        profile_img_path = profile_img_path.replace('\\', '/') # Normalize backslashes
        profile_img_path = profile_img_path.replace('uploads/', '') # Strip redundant 'uploads/' prefix

    # Minimal info for lists (copied/modified from serialize_driver in driver_routes)
    minimal_info = {
        "id": driver.driver_id,
        "full_name": driver.full_name,
        "email": driver.email,
        "phone": driver.phone,
        "vehicle_number": driver.vehicle_number,
        "license_number": driver.license_number,
        "availability_status": driver.availability_status,
        "status": driver.status,
        "total_deliveries": driver.total_deliveries,
        "rating": getattr(driver, 'rating', None) or 'N/A', # Use getattr and 'N/A' fallback
        "rejection_remark": driver.rejection_remark, # ✅ ADDED
    }

    return {
        **minimal_info,
        "profile_image": profile_img_path,
        "documents": documents, # Changed key to match backend response structure
        "created_at": driver.created_at.isoformat() if driver.created_at else None,
        "status_updated_at": driver.status_updated_at.isoformat() if driver.status_updated_at else None
    }

# Now, find get_admin_partner_details and check for the document list return:
@admin_bp.route("/delivery-partners/<int:driver_id>", methods=["GET"])
@jwt_required() # Secure with Admin Auth
def get_admin_partner_details(driver_id):
    """Fetches a single logistic partner's details by ID."""
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403 
    

    try:
        # Eager load documents to avoid N+1 query problem
        partner = db.session.query(DeliveryPartner).options(
            joinedload(DeliveryPartner.documents)
        ).filter(DeliveryPartner.driver_id == driver_id).first()

        if not partner:
            return jsonify({"success": False, "message": "Partner not found"}), 404

        # Return serialized data, which now includes the remark and document info
        return jsonify({"success": True, "data": serialize_driver_detail(partner)}), 200

    except Exception as e:
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "message": "Server error", "error": str(e)}), 500
    

@admin_bp.route("/delivery-partners/<int:partner_id>/status", methods=["PUT"])
@jwt_required() # Secure with Admin Auth
def admin_update_partner_status(partner_id):
    """Updates the status of a delivery partner (Active/Inactive/Pending/Rejected) by admin."""
    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403 
    

    data = request.get_json()
    new_status = data.get("status")
    # ✅ ADDED: Receive remark from frontend
    remark = data.get("remark") 

    if not new_status:
        return jsonify({"success": False, "message": "Missing 'status' in request body"}), 400

    # Ensure status is capitalized to match the database enum
    db_status = new_status.upper() 

    if db_status not in ["ACTIVE", "INACTIVE", "PENDING", "REJECTED"]:
        return jsonify({"success": False, "message": "Invalid status value"}), 400

    partner = DeliveryPartner.query.get(partner_id)
    if not partner:
        return jsonify({"success": False, "message": "Partner not found"}), 404

    partner.status = db_status

    # ✅ MODIFIED: Store the rejection remark if status is REJECTED
    if db_status == "REJECTED":
        partner.rejection_remark = remark
    else:
        partner.rejection_remark = None

    partner.status_updated_at = get_indian_time()

    try:
        db.session.commit()
        return jsonify({"success": True, "message": f"Status updated to {new_status}"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": "Database error", "error": str(e)}), 500
    

@admin_bp.route('/delivery-partners/documents/<int:document_id>/verify', methods=['PUT'])
@jwt_required() 
def verify_partner_document(document_id):
    """Verifies a specific DeliveryPartner document."""
    current_admin_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    if current_user_role != 'admin':
        return jsonify({"message": "Access denied. Admin role required."}), 403

    data = request.get_json()
    admin_id_in_body = data.get('admin_id')

    if current_admin_id != admin_id_in_body:
        return jsonify({"message": "Security error: Admin ID mismatch."}), 403

    admin_id = current_admin_id
    # For this route, we assume doc_user_type is 'DeliveryPartner' (or similar logic)

    if not admin_id:
        return jsonify({"message": "Authenticated Admin ID is required for verification"}), 400

    admin_user = db.session.get(SuperAdmin, admin_id)
    if not admin_user:
        return jsonify({"message": f"SuperAdmin with ID {admin_id} not found in database."}), 404

    # Use the specific model for Delivery Partner Documents
    doc = db.session.get(DeliveryDocuments, document_id)

    if not doc:
        return jsonify({"message": f"Delivery Document ID {document_id} not found"}), 404

    if doc.verified_by_admin_id == admin_id:
        return jsonify({"message": f"Delivery Document {document_id} is already verified by this admin.", "verified_by_admin_name": admin_user.full_name}), 200

    try:
        doc.verified_by_admin_id = admin_id
        db.session.commit()

        return jsonify({
            "message": f"Delivery Document ID {document_id} ({doc.document_type}) verified successfully.", 
            "verified_by_admin_name": admin_user.full_name 
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"Error during delivery document verification: {e}") 
        return jsonify({"message": "Database error during document verification", "error": str(e)}), 500
  

# -----------------------------------------------------------
# 🚨 CORRECTED ADMIN DASHBOARD SUMMARY ROUTE 🚨
# -----------------------------------------------------------

@admin_bp.route('/dashboard/summary', methods=['GET'])
@jwt_required() # Secure this route with admin JWT authentication
def get_admin_dashboard_summary():

    current_user_role = get_jwt().get('role')
    if current_user_role != 'admin':
        return jsonify({"success": False, "message": "Access denied. Admin role required."}), 403
    
    try:
        # --- 1. Metric Calculations ---
        
        # Count Total Users (Wholesalers + Retailers)
        total_wholesalers = db.session.scalar(db.select(func.count()).select_from(Wholesaler))
        total_retailers = db.session.scalar(db.select(func.count()).select_from(Retailer))
        total_users = total_wholesalers + total_retailers

        # Count Active Products
        active_products = db.session.scalar(db.select(func.count()).select_from(Product).filter(Product.status == 'ACTIVE'))
        
        # Count Total Orders
        total_orders = db.session.scalar(db.select(func.count()).select_from(Order))
        
        # Count Total Deliveries (assuming delivered orders)
        total_deliveries = db.session.scalar(db.select(func.count()).select_from(Order).filter(Order.order_status == 'DELIVERED'))
        
        # Calculate Total Revenue
        total_revenue = db.session.scalar(
            db.select(func.coalesce(func.sum(Order.total_amount), 0)).filter(Order.order_status.in_(['DELIVERED', 'SHIPPED']))
        )
        total_revenue = float(total_revenue) if total_revenue else 0.0

        # --- 2. Recent Data Fetching ---
        
        # 2a. Fetch Recent Orders (Limit 5, ordered by newest first)
        recent_orders_query = db.session.query(Order).options(
            joinedload(Order.retailer)
        ).order_by(Order.created_at.desc()).limit(5).all()
        
        recent_orders_list = [serialize_order_for_dashboard(order) for order in recent_orders_query]

        # 2b. Fetch Recent Users (Limit 3, newest wholesalers and retailers)
        recent_wholesalers_raw = db.session.query(Wholesaler).order_by(Wholesaler.created_at.desc()).limit(3).all()
        recent_retailers_raw = db.session.query(Retailer).order_by(Retailer.created_at.desc()).limit(3).all()
        
        # Combine and serialize
        recent_users_combined = [serialize_recent_user(w, 'Wholesaler') for w in recent_wholesalers_raw] + \
                                [serialize_recent_user(r, 'Retailer') for r in recent_retailers_raw]
        
        # ✅ FIX: Sort by the actual 'created_at' field in the dictionary structure.
        recent_users_list = sorted(
            recent_users_combined,
            key=lambda x: x['created_at'] if x and 'created_at' in x else datetime.min,
            reverse=True
        )[:3]
        
        # Remove the 'created_at' field for the final output as the frontend doesn't need it
        final_recent_users = [{k: v for k, v in user.items() if k != 'created_at'} for user in recent_users_list]


        # --- 3. Format and Return Response ---
        
        summary_data = {
            'metrics': {
                'users': {'title': "Total Users", 'value': total_users, 'percentage': "+8%", 'icon': "users", 'colorBg': 'bg-blue-100', 'colorClass': 'text-blue-500'},
                'products': {'title': "Active Products", 'value': active_products, 'percentage': "+12%", 'icon': "products", 'colorBg': 'bg-green-100', 'colorClass': 'text-green-500'},
                'orders': {'title': "Total Orders", 'value': total_orders, 'percentage': "+18%", 'icon': "orders", 'colorBg': 'bg-purple-100', 'colorClass': 'text-purple-500'},
                'revenue': {'title': "Total Revenue", 'value': total_revenue, 'percentage': "+22%", 'icon': "revenue", 'colorBg': 'bg-yellow-100', 'colorClass': 'text-yellow-700'},
            },
            'recentOrders': recent_orders_list,
            'recentUsers': final_recent_users, # Use the correctly sorted and cleaned list
            # Mock placeholders for sections not fetched by this specific route:
            'recentActivity': [], 
            'topProducts': [],
            'recentDeliveries': [{'id': f"DEL-{i}", 'address': f"Address {i}", 'status': "Delivered"} for i in range(1, 4)],
        }
        
        return jsonify({
            'success': True,
            'data': summary_data
        }), 200

    except Exception as e:
        print("Admin Dashboard Summary Fetch Error:", str(e))
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': 'Failed to fetch dashboard summary',
            'error': str(e)
        }), 500