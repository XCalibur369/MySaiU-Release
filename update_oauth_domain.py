#!/usr/bin/env python3
"""
Script to update OAuth configuration for custom domain
"""

def update_oauth_instructions():
    """Provide instructions for updating OAuth configuration"""
    
    print("OAuth Configuration Update Instructions")
    print("="*50)
    
    print("\n1. Go to Google Cloud Console:")
    print("   https://console.cloud.google.com/apis/credentials")
    
    print("\n2. Select your project: 977458188916")
    
    print("\n3. Find your OAuth 2.0 Client ID:")
    print("   977458188916-0ldd180f2a33lvsb1vr7v5puet7qbp5f.apps.googleusercontent.com")
    
    print("\n4. Click 'Edit' on your OAuth client")
    
    print("\n5. In 'Authorized redirect URIs', ADD the new URI:")
    print("   https://[YOUR-SUBDOMAIN].saiuniversity.edu.in/callback")
    print("   (Keep the old one for now as backup)")
    
    print("\n6. Click 'Save'")
    
    print("\n7. Update your app.yaml environment variables:")
    print("   OAUTH_PROD_DOMAIN: [YOUR-SUBDOMAIN].saiuniversity.edu.in")
    
    print("\n8. Redeploy your application:")
    print("   gcloud run deploy mysaiu-app --source . --region us-central1")
    
    print("\n9. Test the new domain:")
    print("   https://[YOUR-SUBDOMAIN].saiuniversity.edu.in")
    
    print("\n10. Once confirmed working, remove the old redirect URI")

if __name__ == "__main__":
    update_oauth_instructions()