"""
Simple daily QR code generation without database
Generates the same code for the entire day based on date and secret
Supports reset functionality to generate new codes for the same day
"""
import hashlib
import base64
from datetime import date
import os

def generate_daily_code(target_date=None, reset_counter=0):
    """
    Generate a consistent daily code based on date, secret, and reset counter
    
    Args:
        target_date: Date object, defaults to today
        reset_counter: Integer to generate different codes for same day (for resets)
        
    Returns:
        str: 16-character daily code
    """
    if target_date is None:
        target_date = date.today()
    
    # Get secret from environment or use default for development
    secret = os.getenv('DAILY_CODE_SECRET', 'default-dev-secret-change-in-production')
    
    # Create deterministic input: secret + date + reset_counter
    date_str = target_date.strftime('%Y-%m-%d')
    input_string = f"{secret}:{date_str}:{reset_counter}"
    
    # Generate hash
    hash_object = hashlib.sha256(input_string.encode())
    hash_bytes = hash_object.digest()
    
    # Convert to URL-safe base64 and take first 16 characters
    b64_string = base64.urlsafe_b64encode(hash_bytes).decode()
    daily_code = b64_string[:16]
    
    return daily_code

def verify_daily_code(provided_code, target_date=None, reset_counter=0):
    """
    Verify if the provided code matches today's daily code
    
    Args:
        provided_code: Code to verify
        target_date: Date to check against, defaults to today
        reset_counter: Reset counter to match against
        
    Returns:
        bool: True if code is valid for the date and reset counter
    """
    expected_code = generate_daily_code(target_date, reset_counter)
    return provided_code.strip() == expected_code

if __name__ == "__main__":
    # Test the function
    today_code = generate_daily_code()
    print(f"Today's code: {today_code}")
    
    # Test verification
    print(f"Verification test: {verify_daily_code(today_code)}")
