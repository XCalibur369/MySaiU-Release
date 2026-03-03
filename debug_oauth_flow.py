#!/usr/bin/env python3
"""
Debug OAuth flow to see exactly what redirect URI is being used
"""

import os
from dotenv import load_dotenv
from app import create_app
from Bifrost.auth_routes import get_dynamic_redirect_uri, get_oauth_uri_manager

# Load environment variables
load_dotenv()

def debug_oauth_flow():
    """Debug the OAuth flow to see what redirect URI is being used"""
    print("🔍 OAuth Flow Debug")
    print("=" * 60)
    
    app = create_app()
    
    with app.app_context():
        # 1. Check what the OAuth URI Manager generates
        print("\n1. OAuth URI Manager Generated URIs:")
        print("-" * 40)
        
        uri_manager = get_oauth_uri_manager()
        if uri_manager:
            # Get the primary redirect URI
            primary_uri = get_dynamic_redirect_uri()
            print(f"Primary redirect URI: {primary_uri}")
            
            # Get all valid URIs
            all_uris = uri_manager.get_all_valid_uris()
            print(f"\nAll valid redirect URIs ({len(all_uris)}):")
            for i, uri in enumerate(all_uris, 1):
                print(f"  {i}. {uri}")
        else:
            print("❌ OAuth URI Manager not available")
            return
        
        # 2. Check what the auth routes are actually using
        print("\n2. Auth Routes Redirect URI:")
        print("-" * 40)
        
        try:
            auth_redirect_uri = get_dynamic_redirect_uri()
            print(f"Auth routes redirect URI: {auth_redirect_uri}")
        except Exception as e:
            print(f"❌ Error getting auth redirect URI: {e}")
        
        # 3. Check Flask url_for generation
        print("\n3. Flask url_for Generation:")
        print("-" * 40)
        
        try:
            from flask import url_for
            callback_url = url_for('auth.callback', _external=True)
            print(f"Flask url_for callback: {callback_url}")
        except Exception as e:
            print(f"❌ Error with url_for: {e}")
        
        # 4. Check environment and configuration
        print("\n4. Environment Configuration:")
        print("-" * 40)
        
        print(f"FLASK_ENV: {os.getenv('FLASK_ENV')}")
        print(f"Server running on: http://localhost:5000")
        print(f"Server also on: http://127.0.0.1:5000")
        
        # Check if there are any network interfaces
        try:
            import socket
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            print(f"Local hostname: {hostname}")
            print(f"Local IP: {local_ip}")
        except Exception as e:
            print(f"Network info error: {e}")
        
        # 5. Simulate what Google OAuth sees
        print("\n5. What Google OAuth Should See:")
        print("-" * 40)
        
        print("When you click login, Google OAuth should redirect to:")
        print(f"✅ {primary_uri}")
        print("\nMake sure this EXACT URI is in your Google Cloud Console OAuth client!")
        
        # 6. Check for common issues
        print("\n6. Common Issues to Check:")
        print("-" * 40)
        
        issues = []
        
        # Check if URI has correct scheme
        if not primary_uri.startswith(('http://', 'https://')):
            issues.append("❌ URI doesn't start with http:// or https://")
        
        # Check if URI has callback path
        if '/callback' not in primary_uri:
            issues.append("❌ URI doesn't contain /callback path")
        
        # Check for localhost vs 127.0.0.1
        if 'localhost' in primary_uri:
            print("ℹ️  Using localhost - make sure Google OAuth client has localhost URIs")
        elif '127.0.0.1' in primary_uri:
            print("ℹ️  Using 127.0.0.1 - make sure Google OAuth client has 127.0.0.1 URIs")
        
        if issues:
            for issue in issues:
                print(issue)
        else:
            print("✅ URI format looks correct")
        
        return primary_uri

def check_google_oauth_config():
    """Provide instructions for checking Google OAuth configuration"""
    print("\n\n🔧 Google Cloud Console Configuration Check")
    print("=" * 60)
    
    print("\n1. Go to Google Cloud Console:")
    print("   https://console.cloud.google.com/")
    
    print("\n2. Navigate to:")
    print("   APIs & Services > Credentials")
    
    print("\n3. Find your OAuth 2.0 Client ID:")
    print(f"   Client ID: {os.getenv('GOOGLE_CLIENT_ID', 'Not found in .env')}")
    
    print("\n4. Click 'Edit' on your OAuth client")
    
    print("\n5. In 'Authorized redirect URIs', make sure you have:")
    print("   http://localhost:5000/callback")
    print("   http://127.0.0.1:5000/callback")
    
    print("\n6. Save the changes")
    
    print("\n7. Wait a few minutes for changes to propagate")

if __name__ == '__main__':
    try:
        primary_uri = debug_oauth_flow()
        check_google_oauth_config()
        
        print("\n\n🎯 Next Steps:")
        print("=" * 60)
        print("1. Check your Google Cloud Console OAuth client configuration")
        print("2. Make sure the redirect URIs match exactly")
        print("3. Try the OAuth login again")
        print("4. If still failing, check the browser network tab for the actual redirect URI being sent")
        
    except Exception as e:
        print(f"\n❌ Debug failed: {e}")
        import traceback
        traceback.print_exc()