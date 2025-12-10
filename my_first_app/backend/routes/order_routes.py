# backend/routes/order_routes.py

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from models import db, Order, OrderItem, Cart, CartItem, Product, Address, Retailer, Wholesaler, get_indian_time, SaleInvoice, SaleInvoiceItem, Payment
from decimal import Decimal
from sqlalchemy.orm import joinedload
from sqlalchemy import or_, func, asc, desc

order_bp = Blueprint('order_bp', __name__)

def serialize_address(address):
    """Helper to serialize the Address object."""
    if not address:
        return None
    return {
        'full_name': address.full_name if hasattr(address, 'full_name') else address.shop_name, # Fallback to shop_name for full_name
        'address_line1': address.address_line1,
        'address_line2': address.address_line2,
        'city': address.city,
        'state': address.state,
        'pincode': address.pincode,
        'country': 'India', # Assuming India for all
    }


# Helper function to generate a unique invoice number (You'll need to implement this)
def generate_unique_invoice_number(wholesaler_id):
    """
    Generate a unique, sequential invoice number, possibly tied to the wholesaler.
    This is a placeholder and should be implemented robustly in a real system.
    """
    # Example placeholder: WID-YYYYMMDD-COUNT
    import datetime
    today = datetime.date.today().strftime('%Y%m%d')
    count = SaleInvoice.query.count() + 1
    return f"INV-{wholesaler_id}-{today}-{count:05d}" 

# Assuming Order has a method or logic to calculate totals similar to what's implied:
# Order.calculate_totals() should calculate sub_total, gst_total, and total_amount on the Order object.

