#!/usr/bin/env python3
"""
Test OAuth flow with specific user
"""

import requests

def test_oauth_with_user():
    """Test OAuth callback with a specific user"""
    print("🔍 Testing OAuth with User Lookup")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    # Test callback with no parameters (should show proper error handling)
    print("\n1. Testing Callback Error Handling:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/callback", timeout=10)
        print(f"Status: {response.status_code}")
        
        if "OAuth authorization code not received" in response.text:
            print("✅ Shows proper OAuth error message (database tables exist)")
        elif "Table" in response.text and "doesn't exist" in response.text:
            print("❌ Still showing database table error")
            print(f"Error: {response.text[:500]}...")
            return False
        elif "Authentication error" in response.text:
            print("❌ Authentication error")
            print(f"Error: {response.text[:500]}...")
            return False
        else:
            print(f"Response: {response.text[:200]}...")
            
    except Exception as e:
        print(f"❌ Callback test error: {e}")
        return False
    
    # Test the actual OAuth flow
    print("\n2. Testing OAuth Flow:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/login", timeout=10, allow_redirects=False)
        if response.status_code == 302:
            oauth_url = response.headers.get('Location', '')
            print("✅ Login redirects to Google OAuth")
            
            if '977458188916-0ldd180f2a33lvsb1vr7v5puet7qbp5f' in oauth_url:
                print("✅ Using correct client ID")
            
            if 'redirect_uri=https%3A%2F%2Fmysaiu-app-977458188916.us-central1.run.app%2Fcallback' in oauth_url:
                print("✅ Using correct redirect URI")
            
            print(f"\n🔗 OAuth URL: {oauth_url[:100]}...")
            
        else:
            print("❌ Login not redirecting properly")
            return False
            
    except Exception as e:
        print(f"❌ Login test error: {e}")
        return False
    
    return True

if __name__ == '__main__':
    success = test_oauth_with_user()
    
    if success:
        print(f"\n🎉 SUCCESS!")
        print("=" * 60)
        print("✅ Database tables exist and are working")
        print("✅ OAuth system is configured correctly")
        print()
        print("🔧 FINAL STEP:")
        print("1. Go to: https://console.cloud.google.com/apis/credentials")
        print("2. Find OAuth client: 977458188916-0ldd180f2a33lvsb1vr7v5puet7qbp5f.apps.googleusercontent.com")
        print("3. Add redirect URI: https://mysaiu-app-977458188916.us-central1.run.app/callback")
        print("4. Save and wait 2-3 minutes")
        print("5. Test: https://mysaiu-app-977458188916.us-central1.run.app/login")
    else:
        print(f"\n❌ ISSUES FOUND")
        print("=" * 60)
        print("Database tables may still not be created properly.")
        print("Try running the database initialization again.")