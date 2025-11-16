from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session
from PIL import Image
import io
import uuid
import logging
from typing import Optional
from datetime import datetime
from pdf2image import convert_from_bytes

logger = logging.getLogger(__name__)

from database.database import get_db
from database.models import KYCRecord, User, AuditLog, VerificationStatus
from security.auth import get_current_user
from services.storage_service import get_storage_service
from services.ocr_service import get_ocr_service
from services.face_service import get_face_service
from services.verification_service import get_verification_service
from services.forgery_detection import get_forgery_detection_service
from services.sanctions_screening import get_sanctions_screening_service
from services.risk_scorer import get_risk_scorer
from services.document_classifier import get_document_classifier

router = APIRouter()


@router.post("/upload")
async def upload_documents(
    document_image: UploadFile = File(...),
    selfie_image: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload KYC documents and selfie
    """
    try:
        # Read uploaded files
        document_bytes = await document_image.read()
        selfie_bytes = await selfie_image.read()
        
        # Convert to PIL Images (handle both images and PDFs)
        def bytes_to_image(file_bytes: bytes, filename: str) -> Image.Image:
            """Convert file bytes to PIL Image, handling both images and PDFs"""
            try:
                # Try opening as image first
                return Image.open(io.BytesIO(file_bytes))
            except Exception:
                # If it fails, try as PDF with poppler path
                try:
                    logger.info(f"Converting PDF to image: {filename}")
                    # Try with explicit poppler path for macOS
                    import os
                    poppler_path = "/opt/homebrew/bin"
                    if os.path.exists(poppler_path):
                        images = convert_from_bytes(
                            file_bytes, 
                            first_page=1, 
                            last_page=1,
                            poppler_path=poppler_path
                        )
                    else:
                        images = convert_from_bytes(file_bytes, first_page=1, last_page=1)
                    
                    if images:
                        return images[0]
                    raise ValueError("Failed to convert PDF")
                except Exception as e:
                    logger.error(f"Failed to process file {filename}: {str(e)}")
                    raise ValueError(f"Unsupported file format: {filename}")
        
        document_img = bytes_to_image(document_bytes, document_image.filename)
        selfie_img = bytes_to_image(selfie_bytes, selfie_image.filename)
        
        # Upload to S3
        storage = get_storage_service()
        
        doc_upload = storage.upload_document(
            document_bytes,
            current_user.id,
            'document',
            'jpg'
        )
        
        selfie_upload = storage.upload_document(
            selfie_bytes,
            current_user.id,
            'selfie',
            'jpg'
        )
        
        if not doc_upload['success'] or not selfie_upload['success']:
            raise HTTPException(status_code=500, detail="Failed to upload documents")
        
        # Create KYC record
        kyc_id = str(uuid.uuid4())
        kyc_record = KYCRecord(
            id=kyc_id,
            user_id=current_user.id,
            document_s3_key=doc_upload['s3_key'],
            selfie_s3_key=selfie_upload['s3_key'],
            status=VerificationStatus.PENDING
        )
        
        db.add(kyc_record)
        db.commit()
        
        # Create audit log
        audit = AuditLog(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            kyc_record_id=kyc_id,
            action='upload',
            actor_id=current_user.id,
            actor_role=current_user.role,
            details={'document_uploaded': True, 'selfie_uploaded': True}
        )
        db.add(audit)
        db.commit()
        
        return {
            "kyc_id": kyc_id,
            "status": "uploaded",
            "message": "Documents uploaded successfully. Verification will begin shortly."
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/verify/{kyc_id}")
async def verify_kyc(
    kyc_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Trigger KYC verification process
    """
    logger.info(f"=== VERIFICATION ENDPOINT CALLED === KYC ID: {kyc_id}, User: {current_user.email}")
    
    # Get KYC record
    kyc_record = db.query(KYCRecord).filter(
        KYCRecord.id == kyc_id,
        KYCRecord.user_id == current_user.id
    ).first()
    
    if not kyc_record:
        logger.error(f"KYC record not found: {kyc_id} for user {current_user.email}")
        raise HTTPException(status_code=404, detail="KYC record not found")
    
    logger.info(f"KYC record found. Current status: {kyc_record.status}")
    
    # Update status
    kyc_record.status = VerificationStatus.IN_PROGRESS
    db.commit()
    logger.info(f"Status updated to IN_PROGRESS for KYC ID: {kyc_id}")
    
    # Add verification to background tasks
    background_tasks.add_task(process_verification, kyc_id, db)
    logger.info(f"Background task added for verification. KYC ID: {kyc_id}")
    
    return {
        "kyc_id": kyc_id,
        "status": "in_progress",
        "message": "Verification process started"
    }


async def process_verification(kyc_id: str, db: Session):
    """
    Background task to process KYC verification
    """
    logger.info(f"🚀 STARTING VERIFICATION PROCESS for KYC ID: {kyc_id}")
    try:
        kyc_record = db.query(KYCRecord).filter(KYCRecord.id == kyc_id).first()
        logger.info(f"✓ KYC record retrieved: {kyc_id}")
        
        # Download documents from S3
        logger.info(f"📥 Downloading documents from storage...")
        storage = get_storage_service()
        document_bytes = storage.download_document(kyc_record.document_s3_key)
        selfie_bytes = storage.download_document(kyc_record.selfie_s3_key)
        logger.info(f"✓ Documents downloaded successfully")
        
        document_img = Image.open(io.BytesIO(document_bytes))
        selfie_img = Image.open(io.BytesIO(selfie_bytes))
        
        # Step 1: Document Classification
        logger.info(f"📄 Step 1/7: Document Classification...")
        classifier = get_document_classifier()
        classification = await classifier.classify(document_img)
        kyc_record.document_classification = classification
        kyc_record.document_type = classification['document_type']
        logger.info(f"✓ Document classified as: {classification['document_type']} (confidence: {classification.get('confidence', 'N/A')})")
        
        # Step 2: OCR Extraction
        logger.info(f"📝 Step 2/7: OCR Extraction...")
        ocr = get_ocr_service()
        extracted_fields = await ocr.extract_fields_by_document_type(
            document_img,
            classification['document_type']
        )
        kyc_record.extracted_fields = extracted_fields
        kyc_record.ocr_results = await ocr.validate_extraction_quality(extracted_fields)
        logger.info(f"✓ OCR extraction complete. Fields extracted: {list(extracted_fields.keys())}")
        
        # Step 3: Face Verification
        logger.info(f"👤 Step 3/7: Face Verification...")
        face_service = get_face_service()
        face_result = await face_service.verify_selfie_with_id(selfie_img, document_img)
        kyc_record.face_verification = face_result
        logger.info(f"✓ Face verification complete. Match: {face_result.get('match', 'N/A')}, Confidence: {face_result.get('confidence', 'N/A')}")
        
        # Step 4: Document Verification
        logger.info(f"🔍 Step 4/7: Document Verification...")
        verification_service = get_verification_service()
        doc_number = extracted_fields.get(
            'aadhaar_number' if classification['document_type'] == 'aadhaar'
            else 'passport_number' if classification['document_type'] == 'passport'
            else 'license_number'
        )
        doc_verification = await verification_service.verify_document(
            classification['document_type'],
            doc_number,
            extracted_fields
        )
        kyc_record.document_verification = doc_verification
        logger.info(f"✓ Document verification complete. Valid: {doc_verification.get('is_valid', 'N/A')}")
        
        # Step 5: Forgery Detection
        logger.info(f"🔬 Step 5/7: Forgery Detection...")
        forgery_service = get_forgery_detection_service()
        forgery_result = await forgery_service.analyze_document(document_img)
        kyc_record.forgery_detection = forgery_result
        logger.info(f"✓ Forgery detection complete. Authentic: {forgery_result.get('is_authentic', 'N/A')}")
        
        # Step 6: Sanctions Screening
        logger.info(f"🛡️ Step 6/7: Sanctions Screening...")
        sanctions_service = get_sanctions_screening_service()
        name = extracted_fields.get('name', '')
        dob = extracted_fields.get('dob')
        sanctions_result = await sanctions_service.screen_individual(name, dob)
        kyc_record.sanctions_screening = sanctions_result
        logger.info(f"✓ Sanctions screening complete. Matches found: {sanctions_result.get('matches_found', 'N/A')}")
        
        # Step 7: Risk Scoring
        logger.info(f"📊 Step 7/7: Risk Scoring...")
        risk_scorer = get_risk_scorer()
        verification_results = {
            'forgery_detection': forgery_result,
            'face_verification': face_result,
            'document_verification': doc_verification,
            'sanctions_screening': sanctions_result,
            'ocr_quality': kyc_record.ocr_results
        }
        risk_assessment = await risk_scorer.calculate_risk_score(verification_results)
        
        kyc_record.risk_score = risk_assessment['overall_risk_score']
        kyc_record.risk_category = risk_assessment['risk_category']
        kyc_record.risk_explanation = risk_assessment
        logger.info(f"✓ Risk scoring complete. Risk: {risk_assessment['risk_category']}, Score: {risk_assessment['overall_risk_score']}")
        
        # Determine final status
        logger.info(f"🎯 Determining final verification status...")
        if risk_assessment['risk_category'] == 'LOW':
            kyc_record.status = VerificationStatus.APPROVED
        elif risk_assessment['risk_category'] == 'HIGH':
            kyc_record.status = VerificationStatus.REJECTED
        else:
            kyc_record.status = VerificationStatus.MANUAL_REVIEW
        
        kyc_record.verified_at = datetime.utcnow()
        kyc_record.completed_at = datetime.utcnow()
        
        logger.info(f"✅ Final status: {kyc_record.status}")
        db.commit()
        logger.info(f"💾 Changes committed to database")
        logger.info(f"🎉 VERIFICATION COMPLETE for KYC ID: {kyc_id} - Status: {kyc_record.status}")
        
    except Exception as e:
        logger.error(f"❌ VERIFICATION FAILED for KYC ID: {kyc_id}")
        logger.error(f"Error details: {str(e)}", exc_info=True)
        kyc_record.status = VerificationStatus.REJECTED
        kyc_record.rejection_reason = f"Verification error: {str(e)}"
        db.commit()


@router.get("/status/{kyc_id}")
async def get_kyc_status(
    kyc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get KYC verification status
    """
    kyc_record = db.query(KYCRecord).filter(
        KYCRecord.id == kyc_id,
        KYCRecord.user_id == current_user.id
    ).first()
    
    if not kyc_record:
        raise HTTPException(status_code=404, detail="KYC record not found")
    
    return {
        "kyc_id": kyc_id,
        "status": kyc_record.status,
        "risk_score": kyc_record.risk_score,
        "risk_category": kyc_record.risk_category,
        "submitted_at": kyc_record.submitted_at,
        "completed_at": kyc_record.completed_at
    }


@router.get("/report/{kyc_id}")
async def get_kyc_report(
    kyc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed KYC verification report
    """
    kyc_record = db.query(KYCRecord).filter(
        KYCRecord.id == kyc_id,
        KYCRecord.user_id == current_user.id
    ).first()
    
    if not kyc_record:
        raise HTTPException(status_code=404, detail="KYC record not found")
    
    return {
        "kyc_id": kyc_id,
        "status": kyc_record.status,
        "document_type": kyc_record.document_type,
        "extracted_fields": kyc_record.extracted_fields,
        "verification_results": {
            "classification": kyc_record.document_classification,
            "ocr": kyc_record.ocr_results,
            "face_verification": kyc_record.face_verification,
            "document_verification": kyc_record.document_verification,
            "forgery_detection": kyc_record.forgery_detection,
            "sanctions_screening": kyc_record.sanctions_screening
        },
        "risk_assessment": kyc_record.risk_explanation,
        "timestamps": {
            "submitted": kyc_record.submitted_at,
            "verified": kyc_record.verified_at,
            "completed": kyc_record.completed_at
        }
    }
