# from flask_sqlalchemy import SQLAlchemy
# from datetime import datetime
# import pytz
# from sqlalchemy import Enum, DECIMAL, Boolean, ForeignKey, Text, String, Integer
# from decimal import Decimal
# from sqlalchemy.orm import relationship, foreign
# from werkzeug.security import generate_password_hash, check_password_hash



# db = SQLAlchemy()

# # Indian timezone
# indian_tz = pytz.timezone('Asia/Kolkata')

# def get_indian_time():
#     return datetime.now(indian_tz)

# # -----------------------------
# # 1. Roles & Authentication
# # -----------------------------

# class SuperAdmin(db.Model):
#     __tablename__ = 'super_admins'

#     admin_id = db.Column(db.Integer, primary_key=True)
#     full_name = db.Column(db.String(100), nullable=False)
#     email = db.Column(db.String(100), unique=True, nullable=False)
#     phone = db.Column(db.String(15), unique=True, nullable=False)
#     password_hash = db.Column(db.String(255), nullable=False) 
#     profile_image = db.Column(db.String(255))
#     status = db.Column(Enum('ACTIVE', 'INACTIVE', name='superadmin_status'), default='ACTIVE')
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
#     def set_password(self, password):
#         self.password_hash = generate_password_hash(password)
#     def check_password(self, password):
#         return check_password_hash(self.password_hash, password)

# class Wholesaler(db.Model):
#     __tablename__ = 'wholesalers'

#     wholesaler_id = db.Column(db.Integer, primary_key=True)
#     full_name = db.Column(db.String(100), nullable=False)
#     business_name = db.Column(db.String(150), nullable=False)
#     email = db.Column(db.String(100), unique=True, nullable=False)
#     phone = db.Column(db.String(15), unique=True, nullable=False)
#     password_hash = db.Column(db.String(255), nullable=False)
#     gst_number = db.Column(db.String(20))
#     business_type = db.Column(db.String(50)) # Added 'business_type'
#     pan_number = db.Column(db.String(10), unique=True)
#     business_license = db.Column(db.String(255))
#     profile_image = db.Column(db.String(255))
#     status = db.Column(Enum('PENDING','ACTIVE','INACTIVE','SUSPENDED','REJECTED', 'TERMINATED', name='wholesaler_status'), default='PENDING')
#     rejection_remark = db.Column(Text)  
#     status_updated_at = db.Column(db.DateTime, default=get_indian_time)  
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)

#     def set_password(self, password):
#         self.password_hash = generate_password_hash(password)
#     def check_password(self, password):
#         return check_password_hash(self.password_hash, password)
    
#     products = relationship("Product", back_populates="wholesaler")
#     addresses = relationship(
#         "Address",
#         back_populates="wholesaler",
#         primaryjoin="and_(Wholesaler.wholesaler_id==foreign(Address.user_id), foreign(Address.user_type)=='WHOLESALER')",
#         overlaps="addresses",
#         cascade="all, delete-orphan"
#     )
#     orders = relationship("Order", back_populates="wholesaler")
#     documents = relationship("WholesalerDocument", back_populates="wholesaler", cascade="all, delete-orphan" ) 
#     carts = relationship("Cart", back_populates="wholesaler")
#     wishlists = relationship("Wishlist", back_populates="wholesaler")

# class Retailer(db.Model):
#     __tablename__ = 'retailers'

#     retailer_id = db.Column(db.Integer, primary_key=True)
#     full_name = db.Column(db.String(100), nullable=False)
#     shop_name = db.Column(db.String(150), nullable=False)
#     email = db.Column(db.String(100), unique=True, nullable=False)
#     phone = db.Column(db.String(15), unique=True, nullable=False)
#     password_hash = db.Column(db.String(255), nullable=False)
#     gst_number = db.Column(db.String(20))
#     pan_number = db.Column(db.String(10), unique=True) # Added 'pan_number'
#     business_type = db.Column(db.String(50)) # Added 'business_type'
#     category_preference = db.Column(db.String(255))
#     profile_image = db.Column(db.String(255))
#     status = db.Column(Enum('PENDING','ACTIVE','INACTIVE','SUSPENDED','REJECTED', 'TERMINATED', name='retailer_status'), default='PENDING')
#     rejection_remark = db.Column(Text)  
#     status_updated_at = db.Column(db.DateTime, default=get_indian_time)
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
#     def set_password(self, password):
#         self.password_hash = generate_password_hash(password)
#     def check_password(self, password):
#         return check_password_hash(self.password_hash, password)
#     addresses = relationship(
#         "Address",
#         back_populates="retailer",
#         primaryjoin="and_(Retailer.retailer_id==foreign(Address.user_id), foreign(Address.user_type)=='RETAILER')",
#         overlaps="addresses", 
#         cascade="all, delete-orphan"
#     )
#     orders = relationship("Order", back_populates="retailer")
#     documents = relationship("RetailerDocument", back_populates="retailer", cascade="all, delete-orphan")  
#     carts = relationship("Cart", back_populates="retailer")
#     wishlists = relationship("Wishlist", back_populates="retailer", cascade="all, delete-orphan")

# class WholesalerDocument(db.Model):
#     __tablename__ = 'wholesaler_documents'

#     document_id = db.Column(db.Integer, primary_key=True)
#     wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
#     document_type = db.Column(Enum('GST_CERTIFICATE', 'BUSINESS_LICENSE', 'PAN_CARD', 'AADHAAR_CARD', name='wholesaler_document_type'), nullable=False)
#     document_name = db.Column(db.String(255), nullable=False)
#     document_url = db.Column(db.String(500), nullable=False)
#     verified_by_admin_id = db.Column(db.Integer, db.ForeignKey('super_admins.admin_id'), nullable=True) 
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
#     wholesaler = relationship("Wholesaler", back_populates="documents")
#     verified_by_admin = relationship("SuperAdmin", foreign_keys=[verified_by_admin_id]) 

# # -----------------------------
# # Retailer Document Upload Table
# # -----------------------------
# class RetailerDocument(db.Model):
#     __tablename__ = 'retailer_documents'

#     document_id = db.Column(db.Integer, primary_key=True)
#     retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)
#     document_type = db.Column(Enum('GST_CERTIFICATE', 'PAN_CARD', 'AADHAAR_CARD', name='retailer_document_type'), nullable=False)
#     document_name = db.Column(db.String(255), nullable=False)
#     document_url = db.Column(db.String(500), nullable=False)
#     verified_by_admin_id = db.Column(db.Integer, db.ForeignKey('super_admins.admin_id'), nullable=True)
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
#     retailer = relationship("Retailer", back_populates="documents")
#     verified_by_admin = relationship("SuperAdmin", foreign_keys=[verified_by_admin_id])

