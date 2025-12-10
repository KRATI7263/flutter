from flask import Blueprint, request, jsonify
from sqlalchemy import func
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt 
from models import db, Retailer, Address, Order, OrderItem, Product, get_indian_time, RetailerDocument
from decimal import Decimal
from sqlalchemy.orm import joinedload
from flask_cors import cross_origin
from werkzeug.utils import secure_filename
import os

# --- Setup and Helpers (Unchanged) ---

UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads', 'retailer_docs')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
# Define UPLOAD_FOLDER_RETAILER for file upload routes
UPLOAD_FOLDER_RETAILER = os.path.join(os.getcwd(), 'uploads', 'retailer_docs') 
if not os.path.exists(UPLOAD_FOLDER_RETAILER):
    os.makedirs(UPLOAD_FOLDER_RETAILER)


retailer_bp = Blueprint('retailer', __name__)

def serialize_address(address):
    """Helper to serialize the Address object for OrderDetails endpoint."""
    if not address:
        return None
    return {
        'full_name': address.full_name if hasattr(address, 'full_name') and address.full_name else (getattr(address, 'shop_name', 'N/A')),
        'address_name': getattr(address, 'address_type', 'Default'),
        'address_line1': address.address_line1,
        'address_line2': address.address_line2,
        'city': address.city,
        'state': address.state,
        'pincode': address.pincode,
        'phone': getattr(address, 'phone', 'N/A'),
        'country': 'India',
    }

# Helper function to serialize Order Details for Retailer
def serialize_retailer_order_details(order):
    """Serializes a detailed Order object for the Retailer Order Details page."""
    
    # 1. Address details
    shipping_address = order.delivery_address 
    address_details = serialize_address(shipping_address) # Uses the existing helper
    
    # Fallback for full_name and phone if missing from address but present on retailer
    if address_details:
        if not address_details.get('full_name') and order.retailer:
            address_details['full_name'] = order.retailer.full_name
        if not address_details.get('phone') and order.retailer:
            address_details['phone'] = order.retailer.phone

    # 2. Item Details
    items_details = []
    for item in order.items:
        product = item.product # Already eagerly loaded
        
        # Get primary image URL
        image_url = (
            product.images[0].image_url 
            if product and product.images and len(product.images) > 0 
            else None
        )
        
        items_details.append({
            'product_name': product.name if product else "Unknown Product",
            'quantity': item.quantity,
            # item.total_price already includes GST for the line item
            'total_price': float(item.total_price) if item.total_price is not None else 0.00,
            'product_image_url': image_url, # Key matches frontend expectation
        })
        
    # 3. Financial Totals
    subtotal = round(float(order.sub_total) if order.sub_total is not None else 0.00, 2)
    gst_total_value = round(float(order.gst_total) if order.gst_total is not None else 0.00, 2)
    total_amount = round(float(order.total_amount) if order.total_amount is not None else 0.00, 2)
    shipping = 0.00
    
    # Calculate discount: Assume any difference between (Subtotal + GST) and Total Amount is Discount
    calculated_discount_raw = subtotal + shipping + gst_total_value - total_amount
    total_discount = max(0.00, calculated_discount_raw) # Discount cannot be negative
    
    wholesaler = order.wholesaler
    wholesaler_details = {
        'wholesaler_id': wholesaler.wholesaler_id if wholesaler else None,
        'business_name': wholesaler.business_name if wholesaler else 'N/A',
        'full_name': wholesaler.full_name if wholesaler else 'N/A',
        'email': wholesaler.email if wholesaler else 'N/A',
        'phone': wholesaler.phone if wholesaler else 'N/A',
    }

    # 4. Construct Final Response
    response_data = {
        'order_id': order.order_id,
        'order_date': order.created_at.isoformat() if order.created_at else None,
        'order_status': order.order_status, 
        'payment_method': str(order.payment_method),
        'payment_status': 'PAID' if str(order.payment_method) != 'COD' else 'PENDING', 
        
        'subtotal': subtotal,
        'shipping': shipping, 
        'total_amount': total_amount,
           'gst_total': gst_total_value,
        'total_discount': round(total_discount, 2), 
        
        'delivery_address': address_details,
        'items': items_details,
        'wholesaler_name': order.wholesaler.business_name if order.wholesaler else 'N/A',
        'wholesaler_details': wholesaler_details,
    }

    return response_data

