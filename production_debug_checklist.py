#!/usr/bin/env python3
"""
Production OAuth Debug Checklist
"""

import os

def check_production_oauth():
    """Complete production OAuth debug checklist"""
    print("🔍 Production OAuth Debug Checklist")
    print("=" * 60)
    
    # Your production details
    production_domain = "mysaiu-app-977458188916.us-central1.run.app"
    expected_redirect_uri = f"https://{production_domain}/callback"
    google_client_id = "226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com"
    
    print(f"Production Domain: {production_domain}")
    print(f"Expected Redirect URI: {expected_redirect_uri}")
    print(f"Google Client ID: {google_client_id}")
    
    # Checklist
    checklist = [
        {
            "item": "1. Environment Variables in Production",
            "details": [
                "FLASK_ENV=production",
                f"OAUTH_PROD_DOMAIN={production_domain}",
                f"GOOGLE_CLIENT_ID={google_client_id}",
                "GOOGLE_CLIENT_SECRET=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"
            ],
            "check": "✅ Fixed in app.yaml"
        },
        {
            "item": "2. Google OAuth Client Configuration",
            "details": [
                "Go to: https://console.cloud.google.com/apis/credentials",
                f"Find OAuth client: {google_client_id}",
                "Click 'Edit'",
                f"Add redirect URI: {expected_redirect_uri}",
                "Save and wait 2-3 minutes"
            ],
            "check": "❓ Need to verify"
        },
        {
            "item": "3. Production Deployment",
            "details": [
                "Deploy with: gcloud app deploy",
                "Or deploy to Cloud Run if using Cloud Run",
                "Verify deployment succeeded",
                f"Check app is accessible at: https://{production_domain}"
            ],
            "check": "❓ Need to verify"
        },
        {
            "item": "4. Test OAuth Flow",
            "details": [
                f"Visit: https://{production_domain}/login",
                "Should redirect to Google OAuth",
                "After login, should redirect back to your app",
                "Check browser network tab for actual redirect URI"
            ],
            "check": "❓ This is where it's failing"
        }
    ]
    
    for item in checklist:
        print(f"\n{item['check']} {item['item']}")
        print("-" * 40)
        for detail in item['details']:
            print(f"  • {detail}")
    
    # Common issues
    print(f"\n\n🚨 Common Issues and Solutions:")
    print("=" * 60)
    
    issues = [
        {
            "issue": "redirect_uri_mismatch error",
            "causes": [
                "Redirect URI not added to Google OAuth client",
                "URI mismatch (check exact spelling)",
                "Google OAuth changes not propagated (wait 2-3 minutes)"
            ],
            "solution": f"Add EXACTLY: {expected_redirect_uri}"
        },
        {
            "issue": "OAuth URI Manager not working",
            "causes": [
                "Environment variables not set in production",
                "FLASK_ENV not set to 'production'",
                "OAUTH_PROD_DOMAIN not set correctly"
            ],
            "solution": "Check production environment variables"
        },
        {
            "issue": "App not accessible",
            "causes": [
                "Deployment failed",
                "Wrong URL being used",
                "App not started properly"
            ],
            "solution": f"Verify app works at: https://{production_domain}"
        }
    ]
    
    for issue in issues:
        print(f"\n❌ {issue['issue']}")
        print("Possible causes:")
        for cause in issue['causes']:
            print(f"  • {cause}")
        print(f"Solution: {issue['solution']}")
    
    # Next steps
    print(f"\n\n🎯 Immediate Next Steps:")
    print("=" * 60)
    print("1. Go to Google Cloud Console OAuth client")
    print("2. Add this EXACT URI:")
    print(f"   {expected_redirect_uri}")
    print("3. Save and wait 2-3 minutes")
    print(f"4. Test at: https://{production_domain}/login")
    print("5. If still failing, check browser network tab for actual redirect URI")
    
    return expected_redirect_uri

def create_google_oauth_instructions():
    """Create step-by-step Google OAuth setup instructions"""
    print(f"\n\n📋 Google OAuth Client Setup Instructions")
    print("=" * 60)
    
    instructions = """
STEP-BY-STEP GOOGLE OAUTH SETUP:

1. Open Google Cloud Console:
   https://console.cloud.google.com/apis/credentials

2. Find your OAuth 2.0 Client ID:
   226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com

3. Click the "Edit" button (pencil icon)

4. Scroll down to "Authorized redirect URIs"

5. Click "ADD URI"

6. Paste this EXACT URI:
   https://mysaiu-app-977458188916.us-central1.run.app/callback

7. Make sure you also have these development URIs:
   http://localhost:5000/callback
   http://127.0.0.1:5000/callback

8. Click "SAVE"

9. Wait 2-3 minutes for changes to propagate

10. Test OAuth login at:
    https://mysaiu-app-977458188916.us-central1.run.app/login

IMPORTANT: The URI must be EXACTLY as shown above!
"""
    
    print(instructions)

if __name__ == '__main__':
    expected_uri = check_production_oauth()
    create_google_oauth_instructions()
    
    print(f"\n\n🎯 CRITICAL: Add this EXACT URI to Google OAuth client:")
    print(f"➡️  {expected_uri}")
    print(f"\nThen test at: https://mysaiu-app-977458188916.us-central1.run.app/login")