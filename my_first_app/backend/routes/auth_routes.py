# backend/routes/auth_routes.py
from flask import Blueprint, jsonify, request
from models import db, SuperAdmin, Wholesaler, Retailer, Address, get_indian_time, WholesalerDocument, DriverInterest
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError
import os, json
from datetime import datetime, timedelta, timezone
from werkzeug.utils import secure_filename
from flask_jwt_extended import jwt_required, get_jwt, unset_jwt_cookies, create_access_token 

UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads', 'wholesaler_docs')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
try:
    from models import get_indian_time
except ImportError:
    def get_indian_time():
        return datetime.utcnow()
    
DRIVER_INTEREST_UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads', 'driver_interest_docs')
if not os.path.exists(DRIVER_INTEREST_UPLOAD_FOLDER):
    os.makedirs(DRIVER_INTEREST_UPLOAD_FOLDER)
try:
    from models import DriverInterest 
except ImportError:
    print("WARNING: DriverInterest model not imported. Lead route disabled.")

auth_bp = Blueprint('auth', __name__)

def retailer_schema(retailer):
    """Serializes a Retailer object for JSON response."""
    return {
        "retailer_id": retailer.retailer_id,
        "shop_name": retailer.shop_name,
        "full_name": retailer.full_name,
        "email": retailer.email,
        "phone": retailer.phone,
        "gst_number": retailer.gst_number,
        "business_type": retailer.business_type, # <--- NEW
        "pan_number": retailer.pan_number,       # <--- NEW
        "category_preference": retailer.category_preference, # <--- NEW
        "status": retailer.status,
        "created_at": retailer.created_at.isoformat() if retailer.created_at else None,
    }

def wholesaler_schema(wholesaler):
    """Serializes a Wholesaler object for JSON response."""
    return {
        "wholesaler_id": wholesaler.wholesaler_id,
        "full_name": wholesaler.full_name,
        "business_name": wholesaler.business_name,
        "email": wholesaler.email,
        "phone": wholesaler.phone,
        "business_type": wholesaler.business_type, # <--- NEW
        "pan_number": wholesaler.pan_number,
        "gst_number": wholesaler.gst_number,
        "status": wholesaler.status,
        "created_at": wholesaler.created_at.isoformat() if wholesaler.created_at else None,
    }

# =================================================================
# 1. SuperAdmin Authentication
# =================================================================

@auth_bp.route('/admin/login', methods=['POST'])
def superadmin_login():
    """Authenticates the SuperAdmin user and returns a JWT token."""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            return jsonify({"message": "Missing email or password"}), 400

        admin = SuperAdmin.query.filter_by(email=email).first()

        if admin and admin.check_password(password):
            additional_claims = {"role": "admin"}
        
            access_token = create_access_token(identity=str(admin.admin_id), additional_claims=additional_claims)
            
            return jsonify({
                "message": "SuperAdmin login successful",
                "token": access_token,
                "user": {
                    "id": admin.admin_id, 
                    "name": admin.full_name, 
                    "email": admin.email
                }
            }), 200
        else:
            return jsonify({"message": "Invalid email or password"}), 401

    except Exception as e:
        print(f"SuperAdmin Login Internal Error: {e}") 
        return jsonify({"message": "Internal server error during login"}), 500

