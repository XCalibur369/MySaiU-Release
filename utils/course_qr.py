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
    """Generate a unique token for course QR code that changes every 10 seconds"""
    if timestamp is None:
        timestamp = datetime.now()
    
    # Round timestamp to nearest 10 seconds for consistency
    rounded_timestamp = timestamp.replace(second=(timestamp.second // 10) * 10, microsecond=0)
    
    # Create a unique token using course code and rounded timestamp
    token_data = f"{course_code}:{rounded_timestamp.isoformat()}:course_attendance"
    token = hashlib.sha256(token_data.encode()).hexdigest()[:16]
    
    return token, rounded_timestamp

def validate_course_qr_token(course_code, provided_token, max_age_seconds=30):
    """Validate if the provided token is valid for the course within the time window"""
    current_time = datetime.now()
    print(f"VALIDATION DEBUG: Checking token '{provided_token}' for course '{course_code}'")
    print(f"VALIDATION DEBUG: Current time: {current_time} (second: {current_time.second})")
    print(f"VALIDATION DEBUG: Max age: {max_age_seconds} seconds")
    
    # Check tokens from the last max_age_seconds (allowing for some clock drift)
    for i in range(0, max_age_seconds + 10, 10):
        check_time = current_time - timedelta(seconds=i)
        expected_token, rounded_time = generate_course_qr_token(course_code, check_time)
        
        print(f"VALIDATION DEBUG: Checking {i}s ago - time: {check_time} -> rounded: {rounded_time} -> token: {expected_token}")
        
        if provided_token == expected_token:
            print(f"VALIDATION DEBUG: ✅ MATCH FOUND at {i}s ago!")
            return True, check_time
    
    print(f"VALIDATION DEBUG: ❌ NO MATCH FOUND")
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
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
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

def is_qr_token_expired(last_updated, max_age_seconds=10):
    """Check if QR token needs to be refreshed"""
    if not last_updated:
        return True
    
    time_diff = (datetime.now() - last_updated).total_seconds()
    return time_diff >= max_age_seconds