@order_bp.route('/', methods=['POST'])
@jwt_required() # Uncomment this once you implement JWT in the frontend request headers
def create_order():
    """
    Creates one or more orders from a retailer's carts (one order per wholesaler cart),
    creates corresponding invoices and pending payments, and clears the corresponding carts.
    """
    try:
        retailer_id_str = get_jwt_identity() 
        retailer_id = int(retailer_id_str)

        current_user_role = get_jwt().get('role')
        
        # 3. Verify the user is a retailer
        if current_user_role != 'retailer':
            return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403

        data = request.get_json()
        #retailer_id = data.get('retailer_id')
        shipping_address_id = data.get('shipping_address_id')
        payment_method = data.get('payment_method', 'CASH') # Defaulting to 'CASH' for payment_method

        if not retailer_id or not shipping_address_id:
            return jsonify({"message": "Missing required fields (retailer_id, shipping_address_id)", "success": False}), 400

        # 1. Fetch all carts for the retailer
        retailer_carts = Cart.query.filter_by(retailer_id=retailer_id).all()
        if not retailer_carts:
            return jsonify({"message": "Cart is empty.", "success": False}), 400
        
        # 2. Validate shipping address
        shipping_address = Address.query.filter_by(address_id=shipping_address_id).first()
        if not shipping_address:
            return jsonify({"message": "Invalid shipping address ID.", "success": False}), 400

        created_order_ids = []
        primary_order_id = None
        
        # 3. Create an Order, SaleInvoice, and Payment for each Cart
        for cart in retailer_carts:
            wholesaler_id = cart.wholesaler_id
            
            # --- Order Creation (Existing Logic) ---
            new_order = Order(
                retailer_id=retailer_id,
                wholesaler_id=wholesaler_id,
                order_status='PENDING',
                payment_method=payment_method,
                delivery_address_id=shipping_address_id,
                created_at=get_indian_time()
            )
            db.session.add(new_order)
            db.session.flush() # Flush to get the new_order.order_id

            # --- SaleInvoice Creation ---
            new_invoice = SaleInvoice(
                order_id=new_order.order_id,
                retailer_id=retailer_id,
                wholesaler_id=wholesaler_id,
                invoice_number=generate_unique_invoice_number(wholesaler_id),
                created_at=get_indian_time()
            )
            db.session.add(new_invoice)
            db.session.flush() # Flush to get the new_invoice.invoice_id

            # Variables to track totals for Order/Invoice
            total_sub_total = 0
            total_gst_total = 0
            
            # 4. Move CartItems to OrderItems AND SaleInvoiceItems
            for cart_item in cart.items:
                product = Product.query.get(cart_item.product_id)

                if not product:
                    # Should not happen in a production system, but handles deleted products
                    continue
                
                quantity = cart_item.quantity

                # 🛑 CRITICAL: STOCK DEDUCTION LOGIC START 🛑
                
                # 1. Stock Check (Highly recommended)
                if product.stock_qty < quantity:
                    db.session.rollback()
                    return jsonify({
                        "message": f"Insufficient stock ({product.stock_qty}) for product: {product.name}",
                        "success": False
                    }), 409 # 409 Conflict / Out of Stock
                
                # 2. Deduct the stock
                product.stock_qty -= quantity
                db.session.add(product)
                
                final_price = product.sale_price if product.sale_price is not None else product.base_price
                
                # Calculate line item totals
                price_excl_gst = final_price
                quantity = cart_item.quantity
                gst_percent = cart_item.gst_percent_at_add
                
                # Base price * Quantity
                sub_total_item = price_excl_gst * quantity 
                
                # GST Calculation: (Sub Total * GST Percent) / 100
                gst_amount_item = (sub_total_item * gst_percent) / 100
                
                # Total Price (Base + GST)
                total_price_item = sub_total_item + gst_amount_item
                
                total_sub_total += sub_total_item
                total_gst_total += gst_amount_item
                
                # Create OrderItem
                new_order_item = OrderItem(
                    order_id=new_order.order_id,
                    product_id=cart_item.product_id,
                    quantity=quantity,
                    price=price_excl_gst, # Price *per unit* excluding GST
                    gst_percent=gst_percent,
                    created_at=get_indian_time()
                )
                db.session.add(new_order_item)
                
                # Create SaleInvoiceItem
                new_invoice_item = SaleInvoiceItem(
                    invoice_id=new_invoice.invoice_id,
                    product_id=cart_item.product_id,
                    quantity=quantity,
                    price=price_excl_gst,      # Price *per unit* excluding GST
                    gst_percent=gst_percent,
                    gst_amount=gst_amount_item,
                    total_price=total_price_item, # Total price for this line item including GST
                    created_at=get_indian_time()
                )
                db.session.add(new_invoice_item)
            
            # 5. Calculate Order Totals and Update Invoice Totals
            new_order.calculate_totals() # Assuming this method sets the totals on the Order object

            # Update SaleInvoice totals using the calculated values (or recalculate if needed)
            # Assuming Order.calculate_totals() sets order.sub_total and order.gst_total
            new_invoice.sub_total = new_order.sub_total
            new_invoice.gst_total = new_order.gst_total
            new_invoice.total_amount = new_order.total_amount
            
            # --- Payment Creation ---
            # Create a PENDING payment record for the full amount
            new_payment = Payment(
                invoice_id=new_invoice.invoice_id,
                payment_method=payment_method, # Uses the method provided in the request
                payment_status='PENDING',      # Payment is pending upon order creation
                amount_paid=new_invoice.total_amount, # Amount expected to be paid
                payment_date=get_indian_time() # This date might be updated on actual payment
            )
            db.session.add(new_payment)
            
            created_order_ids.append(new_order.order_id)
            if primary_order_id is None:
                primary_order_id = new_order.order_id

            # 6. Delete the Cart
            db.session.delete(cart)

        db.session.commit()

        return jsonify({
            "message": f"Successfully placed {len(created_order_ids)} order(s) and generated invoices/payments.", 
            "order_id": primary_order_id, 
            "success": True
        }), 201

    except Exception as e:
        db.session.rollback()
        #print(f"Error creating order and related records: {str(e)}")
        # In a production environment, log the full traceback for debugging
        return jsonify({"message": f"Failed to create order: {str(e)}", "success": False}), 500

@order_bp.route('/<int:order_id>', methods=['GET'])
@jwt_required() # Uncomment this once you implement JWT in the frontend request headers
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
        
        order = Order.query.get(order_id)
        if not order:
            return jsonify({"message": "Order not found."}), 404

        # 1. Get Address Details
        address = Address.query.get(order.delivery_address_id)
        address_details = serialize_address(address)
        
        # We need to manually populate full_name and phone for the address serializer 
        # since it's a generic Address table. Let's fetch it from the Retailer 
        # or assume the Address table has full_name/phone for retailers.
        # For simplicity, let's inject retailer's info if address is generic
        retailer = Retailer.query.get(order.retailer_id)
        if address_details and not address_details.get('full_name'):
             address_details['full_name'] = retailer.full_name
             address_details['phone'] = retailer.phone # Assuming phone is a field on Retailer or Address

        # 2. Get Item Details
        items_details = []
        for item in order.items:
            product = Product.query.get(item.product_id)
            
            # Calculate total_price for the line item including GST
            line_total = item.price * Decimal(item.quantity) + item.gst_amount
            
            items_details.append({
                'product_name': product.name if product else "Unknown Product",
                'quantity': item.quantity,
                'total_price': float(line_total), # Send as float for JSON serialization
                'product_image_url': product.images[0].image_url if product and product.images else None,
            })
            
        # 3. Construct Final Response
        response_data = {
            'order_id': order.order_id,
            'order_date': order.created_at.strftime('%d %B %Y at %I:%M %p') if order.created_at else 'N/A',
            'order_status': order.order_status,
            'payment_method': order.payment_method,
            'payment_status': 'pending', # Assuming all COD orders start as PENDING
            'subtotal': float(order.sub_total),
            'shipping': 0.0, # Assuming free shipping for now
            'total_amount': float(order.total_amount),
            'delivery_address': address_details,
            'items': items_details,
            'wholesaler_name': order.wholesaler.business_name
        }

        return jsonify(response_data), 200

    except Exception as e:
        #print(f"Error fetching order details: {str(e)}")
        return jsonify({"message": f"Failed to fetch order details: {str(e)}", "order": None}), 500




