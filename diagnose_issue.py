#!/usr/bin/env python3
"""
Diagnose current issues with the application
"""

import requests
import json

def diagnose_application():
    """Diagnose application issues"""
    print("🔍 Diagnosing Application Issues")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    # Test 1: Health check
    print("\n1. Health Check:")
    print("-" * 40)
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print("✅ Health check passed")
            print(f"Response: {response.json()}")
        else:
            print("❌ Health check failed")
            print(f"Response: {response.text[:300]}...")
    except Exception as e:
        print(f"❌ Health check error: {e}")
    
    # Test 2: Landing page
    print("\n2. Landing Page:")
    print("-" * 40)
    try:
        response = requests.get(base_url, timeout=10)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print("✅ Landing page accessible")
        else:
            print("❌ Landing page failed")
            print(f"Response: {response.text[:200]}...")
    except Exception as e:
        print(f"❌ Landing page error: {e}")
    
    # Test 3: Login redirect
    print("\n3. Login Redirect:")
    print("-" * 40)
    try:
        response = requests.get(f"{base_url}/login", timeout=10, allow_redirects=False)
        print(f"Status: {response.status_code}")
        if response.status_code == 302:
            redirect_url = response.headers.get('Location', '')
            print("✅ Login redirects to OAuth")
            if '977458188916-0ldd180f2a33lvsb1vr7v5puet7qbp5f' in redirect_url:
                print("✅ Using correct client ID")
            else:
                print("❌ Wrong client ID")
        else:
            print("❌ Login not redirecting")
            print(f"Response: {response.text[:300]}...")
    except Exception as e:
        print(f"❌ Login error: {e}")
    
    # Test 4: Callback handling
    print("\n4. Callback Handling:")
    print("-" * 40)
    try:
        response = requests.get(f"{base_url}/callback", timeout=10)
        print(f"Status: {response.status_code}")
        
        if "OAuth authorization code not received" in response.text:
            print("✅ Proper OAuth error handling")
        elif "Table" in response.text and "doesn't exist" in response.text:
            print("❌ Database table error")
            print("Need to run database initialization")
        elif "Authentication error" in response.text:
            print("❌ Authentication error")
            print(f"Error: {response.text[:500]}...")
        else:
            print(f"Response: {response.text[:200]}...")
    except Exception as e:
        print(f"❌ Callback error: {e}")
    
    # Test 5: Database initialization status
    print("\n5. Database Status:")
    print("-" * 40)
    try:
        response = requests.get(f"{base_url}/init-db", timeout=10)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print("✅ Database initialization available")
            print(f"Response: {json.dumps(result, indent=2)}")
        else:
            print("❌ Database initialization failed")
            print(f"Response: {response.text[:300]}...")
    except Exception as e:
        print(f"❌ Database init error: {e}")

def show_troubleshooting_steps():
    """Show troubleshooting steps based on common issues"""
    print("\n6. Troubleshooting Steps:")
    print("-" * 40)
    
    print("Common issues and solutions:")
    print()
    print("❌ If you see 'Table doesn't exist':")
    print("   → Run: python init_database_tables.py")
    print()
    print("❌ If OAuth shows 'doesn't comply with Google's OAuth 2.0 policy':")
    print("   → Add redirect URI to Google OAuth client:")
    print("   → https://mysaiu-app-977458188916.us-central1.run.app/callback")
    print()
    print("❌ If login doesn't work after OAuth setup:")
    print("   → Clear browser cookies and try incognito mode")
    print("   → Wait 2-3 minutes after adding redirect URI")
    print()
    print("❌ If health check fails:")
    print("   → Check Cloud SQL permissions and connection")
    print()
    print("✅ If everything shows green checkmarks:")
    print("   → Add redirect URI to Google OAuth client")
    print("   → Test: https://mysaiu-app-977458188916.us-central1.run.app/login")

if __name__ == '__main__':
    diagnose_application()
    show_troubleshooting_steps()