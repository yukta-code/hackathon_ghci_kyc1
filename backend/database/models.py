from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, JSON, Text, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

Base = declarative_base()


class RiskCategory(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class VerificationStatus(str, enum.Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True)
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    phone_number = Column(String)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    role = Column(String, default="user")  # user, admin, compliance_officer
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    kyc_records = relationship("KYCRecord", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")


class KYCRecord(Base):
    __tablename__ = "kyc_records"
    
    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Document Information
    document_type = Column(String)  # aadhaar, passport, drivers_license
    document_number = Column(String)
    document_s3_key = Column(String)
    selfie_s3_key = Column(String)
    
    # Extracted Fields (JSON)
    extracted_fields = Column(JSON)
    
    # Verification Results
    document_classification = Column(JSON)
    ocr_results = Column(JSON)
    face_verification = Column(JSON)
    document_verification = Column(JSON)
    forgery_detection = Column(JSON)
    sanctions_screening = Column(JSON)
    
    # Risk Assessment
    risk_score = Column(Float)
    risk_category = Column(Enum(RiskCategory))
    risk_explanation = Column(JSON)
    
    # Status
    status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING)
    rejection_reason = Column(Text)
    
    # Timestamps
    submitted_at = Column(DateTime, default=datetime.utcnow)
    verified_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Metadata
    ip_address = Column(String)
    user_agent = Column(String)
    geolocation = Column(JSON)
    
    # Relationships
    user = relationship("User", back_populates="kyc_records")
    audit_logs = relationship("AuditLog", back_populates="kyc_record")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"))
    kyc_record_id = Column(String, ForeignKey("kyc_records.id"))
    
    # Audit Information
    action = Column(String, nullable=False)  # create, update, approve, reject, review
    actor_id = Column(String)  # Who performed the action
    actor_role = Column(String)  # Role of the actor
    
    # Details
    details = Column(JSON)
    changes = Column(JSON)  # Before/after for updates
    
    # Context
    ip_address = Column(String)
    user_agent = Column(String)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    kyc_record = relationship("KYCRecord", back_populates="audit_logs")


class APIKey(Base):
    __tablename__ = "api_keys"
    
    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"))
    key_hash = Column(String, unique=True, nullable=False)
    name = Column(String)
    is_active = Column(Boolean, default=True)
    permissions = Column(JSON)  # List of allowed operations
    rate_limit = Column(Integer, default=100)  # Requests per hour
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)
    last_used_at = Column(DateTime)


class Configuration(Base):
    __tablename__ = "configurations"
    
    id = Column(Integer, primary_key=True)
    key = Column(String, unique=True, nullable=False)
    value = Column(JSON)
    description = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    updated_by = Column(String)