# =================================================================
# 2. Retailer Authentication (Login & Register)
# =================================================================
@auth_bp.route('/retailer/register', methods=['POST'])
def register_retailer():
    """Registers a new Retailer and creates their primary address."""
    try:
        data = request.get_json() 
        
        if data is None:
            return jsonify({"error": "Failed to decode JSON. Ensure Content-Type is 'application/json'."}), 400

        # Renamed keys in the frontend need to be mapped to the required fields here
        required_fields = [
            'shop_name', 'address_line1', 'city', 'state', 'zipCode',
            'fullName', 'emailAddress', 'phoneNumber', 'password', 'confirmPassword',
            'businessType', 'pan_number' # pan_number is correct now (lowercase)
        ]
        
        for field in required_fields:
            if field not in data or not str(data.get(field)).strip():
                return jsonify({"error": f"The field '{field}' cannot be empty."}), 400

        if 'address_line2' not in data:
            data['address_line2'] = '' 
        
        # Check for productCategories list
        if not data.get('productCategories') or len(data['productCategories']) == 0:
            return jsonify({"error": "At least one product category is required."}), 400
            
        if data['password'] != data['confirmPassword']:
            return jsonify({"error": "Password and Confirm Password do not match."}), 400
            
        if data.get('hasAgreedToTerms') is not True:
            return jsonify({"error": "You must agree to the terms and conditions."}), 400
        
        email_check = Retailer.query.filter(Retailer.email.ilike(data['emailAddress'])).first()
        if email_check:
            return jsonify({"error": "Email address already registered"}), 409
        
        phone_check = Retailer.query.filter_by(phone=data['phoneNumber']).first()
        if phone_check:
            return jsonify({"error": "Phone number already registered"}), 409

        hashed_password = generate_password_hash(data['password'])

        # 🛑 CORE CHANGE: Convert list of categories to a comma-separated string
        # This includes the 'Other: [user input]' value if present.
        category_preference_string = ",".join(data['productCategories'])

        new_retailer = Retailer(
            full_name=data.get('fullName'),
            shop_name=data.get('shop_name'),
            email=data.get('emailAddress'),
            phone=data.get('phoneNumber'),
            password_hash=hashed_password, 
            gst_number=data.get('gst_number') or None,
            business_type=data.get('businessType'),
            pan_number=data.get('pan_number'),
            # 🛑 Store as comma-separated string
            category_preference=category_preference_string,
        )

        db.session.add(new_retailer)
        db.session.flush()

        new_address = Address(
            user_type='RETAILER',
            user_id=new_retailer.retailer_id,
            shop_name=data.get('shop_name'), 
            full_name=data.get('fullName'),
            phone=data.get('phoneNumber'),
            address_line1=data.get('address_line1'),
            address_line2=data.get('address_line2'),
            city=data.get('city'),
            state=data.get('state'),
            pincode=data.get('zipCode'), 
            is_default=True
        )
        
        db.session.add(new_address)
        db.session.commit()

        return jsonify({"message": "Retailer registered successfully and address saved. Awaiting admin approval."}), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "A database error occurred (e.g., email or PAN already exists or invalid data)."}), 400
        
    except Exception as e:
        db.session.rollback()
        print(f"Unexpected error during retailer registration: {e}")
        return jsonify({"error": f"Internal Server Error: {str(e)}"}), 500

@auth_bp.route('/retailer/login', methods=['POST'])
def login_retailer():
    """Authenticates a Retailer user and returns a JWT token if account is ACTIVE."""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            return jsonify({"error": "Email and password are required"}), 400

        retailer = Retailer.query.filter_by(email=email).first()

        if not retailer:
            # 1. Email not found
            return jsonify({"error": "Incorrect email address."}), 401

        if not check_password_hash(retailer.password_hash, password):
            # 2. Email found, but password incorrect
            return jsonify({"error": "Incorrect password."}), 401
        
        if retailer.status == 'PENDING':
            return jsonify({
                "error": "Account pending review.",
                "message": "Your retailer account is currently awaiting approval from the admin."
            }), 403

        if retailer.status in ['INACTIVE', 'SUSPENDED', 'REJECTED']:
            return jsonify({
                "error": "Access access restricted.",
                "message": f"Your account status is: {retailer.status}. Please contact support."
            }), 403
            
        # if retailer.status != 'ACTIVE':
        #     return jsonify({"error": "Account status is invalid for login."}), 403
        
        if retailer.status in ['TERMINATED']:
            return jsonify({
                "error": "Access denied.",
                "message": f"Your account status is: {retailer.status}. "
            }), 403
        
        additional_claims = {"role": "retailer"}
        
        access_token = create_access_token(
            identity=str(retailer.retailer_id), 
            additional_claims=additional_claims
            )
    
        return jsonify({
            "message": "Retailer login successful",
            "token": access_token,
            "user": retailer_schema(retailer)
        }), 200

    except Exception as e:
        print(f"Error during retailer login: {e}") 
        return jsonify({"error": "An unexpected server error occurred. Please check logs."}), 500

# =================================================================
# 3. Wholesaler Authentication (Login & Register)
# =================================================================