# --- NEW HELPER SCHEMAS FOR RETAILER PROFILE FETCH ---

def serialize_retailer_document(doc):
    # This assumes a RetailerDocument model exists and has these fields (checked in models.py)
    return {
        "document_id": doc.document_id,
        "document_type": doc.document_type,
        "document_name": doc.document_name,
        "document_url": f'/retailer_docs/{doc.document_name}',
        "is_verified": doc.verified_by_admin_id is not None,
        "uploaded_at": doc.created_at.isoformat() if doc.created_at else None,
    }

def retailer_profile_schema(retailer):
    """Serializes a Retailer object for the Profile Page."""
    
    primary_address = next((addr for addr in retailer.addresses if addr.is_default), 
                           retailer.addresses[0] if retailer.addresses else None)
    
    serialized_primary_address = serialize_address(primary_address) if primary_address else None
    
    return {
        "retailer_id": retailer.retailer_id,
        "full_name": retailer.full_name,
        "shop_name": retailer.shop_name,
        "email": retailer.email,
        "phone": retailer.phone,
        "profile_image_url": f'/retailer_docs/{retailer.profile_image}' if retailer.profile_image else None,
        "gst_number": retailer.gst_number,
        "pan_number": retailer.pan_number,
        "business_type": retailer.business_type,
        "category_preference": retailer.category_preference,
        "status": retailer.status,
        "created_at": retailer.created_at.isoformat() if retailer.created_at else None,
        "updated_at": retailer.updated_at.isoformat() if retailer.updated_at else None,
        "status_updated_at": retailer.status_updated_at.isoformat() if retailer.status_updated_at else None, # Using updated_at as fallback
        
        "address": serialized_primary_address,
        "documents": [serialize_retailer_document(doc) for doc in retailer.documents],
    }

# Helper for Address Serialization (Ensure this is available)
def serialize_address_list_item(address):
    """Helper to serialize the Address object for the Address list."""
    if not address:
        return None
    return {
        'id': str(address.address_id),
        'full_name': address.full_name or 'N/A',
        'address_line1': address.address_line1 or '',
        'city': address.city or '',
        'state': address.state or '',
        'pincode': address.pincode or '',
        'is_default': address.is_default,
        'phone': address.phone or 'N/A',
        'shop_name': address.shop_name or '',
        'address_line2': address.address_line2 or '',
    }

# --- Order Routes (Unchanged) ---

@retailer_bp.route('/orders/<int:order_id>', methods=['GET'])
@jwt_required()
def get_order_details(order_id):
    """
    Fetches detailed information for a single order.
    """
    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        # 1. Role Check
        if current_user_role != 'retailer':
            return jsonify({"message": "Access denied. Retailer role required.", "order": None}), 403
        
        order = db.session.query(Order).options(
            joinedload(Order.items).joinedload(OrderItem.product).joinedload(Product.images),
            joinedload(Order.delivery_address),
            joinedload(Order.wholesaler), 
            joinedload(Order.retailer) 
        ).filter(Order.order_id == order_id).first()

        if not order:
            return jsonify({"message": "Order not found."}), 404
        
        if order.retailer_id != current_retailer_id:
            return jsonify({"message": "Access denied. Order does not belong to the current user."}), 403
        
        # Use the comprehensive serializer
        response_data = serialize_retailer_order_details(order) 

        return jsonify(response_data), 200

    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error fetching order details: {str(e)}")
        return jsonify({"message": f"Failed to fetch order details: {str(e)}", "order": None}), 500
    
