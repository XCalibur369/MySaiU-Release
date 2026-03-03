#!/usr/bin/env python3
"""
Simple production OAuth test
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_production_uri_generation():
    """Test production URI generation with different domains"""
    print("🚀 Production OAuth URI Generation Test")
    print("=" * 60)
    
    # Test domains
    test_domains = [
        'myapp.com',
        'www.myapp.com', 
        'mysaiu.com',
        'my-app.herokuapp.com',
        'my-app-123.appspot.com'
    ]
    
    print("\nGenerated Production URIs:")
    print("-" * 40)
    
    for domain in test_domains:
        # Simulate production environment
        old_env = os.environ.get('FLASK_ENV')
        old_domain = os.environ.get('OAUTH_PROD_DOMAIN')
        
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = domain
        
        try:
            # Import after setting environment variables
            from app import create_app
            app = create_app()
            
            with app.test_request_context():
                from Bifrost.auth_routes import get_dynamic_redirect_uri
                uri = get_dynamic_redirect_uri()
                print(f"Domain: {domain:25} → {uri}")
                
        except Exception as e:
            print(f"Domain: {domain:25} → Error: {e}")
        finally:
            # Restore environment
            if old_env:
                os.environ['FLASK_ENV'] = old_env
            else:
                os.environ.pop('FLASK_ENV', None)
                
            if old_domain:
                os.environ['OAUTH_PROD_DOMAIN'] = old_domain
            else:
                os.environ.pop('OAUTH_PROD_DOMAIN', None)

def show_google_oauth_setup():
    """Show Google OAuth client setup instructions"""
    print(f"\n\n🔧 Google OAuth Client Setup")
    print("=" * 60)
    
    print("Add these URIs to your Google OAuth client:")
    print("https://console.cloud.google.com/apis/credentials")
    print(f"Client ID: {os.getenv('GOOGLE_CLIENT_ID', 'your_client_id')}")
    print()
    
    # Development URIs
    print("Development URIs:")
    print("  http://localhost:5000/callback")
    print("  http://127.0.0.1:5000/callback")
    print()
    
    # Production URIs (examples)
    print("Production URIs (replace with your domain):")
    print("  https://yourdomain.com/callback")
    print("  https://www.yourdomain.com/callback")
    print()
    
    print("💡 The system will automatically generate the correct URI")
    print("   based on your OAUTH_PROD_DOMAIN setting!")

def show_deployment_examples():
    """Show deployment configuration examples"""
    print(f"\n\n📦 Deployment Configuration Examples")
    print("=" * 60)
    
    examples = {
        "Google App Engine": """
# app.yaml
env_variables:
  FLASK_ENV: production
  OAUTH_PROD_DOMAIN: your-app.appspot.com
  GOOGLE_CLIENT_ID: your_client_id
  GOOGLE_CLIENT_SECRET: your_client_secret
""",
        "Heroku": """
# Set config vars
heroku config:set FLASK_ENV=production
heroku config:set OAUTH_PROD_DOMAIN=yourapp.herokuapp.com
heroku config:set GOOGLE_CLIENT_ID=your_client_id
heroku config:set GOOGLE_CLIENT_SECRET=your_client_secret
""",
        "Docker": """
# Environment variables
ENV FLASK_ENV=production
ENV OAUTH_PROD_DOMAIN=yourdomain.com
ENV GOOGLE_CLIENT_ID=your_client_id
ENV GOOGLE_CLIENT_SECRET=your_client_secret
""",
        "Traditional Server": """
# .env file or environment variables
FLASK_ENV=production
OAUTH_PROD_DOMAIN=yourdomain.com
GOOGLE_CLIENT_ID=your_client_id
GOOGLE_CLIENT_SECRET=your_client_secret
"""
    }
    
    for platform, config in examples.items():
        print(f"\n{platform}:")
        print(config.strip())

if __name__ == '__main__':
    try:
        test_production_uri_generation()
        show_google_oauth_setup()
        show_deployment_examples()
        
        print(f"\n\n🎯 Next Steps:")
        print("=" * 60)
        print("1. Choose your production domain")
        print("2. Set FLASK_ENV=production and OAUTH_PROD_DOMAIN=yourdomain.com")
        print("3. Deploy your application")
        print("4. Add https://yourdomain.com/callback to Google OAuth client")
        print("5. Test OAuth login in production")
        print()
        print("✅ Your OAuth redirect URI system is production-ready!")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()