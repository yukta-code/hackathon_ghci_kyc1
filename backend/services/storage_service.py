import boto3
from botocore.exceptions import ClientError
from cryptography.fernet import Fernet
from typing import Optional, Dict
import logging
import os
import io
from PIL import Image

logger = logging.getLogger(__name__)


class StorageService:
    """
    Storage service - uses AWS S3 if configured, falls back to DEMO mode
    """
    
    def __init__(self):
        self.bucket_name = os.getenv('AWS_S3_BUCKET', 'kyc-documents-bucket')
        self.storage_mode = 'DEMO'
        self.s3_client = None
        self.cipher = None
        
        # Check if AWS credentials are configured
        aws_key = os.getenv('AWS_ACCESS_KEY_ID')
        aws_secret = os.getenv('AWS_SECRET_ACCESS_KEY')
        
        if aws_key and aws_secret and aws_key not in ['your_aws_access_key', 'AKIAIOSFODNN7EXAMPLE']:
            # Initialize S3 client
            try:
                self.s3_client = boto3.client(
                    's3',
                    region_name=os.getenv('AWS_REGION', 'us-east-1'),
                    aws_access_key_id=aws_key,
                    aws_secret_access_key=aws_secret
                )
                
                # Check if bucket exists, create if not
                self._ensure_bucket_exists()
                
                self.storage_mode = 'S3'
                logger.info(f"StorageService initialized with AWS S3 bucket: {self.bucket_name}")
                
                # Initialize encryption (optional)
                encryption_key = os.getenv('ENCRYPTION_KEY')
                self.cipher = Fernet(encryption_key.encode()) if encryption_key else None
                
            except Exception as e:
                logger.warning(f"AWS S3 initialization failed: {e}")
                logger.info("Falling back to DEMO mode")
                self.storage_mode = 'DEMO'
                self.s3_client = None
        else:
            logger.info("AWS credentials not configured - using DEMO mode")
    
    def _ensure_bucket_exists(self):
        """Check if S3 bucket exists, create if not"""
        try:
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"S3 bucket {self.bucket_name} exists")
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                # Bucket doesn't exist, create it
                try:
                    region = os.getenv('AWS_REGION', 'us-east-1')
                    if region == 'us-east-1':
                        self.s3_client.create_bucket(Bucket=self.bucket_name)
                    else:
                        self.s3_client.create_bucket(
                            Bucket=self.bucket_name,
                            CreateBucketConfiguration={'LocationConstraint': region}
                        )
                    
                    # Enable versioning for compliance
                    self.s3_client.put_bucket_versioning(
                        Bucket=self.bucket_name,
                        VersioningConfiguration={'Status': 'Enabled'}
                    )
                    
                    # Set bucket encryption
                    self.s3_client.put_bucket_encryption(
                        Bucket=self.bucket_name,
                        ServerSideEncryptionConfiguration={
                            'Rules': [
                                {
                                    'ApplyServerSideEncryptionByDefault': {
                                        'SSEAlgorithm': 'AES256'
                                    }
                                }
                            ]
                        }
                    )
                    
                    logger.info(f"Created S3 bucket {self.bucket_name} with versioning and encryption")
                except ClientError as create_error:
                    logger.error(f"Failed to create bucket: {create_error}")
                    raise
            else:
                logger.error(f"Error accessing bucket: {e}")
                raise
    
    def upload_document(
        self,
        file_data: bytes,
        user_id: str,
        document_type: str,
        file_extension: str = 'jpg'
    ) -> Dict:
        """
        Upload document to AWS S3 (if configured) or simulate in DEMO mode
        """
        from datetime import datetime
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        s3_key = f"kyc/{user_id}/{document_type}_{timestamp}.{file_extension}"
        
        # DEMO mode - just return success without actual upload
        if self.storage_mode == 'DEMO':
            logger.info(f"DEMO: Simulated upload for {s3_key}")
            return {
                'success': True,
                's3_key': s3_key,
                'bucket': self.bucket_name,
                'encrypted': False,
                'size_bytes': len(file_data),
                'demo_mode': True
            }
        
        # Real S3 upload
        try:
            # Optional client-side encryption
            upload_data = file_data
            encrypted = False
            if self.cipher:
                upload_data = self.cipher.encrypt(file_data)
                encrypted = True
            
            # Upload to S3 with server-side encryption
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=upload_data,
                ServerSideEncryption='AES256',
                Metadata={
                    'user_id': user_id,
                    'document_type': document_type,
                    'encrypted': str(encrypted)
                }
            )
            
            logger.info(f"Document uploaded to S3: {s3_key} (encrypted: {encrypted})")
            
            return {
                'success': True,
                's3_key': s3_key,
                'bucket': self.bucket_name,
                'encrypted': encrypted,
                'size_bytes': len(file_data)
            }
            
        except ClientError as e:
            logger.error(f"S3 upload error: {str(e)}")
            raise Exception(f"Document upload failed: {str(e)}")
    
    def download_document(self, s3_key: str) -> Optional[bytes]:
        """
        Download document from AWS S3 or return placeholder in DEMO mode
        """
        # DEMO mode - return realistic placeholder image
        if self.storage_mode == 'DEMO':
            logger.info(f"DEMO: Simulated download for {s3_key}")
            # Create a realistic size image (1200x900 pixels) for testing
            img = Image.new('RGB', (1200, 900), color=(240, 240, 240))
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='JPEG', quality=85)
            return img_bytes.getvalue()
        
        # Real S3 download
        try:
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            
            file_data = response['Body'].read()
            
            # Decrypt if encrypted
            metadata = response.get('Metadata', {})
            if metadata.get('encrypted') == 'True' and self.cipher:
                file_data = self.cipher.decrypt(file_data)
            
            logger.info(f"Document downloaded from S3: {s3_key}")
            return file_data
            
        except ClientError as e:
            logger.error(f"S3 download error: {str(e)}")
            return None
    
    def get_presigned_url(self, s3_key: str, expiration: int = 3600) -> Optional[str]:
        """
        Generate presigned URL for temporary access
        
        Args:
            s3_key: S3 object key
            expiration: URL expiration time in seconds
            
        Returns:
            Presigned URL or None
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': s3_key
                },
                ExpiresIn=expiration
            )
            return url
        except ClientError as e:
            logger.error(f"Presigned URL error: {str(e)}")
            return None
    
    def delete_document(self, s3_key: str) -> bool:
        """
        Delete document from S3
        
        Args:
            s3_key: S3 object key
            
        Returns:
            True if successful
        """
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=s3_key
            )
            logger.info(f"Document deleted: {s3_key}")
            return True
        except ClientError as e:
            logger.error(f"S3 delete error: {str(e)}")
            return False
    
    def list_user_documents(self, user_id: str) -> list:
        """
        List all documents for a user
        
        Args:
            user_id: User ID
            
        Returns:
            List of S3 keys
        """
        try:
            prefix = f"kyc/{user_id}/"
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )
            
            if 'Contents' in response:
                return [obj['Key'] for obj in response['Contents']]
            else:
                return []
                
        except ClientError as e:
            logger.error(f"S3 list error: {str(e)}")
            return []


# Singleton instance
_storage_service_instance = None

def get_storage_service() -> StorageService:
    """Get or create StorageService singleton instance"""
    global _storage_service_instance
    if _storage_service_instance is None:
        _storage_service_instance = StorageService()
    return _storage_service_instance
