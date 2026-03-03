#!/usr/bin/env python3
"""
Demonstration of OAuth URI Manager Integration

This script demonstrates how the OAuthURIManager integrates with the existing
Flask OAuth system to provide dynamic redirect URI generation.
"""

import os
import sys
from contextlib import contextmanager

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

@contextmanager
def environment_override(**env_vars):
    """Context manager to temporarily override environment variables"""
    old_values = {}
    for key, value in env_vars.items():
        old_values[key] = os.environ.get(key)
        os.environ[key] = str(value)
    
    try:
        yield
    finally:
        for key, old_value in old_values.items():
            if old_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old_value

def demonstrate_integration():
    """Demonstrate OAuth URI Manager integration"""
    print("OAuth URI Manager Integration Demonstration")
    print("=" * 60)
    
    from app import create_app
    from Bifrost.auth_routes import get_dynamic_redirect_uri, get_oauth_uri_manager
    
    # Scenario 1: Default Development Environment
    print("\n🔧 Scenario 1: Default Development Environment")
    print("-" * 50)
    
    with environment_override(FLASK_ENV='development'):
        app = create_app()
        with app.app_context():
            # Show OAuth URI Manager configuration
            uri_manager = get_oauth_uri_manager()
            if uri_manager:
                print("✓ OAuth URI Manager initialized successfully")
                
                # Generate redirect URI
                redirect_uri = get_dynamic_redirect_uri()
                print(f"📍 Generated redirect URI: {redirect_uri}")
                
                # Show all valid URIs
                valid_uris = uri_manager.get_all_valid_uris()
                print(f"📋 All valid URIs ({len(valid_uris)}):")
                for i, uri in enumerate(valid_uris, 1):
                    print(f"   {i}. {uri}")
    
    # Scenario 2: Custom Development Port
    print("\n🔧 Scenario 2: Custom Development Port")
    print("-" * 50)
    
    with environment_override(FLASK_ENV='development', OAUTH_DEV_DEFAULT_PORT='8080'):
        app = create_app()
        with app.app_context():
            redirect_uri = get_dynamic_redirect_uri()
            print(f"📍 Custom port redirect URI: {redirect_uri}")
            
            uri_manager = get_oauth_uri_manager()
            if uri_manager:
                valid_uris = uri_manager.get_all_valid_uris()
                print(f"📋 Valid URIs with custom port ({len(valid_uris)}):")
                for i, uri in enumerate(valid_uris, 1):
                    print(f"   {i}. {uri}")
    
    # Scenario 3: Base URL Override
    print("\n🔧 Scenario 3: Base URL Override")
    print("-" * 50)
    
    with environment_override(
        FLASK_ENV='development', 
        OAUTH_REDIRECT_BASE_URL='http://myapp.local:3000'
    ):
        app = create_app()
        with app.app_context():
            redirect_uri = get_dynamic_redirect_uri()
            print(f"📍 Base URL override redirect URI: {redirect_uri}")
    
    # Scenario 4: Production Environment
    print("\n🔧 Scenario 4: Production Environment")
    print("-" * 50)
    
    with environment_override(
        FLASK_ENV='production',
        OAUTH_PROD_DOMAIN='myapp.com',
        OAUTH_STRICT_VALIDATION='false'  # For demo purposes
    ):
        app = create_app()
        with app.app_context():
            redirect_uri = get_dynamic_redirect_uri()
            print(f"📍 Production redirect URI: {redirect_uri}")
            
            uri_manager = get_oauth_uri_manager()
            if uri_manager:
                print(f"🔒 HTTPS enforced: {uri_manager.is_https_enforced()}")
                print(f"🔐 HTTPS available: {uri_manager.check_https_availability()}")
    
    # Scenario 5: Multiple Production Domains
    print("\n🔧 Scenario 5: Multiple Production Domains")
    print("-" * 50)
    
    with environment_override(
        FLASK_ENV='production',
        OAUTH_PROD_DOMAINS='myapp.com,api.myapp.com,www.myapp.com',
        OAUTH_STRICT_VALIDATION='false'
    ):
        app = create_app()
        with app.app_context():
            uri_manager = get_oauth_uri_manager()
            if uri_manager:
                valid_uris = uri_manager.get_all_valid_uris()
                print(f"📋 Multiple production domains ({len(valid_uris)}):")
                for i, uri in enumerate(valid_uris, 1):
                    print(f"   {i}. {uri}")
    
    # Scenario 6: Backward Compatibility (Fallback)
    print("\n🔧 Scenario 6: Backward Compatibility (Fallback)")
    print("-" * 50)
    
    # Simulate OAuth URI Manager failure
    from unittest.mock import patch
    with patch('oauth_uri_manager.create_oauth_uri_manager') as mock_create:
        mock_create.side_effect = Exception("Simulated failure")
        
        with environment_override(FLASK_ENV='development'):
            app = create_app()
            with app.app_context():
                redirect_uri = get_dynamic_redirect_uri()
                print(f"📍 Fallback redirect URI: {redirect_uri}")
                print("✓ System gracefully fell back to hardcoded URIs")

