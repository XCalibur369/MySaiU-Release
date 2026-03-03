#!/usr/bin/env python3
"""
Test the actual OAuth request to see what redirect URI is being sent to Google
"""

import os
from dotenv import load_dotenv
from app import create_app
from unittest.mock import patch, MagicMock

# Load environment variables
load_dotenv()

def test_oauth_request():
    """Test what redirect URI is actually sent to Google OAuth"""
    print("🔍 Testing Actual OAuth Request")
    print("=" * 60)
    
    app = create_app()
    client = app.test_client()
    
    with app.app_context():
        print("\n1. Testing /login route...")
        
        # Capture what gets sent to Google OAuth
        captured_redirect_uri = None
        captured_params = None
        
        def mock_authorize_redirect(redirect_uri, **kwargs):
            nonlocal captured_redirect_uri, captured_params
            captured_redirect_uri = redirect_uri
            captured_params = kwargs
            
            # Return a mock response instead of actually redirecting to Google
            from flask import Response
            return Response(f"Mock OAuth redirect to Google with URI: {redirect_uri}", status=302)
        
        # Mock the OAuth client
        with patch('Bifrost.auth_routes.get_google_oauth') as mock_get_oauth:
            mock_oauth_instance = MagicMock()
            mock_google = MagicMock()
            mock_oauth_instance.google = mock_google
            mock_get_oauth.return_value = mock_oauth_instance
            
            # Set up the mock to capture the redirect URI
            mock_google.authorize_redirect = mock_authorize_redirect
            
            # Make the request to /login
            response = client.get('/login')
            
            print(f"Response status: {response.status_code}")
            print(f"Response data: {response.get_data(as_text=True)}")
            
            if captured_redirect_uri:
                print(f"\n✅ Captured redirect URI: {captured_redirect_uri}")
                print(f"✅ Additional parameters: {captured_params}")
                
                # Analyze the captured URI
                print(f"\n2. Analyzing captured redirect URI:")
                print("-" * 40)
                
                if captured_redirect_uri.startswith('http://localhost:5000/callback'):
                    print("✅ URI uses localhost:5000")
                elif captured_redirect_uri.startswith('http://127.0.0.1:5000/callback'):
                    print("✅ URI uses 127.0.0.1:5000")
                else:
                    print(f"❌ Unexpected URI format: {captured_redirect_uri}")
                
                if captured_redirect_uri.endswith('/callback'):
                    print("✅ URI ends with /callback")
                else:
                    print("❌ URI doesn't end with /callback")
                
                # Check Google OAuth client configuration
                print(f"\n3. Google OAuth Client Check:")
                print("-" * 40)
                print(f"Your Google Client ID: {os.getenv('GOOGLE_CLIENT_ID')}")
                print(f"Redirect URI being sent: {captured_redirect_uri}")
                print("\nTo fix the redirect_uri_mismatch error:")
                print("1. Go to https://console.cloud.google.com/")
                print("2. Navigate to APIs & Services > Credentials")
                print("3. Find your OAuth 2.0 Client ID and click Edit")
                print("4. In 'Authorized redirect URIs', add:")
                print(f"   {captured_redirect_uri}")
                print("5. Save and wait a few minutes for changes to propagate")
                
                return captured_redirect_uri
            else:
                print("❌ No redirect URI was captured")
                return None

def test_with_different_hosts():
    """Test OAuth with different host configurations"""
    print("\n\n🔧 Testing Different Host Configurations")
    print("=" * 60)
    
    test_configs = [
        {'OAUTH_DEV_DEFAULT_PORT': '5000'},
        {'OAUTH_DEV_DEFAULT_PORT': '8080'},
        {'OAUTH_REDIRECT_BASE_URL': 'http://localhost:3000'},
        {'OAUTH_REDIRECT_BASE_URL': 'http://127.0.0.1:5000'},
    ]
    
    for i, config in enumerate(test_configs, 1):
        print(f"\n{i}. Testing with config: {config}")
        
        # Temporarily set environment variables
        old_values = {}
        for key, value in config.items():
            old_values[key] = os.environ.get(key)
            os.environ[key] = value
        
        try:
            # Test with this configuration
            app = create_app()
            with app.app_context():
                from Bifrost.auth_routes import get_dynamic_redirect_uri
                uri = get_dynamic_redirect_uri()
                print(f"   Generated URI: {uri}")
        except Exception as e:
            print(f"   Error: {e}")
        finally:
            # Restore environment variables
            for key, old_value in old_values.items():
                if old_value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = old_value

if __name__ == '__main__':
    try:
        captured_uri = test_oauth_request()
        test_with_different_hosts()
        
        if captured_uri:
            print(f"\n\n🎯 SOLUTION:")
            print("=" * 60)
            print("Add this EXACT URI to your Google OAuth client:")
            print(f"➡️  {captured_uri}")
            print("\nSteps:")
            print("1. Go to Google Cloud Console")
            print("2. APIs & Services > Credentials")
            print("3. Edit your OAuth 2.0 Client ID")
            print("4. Add the URI above to 'Authorized redirect URIs'")
            print("5. Save and wait 2-3 minutes")
            print("6. Try OAuth login again")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()