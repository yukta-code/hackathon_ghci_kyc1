from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from database.database import get_db
from database.models import User, KYCRecord, AuditLog, VerificationStatus
from routes.auth import get_current_user

router = APIRouter()


def require_admin(current_user: User = Depends(get_current_user)):
    """Dependency to require admin role"""
    if current_user.role not in ['admin', 'compliance_officer']:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


class KYCStatusUpdate(BaseModel):
    status: str
    reason: str = None


@router.get("/kyc/pending")
async def get_pending_kyc(
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Get all pending KYC records for manual review
    """
    records = db.query(KYCRecord).filter(
        KYCRecord.status == VerificationStatus.MANUAL_REVIEW
    ).offset(skip).limit(limit).all()
    
    return {
        "total": len(records),
        "records": records
    }


@router.put("/kyc/{kyc_id}/status")
async def update_kyc_status(
    kyc_id: str,
    status_update: KYCStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Update KYC record status (admin only)
    """
    kyc_record = db.query(KYCRecord).filter(KYCRecord.id == kyc_id).first()
    
    if not kyc_record:
        raise HTTPException(status_code=404, detail="KYC record not found")
    
    # Update status
    old_status = kyc_record.status
    kyc_record.status = getattr(VerificationStatus, status_update.status.upper())
    
    if status_update.reason:
        kyc_record.rejection_reason = status_update.reason
    
    # Create audit log
    audit = AuditLog(
        id=str(uuid.uuid4()),
        user_id=kyc_record.user_id,
        kyc_record_id=kyc_id,
        action='status_update',
        actor_id=admin.id,
        actor_role=admin.role,
        changes={
            'old_status': old_status.value,
            'new_status': status_update.status,
            'reason': status_update.reason
        }
    )
    
    db.add(audit)
    db.commit()
    
    return {"message": "Status updated successfully"}


@router.get("/stats")
async def get_statistics(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Get system statistics
    """
    total_users = db.query(User).count()
    total_kyc = db.query(KYCRecord).count()
    
    pending = db.query(KYCRecord).filter(
        KYCRecord.status == VerificationStatus.PENDING
    ).count()
    
    in_progress = db.query(KYCRecord).filter(
        KYCRecord.status == VerificationStatus.IN_PROGRESS
    ).count()
    
    approved = db.query(KYCRecord).filter(
        KYCRecord.status == VerificationStatus.APPROVED
    ).count()
    
    rejected = db.query(KYCRecord).filter(
        KYCRecord.status == VerificationStatus.REJECTED
    ).count()
    
    manual_review = db.query(KYCRecord).filter(
        KYCRecord.status == VerificationStatus.MANUAL_REVIEW
    ).count()
    
    return {
        "users": {
            "total": total_users
        },
        "kyc": {
            "total": total_kyc,
            "pending": pending,
            "in_progress": in_progress,
            "approved": approved,
            "rejected": rejected,
            "manual_review": manual_review
        }
    }
