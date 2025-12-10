# backend/routes/driver_routes.py
from flask import Blueprint, request, jsonify
from models import db, DeliveryPartner, DeliveryDocuments
from werkzeug.security import generate_password_hash
from datetime import datetime
from werkzeug.utils import secure_filename
from flask_cors import cross_origin

driver_bp = Blueprint('driver_bp', __name__)

UPLOAD_FOLDER = 'uploads/driver_docs'
import os
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

try:
    from models import get_indian_time
except ImportError:
    def get_indian_time():
        return datetime.utcnow()


# -------------------------------
# SERIALIZERS
# -------------------------------
def serialize_driver(driver):
    """Minimal info for lists"""
    return {
        "id": driver.driver_id,
        "full_name": driver.full_name,
        "email": driver.email,
        "phone": driver.phone,
        "vehicle_number": driver.vehicle_number,
        "license_number": driver.license_number,
        "availability_status": driver.availability_status,
        "status": driver.status,
        "total_deliveries": driver.total_deliveries,
        # "rating": str(driver.rating) if driver.rating else None,
    }


def serialize_driver_detail(driver):
    """Full info including profile image & documents"""
    documents = []
    if hasattr(driver, "documents"):
        for doc in driver.documents:
            documents.append({
                "id": doc.document_id,
                "name": doc.document_name,
                "url": doc.document_url,
                "type": doc.document_type,
                "verified_by_admin_id": doc.verified_by_admin_id
            })

    return {
        **serialize_driver(driver),
        "profile_image": driver.profile_image,
        "documents": documents,
        "created_at": driver.created_at.isoformat() if driver.created_at else None,
        "status_updated_at": driver.status_updated_at.isoformat() if driver.status_updated_at else None
    }


# -------------------------------
# DRIVER REGISTRATION
# -------------------------------
@driver_bp.route('/delivery-partners/register', methods=['POST'])
@cross_origin(supports_credentials=True)
def register_driver():
    try:
        data = request.form
        profile_file = request.files.get('profile_image')
        document_files = request.files.getlist('documents')

        full_name = data.get('full_name')
        email = data.get('email')
        phone = data.get('phone')
        password = data.get('password')
        vehicle_number = data.get('vehicle_number')
        license_number = data.get('license_number')

        # Validation
        if not all([full_name, phone, password, vehicle_number, license_number]):
            return jsonify({"success": False, "message": "All required fields are mandatory."}), 400

        if DeliveryPartner.query.filter_by(phone=phone).first():
            return jsonify({"success": False, "message": "Driver with this contact number already exists."}), 409

        password_hash = generate_password_hash(password)

        # Save profile image
        profile_image_path = None
        if profile_file:
            filename = secure_filename(profile_file.filename)
            path = os.path.join(UPLOAD_FOLDER, filename)
            profile_file.save(path)
            profile_image_path = path

        # Create driver
        new_driver = DeliveryPartner(
            full_name=full_name,
            email=email,
            phone=phone,
            password_hash=password_hash,
            vehicle_number=vehicle_number,
            license_number=license_number,
            profile_image=profile_image_path,
            created_at=get_indian_time()
        )
        db.session.add(new_driver)
        db.session.commit()  # get driver_id

        # Save documents
        uploaded_docs = []
        for doc_file in document_files:
            if doc_file and doc_file.filename:
                doc_filename = secure_filename(doc_file.filename)
                doc_path = os.path.join(UPLOAD_FOLDER, doc_filename)
                doc_file.save(doc_path)

                new_doc = DeliveryDocuments(
                    driver_id=new_driver.driver_id,
                    document_type='Document',
                    document_name=doc_filename,
                    document_url=doc_path,
                    created_at=get_indian_time()
                )
                db.session.add(new_doc)
                uploaded_docs.append({
                    "name": doc_filename,
                    "url": doc_path
                })

        db.session.commit()

        response = serialize_driver_detail(new_driver)
        response['uploaded_documents'] = uploaded_docs

        return jsonify({"success": True, "message": "Driver registered successfully!", "driver": response}), 201

    except Exception as e:
        db.session.rollback()
        import traceback; traceback.print_exc()
        return jsonify({"success": False, "message": f"Internal server error: {str(e)}"}), 500



@driver_bp.route("/delivery-documents/register", methods=["POST"])
@cross_origin(supports_credentials=True)
def create_delivery_document():
    # Use form or JSON
    if request.is_json:
        data = request.get_json()
        driver_id = data.get("driver_id")
        document_name = data.get("document_name")
        document_type = data.get("document_type")
        document_url = data.get("document_url")
        verified_by_admin_id = data.get("verified_by_admin_id")
    else:
        driver_id = request.form.get("driver_id")
        document_type = request.form.get("document_type")
        document_name = request.form.get("document_name")
        verified_by_admin_id = request.form.get("verified_by_admin_id")
        file = request.files.get("document_file")
        if file:
            filename = secure_filename(file.filename)
            path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(path)
            document_url = path

    # Ensure driver exists
    driver = DeliveryPartner.query.get(driver_id)
    if not driver:
        return jsonify({"success": False, "message": "Driver not found"}), 404

    # Create document
    doc = DeliveryDocuments(
        driver_id=driver_id,
        document_type=document_type,
        document_name=document_name,
        document_url=document_url,
        verified_by_admin_id=verified_by_admin_id
    )
    db.session.add(doc)
    db.session.commit()

    return jsonify({"success": True, "message": "Document uploaded successfully", "document_id": doc.document_id})