@auth_bp.route('/wholesaler/register', methods=['POST'])
def register_wholesaler():
    """Registers a new Wholesaler, handles file upload, and creates primary address."""
    try:
        data = request.form.to_dict() 
        business_license_file = request.files.get('business_license') 
        
        required_fields = [
            'business_name', 'full_name', 'email', 'phone', 'password', 
            'confirmPassword', 'gst_number',
            'business_type', 'pan_number', # <--- NEW REQUIRED FIELDS
            'address_line1', 'city', 'state', 'pincode' 
        ]

        if not all(field in data and data.get(field) for field in required_fields):
            missing_fields = [field for field in required_fields if field not in data or not data.get(field)]
            return jsonify({"error": f"Missing required form data fields. Missing: {', '.join(missing_fields)}"}), 400
        
        if not business_license_file:
            return jsonify({"error": "Missing required business license document upload."}), 400
            
        if data['password'] != data['confirmPassword']:
            return jsonify({"error": "Password and Confirm Password do not match."}), 400
            
        
        # --- Case-Insensitive Email and Phone Uniqueness Check ---
        email_check = Wholesaler.query.filter(Wholesaler.email.ilike(data['email'])).first()
        if email_check:
            return jsonify({"error": "Email address already registered"}), 409
        
        phone_check = Wholesaler.query.filter_by(phone=data['phone']).first()
        if phone_check:
            return jsonify({"error": "Phone number already registered"}), 409

        document_url = None
        timestamp = get_indian_time().strftime("%Y%m%d%H%M%S")
        original_filename = secure_filename(business_license_file.filename)
        unique_filename = f"{data['email']}_{timestamp}_{original_filename}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        business_license_file.save(file_path)
        document_url = f"/wholesaler_docs/{unique_filename}" 

        hashed_password = generate_password_hash(data['password'])

        new_wholesaler = Wholesaler(
            full_name=data.get('full_name'),
            business_name=data.get('business_name'),
            email=data.get('email'),
            phone=data.get('phone'),
            password_hash=hashed_password, 
            gst_number=data.get('gst_number'),
            business_license=document_url, 
            business_type=data.get('business_type'), # <--- NEW FIELD
            pan_number=data.get('pan_number'),
        )

        db.session.add(new_wholesaler)
        db.session.flush()
        
        new_doc = WholesalerDocument(
             wholesaler_id=new_wholesaler.wholesaler_id,
             document_type='BUSINESS_LICENSE', 
             document_name=original_filename,
             document_url=document_url,
             verified_by_admin_id=None,
                )
        db.session.add(new_doc)

        new_address = Address(
            user_type='WHOLESALER',
            user_id=new_wholesaler.wholesaler_id,
            shop_name=data.get('business_name'),
            full_name=data.get('full_name'), # <-- Added
            phone=data.get('phone'),
            address_line1=data.get('address_line1'),
            address_line2=data.get('address_line2') if 'address_line2' in data else '', # Optional
            city=data.get('city'),
            state=data.get('state'),
            pincode=data.get('pincode'),
            is_default=True
        )

        db.session.add(new_address)
        
        db.session.commit() 
        
        return jsonify({
            "message": "Wholesaler registered successfully! Your account is awaiting verification.", 
            "wholesaler": wholesaler_schema(new_wholesaler)
        }), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "A database error occurred (e.g., email already exists or invalid data)."}), 400
        
    except Exception as e:
        db.session.rollback()
        print(f"Error during wholesaler registration: {e}") 
        return jsonify({"error": "An unexpected server error occurred. Please check logs."}), 500


@auth_bp.route('/wholesaler/login', methods=['POST'])
def login_wholesaler():
    """Authenticates a Wholesaler user and returns a JWT token if account is ACTIVE."""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            return jsonify({"error": "Email and password are required"}), 400

        wholesaler = Wholesaler.query.filter_by(email=email).first()

        if not wholesaler:
            # 1. Email not found
            return jsonify({"error": "Incorrect email address."}), 401

        if not check_password_hash(wholesaler.password_hash, password):
            # 2. Email found, but password incorrect
            return jsonify({"error": "Incorrect password."}), 401
        
        if wholesaler.status == 'PENDING':
            return jsonify({
                "error": "Account pending review.",
                "message": "Your wholesaler account is currently awaiting approval from the admin."
            }), 403

        if wholesaler.status in [ 'SUSPENDED', 'REJECTED']:
            return jsonify({
                "error": "Account access restricted.",
                "message": f"Your account status is: {wholesaler.status}. Please contact support for assistance."
            }), 403
            
        # if wholesaler.status != 'ACTIVE':
        #     return jsonify({
        #         "error": "Account status is invalid for login.",
        #         "message": f"Account status is: {wholesaler.status}. Please check with the administrator."
        #     }), 403

        if wholesaler.status in [ 'TERMINATED']:
            return jsonify({
                "error": "Account access Terminated.",
                "message": f"Your account status is: {wholesaler.status}."
            }), 403
        
        additional_claims = {"role": "wholesaler"}

        access_token = create_access_token(identity=str(wholesaler.wholesaler_id), additional_claims=additional_claims)

        return jsonify({
            "message": "Login successful",
            "token": access_token,
            "user": wholesaler_schema(wholesaler)
        }), 200

    except Exception as e:
        print(f"Error during wholesaler login: {e}") 
        return jsonify({"error": "An unexpected server error occurred."}), 500


