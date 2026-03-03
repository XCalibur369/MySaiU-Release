#!/usr/bin/env python3
"""
Test complete OAuth flow
"""

import requests

def test_oauth_flow():
    """Test the OAuth flow"""
    print("🔍 Testing Complete OAuth Flow")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    # Test callback with no parameters (should show proper error handling)
    print("\n1. Testing Callback Error Handling:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/callback", timeout=10)
        print(f"Status: {response.status_code}")
        
        if "OAuth authorization code not received" in response.text:
            print("✅ Shows proper OAuth error message")
        elif "Table" in response.text and "doesn't exist" in response.text:
            print("❌ Still showing database table error")
            print(f"Error: {response.text[:300]}...")
        elif response.status_code == 302:
            print("✅ Redirects properly (good)")
        else:
            print(f"Response: {response.text[:200]}...")
            
    except Exception as e:
        print(f"❌ Callback test error: {e}")
    
    print(f"\n🎯 Summary:")
    print("=" * 60)
    print("If you see 'OAuth authorization code not received', that's good!")
    print("If you see 'Table doesn't exist', the database initialization failed.")
    print()
    print("To complete the setup:")
    print("1. Add redirect URI to Google OAuth client:")
    print("   https://mysaiu-app-977458188916.us-central1.run.app/callback")
    print("2. Test OAuth flow: https://mysaiu-app-977458188916.us-central1.run.app/login")

if __name__ == '__main__':
    test_oauth_flow()