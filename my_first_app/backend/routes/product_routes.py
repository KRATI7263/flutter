from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from models import db, Product, Wholesaler, Category, ProductImage, Order, OrderItem, Address
from datetime import datetime, date
from flask_cors import cross_origin
from sqlalchemy.orm import joinedload
import uuid
from sqlalchemy import or_, func, asc, desc
import os

product_bp = Blueprint('products', __name__)

UPLOAD_FOLDER = os.path.join(os.getcwd(), 'uploads', 'product_docs')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# Get all products
@product_bp.route('', methods=['GET', 'OPTIONS'])
@cross_origin(supports_credentials=True)
def get_products():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        wholesaler_id = request.args.get('wholesaler_id')
        
        if wholesaler_id:
            products = Product.query.filter_by(wholesaler_id=wholesaler_id, status='ACTIVE').all()
        else:
            products = Product.query.filter_by(status='ACTIVE').all()
            
        products_list = []
        for product in products:
            # Get primary image
            primary_image = None
            for image in product.images:
                if image.is_primary:
                    primary_image = image.image_url
                    break
            if not primary_image and product.images:
                primary_image = product.images[0].image_url
                
            products_list.append({
                'id': product.product_id,
                'name': product.name,
                'description': product.description,
                'price': float(product.sale_price or product.base_price or 0),
                'stock': product.stock_qty,
                'category': product.category.name if product.category else '',
                'brand': '', 
                'weight': '', 
                'dimensions': '', 
                'image': primary_image or 'https://images.unsplash.com/photo-1560472354-b33ff0c44a43?w=150&h=150&fit=crop',
                'status': product.status,
                'wholesaler_id': product.wholesaler_id,
                'created_at': product.created_at.isoformat() if product.created_at else None,
                'sku': f"SKU{product.product_id:06d}",
                'expiry_date': product.expiry_date.isoformat() if product.expiry_date else None
            })
            
        return jsonify({
            'products': products_list,
            'success': True
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to fetch products',
            'message': str(e)
        }), 500
    
# ---------------------------------------------------------------------
# ✅ NEW ROUTE: Public/Retailer Catalog View (Paginated)
# Endpoint: /api/products/catalog/<wholesaler_id>
# ---------------------------------------------------------------------
@product_bp.route('/catalog/<int:wholesaler_id>', methods=['GET', 'OPTIONS'])
@cross_origin(supports_credentials=True)
# @jwt_required(optional=True) # Optional: Enable if you want to track who is viewing
def get_wholesaler_catalog_paged(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        # 1. Parse Query Params
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 9, type=int) # Default 9 as requested
        search_term = request.args.get('search', '').strip().lower()
        category_filter = request.args.get('category', 'All Products')
        
        offset = (page - 1) * limit
        
        # 2. ✅ NEW: Fetch Wholesaler Details & Address
        wholesaler = Wholesaler.query.options(joinedload(Wholesaler.addresses)).filter_by(wholesaler_id=wholesaler_id).first()

        wholesaler_data = None
        if wholesaler:
            # Extract Address logic
            address_info = {
                'address_line1': '', 'address_line2': '', 'city': '', 'state': '', 'pincode': ''
            }
            if wholesaler.addresses:
                # Prioritize default address, fallback to first
                addr = next((a for a in wholesaler.addresses if a.is_default), wholesaler.addresses[0])
                address_info = {
                    'address_line1': addr.address_line1 or '',
                    'address_line2': addr.address_line2 or '',
                    'city': addr.city or '',
                    'state': addr.state or '',
                    'pincode': addr.pincode or ''
                }

            wholesaler_data = {
                'id': wholesaler.wholesaler_id,
                'name': wholesaler.business_name,
                'phone': wholesaler.phone,
                'email': wholesaler.email,
                **address_info # Merge address fields
            }

        # 2. Build Query (Filter by Wholesaler AND Active Status)
        base_query = db.session.query(Product).join(Category).filter(
            Product.wholesaler_id == wholesaler_id,
            Product.status == 'ACTIVE' 
        )
        
        # 3. Apply Category Filter
        if category_filter != 'All Products':
            base_query = base_query.filter(Category.name == category_filter)

        # 4. Apply Search
        if search_term:
            base_query = base_query.filter(
                or_(
                    func.lower(Product.name).ilike(f'%{search_term}%'),
                    func.lower(Product.description).ilike(f'%{search_term}%')
                )
            )

        # 5. Get Total Count
        total_items = base_query.count()
        
        # 6. Fetch Paged Data
        products = base_query.order_by(Product.created_at.desc()).limit(limit).offset(offset).all()
        
        products_list = []
        for product in products:
            primary_image = next((img.image_url for img in product.images if img.is_primary), None)
            if not primary_image and product.images:
                primary_image = product.images[0].image_url

            products_list.append({
                'id': str(product.product_id),
                'name': product.name,
                'description': product.description,
                'price': float(product.sale_price or product.base_price or 0),
                'stock': product.stock_qty,
                'unit': product.unit,
                'category': product.category.name if product.category else '',
                'image': primary_image or 'https://via.placeholder.com/150',
                'expiry_date': product.expiry_date.isoformat() if product.expiry_date else None,
                'wholesaler_id': product.wholesaler_id
            })
            
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0

        # 7. Get Categories available for this wholesaler (for the filter dropdown)
        # This ensures the filter sidebar only shows categories that actually exist for this wholesaler
        available_categories_query = db.session.query(Category.name).join(Product).filter(
            Product.wholesaler_id == wholesaler_id,
            Product.status == 'ACTIVE'
        ).distinct()
        available_categories = [r[0] for r in available_categories_query.all()]

        return jsonify({
            "success": True,
            "wholesaler": wholesaler_data,
            "data": products_list,
            "categories": ['All Products'] + sorted(available_categories),
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page
        }), 200
        
    except Exception as e:
        print(f"❌ Error fetching catalog: {str(e)}")
        return jsonify({"success": False, "message": str(e)}), 500

