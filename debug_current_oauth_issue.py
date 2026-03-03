#!/usr/bin/env python3
"""
Debug current OAuth issue with correct client ID
"""

import requests
import urllib.parse
import json

def debug_current_oauth():
    """Debug the current OAuth setup"""
    print("🔍 Debugging Current OAuth Setup")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    correct_client_id = "977458188916-0ldd180f2a33lvsb1vr7v5puet7qbp5f.apps.googleusercontent.com"
    
    # Test login redirect
    print("\n1. Testing Login Redirect:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/login", timeout=10, allow_redirects=False)
        if response.status_code == 302:
            oauth_url = response.headers.get('Location', '')
            print(f"✅ Login redirects to: {oauth_url[:100]}...")
            
            if '?' in oauth_url:
                query_string = oauth_url.split('?')[1]
                params = urllib.parse.parse_qs(query_string)
                
                print("\n📋 OAuth Parameters:")
                for key, value in params.items():
                    print(f"  {key}: {value[0] if value else 'None'}")
                
                # Check client ID
                client_id = params.get('client_id', [''])[0]
                if client_id == correct_client_id:
                    print(f"✅ Client ID is correct: {client_id}")
                else:
                    print(f"❌ Client ID mismatch!")
                    print(f"Expected: {correct_client_id}")
                    print(f"Got:      {client_id}")
                
                # Check redirect URI
                redirect_uri = params.get('redirect_uri', [''])[0]
                if redirect_uri:
                    redirect_uri = urllib.parse.unquote(redirect_uri)
                    print(f"🎯 Redirect URI: {redirect_uri}")
                    
                    expected_uri = f"{base_url}/callback"
                    if redirect_uri == expected_uri:
                        print("✅ Redirect URI is correct")
                    else:
                        print("❌ Redirect URI mismatch!")
                        print(f"Expected: {expected_uri}")
                        print(f"Got:      {redirect_uri}")
        else:
            print(f"❌ Login not redirecting: {response.status_code}")
            print(f"Response: {response.text[:200]}...")
            
    except Exception as e:
        print(f"❌ Error testing login: {e}")

def show_google_oauth_instructions():
    """Show exact Google OAuth setup instructions"""
    print("\n2. Google OAuth Client Setup:")
    print("-" * 40)
    
    client_id = "977458188916-0ldd180f2a33lvsb1vr7v5puet7qbp5f.apps.googleusercontent.com"
    redirect_uri = "https://mysaiu-app-977458188916.us-central1.run.app/callback"
    
    print(f"Client ID: {client_id}")
    print(f"Required Redirect URI: {redirect_uri}")
    print()
    print("🔧 Steps to configure Google OAuth:")
    print("1. Go to: https://console.cloud.google.com/apis/credentials")
    print(f"2. Find OAuth client: {client_id}")
    print("3. Click 'Edit' (pencil icon)")
    print("4. Scroll to 'Authorized redirect URIs'")
    print("5. Click 'ADD URI'")
    print(f"6. Paste: {redirect_uri}")
    print("7. Click 'SAVE'")
    print("8. Wait 2-3 minutes for changes to propagate")

def test_manual_oauth_url():
    """Test what happens if we manually construct the OAuth URL"""
    print("\n3. Manual OAuth URL Test:")
    print("-" * 40)
    
    client_id = "977458188916-0ldd180f2a33lvsb1vr7v5puet7qbp5f.apps.googleusercontent.com"
    redirect_uri = "https://mysaiu-app-977458188916.us-central1.run.app/callback"
    
    # Construct manual OAuth URL
    oauth_params = {
        'client_id': client_id,
        'redirect_uri': redirect_uri,
        'response_type': 'code',
        'scope': 'openid email profile',
        'access_type': 'offline',
        'prompt': 'select_account'
    }
    
    query_string = urllib.parse.urlencode(oauth_params)
    manual_oauth_url = f"https://accounts.google.com/o/oauth2/auth?{query_string}"
    
    print("Manual OAuth URL:")
    print(manual_oauth_url)
    print()
    print("Try visiting this URL directly in your browser to test OAuth")

def check_common_issues():
    """Check for common OAuth issues"""
    print("\n4. Common Issues Checklist:")
    print("-" * 40)
    
    print("❓ Possible issues:")
    print("1. Google OAuth client not configured with redirect URI")
    print("2. Wrong Google Cloud project selected")
    print("3. OAuth client disabled or restricted")
    print("4. Browser cache/cookies interfering")
    print("5. Network/proxy issues")
    print("6. OAuth consent screen not configured")
    print()
    print("🔧 Quick fixes to try:")
    print("1. Clear browser cache and cookies")
    print("2. Try incognito/private browsing mode")
    print("3. Disable browser extensions")
    print("4. Try a different browser")
    print("5. Check if OAuth consent screen is published")

if __name__ == '__main__':
    try:
        debug_current_oauth()
        show_google_oauth_instructions()
        test_manual_oauth_url()
        check_common_issues()
        
        print(f"\n\n🎯 Next Steps:")
        print("=" * 60)
        print("1. Verify the OAuth client ID in the debug output above")
        print("2. Add the redirect URI to your Google OAuth client")
        print("3. Try the manual OAuth URL to test directly")
        print("4. If still failing, check OAuth consent screen configuration")
        
    except Exception as e:
        print(f"\n❌ Debug failed: {e}")
        import traceback
        traceback.print_exc()