# class DeliveryPartner(db.Model):
#     __tablename__ = 'delivery_partners'

#     driver_id = db.Column(db.Integer, primary_key=True)
#     full_name = db.Column(db.String(100), nullable=False)
#     email = db.Column(db.String(100), unique=True, nullable=False)
#     phone = db.Column(db.String(15), unique=True, nullable=False)
#     password_hash = db.Column(db.String(255), nullable=False)
#     vehicle_number = db.Column(db.String(20), nullable=False)
#     license_number = db.Column(db.String(50), nullable=False)
#     availability_status = db.Column(Enum('AVAILABLE','ON_DELIVERY','OFFLINE', name='driver_availability'), default='AVAILABLE')
#     total_deliveries = db.Column(db.Integer, default=0)
#     #rating = db.Column(DECIMAL(3,2))
#     profile_image = db.Column(db.String(255))
#     status = db.Column(Enum('PENDING','ACTIVE','INACTIVE','REJECTED', name='driver_status'), default='PENDING')
#     rejection_remark = db.Column(Text)  
#     status_updated_at = db.Column(db.DateTime, default=get_indian_time) 
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     orders = relationship("Order", back_populates="delivery_partner")
#     tracking = relationship("OrderTracking", back_populates="driver")
   
#     documents = db.relationship(
#         'DeliveryDocuments',
#         backref='partner',
#         lazy=True,
#         cascade='all, delete-orphan'
#     )
# # -----------------------------
# # 2. Address Table
# # -----------------------------

# class Address(db.Model):
#     __tablename__ = 'addresses'