# ---------------------------------------------------------------------
# ✅ NEW ROUTE: Get all products for a wholesaler's DASHBOARD (ACTIVE/INACTIVE) 
# ---------------------------------------------------------------------
@product_bp.route('/wholesaler/<int:wholesaler_id>', methods=['GET', 'OPTIONS'])
@cross_origin(supports_credentials=True)
@jwt_required() # Isko secure karna zaroori hai!
def get_all_wholesaler_products_for_management(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    try:
        current_wholesaler_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        if current_user_role != 'wholesaler':
            return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403

        if current_wholesaler_id != wholesaler_id:
            return jsonify({"success": False, "message": "Access denied. Cannot view another user's products."}), 403
    except:
        return jsonify({"success": False, "message": "Authentication failed."}), 401
    
    try:
        products = Product.query.filter_by(wholesaler_id=wholesaler_id).all()
        products_list = []
        for product in products:
            primary_image = None
            for image in product.images:
                if image.is_primary:
                    primary_image = image.image_url
                    break
            if not primary_image and product.images:
                primary_image = product.images[0].image_url
                
            products_list.append({
                 'id': product.product_id,
                 'name': product.name,
                  'description': product.description,
                    'price': float(product.sale_price or product.base_price or 0),
                    'stock': product.stock_qty,
                    'category': product.category.name if product.category else '',
                    'brand': '', 
                      'weight': '',
                        'dimensions': '', 
                          'image': primary_image or 'https://images.unsplash.com/photo-1560472354-b33ff0c44a43?w=150&h=150&fit=crop',
                          'status': product.status,
                          'wholesaler_id': product.wholesaler_id,
                          'created_at': product.created_at.isoformat() if product.created_at else None,
                          'sku': f"SKU{product.product_id:06d}",
                          'expiry_date': product.expiry_date.isoformat() if product.expiry_date else None
                          })
            
        return jsonify({
            'products': products_list,
            'success': True
            }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to fetch products for wholesaler management',
            'message': str(e)
            }), 500

