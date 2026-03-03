#!/usr/bin/env python3
"""
Simulate production environment to test OAuth
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def simulate_production_environment(domain):
    """Simulate production environment with given domain"""
    print(f"🚀 Simulating Production Environment: {domain}")
    print("=" * 60)
    
    # Save original environment
    original_env = {
        'FLASK_ENV': os.environ.get('FLASK_ENV'),
        'OAUTH_PROD_DOMAIN': os.environ.get('OAUTH_PROD_DOMAIN'),
    }
    
    try:
        # Set production environment
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = domain
        
        print(f"✅ Set FLASK_ENV=production")
        print(f"✅ Set OAUTH_PROD_DOMAIN={domain}")
        
        # Import and test
        from app import create_app
        app = create_app()
        
        print(f"✅ Flask app created successfully")
        
        # Test with request context
        with app.test_request_context():
            print(f"✅ Request context created")
            
            # Test OAuth URI generation
            from Bifrost.auth_routes import get_dynamic_redirect_uri, get_oauth_uri_manager
            
            print(f"\n📍 Testing OAuth URI Generation:")
            print("-" * 40)
            
            # Get redirect URI
            redirect_uri = get_dynamic_redirect_uri()
            print(f"Generated URI: {redirect_uri}")
            
            # Validate URI
            expected_uri = f"https://{domain}/callback"
            if redirect_uri == expected_uri:
                print(f"✅ URI matches expected: {expected_uri}")
            else:
                print(f"❌ URI mismatch!")
                print(f"   Expected: {expected_uri}")
                print(f"   Got:      {redirect_uri}")
            
            # Test OAuth URI Manager
            uri_manager = get_oauth_uri_manager()
            if uri_manager:
                print(f"✅ OAuth URI Manager available")
                
                # Get all valid URIs
                all_uris = uri_manager.get_all_valid_uris()
                print(f"All valid URIs ({len(all_uris)}):")
                for i, uri in enumerate(all_uris, 1):
                    print(f"  {i}. {uri}")
            else:
                print(f"❌ OAuth URI Manager not available - using fallback")
            
            # Test Flask url_for
            print(f"\n🔧 Testing Flask url_for:")
            print("-" * 40)
            
            try:
                from flask import url_for
                flask_uri = url_for('auth.callback', _external=True, _scheme='https')
                print(f"Flask url_for URI: {flask_uri}")
                
                if flask_uri == redirect_uri:
                    print(f"✅ Dynamic URI matches Flask url_for")
                else:
                    print(f"ℹ️  Dynamic URI differs from Flask url_for")
            except Exception as e:
                print(f"❌ Flask url_for error: {e}")
            
            return redirect_uri
            
    except Exception as e:
        print(f"❌ Error in production simulation: {e}")
        import traceback
        traceback.print_exc()
        return None
        
    finally:
        # Restore original environment
        for key, value in original_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

def test_multiple_domains():
    """Test multiple production domains"""
    print(f"\n\n🌐 Testing Multiple Production Domains")
    print("=" * 60)
    
    test_domains = [
        'myapp.com',
        'www.myapp.com',
        'mysaiu.com',
        'my-app.herokuapp.com',
        'my-app-123.appspot.com'
    ]
    
    results = {}
    
    for domain in test_domains:
        print(f"\n🔍 Testing domain: {domain}")
        print("-" * 30)
        
        uri = simulate_production_environment(domain)
        results[domain] = uri
        
        if uri:
            print(f"✅ Success: {uri}")
        else:
            print(f"❌ Failed")
    
    # Summary
    print(f"\n📊 Results Summary:")
    print("-" * 30)
    for domain, uri in results.items():
        status = "✅" if uri else "❌"
        print(f"{status} {domain}: {uri}")
    
    return results

def show_google_oauth_setup(results):
    """Show Google OAuth setup for all tested domains"""
    print(f"\n\n🔧 Google OAuth Client Setup")
    print("=" * 60)
    
    print(f"Add these URIs to your Google OAuth client:")
    print(f"https://console.cloud.google.com/apis/credentials")
    print(f"Client ID: {os.getenv('GOOGLE_CLIENT_ID', 'your_client_id')}")
    print()
    
    # Development URIs
    print(f"Development URIs:")
    print(f"  http://localhost:5000/callback")
    print(f"  http://127.0.0.1:5000/callback")
    print()
    
    # Production URIs
    print(f"Production URIs:")
    for domain, uri in results.items():
        if uri:
            print(f"  {uri}")

if __name__ == '__main__':
    try:
        # Get domain from command line or use default
        if len(sys.argv) > 1:
            domain = sys.argv[1]
            print(f"Using domain from command line: {domain}")
            uri = simulate_production_environment(domain)
            
            if uri:
                print(f"\n🎯 Success! Add this URI to Google OAuth client:")
                print(f"➡️  {uri}")
            else:
                print(f"\n❌ Failed to generate production URI")
        else:
            # Test multiple domains
            results = test_multiple_domains()
            show_google_oauth_setup(results)
            
            print(f"\n🎯 Usage:")
            print(f"python simulate_production.py yourdomain.com")
        
    except Exception as e:
        print(f"\n❌ Simulation failed: {e}")
        import traceback
        traceback.print_exc()