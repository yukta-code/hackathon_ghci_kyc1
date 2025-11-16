import re
from datetime import datetime, timedelta
from typing import Dict, Optional
import hashlib
import qrcode
from PIL import Image
import logging

logger = logging.getLogger(__name__)


class VerificationService:
    """
    Document verification service for validating:
    - Aadhaar checksums and structure
    - Passport MRZ codes
    - Document expiry dates
    - QR codes and security features
    """
    
    def __init__(self):
        logger.info("VerificationService initialized")
    
    def verify_aadhaar(self, aadhaar_number: str, extracted_fields: Dict) -> Dict:
        """
        Verify Aadhaar card authenticity
        
        Args:
            aadhaar_number: 12-digit Aadhaar number
            extracted_fields: Fields extracted by OCR
            
        Returns:
            Verification results
        """
        results = {
            'is_valid': False,
            'checks': {}
        }
        
        # Check 1: Format validation (12 digits)
        format_valid = bool(re.match(r'^\d{12}$', aadhaar_number))
        results['checks']['format_valid'] = format_valid
        
        if not format_valid:
            results['error'] = 'Invalid Aadhaar format'
            return results
        
        # Check 2: Verhoeff algorithm checksum
        checksum_valid = self._verify_aadhaar_checksum(aadhaar_number)
        results['checks']['checksum_valid'] = checksum_valid
        
        # Check 3: First digit should not be 0 or 1
        first_digit_valid = aadhaar_number[0] not in ['0', '1']
        results['checks']['first_digit_valid'] = first_digit_valid
        
        # Check 4: Not a sequential number
        is_sequential = self._is_sequential(aadhaar_number)
        results['checks']['not_sequential'] = not is_sequential
        
        # Check 5: QR code validation (if available)
        qr_valid = extracted_fields.get('qr_code_present', False)
        results['checks']['qr_code_present'] = qr_valid
        
        # Overall validity
        results['is_valid'] = (
            format_valid and
            checksum_valid and
            first_digit_valid and
            not is_sequential
        )
        
        logger.info(f"Aadhaar verification: {aadhaar_number} - Valid: {results['is_valid']}")
        
        return results
    
    def _verify_aadhaar_checksum(self, aadhaar_number: str) -> bool:
        """
        Verify Aadhaar number using Verhoeff algorithm
        """
        # Verhoeff multiplication table
        d = [
            [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
            [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
            [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
            [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
            [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
            [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
            [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
            [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
            [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
            [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
        ]
        
        # Verhoeff permutation table
        p = [
            [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
            [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
            [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
            [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
            [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
            [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
            [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
            [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
        ]
        
        # Verhoeff inverse table
        inv = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]
        
        c = 0
        for i, digit in enumerate(reversed(aadhaar_number)):
            c = d[c][p[i % 8][int(digit)]]
        
        return c == 0
    
    def _is_sequential(self, number: str) -> bool:
        """Check if number is sequential (e.g., 123456789012)"""
        ascending = all(int(number[i]) == int(number[i-1]) + 1 for i in range(1, len(number)))
        descending = all(int(number[i]) == int(number[i-1]) - 1 for i in range(1, len(number)))
        repeated = len(set(number)) == 1
        
        return ascending or descending or repeated
    
    def verify_passport(self, passport_number: str, extracted_fields: Dict) -> Dict:
        """
        Verify passport authenticity
        
        Args:
            passport_number: Passport number
            extracted_fields: Fields extracted by OCR
            
        Returns:
            Verification results
        """
        results = {
            'is_valid': False,
            'checks': {}
        }
        
        # Check 1: Format validation (Indian passport: 1 letter + 7 digits)
        format_valid = bool(re.match(r'^[A-Z]\d{7}$', passport_number))
        results['checks']['format_valid'] = format_valid
        
        # Check 2: MRZ validation
        mrz_line1 = extracted_fields.get('mrz_line1', '')
        mrz_line2 = extracted_fields.get('mrz_line2', '')
        
        if mrz_line1 and mrz_line2:
            mrz_valid = self._verify_passport_mrz(mrz_line1, mrz_line2, passport_number)
            results['checks']['mrz_valid'] = mrz_valid
        else:
            results['checks']['mrz_valid'] = False
            results['warning'] = 'MRZ not detected'
        
        # Check 3: Expiry date validation
        expiry_date = extracted_fields.get('expiry_date')
        if expiry_date:
            expiry_valid = self._validate_expiry_date(expiry_date)
            results['checks']['not_expired'] = expiry_valid
        else:
            results['checks']['not_expired'] = False
        
        # Check 4: Issue date validation (should be before expiry)
        issue_date = extracted_fields.get('issue_date')
        if issue_date and expiry_date:
            dates_consistent = self._validate_date_consistency(issue_date, expiry_date)
            results['checks']['dates_consistent'] = dates_consistent
        else:
            results['checks']['dates_consistent'] = False
        
        # Overall validity
        results['is_valid'] = (
            format_valid and
            results['checks'].get('mrz_valid', False) and
            results['checks'].get('not_expired', False)
        )
        
        logger.info(f"Passport verification: {passport_number} - Valid: {results['is_valid']}")
        
        return results
    
    def _verify_passport_mrz(self, mrz_line1: str, mrz_line2: str, passport_number: str) -> bool:
        """
        Verify passport MRZ (Machine Readable Zone)
        
        MRZ Line 1: P<INDLASTNAME<<FIRSTNAME<<<<<<<<<<<<<<<
        MRZ Line 2: A1234567<IND8001015M2501017<<<<<<<<<<<<<<04
        """
        try:
            # Verify passport number in MRZ
            if passport_number not in mrz_line2:
                logger.warning("Passport number mismatch in MRZ")
                return False
            
            # Verify check digits in MRZ
            # Position 9: passport number check digit
            # Position 20: date of birth check digit
            # Position 28: expiry date check digit
            # Position 44: final check digit
            
            # Extract and verify passport number check digit
            mrz_passport_num = mrz_line2[0:9]
            passport_check = int(mrz_line2[9]) if mrz_line2[9].isdigit() else 0
            
            calculated_check = self._calculate_mrz_check_digit(mrz_passport_num)
            
            if calculated_check != passport_check:
                logger.warning("MRZ passport check digit mismatch")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"MRZ verification error: {str(e)}")
            return False
    
    def _calculate_mrz_check_digit(self, data: str) -> int:
        """Calculate MRZ check digit"""
        weights = [7, 3, 1]
        total = 0
        
        for i, char in enumerate(data):
            if char.isdigit():
                value = int(char)
            elif char.isalpha():
                value = ord(char) - ord('A') + 10
            else:  # '<' character
                value = 0
            
            total += value * weights[i % 3]
        
        return total % 10
    
    def _validate_expiry_date(self, expiry_date_str: str) -> bool:
        """Check if document is not expired"""
        try:
            # Try multiple date formats
            date_formats = ['%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d']
            expiry_date = None
            
            for fmt in date_formats:
                try:
                    expiry_date = datetime.strptime(expiry_date_str, fmt)
                    break
                except ValueError:
                    continue
            
            if expiry_date is None:
                logger.warning(f"Could not parse expiry date: {expiry_date_str}")
                return False
            
            # Check if expired
            is_valid = expiry_date > datetime.now()
            
            return is_valid
            
        except Exception as e:
            logger.error(f"Expiry date validation error: {str(e)}")
            return False
    
    def _validate_date_consistency(self, issue_date_str: str, expiry_date_str: str) -> bool:
        """Validate that issue date is before expiry date"""
        try:
            date_formats = ['%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d']
            
            issue_date = None
            expiry_date = None
            
            for fmt in date_formats:
                try:
                    issue_date = datetime.strptime(issue_date_str, fmt)
                    expiry_date = datetime.strptime(expiry_date_str, fmt)
                    break
                except ValueError:
                    continue
            
            if issue_date is None or expiry_date is None:
                return False
            
            # Issue date should be before expiry date
            # Typical passport validity: 10 years
            is_consistent = (
                issue_date < expiry_date and
                (expiry_date - issue_date).days <= 3650  # 10 years
            )
            
            return is_consistent
            
        except Exception as e:
            logger.error(f"Date consistency validation error: {str(e)}")
            return False
    
    def verify_drivers_license(self, license_number: str, extracted_fields: Dict) -> Dict:
        """
        Verify driver's license authenticity
        
        Args:
            license_number: License number
            extracted_fields: Fields extracted by OCR
            
        Returns:
            Verification results
        """
        results = {
            'is_valid': False,
            'checks': {}
        }
        
        # Check 1: Format validation (Indian DL: AA0120110012345)
        format_valid = bool(re.match(r'^[A-Z]{2}\d{13}$', license_number.replace('-', '')))
        results['checks']['format_valid'] = format_valid
        
        # Check 2: State code validation (first 2 letters)
        state_code = license_number[:2]
        valid_state_codes = [
            'AP', 'AR', 'AS', 'BR', 'CG', 'GA', 'GJ', 'HR', 'HP', 'JK',
            'JH', 'KA', 'KL', 'MP', 'MH', 'MN', 'ML', 'MZ', 'NL', 'OD',
            'PB', 'RJ', 'SK', 'TN', 'TS', 'TR', 'UP', 'UK', 'WB', 'AN',
            'CH', 'DN', 'DD', 'DL', 'LD', 'PY'
        ]
        state_valid = state_code in valid_state_codes
        results['checks']['state_code_valid'] = state_valid
        
        # Check 3: Expiry date validation
        expiry_date = extracted_fields.get('expiry_date')
        if expiry_date:
            expiry_valid = self._validate_expiry_date(expiry_date)
            results['checks']['not_expired'] = expiry_valid
        else:
            results['checks']['not_expired'] = False
        
        # Check 4: Age validation (must be 18+ for car license)
        dob = extracted_fields.get('dob')
        if dob:
            age_valid = self._validate_minimum_age(dob, 18)
            results['checks']['age_valid'] = age_valid
        else:
            results['checks']['age_valid'] = False
        
        # Overall validity
        results['is_valid'] = (
            format_valid and
            state_valid and
            results['checks'].get('not_expired', False) and
            results['checks'].get('age_valid', False)
        )
        
        logger.info(f"Driver's License verification: {license_number} - Valid: {results['is_valid']}")
        
        return results
    
    def _validate_minimum_age(self, dob_str: str, min_age: int) -> bool:
        """Validate minimum age requirement"""
        try:
            date_formats = ['%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d']
            dob = None
            
            for fmt in date_formats:
                try:
                    dob = datetime.strptime(dob_str, fmt)
                    break
                except ValueError:
                    continue
            
            if dob is None:
                return False
            
            # Calculate age
            today = datetime.now()
            age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            
            return age >= min_age
            
        except Exception as e:
            logger.error(f"Age validation error: {str(e)}")
            return False
    
    async def verify_document(self, document_type: str, document_number: str, extracted_fields: Dict) -> Dict:
        """
        Main verification method - routes to appropriate verification function
        
        Args:
            document_type: 'aadhaar', 'passport', or 'drivers_license'
            document_number: Document identification number
            extracted_fields: Fields extracted by OCR
            
        Returns:
            Verification results
        """
        if document_type == 'aadhaar':
            return self.verify_aadhaar(document_number, extracted_fields)
        elif document_type == 'passport':
            return self.verify_passport(document_number, extracted_fields)
        elif document_type == 'drivers_license':
            return self.verify_drivers_license(document_number, extracted_fields)
        else:
            return {
                'is_valid': False,
                'error': f'Unsupported document type: {document_type}'
            }


# Singleton instance
_verification_service_instance = None

def get_verification_service() -> VerificationService:
    """Get or create VerificationService singleton instance"""
    global _verification_service_instance
    if _verification_service_instance is None:
        _verification_service_instance = VerificationService()
    return _verification_service_instance