@product_bp.route('', methods=['POST', 'OPTIONS'])
@cross_origin(supports_credentials=True)
@jwt_required()
def add_product():
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        current_wholesaler_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')
        
        if current_user_role != 'wholesaler':
            return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403
        
        data = request.form
        expiry_date_str = data.get('expiry_date')
        expiry_date = None
        if expiry_date_str and expiry_date_str.strip():
            try:
                # Convert date string (e.g., '2026-01-15') to Python date object
                expiry_date = datetime.strptime(expiry_date_str, '%Y-%m-%d').date()
                
                # Validation: Expiry date must be in the future (starting from tomorrow)
                today = date.today()
                if expiry_date <= today:
                    return jsonify({
                        'error': 'Invalid Expiry Date',
                        'message': 'Expiry date must be a future date.'
                    }), 400
                    
            except ValueError:
                return jsonify({
                    'error': 'Invalid Date Format',
                    'message': 'Expiry date must be in YYYY-MM-DD format.'
                }), 400
            
        # --- 2. Handle File Upload (request.files) ---
        product_image_file = request.files.get('product_image') # 'product_image' must match frontend key
        image_url = None
        
        if product_image_file and product_image_file.filename != '':
            if allowed_file(product_image_file.filename):
                # Generate a unique filename
                ext = product_image_file.filename.split('.')[-1]
                unique_filename = f"{uuid.uuid4().hex}.{ext}"
                file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                
                # Save the file to the upload folder
                product_image_file.save(file_path)
                
                # Construct the relative URL 
                image_url = f"/uploads/product_docs/{unique_filename}" 
            else:
                return jsonify({'error': 'Unsupported file type'}), 400
        
        # --- 3. Validate required fields ---
        required_fields = ['name', 'stock_qty', 'unit', 'category_id', 'wholesaler_id']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'error': f'Missing required field: {field}'
                }), 400
        
        # --- 4. Verify foreign keys and convert types ---
        
        # Verify wholesaler exists
        #wholesaler_id = data.get('wholesaler_id')
        wholesaler_id = current_wholesaler_id 
        wholesaler = Wholesaler.query.filter_by(wholesaler_id=wholesaler_id).first()
        if not wholesaler:
            return jsonify({'error': 'Secure Wholesaler ID not found in database'}), 404
        

        # Verify category exists
        category_id = data.get('category_id')
        category = Category.query.filter_by(category_id=category_id).first()
        if not category:
            return jsonify({
                'error': f'Category with ID {category_id} not found'
            }), 404
            
        # --- 5. Create new Product ---
        
        new_product = Product(
            wholesaler_id=int(wholesaler_id),
            category_id=int(category_id),
            name=data['name'],
            description=data.get('description', ''),
            base_price=float(data.get('base_price')) if data.get('base_price') else None,
            sale_price=float(data.get('sale_price')) if data.get('sale_price') else None,
            gst_percent=float(data.get('gst_percent', 0)),
            stock_qty=int(data['stock_qty']),
            unit=data['unit'],
            status=data.get('status', 'ACTIVE'),
            expiry_date=expiry_date
        )
        
        db.session.add(new_product)
        db.session.flush()  # Get the product_id
        
        # --- 6. Add Product Image record ---
        if image_url:
            product_image = ProductImage(
                product_id=new_product.product_id,
                image_url=image_url,
                is_primary=True
            )
            db.session.add(product_image)
            
        db.session.commit()
        
        # --- 7. Prepare Response ---
        response_data = {
            'product': {
                'product_id': new_product.product_id,
                'wholesaler_id': new_product.wholesaler_id,
                'category_id': new_product.category_id,
                'name': new_product.name,
                'description': new_product.description,
                'base_price': float(new_product.base_price) if new_product.base_price else None,
                'sale_price': float(new_product.sale_price) if new_product.sale_price else None,
                'gst_percent': float(new_product.gst_percent),
                'stock_qty': new_product.stock_qty,
                'unit': new_product.unit,
                'status': new_product.status,
                'expiry_date': new_product.expiry_date.isoformat() if new_product.expiry_date else None,
                'image_url': image_url, 
                'created_at': new_product.created_at.isoformat() if new_product.created_at else None
            },
            'message': 'Product added successfully',
            'success': True
        }
        
        return jsonify(response_data), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'error': 'Failed to add product',
            'message': str(e)
        }), 500

# Get single product
@product_bp.route('/<int:product_id>', methods=['GET', 'OPTIONS'])
@cross_origin(supports_credentials=True)
# @jwt_required() 
def get_product(product_id):
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        product = Product.query.filter_by(product_id=product_id).first() 
        
        if not product:
            return jsonify({
                'error': 'Product not found'
            }), 404
            
        primary_image = None
        for image in product.images:
            if image.is_primary:
                primary_image = image.image_url
                break
        if not primary_image and product.images:
            primary_image = product.images[0].image_url
            
        return jsonify({
            'product': {
                'id': product.product_id,
                'name': product.name,
                'description': product.description,
                 'price': float(product.sale_price or product.base_price or 0),
                'stock': product.stock_qty,
                'category': product.category.name if product.category else '',
                'brand': '',
                'weight': '',
                'dimensions': '',
                'image': primary_image or 'https://images.unsplash.com/photo-1560472354-b33ff0c44a43?w=150&h=150&fit=crop',
                 'status': product.status, 
                'wholesaler_id': product.wholesaler_id,
                'created_at': product.created_at.isoformat() if product.created_at else None,
                'sku': f"SKU{product.product_id:06d}",
                'base_price': float(product.base_price) if product.base_price is not None else None, 
            'sale_price': float(product.sale_price) if product.sale_price is not None else None,
            'gst_percent': float(product.gst_percent),                                          
             'unit': product.unit,                                                               
            
            # Use the numerical category ID
            'category_id': product.category_id,                                                
            'expiry_date': product.expiry_date.isoformat() if product.expiry_date else None,
            # Keep category name for display/fallback
            'category': product.category.name if product.category else '', 
            },
            'success': True
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to fetch product',
            'message': str(e)
        }), 500