#     address_id = db.Column(db.Integer, primary_key=True)
#     user_type = db.Column(Enum('WHOLESALER','RETAILER', name='address_user_type'), nullable=False)
#     user_id = db.Column(db.Integer, nullable=False)
#     full_name = db.Column(db.String(100)) # Added full_name column
#     phone = db.Column(db.String(15))
#     shop_name = db.Column(db.String(150))
#     address_line1 = db.Column(db.String(255))
#     address_line2 = db.Column(db.String(255))
#     city = db.Column(db.String(50))
#     state = db.Column(db.String(50))
#     pincode = db.Column(db.String(10))
#     latitude = db.Column(DECIMAL(10,8))
#     longitude = db.Column(DECIMAL(11,8))
#     is_default = db.Column(Boolean, default=False)
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     wholesaler = relationship(
#         "Wholesaler",
#         back_populates="addresses",
#         foreign_keys=[user_id],
#         primaryjoin="and_(Address.user_id==Wholesaler.wholesaler_id, Address.user_type=='WHOLESALER')",
#         overlaps="addresses" 
#     )
#     retailer = relationship(
#         "Retailer",
#         back_populates="addresses",
#         foreign_keys=[user_id],
#         primaryjoin="and_(Address.user_id==Retailer.retailer_id, Address.user_type=='RETAILER')",
#         overlaps="addresses,wholesaler" 
#     )
# # -----------------------------
# # 3. Product Management
# # -----------------------------

# class Category(db.Model):
#     __tablename__ = 'categories'

#     category_id = db.Column(db.Integer, primary_key=True)
#     name = db.Column(db.String(100), nullable=False)
#     description = db.Column(db.Text)
#     status = db.Column(Enum('ACTIVE','INACTIVE', name='category_status'), default='ACTIVE')
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     products = relationship("Product", back_populates="category")

# class Product(db.Model):
#     __tablename__ = 'products'

#     product_id = db.Column(db.Integer, primary_key=True)
#     wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
#     category_id = db.Column(db.Integer, db.ForeignKey('categories.category_id'), nullable=False)
#     name = db.Column(db.String(150), nullable=False)
#     description = db.Column(db.Text)
#     base_price = db.Column(DECIMAL(10,2))      
#     sale_price = db.Column(DECIMAL(10,2))     
#     gst_percent = db.Column(DECIMAL(5,2), default=0) 
#     stock_qty = db.Column(db.Integer)
#     unit = db.Column(db.String(20))
#     expiry_date = db.Column(db.Date)
#     status = db.Column(Enum('ACTIVE','INACTIVE', name='product_status'), default='ACTIVE')
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     wholesaler = relationship("Wholesaler", back_populates="products")
#     category = relationship("Category", back_populates="products")
#     images = relationship("ProductImage", back_populates="product")
#     order_items = relationship("OrderItem", back_populates="product")
#     @property
#     def total_price(self):
#         """
#         Returns the final price including GST
#         """
#         if self.sale_price is None:
#             price = self.base_price
#         else:
#             price = self.sale_price
#         return price + (price * self.gst_percent / 100)
    
#     wishlist_items = relationship("WishlistItem", back_populates="product")
    
# class ProductImage(db.Model):
#     __tablename__ = 'product_images'

#     image_id = db.Column(db.Integer, primary_key=True)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
#     image_url = db.Column(db.String(255))
#     is_primary = db.Column(Boolean, default=False)
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     product = relationship("Product", back_populates="images")

# class ProductReview(db.Model):
#     __tablename__ = 'product_reviews'

#     review_id = db.Column(db.Integer, primary_key=True)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
#     retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)  
#     rating = db.Column(db.Integer, nullable=False) 
#     review_text = db.Column(db.Text)
#     status = db.Column(Enum('PENDING', 'APPROVED', 'REJECTED', name='review_status'), default='PENDING')
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     product = relationship("Product")
#     retailer = relationship("Retailer")

# class ProductReviewImage(db.Model):
#     __tablename__ = 'product_review_images'

#     image_id = db.Column(db.Integer, primary_key=True)
#     review_id = db.Column(db.Integer, db.ForeignKey('product_reviews.review_id'), nullable=False)
#     image_url = db.Column(db.String(255), nullable=False)
#     is_primary = db.Column(Boolean, default=False)
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     review = relationship("ProductReview")

# # -----------------------------
# # 4. Order Management
# # -----------------------------

# class Order(db.Model):
#     __tablename__ = 'orders'

#     order_id = db.Column(db.Integer, primary_key=True)
#     retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)
#     wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
#     driver_id = db.Column(db.Integer, db.ForeignKey('delivery_partners.driver_id'))
#     order_status = db.Column(Enum('PENDING','CONFIRMED','SHIPPED','OUT_FOR_DELIVERY','DELIVERED','CANCELLED','PICK_UP_READY', name='order_status'), default='PENDING')
#     payment_method = db.Column(Enum('COD', name='payment_method'), default='COD')
#     sub_total = db.Column(DECIMAL(10,2), default=0) 
#     gst_total = db.Column(DECIMAL(10,2), default=0)  
#     total_amount = db.Column(DECIMAL(10,2), default=0)  
#     delivery_address_id = db.Column(db.Integer, db.ForeignKey('addresses.address_id'), nullable=False)
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
#     retailer = relationship("Retailer", back_populates="orders")
#     wholesaler = relationship("Wholesaler", back_populates="orders")
#     delivery_partner = relationship("DeliveryPartner", back_populates="orders")
#     delivery_address = relationship("Address")
#     items = relationship("OrderItem", back_populates="order")
#     tracking = relationship("OrderTracking", back_populates="order")
#     def calculate_totals(self):
#         """
#         Compute sub_total, gst_total, and total_amount for the order
#         """
#         sub_total = Decimal('0.00')
#         gst_total = Decimal('0.00')
#         total_amount = Decimal('0.00')
#         for item in self.items:
#             item.calculate_line_totals()
#             sub_total += item.price * item.quantity
#             gst_total += item.gst_amount
#             total_amount += item.total_price
#         self.sub_total = sub_total.quantize(Decimal('0.01'))
#         self.gst_total = gst_total.quantize(Decimal('0.01'))
#         self.total_amount = total_amount.quantize(Decimal('0.01'))

# class OrderItem(db.Model):
#     __tablename__ = 'order_items'

#     order_item_id = db.Column(db.Integer, primary_key=True)
#     order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
#     quantity = db.Column(db.Integer, nullable=False, default=1)
#     price = db.Column(DECIMAL(10,2))       
#     gst_percent = db.Column(DECIMAL(5,2))  
#     gst_amount = db.Column(DECIMAL(10,2))  
#     total_price = db.Column(DECIMAL(10,2))  
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     order = relationship("Order", back_populates="items")
#     product = relationship("Product", back_populates="order_items")
#     def calculate_line_totals(self):
#         """
#         Calculate price, GST, and total for this order item.
#         """
#         if self.product.sale_price is not None:
#             self.price = Decimal(self.product.sale_price)
#         else:
#             self.price = Decimal(self.product.base_price)
#         self.gst_percent = Decimal(self.product.gst_percent or 0)
#         self.gst_amount = (self.price * Decimal(self.quantity) * self.gst_percent / 100).quantize(Decimal('0.01'))
#         self.total_price = (self.price * Decimal(self.quantity) + self.gst_amount).quantize(Decimal('0.01'))

# class OrderTracking(db.Model):
#     __tablename__ = 'order_tracking'

#     tracking_id = db.Column(db.Integer, primary_key=True)
#     order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
#     driver_id = db.Column(db.Integer, db.ForeignKey('delivery_partners.driver_id'), nullable=False)
#     status = db.Column(Enum('ASSIGNED','ARRIVED_AT_WHOLESALER','PICKED_UP','OUT_FOR_DELIVERY','DELIVERED', name='tracking_status'))
#     location_lat = db.Column(DECIMAL(10,8))
#     location_lng = db.Column(DECIMAL(11,8))
#     timestamp = db.Column(db.DateTime, default=get_indian_time)
#     order = relationship("Order", back_populates="tracking")
#     driver = relationship("DeliveryPartner", back_populates="tracking")

# # -----------------------------
# # 5. Notifications
# # -----------------------------

# class Notification(db.Model):
#     __tablename__ = 'notifications'

#     notification_id = db.Column(db.Integer, primary_key=True)
#     recipient_type = db.Column(Enum('SUPER_ADMIN','WHOLESALER','RETAILER','DELIVERY_PARTNER', name='notification_recipient_type'), nullable=False)
#     recipient_id = db.Column(db.Integer, nullable=False)
#     title = db.Column(db.String(100))
#     message = db.Column(db.Text)
#     is_read = db.Column(Boolean, default=False)
#     created_at = db.Column(db.DateTime, default=get_indian_time)

# # -----------------------------
# # 6. Payment
# # -----------------------------

# class SaleInvoice(db.Model):
#     __tablename__ = 'sale_invoices'

#     invoice_id = db.Column(db.Integer, primary_key=True)
#     order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
#     retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)
#     wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
#     invoice_number = db.Column(db.String(50), unique=True, nullable=False) 
#     sub_total = db.Column(DECIMAL(10,2), default=0)
#     gst_total = db.Column(DECIMAL(10,2), default=0)
#     total_amount = db.Column(DECIMAL(10,2), default=0)
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
#     order = relationship("Order")
#     retailer = relationship("Retailer")
#     wholesaler = relationship("Wholesaler")
#     items = relationship("SaleInvoiceItem", back_populates="invoice")
#     payments = relationship("Payment", back_populates="invoice")

# class SaleInvoiceItem(db.Model):
#     __tablename__ = 'sale_invoice_items'

#     invoice_item_id = db.Column(db.Integer, primary_key=True)
#     invoice_id = db.Column(db.Integer, db.ForeignKey('sale_invoices.invoice_id'), nullable=False)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
#     quantity = db.Column(db.Integer, nullable=False)
#     price = db.Column(DECIMAL(10,2))        
#     gst_percent = db.Column(DECIMAL(5,2))
#     gst_amount = db.Column(DECIMAL(10,2))
#     total_price = db.Column(DECIMAL(10,2)) 
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     invoice = relationship("SaleInvoice", back_populates="items")
#     product = relationship("Product")

# class Payment(db.Model):
#     __tablename__ = 'payments'

#     payment_id = db.Column(db.Integer, primary_key=True)
#     invoice_id = db.Column(db.Integer, db.ForeignKey('sale_invoices.invoice_id'), nullable=False)
#     # payment_method = db.Column(Enum('CASH','UPI','CARD','BANK_TRANSFER', name='payment_method_enum'), default='CASH')
#     payment_method = db.Column(
#         Enum('CASH', 'UPI', 'CARD', 'BANK_TRANSFER', 'COD', name='payment_method_enum'), 
#         default='CASH'
#     )
#     payment_status = db.Column(Enum('PENDING','COMPLETED','FAILED', name='payment_status_enum'), default='PENDING')
#     amount_paid = db.Column(DECIMAL(10,2), nullable=False)
#     payment_date = db.Column(db.DateTime, default=get_indian_time)
#     transaction_id = db.Column(db.String(100), nullable=True)  
#     invoice = relationship("SaleInvoice", back_populates="payments")


# # -----------------------------
# # 7. Cart Management (Enhanced)
# # -----------------------------

# class Cart(db.Model):
#     __tablename__ = 'carts'

#     cart_id = db.Column(db.Integer, primary_key=True)
    
#     # IMP 1: Link to the Retailer (the buyer)
#     retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)
    
#     # IMP 2: Link to the Wholesaler (the seller)
#     wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
    
#     # NEW: Cached totals for efficiency
#     sub_total = db.Column(DECIMAL(10,2), default=0) 
#     gst_total = db.Column(DECIMAL(10,2), default=0) 
#     total_amount = db.Column(DECIMAL(10,2), default=0) 
#     total_items = db.Column(db.Integer, default=0) # Count of distinct products (CartItem rows)
#     total_quantity = db.Column(db.Integer, default=0) # Sum of quantity across all CartItems
    
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)

