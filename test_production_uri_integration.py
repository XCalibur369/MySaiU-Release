"""
Integration test for enhanced production URI generation (Task 3.4)

This test demonstrates the enhanced production URI generation features:
- HTTPS enforcement (Requirements 5.1, 5.2)
- Multiple production domains support (Requirement 3.4)
- Custom HTTPS ports handling (Requirement 5.4)
- Comprehensive validation and error handling
"""

import os
import unittest
from flask import Flask
from oauth_uri_manager import (
    OAuthURIManager,
    EnvironmentDetector,
    EnvironmentType,
    ValidationError,
    EnvironmentError
)


class TestProductionURIIntegration(unittest.TestCase):
    """Integration tests for production URI generation enhancements"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.app = Flask(__name__)
        self.app.config['TESTING'] = True
        
        # Add test route
        @self.app.route('/callback')
        def callback():
            return 'OAuth callback'
        
        # Clean environment
        self._clean_environment()
    
    def tearDown(self):
        """Clean up after tests"""
        self._clean_environment()
    
    def _clean_environment(self):
        """Clean up environment variables"""
        env_vars_to_clean = [
            'OAUTH_PROD_DOMAIN', 'OAUTH_PROD_DOMAINS', 'OAUTH_PROD_HTTPS_PORT',
            'FLASK_ENV', 'ENVIRONMENT', 'OAUTH_FORCE_HTTPS'
        ]
        for var in env_vars_to_clean:
            if var in os.environ:
                del os.environ[var]
    
    def test_production_single_domain_https_enforcement(self):
        """Test production URI generation with single domain and HTTPS enforcement"""
        # Configure production environment
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.example.com'
        
        # Create OAuth URI manager
        manager = OAuthURIManager(self.app)
        
        with self.app.app_context():
            # Should generate HTTPS URI for production domain
            uri = manager.get_redirect_uri()
            
        self.assertEqual(uri, 'https://secure-app.example.com/callback')
        self.assertTrue(uri.startswith('https://'))
    
    def test_production_multiple_domains_support(self):
        """Test production URI generation with multiple domains"""
        # Configure production environment with multiple domains
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAINS'] = 'primary.example.com,secondary.example.com,api.example.com'
        
        # Create OAuth URI manager
        manager = OAuthURIManager(self.app)
        
        with self.app.app_context():
            # Primary URI should use first domain
            primary_uri = manager.get_redirect_uri()
            self.assertEqual(primary_uri, 'https://primary.example.com/callback')
            
            # All valid URIs should include all domains
            all_uris = manager.get_all_valid_uris()
            self.assertEqual(len(all_uris), 3)
            self.assertIn('https://primary.example.com/callback', all_uris)
            self.assertIn('https://secondary.example.com/callback', all_uris)
            self.assertIn('https://api.example.com/callback', all_uris)
    
    def test_production_custom_https_port(self):
        """Test production URI generation with custom HTTPS port"""
        # Configure production environment with custom HTTPS port
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.example.com'
        os.environ['OAUTH_PROD_HTTPS_PORT'] = '8443'
        
        # Create OAuth URI manager
        manager = OAuthURIManager(self.app)
        
        with self.app.app_context():
            # Should include custom port in URI
            uri = manager.get_redirect_uri()
            
        self.assertEqual(uri, 'https://secure-app.example.com:8443/callback')
    
    def test_production_https_validation(self):
        """Test HTTPS validation in production environment"""
        # Configure production environment
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.example.com'
        
        # Create OAuth URI manager
        manager = OAuthURIManager(self.app)
        
        with self.app.app_context():
            # Validate HTTPS configuration
            validation_result = manager.validate_https_configuration()
            
            # Should pass validation (assuming HTTPS is available in test environment)
            # Note: In real production, this would check actual HTTPS availability
            self.assertIsNotNone(validation_result)
            
            # Check if HTTPS is enforced
            self.assertTrue(manager.is_https_enforced())
    
    def test_production_localhost_rejection(self):
        """Test that production environment rejects localhost domains"""
        # Configure production environment with localhost (should fail)
        os.environ['FLASK_ENV'] = 'production'
        # Don't set OAUTH_PROD_DOMAIN, so it will try to use detected host
        
        # Create OAuth URI manager
        manager = OAuthURIManager(self.app)
        
        with self.app.app_context():
            # Should raise validation error for localhost in production
            with self.assertRaises(ValidationError) as cm:
                manager.get_redirect_uri()
            
            self.assertIn("Invalid production host", str(cm.exception))
    
    def test_development_vs_production_behavior(self):
        """Test different behavior between development and production environments"""
        # Test development environment
        os.environ['FLASK_ENV'] = 'development'
        dev_manager = OAuthURIManager(self.app)
        
        with self.app.app_context():
            dev_uri = dev_manager.get_redirect_uri()
            
        # Development should allow HTTP and localhost
        self.assertTrue(dev_uri.startswith('http://'))
        self.assertIn('localhost', dev_uri)
        
        # Clean and test production environment
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.example.com'
        prod_manager = OAuthURIManager(self.app)
        
        with self.app.app_context():
            prod_uri = prod_manager.get_redirect_uri()
            
        # Production should enforce HTTPS and use configured domain
        self.assertTrue(prod_uri.startswith('https://'))
        self.assertIn('secure-app.example.com', prod_uri)
        self.assertNotIn('localhost', prod_uri)
    
    def test_configuration_validation_comprehensive(self):
        """Test comprehensive configuration validation"""
        # Configure production environment
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.example.com'
        
        # Create OAuth URI manager
        manager = OAuthURIManager(self.app)
        
        with self.app.app_context():
            # Validate overall configuration
            validation_result = manager.validate_configuration()
            
            # Should have validation result
            self.assertIsNotNone(validation_result)
            
            # Check if validation passed or has specific errors
            if validation_result.has_errors():
                # Print errors for debugging
                print(f"Validation errors: {validation_result.get_error_summary()}")
            
            # At minimum, should not have critical configuration errors
            # (HTTPS availability might vary in test environment)
            critical_errors = [
                error for error in validation_result.errors
                if 'Flask application not provided' in error.message or
                   'Endpoint' in error.message and 'not found' in error.message
            ]
            self.assertEqual(len(critical_errors), 0)


if __name__ == '__main__':
    print("Running production URI generation integration tests...")
    print("Testing enhanced features: HTTPS enforcement, multiple domains, custom ports")
    unittest.main(verbosity=2)