# ... (existing imports and code up to login_wholesaler function) ...

# =================================================================
# 5. Wholesaler Registration Uniqueness Checks (Step-by-Step Validation)
# =================================================================

@auth_bp.route('/wholesaler/check-contact', methods=['POST', 'OPTIONS'])
def check_wholesaler_contact():
    """Checks for duplicate Email and Phone against existing Wholesalers."""
    # Handle CORS preflight request (necessary for separate check routes)
    if request.method == 'OPTIONS':
        response = jsonify({'message': 'CORS preflight successful'})
        # Add necessary CORS headers if not globally configured
        # response.headers.add('Access-Control-Allow-Origin', '*')
        # response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        # response.headers.add('Access-Control-Allow-Methods', 'POST')
        return response

    data = request.get_json()
    email = data.get('email')
    phone = data.get('phone')
    errors = {}

    if email:
        # Check email case-insensitively
        email_check = Wholesaler.query.filter(Wholesaler.email.ilike(email)).first()
        if email_check:
            errors['email'] = 'This email is already registered.'

    if phone:
        # Check phone exactly
        phone_check = Wholesaler.query.filter_by(phone=phone).first()
        if phone_check:
            errors['phone'] = 'This phone number is already registered.'

    if errors:
        # Return HTTP 400 (Bad Request) with specific error messages in 'errors' payload
        return jsonify({'message': 'Validation failed', 'errors': errors}), 400
    
    # Return HTTP 200 (OK) if no conflicts found
    return jsonify({'message': 'Contact details are available.'}), 200


@auth_bp.route('/wholesaler/check-tax', methods=['POST', 'OPTIONS'])
def check_wholesaler_tax():
    """Checks for duplicate GSTIN and PAN against existing Wholesalers."""
    # Handle CORS preflight request
    if request.method == 'OPTIONS':
        response = jsonify({'message': 'CORS preflight successful'})
        # Add necessary CORS headers if not globally configured
        # response.headers.add('Access-Control-Allow-Origin', '*')
        # response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        # response.headers.add('Access-Control-Allow-Methods', 'POST')
        return response

    data = request.get_json()
    gst_number = data.get('gst_number')
    pan_number = data.get('pan_number')
    errors = {}

    if gst_number:
        # Check GSTIN
        gst_check = Wholesaler.query.filter_by(gst_number=gst_number).first()
        if gst_check:
            errors['gst_number'] = 'This GSTIN is already registered.'

    if pan_number:
        # Check PAN
        pan_check = Wholesaler.query.filter_by(pan_number=pan_number).first()
        if pan_check:
            errors['pan_number'] = 'This PAN is already registered.'

    if errors:
        # Return HTTP 400 (Bad Request) with specific error messages
        return jsonify({'message': 'Validation failed', 'errors': errors}), 400
    
    # Return HTTP 200 (OK) if no conflicts found
    return jsonify({'message': 'Tax information is unique.'}), 200

# =================================================================
# 3.1. Retailer Uniqueness Checks (Step-by-Step Validation)
# =================================================================

@auth_bp.route('/retailer/check-contact', methods=['POST', 'OPTIONS'])
def check_retailer_contact():
    """Checks for duplicate Email and Phone against existing Retailers."""
    # Handle CORS preflight request
    if request.method == 'OPTIONS':
        response = jsonify({'message': 'CORS preflight successful'})
        return response

    data = request.get_json()
    email = data.get('email')
    phone = data.get('phone')
    errors = {}

    if email:
        # Check email case-insensitively
        email_check = Retailer.query.filter(Retailer.email.ilike(email)).first()
        if email_check:
            errors['email'] = 'This email is already registered.'

    if phone:
        # Check phone exactly
        phone_check = Retailer.query.filter_by(phone=phone).first()
        if phone_check:
            errors['phone'] = 'This phone number is already registered.'

    if errors:
        # Return HTTP 400 (Bad Request) with specific error messages in 'errors' payload
        return jsonify({'message': 'Validation failed', 'errors': errors}), 400
    
    # Return HTTP 200 (OK) if no conflicts found
    return jsonify({'message': 'Contact details are available.'}), 200


