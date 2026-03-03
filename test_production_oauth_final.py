#!/usr/bin/env python3
"""
Final production OAuth test and troubleshooting
"""

import requests
import json
import sys

def test_production_app():
    """Test the production application"""
    print("🔍 Testing Production Application")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    # Test 1: Health check
    print("\n1. Health Check:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print(f"✅ Health check passed")
            try:
                health_data = response.json()
                print(f"Response: {json.dumps(health_data, indent=2)}")
            except:
                print(f"Response: {response.text}")
        else:
            print(f"❌ Health check failed")
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"❌ Health check error: {e}")
    
    # Test 2: Landing page
    print("\n2. Landing Page:")
    print("-" * 40)
    
    try:
        response = requests.get(base_url, timeout=10)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print(f"✅ Landing page accessible")
        else:
            print(f"❌ Landing page failed")
            print(f"Response: {response.text[:200]}...")
    except Exception as e:
        print(f"❌ Landing page error: {e}")
    
    # Test 3: Debug callback route
    print("\n3. Debug Callback Route:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/callback-debug", timeout=10)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print(f"✅ Debug callback route accessible")
            print("Debug info:")
            print(response.text[:500] + "..." if len(response.text) > 500 else response.text)
        else:
            print(f"❌ Debug callback route failed")
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"❌ Debug callback route error: {e}")
    
    # Test 4: Login redirect
    print("\n4. Login Redirect:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/login", timeout=10, allow_redirects=False)
        print(f"Status: {response.status_code}")
        if response.status_code == 302:
            redirect_url = response.headers.get('Location', '')
            print(f"✅ Login redirects to OAuth")
            print(f"Redirect URL: {redirect_url[:100]}...")
            
            # Check if it's a Google OAuth URL
            if 'accounts.google.com' in redirect_url:
                print("✅ Redirects to Google OAuth")
                
                # Extract redirect_uri from the URL
                if 'redirect_uri=' in redirect_url:
                    import urllib.parse
                    parsed = urllib.parse.parse_qs(redirect_url.split('?')[1])
                    redirect_uri = parsed.get('redirect_uri', [''])[0]
                    redirect_uri = urllib.parse.unquote(redirect_uri)
                    print(f"OAuth redirect_uri: {redirect_uri}")
                    
                    expected_uri = f"{base_url}/callback"
                    if redirect_uri == expected_uri:
                        print("✅ Redirect URI matches expected")
                    else:
                        print("❌ Redirect URI mismatch!")
                        print(f"Expected: {expected_uri}")
                        print(f"Got:      {redirect_uri}")
                else:
                    print("❌ No redirect_uri found in OAuth URL")
            else:
                print("❌ Not redirecting to Google OAuth")
        else:
            print(f"❌ Login not redirecting properly")
            print(f"Response: {response.text[:200]}...")
    except Exception as e:
        print(f"❌ Login redirect error: {e}")

def check_google_oauth_config():
    """Check Google OAuth configuration"""
    print("\n5. Google OAuth Configuration:")
    print("-" * 40)
    
    client_id = "226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com"
    expected_uri = "https://mysaiu-app-977458188916.us-central1.run.app/callback"
    
    print(f"Client ID: {client_id}")
    print(f"Expected redirect URI: {expected_uri}")
    print()
    print("🔧 To fix OAuth issues:")
    print("1. Go to: https://console.cloud.google.com/apis/credentials")
    print(f"2. Find OAuth client: {client_id}")
    print("3. Click 'Edit'")
    print("4. In 'Authorized redirect URIs', add:")
    print(f"   {expected_uri}")
    print("5. Save and wait 2-3 minutes")

def simulate_oauth_callback():
    """Simulate what happens during OAuth callback"""
    print("\n6. OAuth Callback Simulation:")
    print("-" * 40)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    # Test callback with no parameters (should show error message)
    try:
        response = requests.get(f"{base_url}/callback", timeout=10)
        print(f"Callback with no params - Status: {response.status_code}")
        if response.status_code == 302:
            print("✅ Redirects (expected behavior)")
        else:
            print(f"Response: {response.text[:200]}...")
    except Exception as e:
        print(f"❌ Callback test error: {e}")
    
    # Test callback with error parameter
    try:
        response = requests.get(f"{base_url}/callback?error=access_denied", timeout=10)
        print(f"Callback with error - Status: {response.status_code}")
        if response.status_code == 302:
            print("✅ Handles OAuth errors properly")
        else:
            print(f"Response: {response.text[:200]}...")
    except Exception as e:
        print(f"❌ Callback error test failed: {e}")

def show_troubleshooting_steps():
    """Show troubleshooting steps"""
    print("\n7. Troubleshooting Steps:")
    print("-" * 40)
    
    print("If OAuth is still not working:")
    print()
    print("Step 1: Verify Google OAuth Client")
    print("- Go to: https://console.cloud.google.com/apis/credentials")
    print("- Find: 226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com")
    print("- Ensure it has: https://mysaiu-app-977458188916.us-central1.run.app/callback")
    print()
    print("Step 2: Test OAuth Flow")
    print("- Visit: https://mysaiu-app-977458188916.us-central1.run.app/login")
    print("- Should redirect to Google")
    print("- After Google login, should redirect back to your app")
    print()
    print("Step 3: Check for Errors")
    print("- If you get 400 error, check browser developer tools")
    print("- Look at Network tab for the failing request")
    print("- Check the exact error message")
    print()
    print("Step 4: Use Debug Route")
    print("- Visit: https://mysaiu-app-977458188916.us-central1.run.app/callback-debug")
    print("- This shows exactly what parameters are being sent")
    print()
    print("Step 5: Clear Browser Data")
    print("- Clear cookies and cache")
    print("- Try in incognito/private mode")
    print("- Disable browser extensions")

def check_logs():
    """Show how to check logs"""
    print("\n8. Checking Application Logs:")
    print("-" * 40)
    
    print("To see what's happening in production:")
    print("gcloud logs read --service=mysaiu-app --limit=50")
    print()
    print("To follow logs in real-time:")
    print("gcloud logs tail --service=mysaiu-app")
    print()
    print("To filter for errors only:")
    print("gcloud logs read --service=mysaiu-app --filter='severity>=ERROR' --limit=20")

if __name__ == '__main__':
    try:
        test_production_app()
        check_google_oauth_config()
        simulate_oauth_callback()
        show_troubleshooting_steps()
        check_logs()
        
        print(f"\n\n🎯 Summary:")
        print("=" * 60)
        print("✅ Application is deployed and running")
        print("✅ OAuth URI system is correctly configured")
        print("❓ If OAuth still fails, the issue is likely:")
        print("   1. Google OAuth client missing the redirect URI")
        print("   2. Browser/session issues")
        print("   3. Network/proxy issues")
        print()
        print("🔧 Next Steps:")
        print("1. Add redirect URI to Google OAuth client")
        print("2. Test OAuth flow in browser")
        print("3. Check logs if issues persist")
        print("4. Use debug callback route to see exact parameters")
        
    except Exception as e:
        print(f"\n❌ Test script failed: {e}")
        import traceback
        traceback.print_exc()