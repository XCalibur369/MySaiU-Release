#!/usr/bin/env python3
"""
Debug production OAuth issues
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def debug_production_oauth():
    """Debug production OAuth configuration and issues"""
    print("🔍 Production OAuth Debug")
    print("=" * 60)
    
    # Check environment variables
    print("\n1. Environment Variables Check:")
    print("-" * 40)
    
    env_vars = {
        'FLASK_ENV': os.getenv('FLASK_ENV'),
        'OAUTH_PROD_DOMAIN': os.getenv('OAUTH_PROD_DOMAIN'),
        'OAUTH_PROD_FORCE_HTTPS': os.getenv('OAUTH_PROD_FORCE_HTTPS'),
        'GOOGLE_CLIENT_ID': os.getenv('GOOGLE_CLIENT_ID'),
        'GOOGLE_CLIENT_SECRET': os.getenv('GOOGLE_CLIENT_SECRET')[:10] + '...' if os.getenv('GOOGLE_CLIENT_SECRET') else None,
    }
    
    for key, value in env_vars.items():
        status = "✅" if value else "❌"
        print(f"{status} {key}: {value}")
    
    # Check if we're in production mode
    flask_env = os.getenv('FLASK_ENV', '').lower()
    if flask_env != 'production':
        print(f"\n❌ FLASK_ENV is '{flask_env}', should be 'production'")
        return False
    
    prod_domain = os.getenv('OAUTH_PROD_DOMAIN')
    if not prod_domain:
        print(f"\n❌ OAUTH_PROD_DOMAIN is not set")
        return False
    
    print(f"\n✅ Production environment detected")
    print(f"✅ Production domain: {prod_domain}")
    
    # Test URI generation
    print(f"\n2. Testing Production URI Generation:")
    print("-" * 40)
    
    try:
        # Set production environment
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = prod_domain
        
        from app import create_app
        app = create_app()
        
        with app.test_request_context():
            from Bifrost.auth_routes import get_dynamic_redirect_uri, get_oauth_uri_manager
            
            # Test URI generation
            redirect_uri = get_dynamic_redirect_uri()
            print(f"Generated URI: {redirect_uri}")
            
            # Validate URI
            if redirect_uri.startswith('https://'):
                print("✅ Uses HTTPS")
            else:
                print("❌ Not using HTTPS")
            
            if prod_domain in redirect_uri:
                print(f"✅ Contains domain: {prod_domain}")
            else:
                print(f"❌ Domain mismatch. Expected: {prod_domain}")
            
            if redirect_uri.endswith('/callback'):
                print("✅ Ends with /callback")
            else:
                print("❌ Doesn't end with /callback")
            
            # Test OAuth URI Manager
            uri_manager = get_oauth_uri_manager()
            if uri_manager:
                print("✅ OAuth URI Manager available")
                all_uris = uri_manager.get_all_valid_uris()
                print(f"All valid URIs: {all_uris}")
            else:
                print("❌ OAuth URI Manager not available")
            
            return redirect_uri
            
    except Exception as e:
        print(f"❌ Error generating production URI: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_production_fallback():
    """Test production fallback behavior"""
    print(f"\n3. Testing Production Fallback:")
    print("-" * 40)
    
    try:
        # Simulate production environment
        os.environ['FLASK_ENV'] = 'production'
        prod_domain = os.getenv('OAUTH_PROD_DOMAIN', 'example.com')
        
        from app import create_app
        app = create_app()
        
        with app.test_request_context():
            from Bifrost.auth_routes import get_dynamic_redirect_uri
            
            # Test fallback behavior
            redirect_uri = get_dynamic_redirect_uri()
            print(f"Fallback URI: {redirect_uri}")
            
            # Check if it's using Flask's url_for fallback
            from flask import url_for
            try:
                flask_uri = url_for('auth.callback', _external=True, _scheme='https')
                print(f"Flask url_for URI: {flask_uri}")
                
                if redirect_uri == flask_uri:
                    print("✅ Using Flask url_for fallback")
                else:
                    print("✅ Using dynamic URI generation")
            except Exception as e:
                print(f"Flask url_for error: {e}")
                
    except Exception as e:
        print(f"❌ Fallback test error: {e}")

def check_google_oauth_config():
    """Check Google OAuth configuration"""
    print(f"\n4. Google OAuth Configuration Check:")
    print("-" * 40)
    
    client_id = os.getenv('GOOGLE_CLIENT_ID')
    if client_id:
        print(f"✅ Client ID: {client_id}")
        print(f"🔗 Google Console: https://console.cloud.google.com/apis/credentials")
        
        prod_domain = os.getenv('OAUTH_PROD_DOMAIN')
        if prod_domain:
            expected_uri = f"https://{prod_domain}/callback"
            print(f"\n📋 Add this URI to your Google OAuth client:")
            print(f"   {expected_uri}")
        
    else:
        print("❌ GOOGLE_CLIENT_ID not found")

def show_production_checklist():
    """Show production deployment checklist"""
    print(f"\n5. Production Deployment Checklist:")
    print("-" * 40)
    
    checklist = [
        "Set FLASK_ENV=production",
        "Set OAUTH_PROD_DOMAIN=yourdomain.com",
        "Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET",
        "Deploy application to production server",
        "Add https://yourdomain.com/callback to Google OAuth client",
        "Test OAuth login at https://yourdomain.com/login",
        "Check application logs for errors"
    ]
    
    for i, item in enumerate(checklist, 1):
        print(f"{i}. {item}")

if __name__ == '__main__':
    try:
        redirect_uri = debug_production_oauth()
        test_production_fallback()
        check_google_oauth_config()
        show_production_checklist()
        
        if redirect_uri:
            print(f"\n\n🎯 Production URI Generated:")
            print("=" * 60)
            print(f"➡️  {redirect_uri}")
            print(f"\nAdd this EXACT URI to your Google OAuth client!")
        else:
            print(f"\n\n❌ Production URI generation failed!")
            print("Check the errors above and fix the configuration.")
        
    except Exception as e:
        print(f"\n❌ Debug failed: {e}")
        import traceback
        traceback.print_exc()