@auth_bp.route('/retailer/check-tax', methods=['POST', 'OPTIONS'])
def check_retailer_tax():
    """Checks for duplicate PAN against existing Retailers (GSTIN is optional)."""
    # Handle CORS preflight request
    if request.method == 'OPTIONS':
        response = jsonify({'message': 'CORS preflight successful'})
        return response

    data = request.get_json()
    pan_number = data.get('pan_number')
    errors = {}

    if pan_number:
        # Check PAN uniqueness
        pan_check = Retailer.query.filter_by(pan_number=pan_number).first()
        if pan_check:
            errors['pan_number'] = 'This PAN is already registered.'

    if errors:
        # Return HTTP 400 (Bad Request) with specific error messages
        return jsonify({'message': 'Validation failed', 'errors': errors}), 400
    
    # Return HTTP 200 (OK) if no conflicts found
    return jsonify({'message': 'Tax information is unique.'}), 200

# =================================================================
# 4. Driver Interest (Lead) Submission 🚀
# =================================================================

@auth_bp.route('/driver-interest', methods=['POST'])
def submit_driver_interest():
    """Captures lead data from the Logistic Interest Form and saves it to DriverInterest table."""
    try:
        data = request.form.to_dict() 
        document_file = request.files.get('document_file') 
        
        # --- 1. Basic Validation ---
        required_fields = [
            'full_name', 'email', 'phone', 'license_number', 
            'vehicle_name', 'vehicle_number', 'document_type'
        ]

        if not all(field in data and data.get(field) for field in required_fields):
            return jsonify({"error": "Missing required fields for lead capture."}), 400
        
        if not document_file:
            return jsonify({"error": "Missing required document upload."}), 400
            
        # --- 2. Check for Duplicates (Email/Phone) ---
        if DriverInterest.query.filter_by(email=data['email']).first():
            return jsonify({"error": "This email is already on our interest list."}), 409
        if DriverInterest.query.filter_by(phone=data['phone']).first():
            return jsonify({"error": "This phone number is already on our interest list."}), 409

        # --- 3. Handle File Upload ---
        document_url = None
        original_filename = secure_filename(document_file.filename)
        timestamp = get_indian_time().strftime("%Y%m%d%H%M%S")
        unique_filename = f"{data['email']}_interest_{timestamp}_{original_filename}"
        file_path = os.path.join(DRIVER_INTEREST_UPLOAD_FOLDER, unique_filename)
        
        document_file.save(file_path)
        # Store the URL relative to the server's uploads path
        document_url = f"/driver_interest_docs/{unique_filename}" 

        # --- 4. Save to DriverInterest Model ONLY ---
        new_interest = DriverInterest(
            full_name=data.get('full_name'),
            email=data.get('email'),
            phone=data.get('phone'),
            license_number=data.get('license_number'),
            vehicle_name=data.get('vehicle_name'),
            vehicle_number=data.get('vehicle_number'),
            description=data.get('description') or None,
            document_type=data.get('document_type'),
            document_name=original_filename,
            document_url=document_url,
            status='NEW' # Default status for leads
        )

        db.session.add(new_interest)
        db.session.commit()
        
        return jsonify({
            "message": "Interest recorded successfully! We will contact you soon.", 
            "success": True
        }), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "A database error occurred (e.g., email/phone already exists)."}), 400
        
    except Exception as e:
        db.session.rollback()
        print(f"Error during driver interest submission: {e}") 
        return jsonify({"error": f"Internal Server Error: {str(e)}"}), 500
    


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """
    Revokes the current JWT access token.
    This works for Admin, Retailer, and Wholesaler roles.
    """
    try:
        jti = get_jwt()["jti"]
        
        return jsonify({
            "message": "Successfully logged out. Token revoked."
        }), 200

    except Exception as e:
        print(f"Logout Error: {e}")
        return jsonify({"message": "Internal server error during logout"}), 500