@product_bp.route('/<int:product_id>', methods=['PUT', 'OPTIONS'])
@cross_origin(supports_credentials=True)
@jwt_required()
def update_product(product_id):
    if request.method == 'OPTIONS':
        return '', 200

    try:
        current_wholesaler_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        if current_user_role != 'wholesaler':
            return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403
        
        # ✅ Handle both JSON and FormData requests
        if request.content_type and 'multipart/form-data' in request.content_type:
            data = request.form.to_dict()
            file = request.files.get('product_image')
        else:
            data = request.get_json() or {}
            file = None

        print("🧾 Incoming data:", data)
        print("📸 File received:", file.filename if file else None)

        product = Product.query.filter_by(product_id=product_id).first()
        if not product:
            return jsonify({'error': 'Product not found'}), 404
        
        if product.wholesaler_id != current_wholesaler_id:
             return jsonify({"error": "Access denied. Product ownership mismatch.", "success": False}), 403
        
        expiry_date_str = data.get('expiry_date')
        new_expiry_date = None
        
        if expiry_date_str and expiry_date_str.strip():
            try:
                new_expiry_date = datetime.strptime(expiry_date_str, '%Y-%m-%d').date()
                today = date.today()
                if new_expiry_date <= today:
                    return jsonify({
                        'error': 'Invalid Expiry Date',
                        'message': 'Expiry date must be a future date.'
                    }), 400
            except ValueError:
                return jsonify({
                    'error': 'Invalid Date Format',
                    'message': 'Expiry date must be in YYYY-MM-DD format.'
                }), 400
        elif expiry_date_str is not None and not expiry_date_str.strip():
            # If the user cleared the field, set the value to None
            new_expiry_date = None
        else:
            # If the field wasn't sent in the request (e.g., JSON PUT without the field), keep the existing value
            new_expiry_date = product.expiry_date


        # ✅ Update fields safely
        product.name = data.get('name', product.name)
        product.description = data.get('description', product.description)
        product.base_price = float(data.get('base_price') or product.base_price or 0)
        product.sale_price = float(data.get('sale_price') or product.sale_price or 0)
        product.gst_percent = float(data.get('gst_percent') or product.gst_percent or 0)
        product.stock_qty = int(data.get('stock_qty') or product.stock_qty or 0)
        product.unit = data.get('unit', product.unit)
        product.category_id = int(data.get('category_id') or product.category_id)
        product.expiry_date = new_expiry_date
        # product.status = data.get('status', product.status)
        new_status = data.get('status', product.status)
        if new_status and new_status.upper() in ['ACTIVE', 'INACTIVE']:
           product.status = new_status.upper()
        else:
           product.status = product.status # Keep existing status if invalid data

        # ✅ Handle image file upload (if provided)
        if file:
            import os, uuid
            from werkzeug.utils import secure_filename

            filename = secure_filename(file.filename)
            unique_name = f"{uuid.uuid4().hex}{os.path.splitext(filename)[1]}"
            upload_dir = os.path.join(os.getcwd(), 'uploads', 'product_docs')
            os.makedirs(upload_dir, exist_ok=True)
            file_path = os.path.join(upload_dir, unique_name)
            file.save(file_path)

            # Save new image record
            ProductImage.query.filter_by(product_id=product_id, is_primary=True).update({'is_primary': False})

            new_image = ProductImage(
                product_id=product_id,
                image_url=f"/uploads/product_docs/{unique_name}",
                is_primary=True
            )
            db.session.add(new_image)

        db.session.commit()

        # ✅ Get latest image
        primary_image = None
        for image in product.images:
            if image.is_primary:
                primary_image = image.image_url
                break

        print(f"✅ Product updated successfully: {product.product_id}")

        return jsonify({
            'product': {
                'id': product.product_id,
                'name': product.name,
                'description': product.description,
                'price': float(product.sale_price or product.base_price or 0),
                'stock': product.stock_qty,
                'category': product.category.name if product.category else '',
                'image': primary_image or 'https://via.placeholder.com/150',
                'status': product.status,
                'wholesaler_id': product.wholesaler_id,
                'created_at': product.created_at.isoformat() if product.created_at else None,
                'expiry_date': product.expiry_date.isoformat() if product.expiry_date else None,
            },
            'message': 'Product updated successfully',
            'success': True
        }), 200

    except Exception as e:
        db.session.rollback()
        print("❌ Update error:", str(e))
        return jsonify({
            'error': 'Failed to update product',
            'message': str(e)
        }), 500


