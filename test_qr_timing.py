#!/usr/bin/env python3

"""
Test script to debug QR token timing issues
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.course_qr import generate_course_qr_token, validate_course_qr_token
from datetime import datetime, timedelta
import time

def test_timing_logic():
    print("=== QR Token Timing Test ===")
    course_code = "CS101"
    
    print(f"\nCurrent time: {datetime.now()}")
    print(f"Testing with course: {course_code}")
    
    # Generate a token now
    token1, timestamp1 = generate_course_qr_token(course_code)
    print(f"\nGenerated Token 1: {token1}")
    print(f"Token 1 Timestamp: {timestamp1}")
    print(f"Token 1 rounded seconds: {timestamp1.second}")
    
    # Test immediate validation
    is_valid, valid_time = validate_course_qr_token(course_code, token1, max_age_seconds=15)
    print(f"\nImmediate validation: {is_valid} (should be True)")
    print(f"Valid timestamp: {valid_time}")
    
    # Wait a moment and test again
    print("\n--- Waiting 2 seconds ---")
    time.sleep(2)
    
    # Test validation after 2 seconds
    is_valid, valid_time = validate_course_qr_token(course_code, token1, max_age_seconds=15)
    print(f"After 2 seconds: {is_valid} (should be True)")
    print(f"Valid timestamp: {valid_time}")
    
    # Generate a new token and see if it's different
    token2, timestamp2 = generate_course_qr_token(course_code)
    print(f"\nGenerated Token 2: {token2}")
    print(f"Token 2 Timestamp: {timestamp2}")
    print(f"Token 2 rounded seconds: {timestamp2.second}")
    
    print(f"\nTokens are same: {token1 == token2}")
    
    # Test what happens at the 10-second boundary
    print("\n=== Testing 10-second boundary ===")
    current_time = datetime.now()
    seconds_to_next_10 = 10 - (current_time.second % 10)
    print(f"Current second: {current_time.second}")
    print(f"Seconds until next 10-second mark: {seconds_to_next_10}")
    
    # Show what tokens would be generated for the last few 10-second intervals
    print("\n=== Recent Token History ===")
    for i in range(0, 30, 10):
        check_time = current_time - timedelta(seconds=i)
        token, timestamp = generate_course_qr_token(course_code, check_time)
        print(f"{i}s ago: {token} at {timestamp}")

if __name__ == "__main__":
    test_timing_logic()