def demonstrate_configuration():
    """Demonstrate configuration options"""
    print("\n\n📋 Configuration Options Demonstration")
    print("=" * 60)
    
    from app import create_app
    
    # Show configuration summary for different environments
    environments = [
        ('development', {'FLASK_ENV': 'development'}),
        ('production', {'FLASK_ENV': 'production', 'OAUTH_PROD_DOMAIN': 'example.com', 'OAUTH_STRICT_VALIDATION': 'false'}),
        ('staging', {'FLASK_ENV': 'staging', 'OAUTH_STAGING_DOMAIN': 'staging.example.com'}),
    ]
    
    for env_name, env_vars in environments:
        print(f"\n🌍 {env_name.upper()} Environment Configuration")
        print("-" * 40)
        
        with environment_override(**env_vars):
            app = create_app()
            with app.app_context():
                uri_manager = app.extensions.get('oauth_uri_manager')
                if uri_manager:
                    # Show configuration summary
                    summary = uri_manager.get_configuration_summary()
                    # Print just the key parts
                    lines = summary.split('\n')
                    for line in lines[:15]:  # First 15 lines
                        if line.strip():
                            print(f"  {line}")
                    if len(lines) > 15:
                        print(f"  ... ({len(lines) - 15} more lines)")

def demonstrate_validation():
    """Demonstrate configuration validation"""
    print("\n\n✅ Configuration Validation Demonstration")
    print("=" * 60)
    
    from app import create_app
    
    # Valid configuration
    print("\n✅ Valid Development Configuration")
    print("-" * 40)
    
    with environment_override(FLASK_ENV='development'):
        app = create_app()
        with app.app_context():
            uri_manager = app.extensions.get('oauth_uri_manager')
            if uri_manager:
                validation = uri_manager.validate_configuration()
                print(f"  Valid: {validation.is_valid}")
                print(f"  Errors: {len(validation.errors)}")
                print(f"  Warnings: {len(validation.warnings)}")
                
                if validation.warnings:
                    print("  Warnings:")
                    for warning in validation.warnings[:3]:  # Show first 3
                        print(f"    - {warning}")
    
    # HTTPS validation
    print("\n🔒 HTTPS Validation")
    print("-" * 40)
    
    with environment_override(
        FLASK_ENV='production',
        OAUTH_PROD_DOMAIN='example.com',
        OAUTH_STRICT_VALIDATION='false'
    ):
        app = create_app()
        with app.app_context():
            uri_manager = app.extensions.get('oauth_uri_manager')
            if uri_manager:
                https_validation = uri_manager.validate_https_configuration()
                print(f"  HTTPS Valid: {https_validation.is_valid}")
                print(f"  HTTPS Errors: {len(https_validation.errors)}")
                print(f"  HTTPS Warnings: {len(https_validation.warnings)}")

if __name__ == '__main__':
    try:
        demonstrate_integration()
        demonstrate_configuration()
        demonstrate_validation()
        
        print("\n" + "=" * 60)
        print("🎉 OAuth URI Manager Integration Demo Complete!")
        print("\nKey Integration Features Demonstrated:")
        print("✓ Dynamic redirect URI generation")
        print("✓ Environment-aware configuration")
        print("✓ Custom port and domain support")
        print("✓ Production HTTPS enforcement")
        print("✓ Multiple domain support")
        print("✓ Backward compatibility with fallback")
        print("✓ Configuration validation")
        print("✓ Integration with existing auth routes")
        
        print("\n📚 Next Steps:")
        print("1. Configure your OAuth client redirect URIs in Google Cloud Console")
        print("2. Set environment variables for your deployment")
        print("3. Test OAuth login flow in your application")
        print("4. Monitor logs for URI generation and validation")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)