#!/usr/bin/env python3
"""
Test OAuth flow and database connection
"""

import requests
import urllib.parse

def test_oauth_flow():
    """Test the complete OAuth flow"""
    print("🔍 Testing OAuth Flow and Database Connection")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    # Test 1: Landing page
    print("\n1. Testing Landing Page:")
    print("-" * 40)
    
    try:
        response = requests.get(base_url, timeout=10)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print("✅ Landing page loads successfully")
        else:
            print(f"❌ Landing page failed: {response.text[:200]}...")
    except Exception as e:
        print(f"❌ Landing page error: {e}")
    
    # Test 2: Login redirect
    print("\n2. Testing Login Redirect:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/login", timeout=10, allow_redirects=False)
        if response.status_code == 302:
            oauth_url = response.headers.get('Location', '')
            print("✅ Login redirects to Google OAuth")
            
            # Check client ID in OAuth URL
            if '977458188916-0ldd180f2a33lvsb1vr7v5puet7qbp5f' in oauth_url:
                print("✅ Using correct client ID")
            else:
                print("❌ Wrong client ID in OAuth URL")
            
            # Check redirect URI
            if 'redirect_uri=https%3A%2F%2Fmysaiu-app-977458188916.us-central1.run.app%2Fcallback' in oauth_url:
                print("✅ Using correct redirect URI")
            else:
                print("❌ Wrong redirect URI in OAuth URL")
                
        else:
            print(f"❌ Login not redirecting: {response.status_code}")
            if response.text:
                print(f"Response: {response.text[:300]}...")
    except Exception as e:
        print(f"❌ Login redirect error: {e}")
    
    # Test 3: Callback with no parameters (should show error message, not database error)
    print("\n3. Testing Callback Error Handling:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/callback", timeout=10)
        print(f"Status: {response.status_code}")
        
        if "OAuth authorization code not received" in response.text:
            print("✅ Shows OAuth error message (good)")
        elif "MySQL" in response.text or "database" in response.text.lower():
            print("❌ Database error on callback (bad)")
            print(f"Error: {response.text[:500]}...")
        elif response.status_code == 302:
            print("✅ Redirects properly (good)")
        else:
            print(f"❓ Unexpected response: {response.text[:200]}...")
            
    except Exception as e:
        print(f"❌ Callback test error: {e}")

def show_next_steps():
    """Show what to do next"""
    print("\n4. Next Steps:")
    print("-" * 40)
    
    print("If the tests above show no database errors:")
    print("1. Go to: https://console.cloud.google.com/apis/credentials")
    print("2. Find OAuth client: 977458188916-0ldd180f2a33lvsb1vr7v5puet7qbp5f.apps.googleusercontent.com")
    print("3. Add redirect URI: https://mysaiu-app-977458188916.us-central1.run.app/callback")
    print("4. Save and wait 2-3 minutes")
    print("5. Test OAuth flow: https://mysaiu-app-977458188916.us-central1.run.app/login")
    print()
    print("If you still see database errors, check Cloud SQL configuration.")

if __name__ == '__main__':
    try:
        test_oauth_flow()
        show_next_steps()
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()