# ✅ NEW ROUTE: Get all orders for a retailer
@order_bp.route('/retailer/<int:retailer_id>', methods=['GET'])
@jwt_required() # Uncomment this once you implement JWT in the frontend request headers
def get_retailer_orders(retailer_id):
    """
    Fetches all orders for a specific retailer.
    """
    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')

        # 1. Role Check
        if current_user_role != 'retailer':
            return jsonify({"message": "Access denied. Retailer role required.", "success": False}), 403

        # 2. Ownership Check (Crucial: Prevents a retailer from accessing another's orders)
        if current_retailer_id != retailer_id:
            return jsonify({"message": "Access denied. Cannot view other retailer's orders.", "success": False}), 403
        
        # Get all orders for the retailer, ordered by latest first
        orders = Order.query.filter_by(retailer_id=retailer_id).order_by(Order.created_at.desc()).all()
        
        #print(f"🔍 Found {len(orders)} orders")
        
        if not orders:
            return jsonify({
                "message": "No orders found for this retailer.", 
                "orders": []
            }), 200
        
        orders_list = []
        for order in orders:
            #print(f"Processing order ID: {order.order_id}")
            
            # Get wholesaler name safely
            wholesaler_name = "Unknown Wholesaler"
            if order.wholesaler:
                wholesaler_name = order.wholesaler.business_name
            elif hasattr(order, 'wholesaler_id') and order.wholesaler_id:
                # Try to fetch wholesaler if relationship doesn't exist
                wholesaler = Wholesaler.query.get(order.wholesaler_id)
                if wholesaler:
                    wholesaler_name = wholesaler.business_name
            
            # Count total items in the order
            items_count = 0
            if order.items:
                items_count = sum(item.quantity for item in order.items)
            
            # ✅ FIX: Safely access tracking_number (check if attribute exists)
            tracking_number = None
            if hasattr(order, 'tracking_number'):
                tracking_number = order.tracking_number
            
            # Format order data
            order_data = {
                'order_id': order.order_id,
                'order_number': f"ORD-{order.order_id:06d}",
                'order_date': order.created_at.isoformat() if order.created_at else None,
                'order_status': order.order_status or 'PENDING',
                'total_amount': float(order.total_amount) if order.total_amount else 0.0,
                'items_count': items_count,
                'wholesaler_name': wholesaler_name,
                'estimated_delivery': None,
                'tracking_number': tracking_number  # ✅ Now safe
            }
            orders_list.append(order_data)
        
        #print(f"✅ Returning {len(orders_list)} orders")
        return jsonify({
            "message": "Orders fetched successfully",
            "orders": orders_list,
            "count": len(orders_list)
        }), 200
        
    except Exception as e:
        #print(f"❌ Error fetching retailer orders: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "message": "Internal server error",
            "error": str(e)
        }), 500