#     # Constraint: A retailer can only have one active cart per wholesaler
#     __table_args__ = (db.UniqueConstraint('retailer_id', 'wholesaler_id', name='_retailer_wholesaler_uc'),)

#     # Relationships
#     retailer = relationship("Retailer", foreign_keys=[retailer_id], back_populates="carts")
#     wholesaler = relationship("Wholesaler", foreign_keys=[wholesaler_id], back_populates="carts")
#     items = relationship("CartItem", back_populates="cart", cascade="all, delete-orphan")

#     def calculate_cart_totals(self):
#         """
#         Compute and cache sub_total, gst_total, total_amount, item count, and total quantity for the cart.
#         This should be called every time a CartItem is added, removed, or quantity is changed.
#         """
#         sub_total = Decimal('0.00')
#         gst_total = Decimal('0.00')
#         total_amount = Decimal('0.00')
#         total_qty = 0
        
#         for item in self.items:
#             # Calculate line totals (without saving to DB, as CartItem doesn't need these columns)
#             line_price = item.price_at_add * Decimal(item.quantity)
#             line_gst = line_price * item.gst_percent_at_add / 100
            
#             sub_total += line_price
#             gst_total += line_gst
#             total_amount += line_price + line_gst
#             total_qty += item.quantity
            
#         self.sub_total = sub_total.quantize(Decimal('0.01'))
#         self.gst_total = gst_total.quantize(Decimal('0.01'))
#         self.total_amount = total_amount.quantize(Decimal('0.01'))
#         self.total_items = len(self.items)
#         self.total_quantity = total_qty


# class CartItem(db.Model):
#     __tablename__ = 'cart_items'

#     cart_item_id = db.Column(db.Integer, primary_key=True)
#     cart_id = db.Column(db.Integer, db.ForeignKey('carts.cart_id'), nullable=False)
#     product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
#     quantity = db.Column(db.Integer, nullable=False, default=1)
#     price_at_add = db.Column(DECIMAL(10,2), nullable=False) # The price of the product (base/sale price)
#     gst_percent_at_add = db.Column(DECIMAL(5,2), default=0)
#     product_image_url = db.Column(db.String(255)) 
#     created_at = db.Column(db.DateTime, default=get_indian_time)
    
#     __table_args__ = (db.UniqueConstraint('cart_id', 'product_id', name='_cart_product_uc'),)

#     # Relationships
#     cart = relationship("Cart", back_populates="items")
#     product = relationship("Product")

# # -----------------------------
# # 8. Wishlist Management
# # -----------------------------

# class Wishlist(db.Model):
#     __tablename__ = 'wishlists'

#     wishlist_id = db.Column(db.Integer, primary_key=True)
    
#     # Retailer ID aur Wholesaler ID jaisi Cart mein hai
#     retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)
#     wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
    
#     name = db.Column(db.String(100), default='My Saved List') 
    
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)

#     # Constraint: Ek retailer ka ek wholesaler ke liye ek hi wishlist ho (Cart jaisa)
#     __table_args__ = (db.UniqueConstraint('retailer_id', 'wholesaler_id', name='_retailer_wholesaler_wishlist_uc'),)

#     # Relationships
#     retailer = relationship("Retailer", foreign_keys=[retailer_id], back_populates="wishlists")
#     wholesaler = relationship("Wholesaler", foreign_keys=[wholesaler_id], back_populates="wishlists")
#     items = relationship("WishlistItem", back_populates="wishlist", cascade="all, delete-orphan")


# class WishlistItem(db.Model):
#     __tablename__ = 'wishlist_items'

#     wishlist_item_id = db.Column(db.Integer, primary_key=True)
#     wishlist_id = db.Column(db.Integer, db.ForeignKey('wishlists.wishlist_id'), nullable=False)
    
#     # Product ID
#     product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    
#     # Cached Product Details (CartItem jaisi details)
#     product_name = db.Column(db.String(150), nullable=False) # Product ka naam
#     price_at_add = db.Column(DECIMAL(10,2), nullable=False)  # Product ki price
#     gst_percent_at_add = db.Column(DECIMAL(5,2), default=0) # GST percentage
#     product_image_url = db.Column(db.String(255)) 
    
#     # Target Quantity (Jaise Cart mein quantity hoti hai)
#     target_quantity = db.Column(db.Integer, default=1) 
    
#     created_at = db.Column(db.DateTime, default=get_indian_time)
    
#     # Constraint: Ek wishlist mein ek product sirf ek baar
#     __table_args__ = (db.UniqueConstraint('wishlist_id', 'product_id', name='_wishlist_product_uc'),)

#     # Relationships
#     wishlist = relationship("Wishlist", back_populates="items")
#     product = relationship("Product", back_populates="wishlist_items")


# class DeliveryDocuments(db.Model):
#     __tablename__ = 'delivery_documents'

#     document_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
#     driver_id = db.Column(db.Integer, db.ForeignKey('delivery_partners.driver_id'), nullable=False)
#     document_type = db.Column(db.String(100))
#     document_name = db.Column(db.String(255))
#     document_url = db.Column(db.String(500))
#     verified_by_admin_id = db.Column(db.Integer, db.ForeignKey('super_admins.admin_id'), nullable=True)
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)

#     driver = db.relationship("DeliveryPartner", back_populates="documents")
#     verified_by_admin = db.relationship("SuperAdmin", foreign_keys=[verified_by_admin_id])


