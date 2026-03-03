"""
Unit tests for HTTPS detection and validation functionality

Tests the enhanced HTTPS capabilities added to the EnvironmentDetector
and OAuthURIManager classes as part of task 2.3.

Requirements tested: 5.1, 5.2, 5.3
"""

import os
import unittest
from unittest.mock import patch, MagicMock
from flask import Flask
from oauth_uri_manager import (
    EnvironmentDetector,
    OAuthURIManager,
    EnvironmentType,
    ValidationErrorType,
    ValidationError as OAuthValidationError,
    OAuthConfig
)


class TestHTTPSDetection(unittest.TestCase):
    """Test HTTPS detection functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.app = Flask(__name__)
        self.app.config['TESTING'] = True
        
        # Add test route
        @self.app.route('/callback')
        def callback():
            return 'OAuth callback'
    
    def tearDown(self):
        """Clean up after tests"""
        # Clean up environment variables
        env_vars_to_clean = [
            'FLASK_ENV', 'ENVIRONMENT', 'OAUTH_FORCE_HTTPS',
            'OAUTH_PROD_DOMAIN', 'GAE_ENV', 'HEROKU_APP_NAME'
        ]
        for var in env_vars_to_clean:
            if var in os.environ:
                del os.environ[var]
    
    def test_should_use_https_development(self):
        """Test HTTPS detection in development environment"""
        os.environ['FLASK_ENV'] = 'development'
        
        with self.app.app_context():
            detector = EnvironmentDetector(self.app)
            self.assertFalse(detector.should_use_https())
    
    def test_should_use_https_production(self):
        """Test HTTPS detection in production environment"""
        os.environ['FLASK_ENV'] = 'production'
        
        with self.app.app_context():
            detector = EnvironmentDetector(self.app)
            self.assertTrue(detector.should_use_https())
    
    def test_should_use_https_forced(self):
        """Test HTTPS detection with forced HTTPS"""
        os.environ['FLASK_ENV'] = 'development'
        os.environ['OAUTH_FORCE_HTTPS'] = 'true'
        
        with self.app.app_context():
            detector = EnvironmentDetector(self.app)
            self.assertTrue(detector.should_use_https())
    
    def test_should_use_https_proxy_headers(self):
        """Test HTTPS detection with proxy headers"""
        os.environ['FLASK_ENV'] = 'development'
        
        with self.app.test_client() as client:
            with client.application.test_request_context(
                '/', headers={'X-Forwarded-Proto': 'https'}
            ):
                detector = EnvironmentDetector(self.app)
                self.assertTrue(detector.should_use_https())
    
    def test_is_https_available_production_platforms(self):
        """Test HTTPS availability detection for production platforms"""
        test_cases = [
            ('GAE_ENV', 'standard'),
            ('HEROKU_APP_NAME', 'my-app'),
            ('AWS_EXECUTION_ENV', 'AWS_ECS_FARGATE')
        ]
        
        for env_var, value in test_cases:
            with self.subTest(platform=env_var):
                os.environ['FLASK_ENV'] = 'production'
                os.environ[env_var] = value
                
                with self.app.app_context():
                    detector = EnvironmentDetector(self.app)
                    self.assertTrue(detector.is_https_available())
                
                del os.environ[env_var]
    
    def test_is_https_available_configured_domain(self):
        """Test HTTPS availability with configured production domain"""
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = 'myapp.com'
        
        with self.app.app_context():
            detector = EnvironmentDetector(self.app)
            self.assertTrue(detector.is_https_available())
    
    def test_is_https_available_ssl_headers(self):
        """Test HTTPS availability detection with SSL headers"""
        ssl_headers = [
            ('X-Forwarded-SSL', 'on'),
            ('X-Forwarded-Scheme', 'https'),
            ('X-SSL-Termination', 'true')
        ]
        
        for header, value in ssl_headers:
            with self.subTest(header=header):
                # Include X-Forwarded-For to trigger proxy detection
                headers = {
                    header: value,
                    'X-Forwarded-For': '192.168.1.1'
                }
                
                with self.app.test_client() as client:
                    with client.application.test_request_context('/', headers=headers):
                        detector = EnvironmentDetector(self.app)
                        self.assertTrue(detector.is_https_available())


class TestHTTPSValidation(unittest.TestCase):
    """Test HTTPS validation functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.app = Flask(__name__)
        self.app.config['TESTING'] = True
        
        # Add test route
        @self.app.route('/callback')
        def callback():
            return 'OAuth callback'
    
    def tearDown(self):
        """Clean up after tests"""
        # Clean up environment variables
        env_vars_to_clean = [
            'FLASK_ENV', 'OAUTH_FORCE_HTTPS', 'OAUTH_PROD_DOMAIN'
        ]
        for var in env_vars_to_clean:
            if var in os.environ:
                del os.environ[var]
    
    def test_validate_https_requirements_development_success(self):
        """Test HTTPS validation passes in development"""
        os.environ['FLASK_ENV'] = 'development'
        
        with self.app.app_context():
            detector = EnvironmentDetector(self.app)
            result = detector.validate_https_requirements()
            self.assertTrue(result.is_valid)
            self.assertEqual(len(result.errors), 0)
    
    def test_validate_https_requirements_production_failure(self):
        """Test HTTPS validation fails in production without HTTPS"""
        os.environ['FLASK_ENV'] = 'production'
        
        with self.app.app_context():
            detector = EnvironmentDetector(self.app)
            result = detector.validate_https_requirements()
            self.assertFalse(result.is_valid)
            self.assertGreater(len(result.errors), 0)
            
            # Check for HTTPS_REQUIRED error
            https_errors = [e for e in result.errors 
                          if e.error_type == ValidationErrorType.HTTPS_REQUIRED]
            self.assertGreater(len(https_errors), 0)
    
    def test_validate_https_requirements_production_success(self):
        """Test HTTPS validation passes in production with proper setup"""
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.com'
        
        with self.app.app_context():
            detector = EnvironmentDetector(self.app)
            result = detector.validate_https_requirements()
            self.assertTrue(result.is_valid)
            self.assertEqual(len(result.errors), 0)
    
    def test_validate_https_requirements_forced_https_failure(self):
        """Test HTTPS validation fails when HTTPS is forced but not available"""
        os.environ['FLASK_ENV'] = 'development'
        os.environ['OAUTH_FORCE_HTTPS'] = 'true'
        
        with self.app.app_context():
            detector = EnvironmentDetector(self.app)
            # Mock HTTPS as not available
            detector.is_https_available = MagicMock(return_value=False)
            
            result = detector.validate_https_requirements()
            self.assertFalse(result.is_valid)
            
            # Check for HTTPS_REQUIRED error
            https_errors = [e for e in result.errors 
                          if e.error_type == ValidationErrorType.HTTPS_REQUIRED]
            self.assertGreater(len(https_errors), 0)
    
    def test_validate_https_requirements_staging_warnings(self):
        """Test HTTPS validation generates warnings for staging without HTTPS"""
        os.environ['FLASK_ENV'] = 'staging'
        
        with self.app.app_context():
            detector = EnvironmentDetector(self.app)
            result = detector.validate_https_requirements()
            self.assertTrue(result.is_valid)  # Should still be valid
            self.assertGreater(len(result.warnings), 0)  # But should have warnings


