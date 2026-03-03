#!/usr/bin/env python3
"""
Verify the actual callback URL that Flask generates
"""

import os
from dotenv import load_dotenv
from app import create_app

# Load environment variables
load_dotenv()

def verify_callback_url():
    """Verify what URL Flask generates for the callback route"""
    print("🔍 Verifying Callback URL")
    print("=" * 50)
    
    app = create_app()
    
    with app.test_request_context():
        from flask import url_for
        
        try:
            # Test different ways to reference the callback
            callback_url_1 = url_for('auth.callback')
            print(f"url_for('auth.callback'): {callback_url_1}")
        except Exception as e:
            print(f"url_for('auth.callback') failed: {e}")
        
        try:
            callback_url_2 = url_for('callback')
            print(f"url_for('callback'): {callback_url_2}")
        except Exception as e:
            print(f"url_for('callback') failed: {e}")
        
        try:
            # Test with external=True
            callback_url_3 = url_for('auth.callback', _external=True)
            print(f"url_for('auth.callback', _external=True): {callback_url_3}")
        except Exception as e:
            print(f"url_for('auth.callback', _external=True) failed: {e}")
        
        # List all routes to see what's available
        print(f"\n📋 All registered routes:")
        print("-" * 30)
        for rule in app.url_map.iter_rules():
            if 'callback' in rule.rule.lower():
                print(f"Route: {rule.rule} -> Endpoint: {rule.endpoint}")

if __name__ == '__main__':
    verify_callback_url()