# Get categories
@product_bp.route('/categories', methods=['GET', 'OPTIONS'])
@jwt_required()
@cross_origin(supports_credentials=True)
def get_categories():
    if request.method == 'OPTIONS':
        return '', 200
    
    current_user_role = get_jwt().get('role')
    
    # Allow both 'retailer' and 'wholesaler' roles to access category data
    if current_user_role not in ['retailer', 'wholesaler', 'admin']: 
        return jsonify({"success": False, "message": "Access denied. Login required."}), 403
    # --- END SECURITY CHECK ---
    try:
        categories = Category.query.filter_by(status='ACTIVE').all()
        
        categories_list = []
        for category in categories:
            categories_list.append({
                'id': category.category_id,
                'name': category.name,
                'description': category.description,
                'status': category.status
            })
            
        return jsonify({
            'categories': categories_list,
            'success': True
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Failed to fetch categories',
            'message': str(e)
        }), 500
    

# --- product_routes.py FIX ---

# Delete product (PERMANENT/HARD delete)
@product_bp.route('/<int:product_id>', methods=['DELETE', 'OPTIONS'])
@cross_origin(supports_credentials=True)
@jwt_required()
def delete_product(product_id):
    if request.method == 'OPTIONS':
        return '', 200

    try:
        current_wholesaler_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')
        
        if current_user_role != 'wholesaler':
            return jsonify({"success": False, "message": "Access denied. Wholesaler role required."}), 403
        
        product = Product.query.filter_by(product_id=product_id).first()
        
        if not product:
            return jsonify({'error': 'Product not found'}), 404
        
        if product.wholesaler_id != current_wholesaler_id:
             return jsonify({"error": "Access denied. Product ownership mismatch.", "success": False}), 403
        
        ProductImage.query.filter_by(product_id=product_id).delete()
        
        # 2. Delete the main Product record
        db.session.delete(product)
        
        db.session.commit()
        
        print(f"✅ PERMANENT delete successful for product ID: {product_id}. Record removed from DB.")

        # The response should be a success message
        return jsonify({
            'message': f'Product {product_id} permanently deleted successfully', 
            'success': True
        }), 200

    except Exception as e:
        db.session.rollback()
        print("❌ Permanent delete error:", e)
        if "foreign key constraint" in str(e).lower():
             return jsonify({
                'error': 'Failed to delete product due to existing related data (e.g., cart items, orders)',
                'message': 'Product has dependent records. Delete dependencies first or perform a soft delete.'
            }), 409
        
        return jsonify({
            'error': 'Failed to permanently delete product',
            'message': str(e)
        }), 500
    
