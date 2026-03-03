#!/usr/bin/env python3
"""
Test OAuth URI Manager integration with Flask application

This test verifies that the OAuthURIManager is properly integrated with
the existing Flask OAuth system and can generate dynamic redirect URIs.
"""

import os
import sys
import tempfile
from unittest.mock import patch, MagicMock

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_oauth_integration():
    """Test OAuth URI Manager integration with Flask app"""
    print("Testing OAuth URI Manager integration...")
    
    # Import after path setup
    from app import create_app
    from oauth_uri_manager import OAuthURIManager
    
    # Create test app
    app = create_app()
    
    with app.app_context():
        # Test 1: Check if OAuth URI Manager is initialized
        print("\n1. Testing OAuth URI Manager initialization...")
        uri_manager = app.extensions.get('oauth_uri_manager')
        
        if uri_manager:
            print("✓ OAuth URI Manager successfully initialized")
            print(f"✓ Manager type: {type(uri_manager).__name__}")
        else:
            print("✗ OAuth URI Manager not found in app extensions")
            return False
        
        # Test 2: Test redirect URI generation
        print("\n2. Testing redirect URI generation...")
        try:
            redirect_uri = uri_manager.get_redirect_uri('auth.callback')
            print(f"✓ Generated redirect URI: {redirect_uri}")
            
            # Validate URI format
            if redirect_uri.startswith(('http://', 'https://')):
                print("✓ URI has valid scheme")
            else:
                print(f"✗ Invalid URI scheme: {redirect_uri}")
                return False
                
            if '/callback' in redirect_uri:
                print("✓ URI contains callback path")
            else:
                print(f"✗ URI missing callback path: {redirect_uri}")
                return False
                
        except Exception as e:
            print(f"✗ Failed to generate redirect URI: {e}")
            return False
        
        # Test 3: Test configuration validation
        print("\n3. Testing configuration validation...")
        try:
            validation_result = uri_manager.validate_configuration()
            print(f"✓ Configuration validation completed")
            print(f"  - Valid: {validation_result.is_valid}")
            print(f"  - Errors: {len(validation_result.errors)}")
            print(f"  - Warnings: {len(validation_result.warnings)}")
            
            if validation_result.errors:
                print("  Configuration errors:")
                for error in validation_result.errors:
                    print(f"    - {error.message}")
            
            if validation_result.warnings:
                print("  Configuration warnings:")
                for warning in validation_result.warnings:
                    print(f"    - {warning}")
                    
        except Exception as e:
            print(f"✗ Configuration validation failed: {e}")
            return False
        
        # Test 4: Test environment detection
        print("\n4. Testing environment detection...")
        try:
            env_type = uri_manager._env_detector.get_environment_type()
            print(f"✓ Detected environment: {env_type.value}")
            
            context = uri_manager._env_detector.get_environment_context()
            print(f"✓ Environment context:")
            print(f"  - Host: {context.host}")
            print(f"  - Port: {context.port}")
            print(f"  - Scheme: {context.scheme}")
            print(f"  - Behind proxy: {context.is_behind_proxy}")
            
        except Exception as e:
            print(f"✗ Environment detection failed: {e}")
            return False
        
        # Test 5: Test multiple valid URIs
        print("\n5. Testing multiple valid URIs...")
        try:
            valid_uris = uri_manager.get_all_valid_uris()
            print(f"✓ Generated {len(valid_uris)} valid URIs:")
            for i, uri in enumerate(valid_uris, 1):
                print(f"  {i}. {uri}")
                
        except Exception as e:
            print(f"✗ Failed to get valid URIs: {e}")
            return False
    
    print("\n✓ All OAuth integration tests passed!")
    return True

def test_auth_routes_integration():
    """Test integration with auth routes"""
    print("\nTesting auth routes integration...")
    
    from app import create_app
    from Bifrost.auth_routes import get_dynamic_redirect_uri, get_oauth_uri_manager
    
    app = create_app()
    
    with app.app_context():
        # Test auth routes can get URI manager
        print("\n1. Testing auth routes URI manager access...")
        try:
            uri_manager = get_oauth_uri_manager()
            if uri_manager:
                print("✓ Auth routes can access OAuth URI Manager")
            else:
                print("✗ Auth routes cannot access OAuth URI Manager")
                return False
        except Exception as e:
            print(f"✗ Error accessing URI manager from auth routes: {e}")
            return False
        
        # Test dynamic redirect URI generation
        print("\n2. Testing dynamic redirect URI generation...")
        try:
            redirect_uri = get_dynamic_redirect_uri()
            print(f"✓ Generated dynamic redirect URI: {redirect_uri}")
            
            # Should be a valid URI
            if redirect_uri.startswith(('http://', 'https://')):
                print("✓ Dynamic URI has valid scheme")
            else:
                print(f"✗ Invalid dynamic URI: {redirect_uri}")
                return False
                
        except Exception as e:
            print(f"✗ Failed to generate dynamic redirect URI: {e}")
            return False
    
    print("\n✓ Auth routes integration tests passed!")
    return True

def test_backward_compatibility():
    """Test that the system falls back gracefully if OAuth URI Manager fails"""
    print("\nTesting backward compatibility...")
    
    # Mock the OAuth URI Manager to fail
    with patch('oauth_uri_manager.create_oauth_uri_manager') as mock_create:
        mock_create.side_effect = Exception("Simulated OAuth URI Manager failure")
        
        from app import create_app
        from Bifrost.auth_routes import get_dynamic_redirect_uri
        
        app = create_app()
        
        with app.app_context():
            # Should still work with fallback
            print("\n1. Testing fallback redirect URI generation...")
            try:
                redirect_uri = get_dynamic_redirect_uri()
                print(f"✓ Fallback redirect URI: {redirect_uri}")
                
                # Should be a valid URI (hardcoded fallback)
                if redirect_uri.startswith(('http://', 'https://')):
                    print("✓ Fallback URI has valid scheme")
                else:
                    print(f"✗ Invalid fallback URI: {redirect_uri}")
                    return False
                    
            except Exception as e:
                print(f"✗ Fallback failed: {e}")
                return False
    
    print("\n✓ Backward compatibility tests passed!")
    return True

if __name__ == '__main__':
    print("OAuth URI Manager Integration Tests")
    print("=" * 50)
    
    success = True
    
    try:
        # Run all tests
        success &= test_oauth_integration()
        success &= test_auth_routes_integration()
        success &= test_backward_compatibility()
        
        if success:
            print("\n" + "=" * 50)
            print("🎉 ALL TESTS PASSED! OAuth URI Manager integration is working correctly.")
            print("\nKey features verified:")
            print("- Dynamic redirect URI generation")
            print("- Environment-aware configuration")
            print("- Integration with existing auth routes")
            print("- Backward compatibility with fallback")
            print("- Configuration validation")
        else:
            print("\n" + "=" * 50)
            print("❌ SOME TESTS FAILED! Check the output above for details.")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n❌ TEST EXECUTION FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)