#!/usr/bin/env python3
"""
Debug OAuth callback 400 Bad Request errors
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def debug_oauth_callback_error():
    """Debug OAuth callback 400 Bad Request errors"""
    print("🔍 OAuth Callback 400 Bad Request Debug")
    print("=" * 60)
    
    # Check environment setup
    print("\n1. Environment Configuration Check:")
    print("-" * 40)
    
    env_vars = {
        'FLASK_ENV': os.getenv('FLASK_ENV'),
        'OAUTH_PROD_DOMAIN': os.getenv('OAUTH_PROD_DOMAIN'),
        'GOOGLE_CLIENT_ID': os.getenv('GOOGLE_CLIENT_ID'),
        'GOOGLE_CLIENT_SECRET': os.getenv('GOOGLE_CLIENT_SECRET')[:10] + '...' if os.getenv('GOOGLE_CLIENT_SECRET') else None,
        'SECRET_KEY': 'Set' if os.getenv('SECRET_KEY') else 'Not set',
    }
    
    for key, value in env_vars.items():
        status = "✅" if value else "❌"
        print(f"{status} {key}: {value}")
    
    # Test OAuth configuration
    print(f"\n2. Testing OAuth Configuration:")
    print("-" * 40)
    
    try:
        from app import create_app
        app = create_app()
        
        print("✅ Flask app created successfully")
        
        # Check OAuth client configuration
        oauth = app.extensions.get('authlib.integrations.flask_client')
        if oauth and hasattr(oauth, 'google'):
            print("✅ Google OAuth client configured")
            
            # Check client configuration
            google_client = oauth.google
            print(f"✅ Client ID configured: {google_client.client_id[:20]}...")
            print(f"✅ Client Secret configured: {'Yes' if google_client.client_secret else 'No'}")
            
        else:
            print("❌ Google OAuth client not configured properly")
            return False
        
        # Test with request context
        with app.test_request_context():
            from Bifrost.auth_routes import get_dynamic_redirect_uri
            
            redirect_uri = get_dynamic_redirect_uri()
            print(f"✅ Redirect URI: {redirect_uri}")
            
            # Validate redirect URI format
            if redirect_uri.startswith('https://') or redirect_uri.startswith('http://'):
                print("✅ Redirect URI has valid scheme")
            else:
                print("❌ Redirect URI has invalid scheme")
            
            if '/callback' in redirect_uri:
                print("✅ Redirect URI contains callback path")
            else:
                print("❌ Redirect URI missing callback path")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing OAuth configuration: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_common_400_causes():
    """Check common causes of 400 Bad Request errors"""
    print(f"\n3. Common 400 Bad Request Causes:")
    print("-" * 40)
    
    causes = [
        {
            "cause": "Invalid OAuth state parameter",
            "description": "OAuth state parameter is missing or invalid",
            "solution": "Ensure Flask session is working and SECRET_KEY is set"
        },
        {
            "cause": "Malformed callback URL",
            "description": "The callback URL contains invalid characters or format",
            "solution": "Check that redirect URI is properly URL encoded"
        },
        {
            "cause": "Missing or invalid authorization code",
            "description": "Google didn't provide a valid authorization code",
            "solution": "Check Google OAuth client configuration"
        },
        {
            "cause": "Session/Cookie issues",
            "description": "Flask session not working properly",
            "solution": "Ensure SECRET_KEY is set and cookies are enabled"
        },
        {
            "cause": "HTTPS/HTTP mismatch",
            "description": "OAuth configured for HTTPS but app running on HTTP",
            "solution": "Ensure production app is accessible via HTTPS"
        },
        {
            "cause": "Request size too large",
            "description": "OAuth callback request exceeds server limits",
            "solution": "Check server configuration for request size limits"
        }
    ]
    
    for i, cause in enumerate(causes, 1):
        print(f"\n{i}. {cause['cause']}")
        print(f"   Description: {cause['description']}")
        print(f"   Solution: {cause['solution']}")

def test_callback_route():
    """Test the callback route directly"""
    print(f"\n4. Testing Callback Route:")
    print("-" * 40)
    
    try:
        from app import create_app
        app = create_app()
        
        with app.test_client() as client:
            # Test callback route without parameters (should handle gracefully)
            response = client.get('/callback')
            print(f"Callback route status: {response.status_code}")
            
            if response.status_code == 400:
                print("❌ Callback route returns 400 even without parameters")
                print("This suggests an issue in the callback route itself")
            elif response.status_code == 302:
                print("✅ Callback route redirects (expected behavior)")
            else:
                print(f"ℹ️  Callback route returns {response.status_code}")
            
            # Test with minimal OAuth parameters
            test_params = {
                'code': 'test_code',
                'state': 'test_state'
            }
            
            response = client.get('/callback', query_string=test_params)
            print(f"Callback with test params status: {response.status_code}")
            
            if response.status_code == 400:
                print("❌ Callback route returns 400 with basic parameters")
                print("This suggests an issue in OAuth token exchange")
            
    except Exception as e:
        print(f"❌ Error testing callback route: {e}")
        import traceback
        traceback.print_exc()

def check_flask_configuration():
    """Check Flask configuration that might cause 400 errors"""
    print(f"\n5. Flask Configuration Check:")
    print("-" * 40)
    
    try:
        from app import create_app
        app = create_app()
        
        # Check important Flask config
        config_items = [
            'SECRET_KEY',
            'DEBUG',
            'TESTING',
            'SESSION_COOKIE_SECURE',
            'SESSION_COOKIE_HTTPONLY',
            'MAX_CONTENT_LENGTH'
        ]
        
        for item in config_items:
            value = app.config.get(item, 'Not set')
            if item == 'SECRET_KEY' and value != 'Not set':
                value = f"Set ({len(str(value))} chars)"
            print(f"  {item}: {value}")
        
        # Check if SECRET_KEY is properly set
        secret_key = app.config.get('SECRET_KEY')
        if not secret_key or secret_key == 'your-super-secret-key-change-this':
            print("❌ SECRET_KEY is not properly configured")
            print("   This can cause OAuth state validation to fail")
        else:
            print("✅ SECRET_KEY is properly configured")
        
    except Exception as e:
        print(f"❌ Error checking Flask configuration: {e}")

def show_debugging_steps():
    """Show step-by-step debugging instructions"""
    print(f"\n6. Debugging Steps:")
    print("-" * 40)
    
    steps = [
        "1. Check browser developer tools Network tab during OAuth flow",
        "2. Look for the exact request that returns 400",
        "3. Check request headers and parameters",
        "4. Verify the callback URL matches Google OAuth client exactly",
        "5. Check server logs for more detailed error messages",
        "6. Test OAuth flow in development environment first",
        "7. Ensure production app is accessible via HTTPS",
        "8. Verify Google OAuth client has correct redirect URI"
    ]
    
    for step in steps:
        print(f"  {step}")
    
    print(f"\n📋 Quick Fixes to Try:")
    print("-" * 40)
    
    fixes = [
        "Clear browser cookies and try again",
        "Try OAuth flow in incognito/private browsing mode",
        "Check if app is accessible at the production URL",
        "Verify SECRET_KEY is set in production environment",
        "Ensure Google OAuth client has the exact redirect URI",
        "Check if there are any server-side request size limits"
    ]
    
    for fix in fixes:
        print(f"  • {fix}")

def create_test_callback_handler():
    """Create a test callback handler to debug the issue"""
    print(f"\n7. Creating Test Callback Handler:")
    print("-" * 40)
    
    test_handler_code = '''
# Add this temporary route to your auth_routes.py for debugging
@auth_bp.route('/callback-debug')
def callback_debug():
    """Debug version of callback route"""
    import json
    from flask import request
    
    debug_info = {
        'method': request.method,
        'url': request.url,
        'args': dict(request.args),
        'headers': dict(request.headers),
        'form': dict(request.form),
        'json': request.get_json() if request.is_json else None,
        'content_length': request.content_length,
        'content_type': request.content_type,
    }
    
    return f"<pre>{json.dumps(debug_info, indent=2)}</pre>"
'''
    
    print("Add this debug route to see exactly what's being sent:")
    print(test_handler_code)
    
    print("\nThen visit: https://your-domain.com/callback-debug")
    print("This will show you the exact request details")

if __name__ == '__main__':
    try:
        success = debug_oauth_callback_error()
        check_common_400_causes()
        test_callback_route()
        check_flask_configuration()
        show_debugging_steps()
        create_test_callback_handler()
        
        print(f"\n\n🎯 Summary:")
        print("=" * 60)
        if success:
            print("✅ Basic OAuth configuration appears correct")
            print("❓ The 400 error is likely due to:")
            print("   1. Invalid OAuth state parameter")
            print("   2. Session/cookie issues")
            print("   3. Request format problems")
            print("   4. Server configuration issues")
        else:
            print("❌ OAuth configuration has issues that need to be fixed first")
        
        print(f"\n🔧 Next Steps:")
        print("1. Check browser developer tools during OAuth flow")
        print("2. Add the debug callback route to see request details")
        print("3. Check server logs for more specific error messages")
        print("4. Verify production app is accessible via HTTPS")
        
    except Exception as e:
        print(f"\n❌ Debug script failed: {e}")
        import traceback
        traceback.print_exc()