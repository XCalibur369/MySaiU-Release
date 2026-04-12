"""
Course QR Code Generation Utilities
Handles QR code generation and validation for course attendance
"""

import hashlib
import json
import qrcode
import io
import base64
from datetime import datetime, timedelta
import secrets

def generate_course_qr_token(course_code, timestamp=None):
    """Generate a unique token for course QR code that changes every 6 seconds"""
    if timestamp is None:
        timestamp = datetime.now()
    
    # Round timestamp to nearest 6 seconds for consistency
    rounded_timestamp = timestamp.replace(second=(timestamp.second // 6) * 6, microsecond=0)
    
    # Create a unique token using course code and rounded timestamp
    token_data = f"{course_code}:{rounded_timestamp.isoformat()}:course_attendance"
    token = hashlib.sha256(token_data.encode()).hexdigest()[:16]
    
    return token, rounded_timestamp

def validate_course_qr_token(course_code, provided_token, max_age_seconds=6):
    """Validate if the provided token is valid for the course within the time window"""
    current_time = datetime.now()
    print(f"VALIDATION DEBUG: Checking token '{provided_token}' for course '{course_code}'")
    print(f"VALIDATION DEBUG: Current time: {current_time} (second: {current_time.second})")
    print(f"VALIDATION DEBUG: Max age: {max_age_seconds} seconds")

    # Tokens are always 16 hex chars — reject anything shorter immediately
    if not provided_token or len(provided_token) < 16:
        print(f"VALIDATION DEBUG: ❌ REJECTED — token too short ({len(provided_token) if provided_token else 0} chars)")
        return False, None

    # Also reject if the token looks like a course code (all uppercase letters/digits, no hex pattern)
    # Valid tokens are lowercase hex strings
    if not all(c in '0123456789abcdef' for c in provided_token):
        print(f"VALIDATION DEBUG: ❌ REJECTED — token contains non-hex characters")
        return False, None

    # Check all 6-second windows that fall within max_age_seconds
    windows_to_check = max(1, (max_age_seconds // 6) + 1)

    for i in range(windows_to_check):
        check_time = current_time - timedelta(seconds=i * 6)
        expected_token, rounded_time = generate_course_qr_token(course_code, check_time)
        print(f"VALIDATION DEBUG: Window {i} - time: {check_time} -> rounded: {rounded_time} -> token: {expected_token}")
        if provided_token == expected_token:
            print(f"VALIDATION DEBUG: ✅ MATCH FOUND at window {i}!")
            return True, check_time

    print(f"VALIDATION DEBUG: ❌ NO MATCH - Token expired or invalid")
    return False, None

def generate_course_qr_image(course_code, session_id=None):
    """Generate QR code image for course attendance"""
    try:
        # Generate current token
        token, timestamp = generate_course_qr_token(course_code)
        
        # QR code data
        qr_data = {
            'type': 'course_attendance',
            'course_code': course_code,
            'token': token,
            'timestamp': timestamp.isoformat(),
            'session_id': session_id
        }
        
        # Create QR code
        # ERROR_CORRECT_H allows recovery from up to 30% distortion (better for projectors)
        # box_size=20 makes the QR larger and easier to scan from distance
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=20,
            border=6,
        )
        
        qr.add_data(json.dumps(qr_data))
        qr.make(fit=True)
        
        # Create QR code image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64 for web display
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return img_str, token, timestamp
        
    except Exception as e:
        print(f"Error generating QR code: {str(e)}")
        return None, None, None

def is_qr_token_expired(last_updated, max_age_seconds=6):
    """Check if QR token needs to be refreshed"""
    if not last_updated:
        return True
    
    time_diff = (datetime.now() - last_updated).total_seconds()
    return time_diff >= max_age_seconds