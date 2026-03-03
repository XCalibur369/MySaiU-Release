#!/usr/bin/env python3
"""
Production OAuth Configuration Helper

This script helps you set up OAuth for production deployment.
"""

import os

def create_production_config(domain):
    """Create production configuration for a specific domain"""
    config = f"""
# Production OAuth Configuration for {domain}
# Copy these environment variables to your production deployment

# Required: Set environment to production
FLASK_ENV=production

# Required: Your production domain
OAUTH_PROD_DOMAIN={domain}

# Optional: Force HTTPS (default: true in production)
OAUTH_PROD_FORCE_HTTPS=true

# Optional: Enable detailed logging
OAUTH_LOG_URI_GENERATION=true

# Google OAuth credentials (use your actual values)
GOOGLE_CLIENT_ID=226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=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

# Production database configuration (update with your values)
DB_USER=your_prod_db_user
DB_PASSWORD=your_prod_db_password
DB_HOST=your_prod_db_host
DB_NAME=your_prod_db_name
"""
    
    return config.strip()

def show_google_oauth_setup(domain):
    """Show Google OAuth client setup for production"""
    redirect_uri = f"https://{domain}/callback"
    
    setup_instructions = f"""
🔧 Google OAuth Client Setup for Production

1. Go to: https://console.cloud.google.com/apis/credentials

2. Find your OAuth 2.0 Client ID:
   226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com

3. Click "Edit"

4. In "Authorized redirect URIs", add:
   {redirect_uri}

5. Keep your development URIs:
   http://localhost:5000/callback
   http://127.0.0.1:5000/callback

6. Save and wait 2-3 minutes for changes to propagate

✅ Your production redirect URI: {redirect_uri}
"""
    
    return setup_instructions

def show_deployment_examples(domain):
    """Show deployment examples for different platforms"""
    examples = {
        "Google App Engine": f"""
# app.yaml
env_variables:
  FLASK_ENV: production
  OAUTH_PROD_DOMAIN: {domain}
  GOOGLE_CLIENT_ID: 226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com
  GOOGLE_CLIENT_SECRET: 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
""",
        "Heroku": f"""
# Set config vars
heroku config:set FLASK_ENV=production
heroku config:set OAUTH_PROD_DOMAIN={domain}
heroku config:set GOOGLE_CLIENT_ID=226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com
heroku config:set GOOGLE_CLIENT_SECRET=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
""",
        "Docker": f"""
# Environment variables
ENV FLASK_ENV=production
ENV OAUTH_PROD_DOMAIN={domain}
ENV GOOGLE_CLIENT_ID=226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com
ENV GOOGLE_CLIENT_SECRET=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
""",
        "Traditional Server": f"""
# .env file or environment variables
FLASK_ENV=production
OAUTH_PROD_DOMAIN={domain}
GOOGLE_CLIENT_ID=226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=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
"""
    }
    
    return examples

def main():
    """Main function to generate production configuration"""
    print("🚀 Production OAuth Configuration Generator")
    print("=" * 60)
    
    # Get domain from user or use example
    domain = input("Enter your production domain (e.g., myapp.com): ").strip()
    
    if not domain:
        domain = "yourdomain.com"
        print(f"Using example domain: {domain}")
    
    print(f"\n📋 Production Configuration for {domain}")
    print("-" * 40)
    config = create_production_config(domain)
    print(config)
    
    # Save to file
    filename = f"production_{domain.replace('.', '_')}.env"
    with open(filename, 'w') as f:
        f.write(config)
    print(f"\n💾 Configuration saved to: {filename}")
    
    # Show Google OAuth setup
    print(show_google_oauth_setup(domain))
    
    # Show deployment examples
    print(f"\n📦 Deployment Examples for {domain}")
    print("=" * 60)
    examples = show_deployment_examples(domain)
    
    for platform, config in examples.items():
        print(f"\n{platform}:")
        print(config.strip())
    
    # Show next steps
    print(f"\n\n🎯 Next Steps:")
    print("=" * 60)
    print(f"1. Deploy your app with FLASK_ENV=production and OAUTH_PROD_DOMAIN={domain}")
    print(f"2. Add https://{domain}/callback to your Google OAuth client")
    print(f"3. Test OAuth login at https://{domain}/login")
    print(f"4. Monitor logs for any issues")
    print()
    print("✅ Your OAuth redirect URI system is production-ready!")

if __name__ == '__main__':
    main()