# ---------------------------------------------------------------------
# ✅ NEW ROUTE: Get all products for a wholesaler with pagination, search, sort, and filter
# ---------------------------------------------------------------------
@product_bp.route('/wholesaler/<int:wholesaler_id>/paged', methods=['GET', 'OPTIONS'])
@cross_origin(supports_credentials=True)
@jwt_required() 
def get_wholesaler_products_paged(wholesaler_id):
    if request.method == 'OPTIONS':
        return '', 200
    
    current_wholesaler_id = int(get_jwt_identity())
    current_user_role = get_jwt().get('role')

    # Security Check: Role and Ownership
    if current_user_role != 'wholesaler':
        return jsonify({"message": "Access denied. Wholesaler role required.", "data": []}), 403
    if current_wholesaler_id != wholesaler_id:
        return jsonify({"message": "Access denied. Cannot view another user's products.", "data": []}), 403
     
    try:
        # 1. PARSE QUERY PARAMETERS
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        search_term = request.args.get('search', '').strip().lower()
        status_filter = request.args.get('status', 'All').upper() # ACTIVE, INACTIVE, ALL
        category_filter = request.args.get('category', 'All')
        stock_status_filter = request.args.get('stockStatus', 'All') # In Stock, Low Stock, Out of Stock, All
        sort_by = request.args.get('sortBy', 'id') # e.g., 'id', 'name', 'base_price', 'stock_qty'
        sort_direction = request.args.get('sortDirection', 'descending')
        
        offset = (page - 1) * limit
        
        # 2. BUILD BASE QUERY with JOIN
        # Join Product with Category for filtering/sorting by category name
        base_query = db.session.query(Product).join(Category).filter(Product.wholesaler_id == wholesaler_id)
        
      
         
        # 3a. Status Filter
        if status_filter != 'ALL':
            base_query = base_query.filter(Product.status == status_filter)

        # 3b. Category Filter
        if category_filter != 'All':
             # Assuming category is stored by name in Category model's 'name' field
            base_query = base_query.filter(Category.name == category_filter)

        # 3c. Search Term Filter (by Product Name or Description)
        if search_term:
            search_conditions = [
                func.lower(Product.name).ilike(f'%{search_term}%'),
                func.lower(Product.description).ilike(f'%{search_term}%'),
            ]
            base_query = base_query.filter(or_(*search_conditions))
            
        # 3d. ✅ ADD STOCK STATUS FILTER
        if stock_status_filter == 'Out of Stock':
            # Stock is 0
            base_query = base_query.filter(Product.stock_qty == 0)
        elif stock_status_filter == 'Low Stock':
            # Stock is > 0 and < 10
            base_query = base_query.filter(Product.stock_qty > 0, Product.stock_qty < 10)
        elif stock_status_filter == 'In Stock':
            # Stock is >= 10 (or whatever threshold you define for 'In Stock')
            base_query = base_query.filter(Product.stock_qty >= 10)

        # 4. GET TOTAL COUNT
        total_items = db.session.query(func.count()).select_from(base_query.subquery()).scalar() or 0

        # 5. APPLY SORTING
        sort_column = None
        if sort_by == 'name':
            sort_column = Product.name
        elif sort_by == 'base_price':
            sort_column = Product.base_price
        elif sort_by == 'stock_qty':
            sort_column = Product.stock_qty
        # 'id' and 'created_at' typically map to Product.product_id and Product.created_at
        elif sort_by == 'id' or sort_by == 'created_at': 
            sort_column = Product.product_id

        if sort_column:
            direction_func = desc if sort_direction == 'descending' else asc
            base_query = base_query.order_by(direction_func(sort_column))
        else:
            # Default sort (newest first)
            base_query = base_query.order_by(Product.created_at.desc())
            
        # 6. APPLY LIMIT AND OFFSET
        products = base_query.limit(limit).offset(offset).all()
        
        # 7. FORMAT RESULTS
        products_list = []
        for product in products:
            # Check if there are ANY OrderItem records associated with this product_id
            has_orders = db.session.query(OrderItem).filter(OrderItem.product_id == product.product_id).first() is not None
            # Get primary image
            primary_image = next((image.image_url for image in product.images if image.is_primary), None)
            if not primary_image and product.images:
                primary_image = product.images[0].image_url
            
            # Use sale_price if available, otherwise base_price
            price_to_display = float(product.sale_price or product.base_price or 0)

            products_list.append({
                'id': str(product.product_id),
                'name': product.name,
                'description': product.description,
                'price': price_to_display,
                'stock': product.stock_qty,
                'unit': product.unit,
                'category': product.category.name if product.category else '',
                'image': primary_image or 'https://via.placeholder.com/150',
                'status': product.status, # ACTIVE or INACTIVE (uppercase)
                'created_at': product.created_at.isoformat() if product.created_at else None,
                'expiry_date': product.expiry_date.isoformat() if product.expiry_date else None,
                'has_orders': has_orders,
            })
            
        # 8. RETURN FINAL PAGINATED RESPONSE
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0
        
        return jsonify({
            "message": "Products fetched successfully",
            "data": products_list,
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page
        }), 200
        
    except Exception as e:
        print(f"❌ Error fetching paginated wholesaler products: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "message": "Internal server error while fetching products",
            "error": str(e)
        }), 500