# ✅ MODIFIED ROUTE: Get all orders for a retailer with pagination, search, sort
@order_bp.route('/retailer/<int:retailer_id>/paged', methods=['GET']) # 👈 NEW ENDPOINT for paginated data
@jwt_required() 
def get_retailer_orders_paged(retailer_id):
    """
    Fetches orders for a specific retailer with server-side filtering, sorting, and pagination.
    
    Expected Query Params: page, limit, search, status, sortBy, sortDirection
    """
    try:
        current_retailer_id = int(get_jwt_identity())
        current_user_role = get_jwt().get('role')
        
        # 1. Role Check
        if current_user_role != 'retailer':
            return jsonify({"message": "Access denied. Retailer role required.", "data": []}), 403
        
        # 2. Ownership Check (Crucial)
        if current_retailer_id != retailer_id:
            return jsonify({"message": "Access denied. Cannot view other retailer's orders.", "data": []}), 403
        

        # 1. PARSE QUERY PARAMETERS
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        search_term = request.args.get('search', '').strip().lower()
        status_filter = request.args.get('status', 'All').upper() # PENDING, CONFIRMED, etc., or ALL
        
        sort_by = request.args.get('sortBy', 'id') # e.g., 'id', 'wholesaler_name', 'total_amount'
        sort_direction = request.args.get('sortDirection', 'descending')
        
        offset = (page - 1) * limit
        
        # 2. BUILD BASE QUERY with JOIN
        # Join Order with Wholesaler to allow filtering/sorting by wholesaler name
        base_query = db.session.query(Order).join(Wholesaler).filter(Order.retailer_id == retailer_id)
        
        # 3. APPLY FILTERING
        
        # 3a. Status Filter
        if status_filter != 'ALL':
            base_query = base_query.filter(Order.order_status == status_filter)

        # 3b. Search Term Filter (by Order ID or Wholesaler Name)
        if search_term:
            search_conditions = [
                # Search by Order ID (cast to string)
                func.cast(Order.order_id, db.String).ilike(f'%{search_term}%'),
                # Search by Wholesaler Business Name
                func.lower(Wholesaler.business_name).ilike(f'%{search_term}%'),
            ]
            base_query = base_query.filter(or_(*search_conditions))
            
        # 4. GET TOTAL COUNT (Crucial for pagination metadata)
        # Use a subquery to get the count of the filtered results
        total_items = db.session.query(func.count()).select_from(base_query.subquery()).scalar() or 0

        # 5. APPLY SORTING
        sort_column = None
        if sort_by == 'wholesaler_name':
            sort_column = Wholesaler.business_name
        elif sort_by == 'total_amount':
            sort_column = Order.total_amount
        # 'id' and 'order_date' typically map to Order.order_id and Order.created_at
        elif sort_by == 'id' or sort_by == 'order_date': 
            sort_column = Order.order_id # Using order_id for primary ID/Date sort. Order.created_at could also be used.

        if sort_column:
            direction_func = desc if sort_direction == 'descending' else asc
            base_query = base_query.order_by(direction_func(sort_column))
        else:
            # Default sort (newest first)
            base_query = base_query.order_by(Order.created_at.desc())
            
        # 6. APPLY LIMIT AND OFFSET
        orders = base_query.limit(limit).offset(offset).all()
        
        # 7. FORMAT RESULTS
        orders_list = []
        for order in orders:
            # Safely get wholesaler name
            wholesaler_name = order.wholesaler.business_name if order.wholesaler else 'Unknown Wholesaler'
            
            # Count total items in the order
            items_count = sum(item.quantity for item in order.items) if order.items else 0
            
            # Safely access tracking_number
            tracking_number = getattr(order, 'tracking_number', None)
            estimated_delivery = getattr(order, 'estimated_delivery', None)
            
            orders_list.append({
                'id': str(order.order_id),
                'order_number': f"ORD-{order.order_id:06d}",
                'order_date': order.created_at.isoformat() if order.created_at else None,
                'order_status': order.order_status or 'PENDING',
                'total_amount': float(order.total_amount) if order.total_amount else 0.0,
                'items_count': items_count,
                'wholesaler_name': wholesaler_name,
                'estimated_delivery': estimated_delivery.isoformat() if estimated_delivery else None,
                'tracking_number': tracking_number
            })
            
        # 8. RETURN FINAL PAGINATED RESPONSE
        total_pages = (total_items + limit - 1) // limit if limit > 0 else 0
        
        return jsonify({
            "message": "Orders fetched successfully",
            "data": orders_list,
            "totalItems": total_items,
            "totalPages": total_pages,
            "currentPage": page
        }), 200
        
    except Exception as e:
        #print(f"❌ Error fetching paginated retailer orders: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "message": "Internal server error while fetching orders",
            "error": str(e)
        }), 500

# ⚠️ NOTE: The original `get_retailer_orders` route at `/retailer/<int:retailer_id>` is now redundant 
# if the frontend exclusively uses the new paginated route. You can choose to remove it 
# or keep it as a fallback for non-paginated fetchers. 
# For this exercise, I recommend keeping it as is, and ONLY using the new route.