# class DriverInterest(db.Model):
#     __tablename__ = 'driver_interests'

#     id = db.Column(db.Integer, primary_key=True)
#     full_name = db.Column(db.String(100), nullable=False)
#     email = db.Column(db.String(100), unique=True, nullable=False)
#     phone = db.Column(db.String(15), unique=True, nullable=False)
    
#     # Description/Notes from the lead or admin
#     description = db.Column(db.Text) 

#     # Vehicle and License Details
#     vehicle_name = db.Column(db.String(100)) # Added column as per request for 'vehicle name'
#     vehicle_number = db.Column(db.String(20)) 
#     license_number = db.Column(db.String(50))
    
#     # Initial Document Upload (for lead capture) - similar to the structure in your request
#     document_type = db.Column(db.String(100)) # Simple string for type, or can use an Enum
#     document_name = db.Column(db.String(255))
#     document_url = db.Column(db.String(500))
    
#     status = db.Column(Enum('NEW', 'CONTACTED', 'APPROVED', 'REJECTED', name='interest_status'), default='NEW') # To track the lead status
#     rejection_remark = db.Column(db.Text) 
    
#     created_at = db.Column(db.DateTime, default=get_indian_time)
#     updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)




















from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import pytz
from sqlalchemy import Enum, DECIMAL, Boolean, ForeignKey, Text, String, Integer
from decimal import Decimal
from sqlalchemy.orm import relationship, foreign
from werkzeug.security import generate_password_hash, check_password_hash



db = SQLAlchemy()

# Indian timezone
indian_tz = pytz.timezone('Asia/Kolkata')

def get_indian_time():
    return datetime.now(indian_tz)

# -----------------------------
# 1. Roles & Authentication
# -----------------------------

class SuperAdmin(db.Model):
    __tablename__ = 'super_admins'

    admin_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(15), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False) 
    profile_image = db.Column(db.String(255))
    status = db.Column(Enum('ACTIVE', 'INACTIVE', name='superadmin_status'), default='ACTIVE')
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Wholesaler(db.Model):
    __tablename__ = 'wholesalers'

    wholesaler_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    business_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(15), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    gst_number = db.Column(db.String(20))
    business_type = db.Column(db.String(50)) # Added 'business_type'
    pan_number = db.Column(db.String(10), unique=True)
    business_license = db.Column(db.String(255))
    profile_image = db.Column(db.String(255))
    status = db.Column(Enum('PENDING','ACTIVE','INACTIVE','SUSPENDED','REJECTED', 'TERMINATED', name='wholesaler_status'), default='PENDING')
    rejection_remark = db.Column(Text)  
    status_updated_at = db.Column(db.DateTime, default=get_indian_time)  
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)

    category_id = db.Column(db.Integer, db.ForeignKey('categories.category_id'), nullable=True) 
    
    primary_category = relationship("Category")
    # -----------------------------------   
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    products = relationship("Product", back_populates="wholesaler")
    addresses = relationship(
        "Address",
        back_populates="wholesaler",
        primaryjoin="and_(Wholesaler.wholesaler_id==foreign(Address.user_id), foreign(Address.user_type)=='WHOLESALER')",
        overlaps="addresses",
        cascade="all, delete-orphan"
    )
    orders = relationship("Order", back_populates="wholesaler")
    documents = relationship("WholesalerDocument", back_populates="wholesaler", cascade="all, delete-orphan" ) 
    carts = relationship("Cart", back_populates="wholesaler")
    wishlists = relationship("Wishlist", back_populates="wholesaler")
    images = relationship("WholesalerImage", back_populates="wholesaler", cascade="all, delete-orphan")

class WholesalerImage(db.Model):
    __tablename__ = 'wholesaler_images'

    image_id = db.Column(db.Integer, primary_key=True)
    wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
    image_url = db.Column(db.String(500), nullable=False)
    is_primary = db.Column(Boolean, default=False)
    created_at = db.Column(db.DateTime, default=get_indian_time)
    
    # Relationships
    wholesaler = relationship("Wholesaler", back_populates="images")

class Retailer(db.Model):
    __tablename__ = 'retailers'

    retailer_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    shop_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(15), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    gst_number = db.Column(db.String(20))
    pan_number = db.Column(db.String(10), unique=True) # Added 'pan_number'
    business_type = db.Column(db.String(50)) # Added 'business_type'
    category_preference = db.Column(db.String(255))
    profile_image = db.Column(db.String(255))
    status = db.Column(Enum('PENDING','ACTIVE','INACTIVE','SUSPENDED','REJECTED', 'TERMINATED', name='retailer_status'), default='PENDING')
    rejection_remark = db.Column(Text)  
    status_updated_at = db.Column(db.DateTime, default=get_indian_time)
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    addresses = relationship(
        "Address",
        back_populates="retailer",
        primaryjoin="and_(Retailer.retailer_id==foreign(Address.user_id), foreign(Address.user_type)=='RETAILER')",
        overlaps="addresses", 
        cascade="all, delete-orphan"
    )
    orders = relationship("Order", back_populates="retailer")
    documents = relationship("RetailerDocument", back_populates="retailer", cascade="all, delete-orphan")  
    carts = relationship("Cart", back_populates="retailer")
    wishlists = relationship("Wishlist", back_populates="retailer", cascade="all, delete-orphan")

class WholesalerDocument(db.Model):
    __tablename__ = 'wholesaler_documents'

    document_id = db.Column(db.Integer, primary_key=True)
    wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
    document_type = db.Column(Enum('GST_CERTIFICATE', 'BUSINESS_LICENSE', 'PAN_CARD', 'AADHAAR_CARD', name='wholesaler_document_type'), nullable=False)
    document_name = db.Column(db.String(255), nullable=False)
    document_url = db.Column(db.String(500), nullable=False)
    verified_by_admin_id = db.Column(db.Integer, db.ForeignKey('super_admins.admin_id'), nullable=True) 
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
    wholesaler = relationship("Wholesaler", back_populates="documents")
    verified_by_admin = relationship("SuperAdmin", foreign_keys=[verified_by_admin_id]) 

# -----------------------------
# Retailer Document Upload Table
# -----------------------------
class RetailerDocument(db.Model):
    __tablename__ = 'retailer_documents'

    document_id = db.Column(db.Integer, primary_key=True)
    retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)
    document_type = db.Column(Enum('GST_CERTIFICATE', 'PAN_CARD', 'AADHAAR_CARD', name='retailer_document_type'), nullable=False)
    document_name = db.Column(db.String(255), nullable=False)
    document_url = db.Column(db.String(500), nullable=False)
    verified_by_admin_id = db.Column(db.Integer, db.ForeignKey('super_admins.admin_id'), nullable=True)
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
    retailer = relationship("Retailer", back_populates="documents")
    verified_by_admin = relationship("SuperAdmin", foreign_keys=[verified_by_admin_id])