@retailer_bp.route('/orders/<int:order_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_order(order_id):
    """
    Allows a retailer to cancel an order if its status is PENDING or CONFIRMED.
    """
    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')
        
        # 1. Role Check
        if current_user_role != 'retailer':
            return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403
        
        # 1. Fetch the order
        order = db.session.query(Order).filter(Order.order_id == order_id).first()

        if not order:
            return jsonify({"message": "Order not found."}), 404
        
        if order.retailer_id != current_retailer_id:
            return jsonify({"message": "Forbidden: Order does not belong to this retailer."}), 403
        
        
        # 2. Check current status for eligibility
        # Only allow cancellation if status is PENDING or CONFIRMED
        if order.order_status not in ['PENDING', 'CONFIRMED']:
            return jsonify({
                "message": f"Order status is '{order.order_status}'. Cancellation is only allowed for PENDING or CONFIRMED orders."
            }), 400
        
        for item in order.items:
            product = item.product
            quantity_to_return = item.quantity
            
            if product:
                # Increase the stock quantity of the product
                product.stock_qty += quantity_to_return
                db.session.add(product)
                print(f"✅ Restored {quantity_to_return} units for Product ID: {product.product_id}. New stock: {product.stock_qty}")
            else:
                # Log or handle case where product associated with OrderItem is missing
                print(f"⚠️ Warning: Product ID {item.product_id} not found for stock restoration.")

        # 3. Update the status and commit
        order.order_status = 'CANCELLED'
        # Optional: update a 'cancelled_at' timestamp if your model has it
        # order.cancelled_at = get_indian_time() 
        db.session.commit()

        return jsonify({
            "message": f"Order {order_id} successfully cancelled.",
            "new_status": "CANCELLED"
        }), 200

    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error cancelling order: {str(e)}")
        db.session.rollback() # Ensure rollback on error
        return jsonify({"message": f"Failed to cancel order: {str(e)}"}), 500
    
# ----------------------------------------
# 1. RETAILER PROFILE MANAGEMENT API 
# ----------------------------------------

# 1. GET Retailer Profile
@retailer_bp.route('/<int:retailer_id>/profile', methods=['GET', 'OPTIONS'], endpoint='get_retailer_profile')
@jwt_required()
@cross_origin(supports_credentials=True)
def get_retailer_profile(retailer_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        # Ownership Check
        if current_user_role != 'retailer' or current_retailer_id != retailer_id:
            return jsonify({"success": False, "message": "Access denied. Retailer role required or ID mismatch."}), 403

        retailer = Retailer.query.options(
            joinedload(Retailer.addresses),
            joinedload(Retailer.documents)
        ).filter_by(retailer_id=retailer_id).first()
        
        if not retailer:
            return jsonify({
                'success': False,
                'message': 'Retailer not found'
            }), 404
            
        return jsonify(retailer_profile_schema(retailer)), 200
        
    except Exception as e:
        print(f"ERROR fetching retailer profile: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': 'Failed to fetch profile data', 'details': str(e)}), 500
    

# 2. UPDATE Retailer Profile
@retailer_bp.route('/<int:retailer_id>/profile', methods=['PUT', 'OPTIONS'], endpoint='update_retailer_profile')
@jwt_required()
@cross_origin(supports_credentials=True)
def update_retailer_profile(retailer_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        # Ownership Check
        if current_user_role != 'retailer' or current_retailer_id != retailer_id:
            return jsonify({"success": False, "message": "Access denied. Retailer role required or ID mismatch."}), 403

        data = request.get_json()
        retailer = Retailer.query.options(joinedload(Retailer.addresses)).filter_by(retailer_id=retailer_id).first()
        
        if not retailer:
            return jsonify({"success": False, "message": "Retailer not found."}), 404

        # Get or create primary address
        primary_address = next((addr for addr in retailer.addresses if addr.is_default), 
                                retailer.addresses[0] if retailer.addresses else None)
        
        # Update Retailer Model Fields
        retailer.full_name = data.get('full_name', retailer.full_name)
        retailer.shop_name = data.get('shop_name', retailer.shop_name)
        retailer.email = data.get('email', retailer.email)
        retailer.phone = data.get('phone', retailer.phone)
        retailer.gst_number = data.get('gst_number', retailer.gst_number)
        retailer.business_type = data.get('business_type', retailer.business_type)
        retailer.pan_number = data.get('pan_number', retailer.pan_number)
        retailer.category_preference = data.get('category_preference', retailer.category_preference)
        
        # Update Address Model Fields (Handling creation/update of primary address)
        address_data = data.get('address', {})
        if primary_address:
            # The FE Profile page sends full_name/phone inside data but assumes they update the address too
            primary_address.full_name = data.get('full_name', primary_address.full_name) 
            primary_address.phone = data.get('phone', primary_address.phone) 
            primary_address.address_line1 = address_data.get('address_line1', primary_address.address_line1)
            primary_address.address_line2 = address_data.get('address_line2', primary_address.address_line2)
            primary_address.city = address_data.get('city', primary_address.city)
            primary_address.state = address_data.get('state', primary_address.state)
            primary_address.pincode = address_data.get('pincode', primary_address.pincode)
            primary_address.shop_name = data.get('shop_name', primary_address.shop_name) # Keep shop_name synced
            db.session.add(primary_address)
        elif address_data and any(address_data.values()): # Create new default address if none exists and address data is provided
             new_address = Address(
                user_type='RETAILER', user_id=retailer_id, is_default=True, 
                full_name=data.get('full_name'), 
                phone=data.get('phone'),
                shop_name=data.get('shop_name'),
                address_line1=address_data.get('address_line1'),
                address_line2=address_data.get('address_line2'),
                city=address_data.get('city'),
                state=address_data.get('state'),
                pincode=address_data.get('pincode'),
            )
             db.session.add(new_address)

        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Profile updated successfully',
            # Re-fetch or re-serialize to ensure the latest data is returned
            'updated_profile': retailer_profile_schema(retailer) 
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"ERROR updating retailer profile: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Failed to update profile data: {str(e)}'}), 500
    

# 3. UPDATE Retailer Status
# This route is typically for Admin, but if Retailer can self-deactivate, the logic is fine.
# For security, we allow Admin/Owner Retailer.
@retailer_bp.route('/<int:retailer_id>/status', methods=['PUT', 'OPTIONS'], endpoint='update_retailer_status')
@jwt_required()
@cross_origin(supports_credentials=True)
def update_retailer_status(retailer_id):
    if request.method == 'OPTIONS':
        return '', 200

    data = request.get_json()
    new_status = data.get('status')
    
    if new_status not in ['ACTIVE', 'INACTIVE']:
        return jsonify({"success": False, "message": "Invalid status value. Must be ACTIVE or INACTIVE."}), 400

    try:
        current_user_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        # Authorization: Must be Admin OR the retailer who owns the account
        if current_user_role == 'retailer' and current_user_id != retailer_id:
            return jsonify({"success": False, "message": "Access denied. Cannot update status for another retailer."}), 403

        retailer = Retailer.query.filter_by(retailer_id=retailer_id).first()
        
        if not retailer:
            return jsonify({"success": False, "message": "Retailer not found."}), 404

        retailer.status = new_status
        retailer.status_updated_at = get_indian_time() 
        
        db.session.commit()
        
        return jsonify({
            "success": True, 
            "message": f"Retailer status updated to {new_status}",
            "new_status": new_status,
            "status_updated_at": retailer.status_updated_at.isoformat() 
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"ERROR updating retailer status: {str(e)}")
        return jsonify({"success": False, "message": "Internal server error"}), 500
    

# 4. UPLOAD Retailer Document
@retailer_bp.route('/<int:retailer_id>/document', methods=['POST', 'OPTIONS'], endpoint='upload_retailer_document')
@jwt_required()
@cross_origin(supports_credentials=True)
def upload_retailer_document(retailer_id):
    if request.method == 'OPTIONS':
        return '', 200

    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        if current_user_role != 'retailer' or current_retailer_id != retailer_id:
            return jsonify({"success": False, "message": "Access denied. Retailer role required or ID mismatch."}), 403

        if 'document_file' not in request.files or 'document_type' not in request.form:
            return jsonify({"success": False, "message": "File or document type missing"}), 400

        document_file = request.files['document_file']
        doc_type = request.form.get('document_type')
        
        if doc_type not in ['GST_CERTIFICATE', 'PAN_CARD', 'AADHAAR_CARD', 'OTHER_DOC']:
            return jsonify({"success": False, "message": f"Invalid document type: {doc_type}"}), 400

        
        filename_base = f'{retailer_id}_{doc_type}_{document_file.filename}'
        filename = secure_filename(filename_base)
        # Use the predefined UPLOAD_FOLDER_RETAILER
        filepath = os.path.join(UPLOAD_FOLDER_RETAILER, filename) 
        document_file.save(filepath)
        
        # Check and update/create document record
        existing_doc = RetailerDocument.query.filter_by(retailer_id=retailer_id, document_type=doc_type).first()

        if existing_doc:
            existing_doc.document_name = filename
            existing_doc.document_url = f'/retailer_docs/{filename}'
            # Important: Ensure verified_by_admin_id is cleared upon re-upload
            existing_doc.verified_by_admin_id = None
            db.session.commit()
            new_doc = existing_doc
        else:
            new_doc = RetailerDocument(retailer_id=retailer_id, document_type=doc_type, document_name=filename, document_url=f'/retailer_docs/{filename}')
            db.session.add(new_doc)
            db.session.commit()

        return jsonify({
            "success": True, 
            "message": "Document uploaded successfully. Awaiting verification.",
            "document": serialize_retailer_document(new_doc) 
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"ERROR uploading retailer document: {str(e)}")
        return jsonify({"success": False, "message": f"Failed to upload document: {str(e)}"}), 500
    
    
# 5. UPLOAD Retailer Profile Image
@retailer_bp.route('/<int:retailer_id>/profile-image', methods=['POST', 'OPTIONS'], endpoint='upload_retailer_profile_image')
@jwt_required()
@cross_origin(supports_credentials=True)
def upload_retailer_profile_image(retailer_id):
    if request.method == 'OPTIONS':
        return '', 200

    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        if current_user_role != 'retailer' or current_retailer_id != retailer_id:
            return jsonify({"success": False, "message": "Access denied. Retailer role required or ID mismatch."}), 403

        if 'profile_image' not in request.files:
            return jsonify({"success": False, "message": "No profile image file part in the request"}), 400

        image_file = request.files['profile_image']
        
        if image_file.filename == '':
            return jsonify({"success": False, "message": "No selected file"}), 400

        retailer = Retailer.query.filter_by(retailer_id=retailer_id).first()
        if not retailer:
            return jsonify({"success": False, "message": "Retailer not found."}), 404
            
        # Create a unique filename (e.g., ID_profile.jpg)
        file_extension = os.path.splitext(image_file.filename)[1]
        filename = secure_filename(f'{retailer_id}_retailer_profile{file_extension}')
        filepath = os.path.join(UPLOAD_FOLDER_RETAILER, filename)

        # Save the file
        image_file.save(filepath)
        
        # Update the retailer database record
        retailer.profile_image = filename # Save the filename/path relative to the UPLOAD_FOLDER
        db.session.commit()

        return jsonify({
            "success": True, 
            "message": "Profile image updated successfully",
            "image_url": f'/retailer_docs/{filename}' 
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"ERROR uploading retailer profile image: {str(e)}")
        return jsonify({
            "success": False, 
            "message": "Failed to upload image",
            "details": str(e)
        }), 500
    
# 6. DELETE Retailer Profile Image
@retailer_bp.route('/<int:retailer_id>/profile-image', methods=['DELETE', 'OPTIONS'], endpoint='delete_retailer_profile_image')
@jwt_required()
@cross_origin(supports_credentials=True)
def delete_retailer_profile_image(retailer_id):
    if request.method == 'OPTIONS':
        return '', 200

    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        if current_user_role != 'retailer' or current_retailer_id != retailer_id:
            return jsonify({"success": False, "message": "Access denied. Retailer role required or ID mismatch."}), 403

        retailer = Retailer.query.filter_by(retailer_id=retailer_id).first()
        if not retailer:
            return jsonify({"success": False, "message": "Retailer not found."}), 404

        # Optionally delete the file from the filesystem if needed.
        # file_to_delete = retailer.profile_image
        
        retailer.profile_image = None
        db.session.commit()

        # if file_to_delete:
        #     file_path = os.path.join(UPLOAD_FOLDER_RETAILER, file_to_delete)
        #     if os.path.exists(file_path):
        #         os.remove(file_path)

        return jsonify({
            "success": True, 
            "message": "Profile image removed successfully.",
            "image_url": None 
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"ERROR deleting retailer profile image: {str(e)}")
        return jsonify({
            "success": False, 
            "message": "Failed to remove image reference",
            "details": str(e)
        }), 500
    
# 7. UPDATE Retailer Password
@retailer_bp.route('/<int:retailer_id>/update-password', methods=['PUT', 'OPTIONS'])
@cross_origin(supports_credentials=True)
@jwt_required() 
def update_retailer_password(retailer_id):
    if request.method == 'OPTIONS':
        return '', 200

    data = request.get_json()
    current_password = data.get('current_password')
    new_password = data.get('new_password')
    
    if not all([current_password, new_password]):
        return jsonify({"success": False, "message": "Missing current password or new password."}), 400

    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        if current_user_role != 'retailer':
            return jsonify({"success": False, "message": "Access denied. Retailer role required."}), 403

        if current_retailer_id != retailer_id:
            return jsonify({"success": False, "message": "Access denied. Cannot manage other users' profiles."}), 403
        
        retailer = Retailer.query.filter_by(retailer_id=retailer_id).first()
        
        if not retailer:
            return jsonify({"success": False, "message": "Retailer not found."}), 404

        # 1. Check current password (assuming check_password is implemented on Retailer model)
        if not retailer.check_password(current_password):
            return jsonify({"success": False, "message": "Incorrect current password."}), 401

        # 2. Update to new password (assuming set_password is implemented on Retailer model)
        retailer.set_password(new_password)
        retailer.updated_at = get_indian_time() # Update 'updated_at' column
        
        db.session.commit()
        
        return jsonify({
            "success": True, 
            "message": "Password updated successfully. Please log in with your new password."
        }), 200

    except Exception as e:
        db.session.rollback()
        print(f"ERROR updating retailer password: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "message": "Internal server error"}), 500
    

# --- Address Routes (Unchanged, already safe) ---

# ✅ NEW PAGINATED ADDRESS LIST ROUTE
@retailer_bp.route('/address/<int:retailer_id>/paged', methods=['GET'])
@cross_origin(supports_credentials=True)
@jwt_required() 
def get_retailer_addresses_paged(retailer_id):
    """
    Fetches retailer addresses with pagination.
    """
    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        # 1. Role Check
        if current_user_role != 'retailer':
            return jsonify({"success": False, "message": "Access denied. Retailer role required.", "data": []}), 403

        # 2. Ownership Check (CRUCIAL)
        if current_retailer_id != retailer_id:
            return jsonify({"success": False, "message": "Access denied. Cannot view other retailer's addresses.", "data": []}), 403
        
        # 1. Parse Pagination Parameters
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 5, type=int) # Default to 5 entries per page
        
        # 2. Build Base Query
        base_query = db.select(Address).filter_by(user_type='RETAILER', user_id=retailer_id)
        
        # 3. Apply Sorting (Always sort by default first, then newest first)
        base_query = base_query.order_by(
            Address.is_default.desc(), 
            Address.created_at.desc()
        )
        
        # 4. Execute Paginated Query
        pagination = db.session.execute(
            base_query.limit(limit).offset((page - 1) * limit)
        ).scalars().all()
        
        # 5. Get Total Count
        total_items = db.session.scalar(
            db.select(func.count(Address.address_id)).filter_by(user_type='RETAILER', user_id=retailer_id)
        ) or 0
        
        # 6. Format Response
        addresses_list = [serialize_address_list_item(addr) for addr in pagination]
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0
        
        return jsonify({
            "success": True,
            "data": addresses_list,
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page
        }), 200

    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error fetching paginated addresses: {str(e)}")
        return jsonify({
            "success": False,
            "message": "Internal server error while fetching addresses", 
            "error": str(e)
        }), 500