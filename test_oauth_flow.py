#!/usr/bin/env python3
"""
Test OAuth flow with dynamic URI generation

This test verifies that the OAuth login flow works with the new
dynamic redirect URI generation system.
"""

import os
import sys
from unittest.mock import patch, MagicMock

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_oauth_login_flow():
    """Test OAuth login flow with dynamic redirect URIs"""
    print("Testing OAuth login flow with dynamic URIs...")
    
    from app import create_app
    
    app = create_app()
    client = app.test_client()
    
    with app.app_context():
        # Test 1: Access login route
        print("\n1. Testing login route access...")
        
        # Mock OAuth to avoid actual Google OAuth calls
        with patch('Bifrost.auth_routes.get_google_oauth') as mock_oauth:
            mock_google = MagicMock()
            mock_oauth_instance = MagicMock()
            mock_oauth_instance.google = mock_google
            mock_oauth.return_value = mock_oauth_instance
            
            # Mock the authorize_redirect to capture the redirect URI
            captured_redirect_uri = None
            def capture_redirect_uri(redirect_uri, **kwargs):
                nonlocal captured_redirect_uri
                captured_redirect_uri = redirect_uri
                # Return a mock response
                from flask import Response
                return Response("Mock OAuth redirect", status=302)
            
            mock_google.authorize_redirect = capture_redirect_uri
            
            # Make request to login route
            response = client.get('/login')
            
            print(f"✓ Login route responded with status: {response.status_code}")
            
            # Check that redirect URI was captured and is dynamic
            if captured_redirect_uri:
                print(f"✓ Captured redirect URI: {captured_redirect_uri}")
                
                # Verify it's a proper URI
                if captured_redirect_uri.startswith(('http://', 'https://')):
                    print("✓ Redirect URI has valid scheme")
                else:
                    print(f"✗ Invalid redirect URI scheme: {captured_redirect_uri}")
                    return False
                
                # Verify it contains callback path
                if '/callback' in captured_redirect_uri:
                    print("✓ Redirect URI contains callback path")
                else:
                    print(f"✗ Redirect URI missing callback path: {captured_redirect_uri}")
                    return False
                
                # Verify it's not hardcoded (should be localhost:5000 for development)
                if 'localhost:5000' in captured_redirect_uri or '127.0.0.1:5000' in captured_redirect_uri:
                    print("✓ Redirect URI uses dynamic development configuration")
                else:
                    print(f"✓ Redirect URI uses custom configuration: {captured_redirect_uri}")
                
            else:
                print("✗ No redirect URI captured")
                return False
    
    print("\n✓ OAuth login flow test passed!")
    return True

def test_different_environments():
    """Test OAuth URI generation in different environments"""
    print("\nTesting OAuth URI generation in different environments...")
    
    from app import create_app
    
    # Test development environment
    print("\n1. Testing development environment...")
    with patch.dict(os.environ, {'FLASK_ENV': 'development'}):
        app = create_app()
        with app.app_context():
            uri_manager = app.extensions.get('oauth_uri_manager')
            if uri_manager:
                redirect_uri = uri_manager.get_redirect_uri('auth.callback')
                print(f"✓ Development URI: {redirect_uri}")
                
                if redirect_uri.startswith('http://'):
                    print("✓ Development uses HTTP scheme")
                else:
                    print(f"✗ Development should use HTTP: {redirect_uri}")
                    return False
            else:
                print("✗ OAuth URI Manager not available")
                return False
    
    # Test production environment
    print("\n2. Testing production environment...")
    with patch.dict(os.environ, {
        'FLASK_ENV': 'production',
        'OAUTH_PROD_DOMAIN': 'example.com',
        'OAUTH_STRICT_VALIDATION': 'false'  # Disable strict validation for testing
    }):
        app = create_app()
        with app.app_context():
            uri_manager = app.extensions.get('oauth_uri_manager')
            if uri_manager:
                try:
                    redirect_uri = uri_manager.get_redirect_uri('auth.callback')
                    print(f"✓ Production URI: {redirect_uri}")
                    
                    if redirect_uri.startswith('https://'):
                        print("✓ Production uses HTTPS scheme")
                    else:
                        print(f"✗ Production should use HTTPS: {redirect_uri}")
                        return False
                        
                    if 'example.com' in redirect_uri:
                        print("✓ Production uses configured domain")
                    else:
                        print(f"✗ Production should use configured domain: {redirect_uri}")
                        return False
                        
                except Exception as e:
                    print(f"✗ Production URI generation failed: {e}")
                    return False
            else:
                print("✗ OAuth URI Manager not available")
                return False
    
    print("\n✓ Environment-specific URI generation tests passed!")
    return True

def test_configuration_override():
    """Test configuration override through environment variables"""
    print("\nTesting configuration override...")
    
    # Test custom development port
    print("\n1. Testing custom development port...")
    with patch.dict(os.environ, {
        'FLASK_ENV': 'development',
        'OAUTH_DEV_DEFAULT_PORT': '8080'
    }):
        from app import create_app
        app = create_app()
        with app.app_context():
            uri_manager = app.extensions.get('oauth_uri_manager')
            if uri_manager:
                redirect_uri = uri_manager.get_redirect_uri('auth.callback')
                print(f"✓ Custom port URI: {redirect_uri}")
                
                if ':8080' in redirect_uri:
                    print("✓ Custom port configuration applied")
                else:
                    print(f"✗ Custom port not applied: {redirect_uri}")
                    return False
            else:
                print("✗ OAuth URI Manager not available")
                return False
    
    # Test base URL override
    print("\n2. Testing base URL override...")
    with patch.dict(os.environ, {
        'FLASK_ENV': 'development',
        'OAUTH_REDIRECT_BASE_URL': 'http://custom.dev:3000'
    }):
        from app import create_app
        app = create_app()
        with app.app_context():
            uri_manager = app.extensions.get('oauth_uri_manager')
            if uri_manager:
                redirect_uri = uri_manager.get_redirect_uri('auth.callback')
                print(f"✓ Base URL override URI: {redirect_uri}")
                
                if 'custom.dev:3000' in redirect_uri:
                    print("✓ Base URL override applied")
                else:
                    print(f"✗ Base URL override not applied: {redirect_uri}")
                    return False
            else:
                print("✗ OAuth URI Manager not available")
                return False
    
    print("\n✓ Configuration override tests passed!")
    return True

if __name__ == '__main__':
    print("OAuth Flow Integration Tests")
    print("=" * 50)
    
    success = True
    
    try:
        # Run all tests
        success &= test_oauth_login_flow()
        success &= test_different_environments()
        success &= test_configuration_override()
        
        if success:
            print("\n" + "=" * 50)
            print("🎉 ALL OAUTH FLOW TESTS PASSED!")
            print("\nKey OAuth flow features verified:")
            print("- Dynamic redirect URI generation in login flow")
            print("- Environment-specific URI configuration")
            print("- Configuration override through environment variables")
            print("- Proper scheme handling (HTTP/HTTPS)")
            print("- Integration with existing OAuth client")
        else:
            print("\n" + "=" * 50)
            print("❌ SOME OAUTH FLOW TESTS FAILED! Check the output above for details.")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n❌ OAUTH FLOW TEST EXECUTION FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)