class DeliveryPartner(db.Model):
    __tablename__ = 'delivery_partners'

    driver_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(15), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    vehicle_number = db.Column(db.String(20), nullable=False)
    license_number = db.Column(db.String(50), nullable=False)
    availability_status = db.Column(Enum('AVAILABLE','ON_DELIVERY','OFFLINE', name='driver_availability'), default='AVAILABLE')
    total_deliveries = db.Column(db.Integer, default=0)
    #rating = db.Column(DECIMAL(3,2))
    profile_image = db.Column(db.String(255))
    status = db.Column(Enum('PENDING','ACTIVE','INACTIVE','REJECTED', name='driver_status'), default='PENDING')
    rejection_remark = db.Column(Text)  
    status_updated_at = db.Column(db.DateTime, default=get_indian_time) 
    created_at = db.Column(db.DateTime, default=get_indian_time)
    orders = relationship("Order", back_populates="delivery_partner")
    tracking = relationship("OrderTracking", back_populates="driver")
   
    documents = db.relationship(
        'DeliveryDocuments',
        backref='partner',
        lazy=True,
        cascade='all, delete-orphan'
    )
# -----------------------------
# 2. Address Table
# -----------------------------

class Address(db.Model):
    __tablename__ = 'addresses'

    address_id = db.Column(db.Integer, primary_key=True)
    user_type = db.Column(Enum('WHOLESALER','RETAILER', name='address_user_type'), nullable=False)
    user_id = db.Column(db.Integer, nullable=False)
    full_name = db.Column(db.String(100)) # Added full_name column
    phone = db.Column(db.String(15))
    shop_name = db.Column(db.String(150))
    address_line1 = db.Column(db.String(255))
    address_line2 = db.Column(db.String(255))
    city = db.Column(db.String(50))
    state = db.Column(db.String(50))
    pincode = db.Column(db.String(10))
    latitude = db.Column(DECIMAL(10,8))
    longitude = db.Column(DECIMAL(11,8))
    is_default = db.Column(Boolean, default=False)
    created_at = db.Column(db.DateTime, default=get_indian_time)
    wholesaler = relationship(
        "Wholesaler",
        back_populates="addresses",
        foreign_keys=[user_id],
        primaryjoin="and_(Address.user_id==Wholesaler.wholesaler_id, Address.user_type=='WHOLESALER')",
        overlaps="addresses" 
    )
    retailer = relationship(
        "Retailer",
        back_populates="addresses",
        foreign_keys=[user_id],
        primaryjoin="and_(Address.user_id==Retailer.retailer_id, Address.user_type=='RETAILER')",
        overlaps="addresses,wholesaler" 
    )
# -----------------------------
# 3. Product Management
# -----------------------------

class Category(db.Model):
    __tablename__ = 'categories'

    category_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    category_img = db.Column(db.String(255))
    status = db.Column(Enum('ACTIVE','INACTIVE', name='category_status'), default='ACTIVE')
    created_at = db.Column(db.DateTime, default=get_indian_time)
    

class ProductCategory(db.Model):
    __tablename__ = 'product_categories'

    product_category_id = db.Column(db.Integer, primary_key=True)
    wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=True) # <-- Added Wholesaler ID
    name = db.Column(db.String(100), nullable=False)
    product_category_img = db.Column(db.String(255)) # <-- Added Image Column
    status = db.Column(Enum('ACTIVE','INACTIVE', name='product_category_status'), default='ACTIVE')
    created_at = db.Column(db.DateTime, default=get_indian_time)

    # Relationship to products
    wholesaler = relationship("Wholesaler")
    products = relationship("Product", back_populates="product_category")

class Product(db.Model):
    __tablename__ = 'products'

    product_id = db.Column(db.Integer, primary_key=True)
    wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
    product_category_id = db.Column(db.Integer, db.ForeignKey('product_categories.product_category_id'), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    base_price = db.Column(DECIMAL(10,2))      
    sale_price = db.Column(DECIMAL(10,2))     
    gst_percent = db.Column(DECIMAL(5,2), default=0) 
    stock_qty = db.Column(db.Integer)
    unit = db.Column(db.String(20))
    expiry_date = db.Column(db.Date)
    status = db.Column(Enum('ACTIVE','INACTIVE', name='product_status'), default='ACTIVE')
    created_at = db.Column(db.DateTime, default=get_indian_time)
    wholesaler = relationship("Wholesaler", back_populates="products")
    product_category = relationship("ProductCategory", back_populates="products")
    images = relationship("ProductImage", back_populates="product")
    order_items = relationship("OrderItem", back_populates="product")
    @property
    def total_price(self):
        """
        Returns the final price including GST
        """
        if self.sale_price is None:
            price = self.base_price
        else:
            price = self.sale_price
        return price + (price * self.gst_percent / 100)
    
    wishlist_items = relationship("WishlistItem", back_populates="product")
    
class ProductImage(db.Model):
    __tablename__ = 'product_images'

    image_id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    image_url = db.Column(db.String(255))
    is_primary = db.Column(Boolean, default=False)
    created_at = db.Column(db.DateTime, default=get_indian_time)
    product = relationship("Product", back_populates="images")

class ProductReview(db.Model):
    __tablename__ = 'product_reviews'

    review_id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)  
    rating = db.Column(db.Integer, nullable=False) 
    review_text = db.Column(db.Text)
    status = db.Column(Enum('PENDING', 'APPROVED', 'REJECTED', name='review_status'), default='PENDING')
    created_at = db.Column(db.DateTime, default=get_indian_time)
    product = relationship("Product")
    retailer = relationship("Retailer")

class ProductReviewImage(db.Model):
    __tablename__ = 'product_review_images'

    image_id = db.Column(db.Integer, primary_key=True)
    review_id = db.Column(db.Integer, db.ForeignKey('product_reviews.review_id'), nullable=False)
    image_url = db.Column(db.String(255), nullable=False)
    is_primary = db.Column(Boolean, default=False)
    created_at = db.Column(db.DateTime, default=get_indian_time)
    review = relationship("ProductReview")

# -----------------------------
# 4. Order Management
# -----------------------------

