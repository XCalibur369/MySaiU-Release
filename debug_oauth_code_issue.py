#!/usr/bin/env python3
"""
Debug OAuth authorization code issue
"""

import requests
import urllib.parse
import json

def debug_oauth_code_issue():
    """Debug why OAuth authorization code is not being received"""
    print("🔍 Debugging OAuth Authorization Code Issue")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    # Step 1: Test the login redirect and extract OAuth parameters
    print("\n1. Testing Login Redirect:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/login", timeout=10, allow_redirects=False)
        if response.status_code == 302:
            oauth_url = response.headers.get('Location', '')
            print(f"✅ Login redirects to: {oauth_url[:100]}...")
            
            # Parse OAuth URL parameters
            if '?' in oauth_url:
                query_string = oauth_url.split('?')[1]
                params = urllib.parse.parse_qs(query_string)
                
                print("\n📋 OAuth Parameters:")
                for key, value in params.items():
                    print(f"  {key}: {value[0] if value else 'None'}")
                
                # Check critical parameters
                redirect_uri = params.get('redirect_uri', [''])[0]
                if redirect_uri:
                    redirect_uri = urllib.parse.unquote(redirect_uri)
                    print(f"\n🎯 Redirect URI: {redirect_uri}")
                    
                    expected_uri = f"{base_url}/callback"
                    if redirect_uri == expected_uri:
                        print("✅ Redirect URI is correct")
                    else:
                        print("❌ Redirect URI mismatch!")
                        print(f"Expected: {expected_uri}")
                        print(f"Got:      {redirect_uri}")
                
                client_id = params.get('client_id', [''])[0]
                if client_id:
                    print(f"🔑 Client ID: {client_id}")
                
                state = params.get('state', [''])[0]
                if state:
                    print(f"🔒 State parameter: {state[:20]}...")
                else:
                    print("❌ No state parameter (this could cause issues)")
            
        else:
            print(f"❌ Login not redirecting properly: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error testing login: {e}")
    
    # Step 2: Test callback with various scenarios
    print("\n2. Testing Callback Scenarios:")
    print("-" * 40)
    
    # Test 2a: Callback with no parameters
    try:
        response = requests.get(f"{base_url}/callback", timeout=10)
        print(f"No params - Status: {response.status_code}")
        if "OAuth authorization code not received" in response.text:
            print("✅ Correctly shows 'authorization code not received' message")
        else:
            print("❓ Different response than expected")
    except Exception as e:
        print(f"❌ Error testing callback: {e}")
    
    # Test 2b: Callback with error parameter
    try:
        response = requests.get(f"{base_url}/callback?error=access_denied&error_description=User%20denied%20access", timeout=10)
        print(f"With error - Status: {response.status_code}")
        if "OAuth error" in response.text or "access_denied" in response.text:
            print("✅ Correctly handles OAuth errors")
        else:
            print("❓ Error handling might not be working")
    except Exception as e:
        print(f"❌ Error testing callback with error: {e}")
    
    # Test 2c: Callback with fake code (to test code handling)
    try:
        response = requests.get(f"{base_url}/callback?code=fake_code&state=fake_state", timeout=10)
        print(f"With fake code - Status: {response.status_code}")
        # This should fail at token exchange, not at code reception
        if "OAuth authorization code not received" not in response.text:
            print("✅ Code parameter is being received and processed")
        else:
            print("❌ Still showing 'code not received' even with code parameter")
    except Exception as e:
        print(f"❌ Error testing callback with fake code: {e}")

