#!/usr/bin/env python3
"""
Test production OAuth configuration
"""

import os
from dotenv import load_dotenv
from app import create_app

# Load environment variables
load_dotenv()

def test_production_oauth():
    """Test OAuth configuration for production"""
    print("🚀 Testing Production OAuth Configuration")
    print("=" * 60)
    
    # Test different production scenarios
    production_configs = [
        {
            'name': 'Basic Production',
            'env_vars': {
                'FLASK_ENV': 'production',
                'OAUTH_PROD_DOMAIN': 'myapp.com'
            }
        },
        {
            'name': 'Production with Custom Domain',
            'env_vars': {
                'FLASK_ENV': 'production',
                'OAUTH_PROD_DOMAIN': 'mysaiu.com'
            }
        },
        {
            'name': 'Production with Multiple Domains',
            'env_vars': {
                'FLASK_ENV': 'production',
                'OAUTH_PROD_DOMAINS': 'mysaiu.com,www.mysaiu.com,api.mysaiu.com'
            }
        },
        {
            'name': 'Production with Custom HTTPS Port',
            'env_vars': {
                'FLASK_ENV': 'production',
                'OAUTH_PROD_DOMAIN': 'mysaiu.com',
                'OAUTH_PROD_HTTPS_PORT': '8443'
            }
        }
    ]
    
    for i, config in enumerate(production_configs, 1):
        print(f"\n{i}. {config['name']}")
        print("-" * 40)
        
        # Save current environment
        old_env = {}
        for key, value in config['env_vars'].items():
            old_env[key] = os.environ.get(key)
            os.environ[key] = value
        
        try:
            app = create_app()
            with app.app_context():
                from Bifrost.auth_routes import get_dynamic_redirect_uri, get_oauth_uri_manager
                
                # Get the redirect URI
                redirect_uri = get_dynamic_redirect_uri()
                print(f"Redirect URI: {redirect_uri}")
                
                # Get all valid URIs
                uri_manager = get_oauth_uri_manager()
                if uri_manager:
                    all_uris = uri_manager.get_all_valid_uris()
                    if len(all_uris) > 1:
                        print(f"All valid URIs ({len(all_uris)}):")
                        for j, uri in enumerate(all_uris, 1):
                            print(f"  {j}. {uri}")
                
                # Validate HTTPS
                if redirect_uri.startswith('https://'):
                    print("✅ Uses HTTPS (required for production)")
                else:
                    print("❌ Not using HTTPS (required for production)")
                
                # Check domain
                for domain_key in ['OAUTH_PROD_DOMAIN', 'OAUTH_PROD_DOMAINS']:
                    if domain_key in config['env_vars']:
                        domain_value = config['env_vars'][domain_key]
                        if domain_key == 'OAUTH_PROD_DOMAINS':
                            domains = [d.strip() for d in domain_value.split(',')]
                            primary_domain = domains[0]
                        else:
                            primary_domain = domain_value
                        
                        if primary_domain in redirect_uri:
                            print(f"✅ Uses configured domain: {primary_domain}")
                        else:
                            print(f"❌ Domain mismatch. Expected: {primary_domain}")
                        break
                
        except Exception as e:
            print(f"❌ Error: {e}")
        finally:
            # Restore environment
            for key, old_value in old_env.items():
                if old_value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = old_value

def create_production_env_template():
    """Create a template for production environment variables"""
    print(f"\n\n📋 Production Environment Variables Template")
    print("=" * 60)
    
    template = """
# Production Environment Variables for OAuth
# Add these to your production deployment

# Required: Set environment to production
FLASK_ENV=production

# Required: Your production domain
OAUTH_PROD_DOMAIN=yourdomain.com

# Optional: Multiple production domains (comma-separated)
# OAUTH_PROD_DOMAINS=yourdomain.com,www.yourdomain.com,api.yourdomain.com

# Optional: Force HTTPS (default: true in production)
OAUTH_PROD_FORCE_HTTPS=true

# Optional: Custom HTTPS port (default: 443, omitted from URL)
# OAUTH_PROD_HTTPS_PORT=8443

# Optional: Enable detailed logging
OAUTH_LOG_URI_GENERATION=true

# Optional: Strict validation (recommended for production)
OAUTH_STRICT_VALIDATION=true

# Database configuration for production
DB_USER=your_prod_db_user
DB_PASSWORD=your_prod_db_password
DB_HOST=your_prod_db_host
DB_NAME=your_prod_db_name

# Google OAuth credentials (same as development)
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
"""
    
    print(template)
    
    # Save to file
    with open('production.env.template', 'w') as f:
        f.write(template.strip())
    
    print(f"\n💾 Template saved to: production.env.template")

if __name__ == '__main__':
    try:
        test_production_oauth()
        create_production_env_template()
        
        print(f"\n\n🎯 Next Steps for Production:")
        print("=" * 60)
        print("1. Set your production domain in OAUTH_PROD_DOMAIN")
        print("2. Deploy with FLASK_ENV=production")
        print("3. Add the generated HTTPS URI to Google OAuth client")
        print("4. Test OAuth login in production")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()