class Order(db.Model):
    __tablename__ = 'orders'

    order_id = db.Column(db.Integer, primary_key=True)
    retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)
    wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('delivery_partners.driver_id'))
    order_status = db.Column(Enum('PENDING','CONFIRMED','SHIPPED','OUT_FOR_DELIVERY','DELIVERED','CANCELLED','PICK_UP_READY', name='order_status'), default='PENDING')
    payment_method = db.Column(Enum('COD', name='payment_method'), default='COD')
    sub_total = db.Column(DECIMAL(10,2), default=0) 
    gst_total = db.Column(DECIMAL(10,2), default=0)  
    total_amount = db.Column(DECIMAL(10,2), default=0)  
    delivery_address_id = db.Column(db.Integer, db.ForeignKey('addresses.address_id'), nullable=False)
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
    retailer = relationship("Retailer", back_populates="orders")
    wholesaler = relationship("Wholesaler", back_populates="orders")
    delivery_partner = relationship("DeliveryPartner", back_populates="orders")
    delivery_address = relationship("Address")
    items = relationship("OrderItem", back_populates="order")
    tracking = relationship("OrderTracking", back_populates="order")
    def calculate_totals(self):
        """
        Compute sub_total, gst_total, and total_amount for the order
        """
        sub_total = Decimal('0.00')
        gst_total = Decimal('0.00')
        total_amount = Decimal('0.00')
        for item in self.items:
            item.calculate_line_totals()
            sub_total += item.price * item.quantity
            gst_total += item.gst_amount
            total_amount += item.total_price
        self.sub_total = sub_total.quantize(Decimal('0.01'))
        self.gst_total = gst_total.quantize(Decimal('0.01'))
        self.total_amount = total_amount.quantize(Decimal('0.01'))

class OrderItem(db.Model):
    __tablename__ = 'order_items'

    order_item_id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    price = db.Column(DECIMAL(10,2))       
    gst_percent = db.Column(DECIMAL(5,2))  
    gst_amount = db.Column(DECIMAL(10,2))  
    total_price = db.Column(DECIMAL(10,2))  
    created_at = db.Column(db.DateTime, default=get_indian_time)
    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="order_items")
    def calculate_line_totals(self):
        """
        Calculate price, GST, and total for this order item.
        """
        if self.product.sale_price is not None:
            self.price = Decimal(self.product.sale_price)
        else:
            self.price = Decimal(self.product.base_price)
        self.gst_percent = Decimal(self.product.gst_percent or 0)
        self.gst_amount = (self.price * Decimal(self.quantity) * self.gst_percent / 100).quantize(Decimal('0.01'))
        self.total_price = (self.price * Decimal(self.quantity) + self.gst_amount).quantize(Decimal('0.01'))

class OrderTracking(db.Model):
    __tablename__ = 'order_tracking'

    tracking_id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('delivery_partners.driver_id'), nullable=False)
    status = db.Column(Enum('ASSIGNED','ARRIVED_AT_WHOLESALER','PICKED_UP','OUT_FOR_DELIVERY','DELIVERED', name='tracking_status'))
    location_lat = db.Column(DECIMAL(10,8))
    location_lng = db.Column(DECIMAL(11,8))
    timestamp = db.Column(db.DateTime, default=get_indian_time)
    order = relationship("Order", back_populates="tracking")
    driver = relationship("DeliveryPartner", back_populates="tracking")

# -----------------------------
# 5. Notifications
# -----------------------------

class Notification(db.Model):
    __tablename__ = 'notifications'

    notification_id = db.Column(db.Integer, primary_key=True)
    recipient_type = db.Column(Enum('SUPER_ADMIN','WHOLESALER','RETAILER','DELIVERY_PARTNER', name='notification_recipient_type'), nullable=False)
    recipient_id = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(100))
    message = db.Column(db.Text)
    is_read = db.Column(Boolean, default=False)
    created_at = db.Column(db.DateTime, default=get_indian_time)

# -----------------------------
# 6. Payment
# -----------------------------

class SaleInvoice(db.Model):
    __tablename__ = 'sale_invoices'

    invoice_id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
    retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)
    wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
    invoice_number = db.Column(db.String(50), unique=True, nullable=False) 
    sub_total = db.Column(DECIMAL(10,2), default=0)
    gst_total = db.Column(DECIMAL(10,2), default=0)
    total_amount = db.Column(DECIMAL(10,2), default=0)
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)
    order = relationship("Order")
    retailer = relationship("Retailer")
    wholesaler = relationship("Wholesaler")
    items = relationship("SaleInvoiceItem", back_populates="invoice")
    payments = relationship("Payment", back_populates="invoice")

class SaleInvoiceItem(db.Model):
    __tablename__ = 'sale_invoice_items'

    invoice_item_id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('sale_invoices.invoice_id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(DECIMAL(10,2))        
    gst_percent = db.Column(DECIMAL(5,2))
    gst_amount = db.Column(DECIMAL(10,2))
    total_price = db.Column(DECIMAL(10,2)) 
    created_at = db.Column(db.DateTime, default=get_indian_time)
    invoice = relationship("SaleInvoice", back_populates="items")
    product = relationship("Product")

class Payment(db.Model):
    __tablename__ = 'payments'

    payment_id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('sale_invoices.invoice_id'), nullable=False)
    # payment_method = db.Column(Enum('CASH','UPI','CARD','BANK_TRANSFER', name='payment_method_enum'), default='CASH')
    payment_method = db.Column(
        Enum('CASH', 'UPI', 'CARD', 'BANK_TRANSFER', 'COD', name='payment_method_enum'), 
        default='CASH'
    )
    payment_status = db.Column(Enum('PENDING','COMPLETED','FAILED', name='payment_status_enum'), default='PENDING')
    amount_paid = db.Column(DECIMAL(10,2), nullable=False)
    payment_date = db.Column(db.DateTime, default=get_indian_time)
    transaction_id = db.Column(db.String(100), nullable=True)  
    invoice = relationship("SaleInvoice", back_populates="payments")


# -----------------------------
# 7. Cart Management (Enhanced)
# -----------------------------