def check_google_oauth_setup():
    """Provide specific instructions for Google OAuth setup"""
    print("\n3. Google OAuth Client Setup Check:")
    print("-" * 40)
    
    client_id = "226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com"
    redirect_uri = "https://mysaiu-app-977458188916.us-central1.run.app/callback"
    
    print(f"Client ID: {client_id}")
    print(f"Required Redirect URI: {redirect_uri}")
    print()
    print("🔧 EXACT Steps to Fix:")
    print("1. Open: https://console.cloud.google.com/apis/credentials")
    print("2. Click on your OAuth 2.0 Client ID")
    print("3. Scroll to 'Authorized redirect URIs'")
    print("4. Click 'ADD URI'")
    print(f"5. Paste EXACTLY: {redirect_uri}")
    print("6. Click 'SAVE'")
    print("7. Wait 2-3 minutes")
    print()
    print("❗ IMPORTANT: The URI must be EXACTLY as shown above!")
    print("   - Must start with https://")
    print("   - Must end with /callback")
    print("   - No extra spaces or characters")

def test_debug_callback():
    """Test the debug callback to see what's actually being sent"""
    print("\n4. Debug Callback Test:")
    print("-" * 40)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    try:
        response = requests.get(f"{base_url}/callback-debug", timeout=10)
        if response.status_code == 200:
            print("✅ Debug callback accessible")
            print("📋 Current request info:")
            print(response.text[:800] + "..." if len(response.text) > 800 else response.text)
        else:
            print(f"❌ Debug callback failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Debug callback error: {e}")

def show_manual_test_steps():
    """Show manual testing steps"""
    print("\n5. Manual Testing Steps:")
    print("-" * 40)
    
    print("To manually test the OAuth flow:")
    print()
    print("Step 1: Open browser developer tools (F12)")
    print("Step 2: Go to Network tab")
    print("Step 3: Visit: https://mysaiu-app-977458188916.us-central1.run.app/login")
    print("Step 4: Complete Google OAuth login")
    print("Step 5: Look at the Network tab for the callback request")
    print()
    print("What to look for:")
    print("- Does the callback URL have a 'code' parameter?")
    print("- Does the callback URL have a 'state' parameter?")
    print("- Are there any 'error' parameters?")
    print("- What is the exact callback URL being called?")
    print()
    print("Common issues:")
    print("- If no 'code' parameter: Google OAuth client not configured")
    print("- If 'error=redirect_uri_mismatch': URI not added to Google client")
    print("- If 'error=access_denied': User denied access or client issue")

def show_logs_command():
    """Show how to check application logs"""
    print("\n6. Check Application Logs:")
    print("-" * 40)
    
    print("To see what's happening in the application:")
    print()
    print("Real-time logs:")
    print("gcloud logs tail --service=mysaiu-app")
    print()
    print("Recent logs:")
    print("gcloud logs read --service=mysaiu-app --limit=50")
    print()
    print("Error logs only:")
    print("gcloud logs read --service=mysaiu-app --filter='severity>=ERROR' --limit=20")
    print()
    print("OAuth-related logs:")
    print("gcloud logs read --service=mysaiu-app --filter='textPayload:\"OAuth\"' --limit=20")

if __name__ == '__main__':
    try:
        debug_oauth_code_issue()
        check_google_oauth_setup()
        test_debug_callback()
        show_manual_test_steps()
        show_logs_command()
        
        print(f"\n\n🎯 Summary:")
        print("=" * 60)
        print("The error 'OAuth authorization code not received' means:")
        print("1. Google is not sending the 'code' parameter to your callback")
        print("2. This usually happens when the redirect URI is not configured in Google OAuth client")
        print("3. Or when there's a mismatch between expected and actual redirect URI")
        print()
        print("🔧 Most Likely Solution:")
        print("Add this EXACT URI to your Google OAuth client:")
        print("https://mysaiu-app-977458188916.us-central1.run.app/callback")
        print()
        print("🔍 To Verify:")
        print("1. Use browser developer tools to see the actual callback URL")
        print("2. Check if it has a 'code' parameter")
        print("3. If no 'code', the Google OAuth client needs the redirect URI")
        
    except Exception as e:
        print(f"\n❌ Debug script failed: {e}")
        import traceback
        traceback.print_exc()