class TestOAuthURIManagerHTTPS(unittest.TestCase):
    """Test OAuthURIManager HTTPS integration"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.app = Flask(__name__)
        self.app.config['TESTING'] = True
        
        # Add test route
        @self.app.route('/callback')
        def callback():
            return 'OAuth callback'
    
    def tearDown(self):
        """Clean up after tests"""
        # Clean up environment variables
        env_vars_to_clean = [
            'FLASK_ENV', 'OAUTH_FORCE_HTTPS', 'OAUTH_PROD_DOMAIN'
        ]
        for var in env_vars_to_clean:
            if var in os.environ:
                del os.environ[var]
    
    def test_get_redirect_uri_development_success(self):
        """Test URI generation succeeds in development"""
        os.environ['FLASK_ENV'] = 'development'
        
        with self.app.app_context():
            manager = OAuthURIManager(self.app)
            uri = manager.get_redirect_uri()
            self.assertTrue(uri.startswith('http://'))
            self.assertIn('/callback', uri)
    
    def test_get_redirect_uri_production_failure(self):
        """Test URI generation fails in production without HTTPS"""
        os.environ['FLASK_ENV'] = 'production'
        
        with self.app.app_context():
            manager = OAuthURIManager(self.app)
            with self.assertRaises(OAuthValidationError):
                manager.get_redirect_uri()
    
    def test_get_redirect_uri_production_success(self):
        """Test URI generation succeeds in production with HTTPS"""
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.com'
        
        with self.app.app_context():
            manager = OAuthURIManager(self.app)
            uri = manager.get_redirect_uri()
            self.assertTrue(uri.startswith('https://'))
            self.assertIn('secure-app.com', uri)
            self.assertIn('/callback', uri)
    
    def test_get_redirect_uri_production_https_enforcement(self):
        """Test production URI generation enforces HTTPS scheme"""
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.com'
        
        with self.app.app_context():
            manager = OAuthURIManager(self.app)
            
            # Mock environment context to return HTTP (should be rejected)
            original_method = manager._env_detector.get_environment_context
            
            def mock_context():
                context = original_method()
                context.scheme = 'http'  # Force HTTP scheme
                return context
            
            manager._env_detector.get_environment_context = mock_context
            
            with self.assertRaises(OAuthValidationError) as cm:
                manager.get_redirect_uri()
            
            self.assertIn("Production OAuth redirect URI must use HTTPS", str(cm.exception))
    
    def test_validate_https_configuration(self):
        """Test HTTPS configuration validation method"""
        os.environ['FLASK_ENV'] = 'production'
        
        with self.app.app_context():
            manager = OAuthURIManager(self.app)
            result = manager.validate_https_configuration()
            self.assertFalse(result.is_valid)
            
            # Check that we get HTTPS-related errors
            https_errors = [e for e in result.errors 
                          if e.error_type == ValidationErrorType.HTTPS_REQUIRED]
            self.assertGreater(len(https_errors), 0)
    
    def test_is_https_enforced(self):
        """Test HTTPS enforcement detection"""
        test_cases = [
            ('development', False),
            ('production', True)
        ]
        
        for env, expected in test_cases:
            with self.subTest(environment=env):
                os.environ['FLASK_ENV'] = env
                
                with self.app.app_context():
                    manager = OAuthURIManager(self.app)
                    self.assertEqual(manager.is_https_enforced(), expected)
    
    def test_check_https_availability(self):
        """Test HTTPS availability checking"""
        os.environ['FLASK_ENV'] = 'production'
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.com'
        
        with self.app.app_context():
            manager = OAuthURIManager(self.app)
            self.assertTrue(manager.check_https_availability())


if __name__ == '__main__':
    unittest.main()