class Cart(db.Model):
    __tablename__ = 'carts'

    cart_id = db.Column(db.Integer, primary_key=True)
    
    # IMP 1: Link to the Retailer (the buyer)
    retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)
    
    # IMP 2: Link to the Wholesaler (the seller)
    wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
    
    # NEW: Cached totals for efficiency
    sub_total = db.Column(DECIMAL(10,2), default=0) 
    gst_total = db.Column(DECIMAL(10,2), default=0) 
    total_amount = db.Column(DECIMAL(10,2), default=0) 
    total_items = db.Column(db.Integer, default=0) # Count of distinct products (CartItem rows)
    total_quantity = db.Column(db.Integer, default=0) # Sum of quantity across all CartItems
    
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)

    # Constraint: A retailer can only have one active cart per wholesaler
    __table_args__ = (db.UniqueConstraint('retailer_id', 'wholesaler_id', name='_retailer_wholesaler_uc'),)

    # Relationships
    retailer = relationship("Retailer", foreign_keys=[retailer_id], back_populates="carts")
    wholesaler = relationship("Wholesaler", foreign_keys=[wholesaler_id], back_populates="carts")
    items = relationship("CartItem", back_populates="cart", cascade="all, delete-orphan")

    def calculate_cart_totals(self):
        """
        Compute and cache sub_total, gst_total, total_amount, item count, and total quantity for the cart.
        This should be called every time a CartItem is added, removed, or quantity is changed.
        """
        sub_total = Decimal('0.00')
        gst_total = Decimal('0.00')
        total_amount = Decimal('0.00')
        total_qty = 0
        
        for item in self.items:
            # Calculate line totals (without saving to DB, as CartItem doesn't need these columns)
            line_price = item.price_at_add * Decimal(item.quantity)
            line_gst = line_price * item.gst_percent_at_add / 100
            
            sub_total += line_price
            gst_total += line_gst
            total_amount += line_price + line_gst
            total_qty += item.quantity
            
        self.sub_total = sub_total.quantize(Decimal('0.01'))
        self.gst_total = gst_total.quantize(Decimal('0.01'))
        self.total_amount = total_amount.quantize(Decimal('0.01'))
        self.total_items = len(self.items)
        self.total_quantity = total_qty


class CartItem(db.Model):
    __tablename__ = 'cart_items'

    cart_item_id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.Integer, db.ForeignKey('carts.cart_id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    price_at_add = db.Column(DECIMAL(10,2), nullable=False) # The price of the product (base/sale price)
    gst_percent_at_add = db.Column(DECIMAL(5,2), default=0)
    product_image_url = db.Column(db.String(255)) 
    created_at = db.Column(db.DateTime, default=get_indian_time)
    
    __table_args__ = (db.UniqueConstraint('cart_id', 'product_id', name='_cart_product_uc'),)

    # Relationships
    cart = relationship("Cart", back_populates="items")
    product = relationship("Product")

# -----------------------------
# 8. Wishlist Management
# -----------------------------

class Wishlist(db.Model):
    __tablename__ = 'wishlists'

    wishlist_id = db.Column(db.Integer, primary_key=True)
    
    # Retailer ID aur Wholesaler ID jaisi Cart mein hai
    retailer_id = db.Column(db.Integer, db.ForeignKey('retailers.retailer_id'), nullable=False)
    wholesaler_id = db.Column(db.Integer, db.ForeignKey('wholesalers.wholesaler_id'), nullable=False)
    
    name = db.Column(db.String(100), default='My Saved List') 
    
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)

    # Constraint: Ek retailer ka ek wholesaler ke liye ek hi wishlist ho (Cart jaisa)
    __table_args__ = (db.UniqueConstraint('retailer_id', 'wholesaler_id', name='_retailer_wholesaler_wishlist_uc'),)

    # Relationships
    retailer = relationship("Retailer", foreign_keys=[retailer_id], back_populates="wishlists")
    wholesaler = relationship("Wholesaler", foreign_keys=[wholesaler_id], back_populates="wishlists")
    items = relationship("WishlistItem", back_populates="wishlist", cascade="all, delete-orphan")


class WishlistItem(db.Model):
    __tablename__ = 'wishlist_items'

    wishlist_item_id = db.Column(db.Integer, primary_key=True)
    wishlist_id = db.Column(db.Integer, db.ForeignKey('wishlists.wishlist_id'), nullable=False)
    
    # Product ID
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    
    # Cached Product Details (CartItem jaisi details)
    product_name = db.Column(db.String(150), nullable=False) # Product ka naam
    price_at_add = db.Column(DECIMAL(10,2), nullable=False)  # Product ki price
    gst_percent_at_add = db.Column(DECIMAL(5,2), default=0) # GST percentage
    product_image_url = db.Column(db.String(255)) 
    
    # Target Quantity (Jaise Cart mein quantity hoti hai)
    target_quantity = db.Column(db.Integer, default=1) 
    
    created_at = db.Column(db.DateTime, default=get_indian_time)
    
    # Constraint: Ek wishlist mein ek product sirf ek baar
    __table_args__ = (db.UniqueConstraint('wishlist_id', 'product_id', name='_wishlist_product_uc'),)

    # Relationships
    wishlist = relationship("Wishlist", back_populates="items")
    product = relationship("Product", back_populates="wishlist_items")


class DeliveryDocuments(db.Model):
    __tablename__ = 'delivery_documents'

    document_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('delivery_partners.driver_id'), nullable=False)
    document_type = db.Column(db.String(100))
    document_name = db.Column(db.String(255))
    document_url = db.Column(db.String(500))
    verified_by_admin_id = db.Column(db.Integer, db.ForeignKey('super_admins.admin_id'), nullable=True)
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)

    driver = db.relationship("DeliveryPartner", back_populates="documents")
    verified_by_admin = db.relationship("SuperAdmin", foreign_keys=[verified_by_admin_id])


class DriverInterest(db.Model):
    __tablename__ = 'driver_interests'

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(15), unique=True, nullable=False)
    
    # Description/Notes from the lead or admin
    description = db.Column(db.Text) 

    # Vehicle and License Details
    vehicle_name = db.Column(db.String(100)) # Added column as per request for 'vehicle name'
    vehicle_number = db.Column(db.String(20)) 
    license_number = db.Column(db.String(50))
    
    # Initial Document Upload (for lead capture) - similar to the structure in your request
    document_type = db.Column(db.String(100)) # Simple string for type, or can use an Enum
    document_name = db.Column(db.String(255))
    document_url = db.Column(db.String(500))
    
    status = db.Column(Enum('NEW', 'CONTACTED', 'APPROVED', 'REJECTED', name='interest_status'), default='NEW') # To track the lead status
    rejection_remark = db.Column(db.Text) 
    
    created_at = db.Column(db.DateTime, default=get_indian_time)
    updated_at = db.Column(db.DateTime, default=get_indian_time, onupdate=get_indian_time)