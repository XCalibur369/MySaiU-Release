"""
Unit tests for URIGenerator class

Tests the URIGenerator implementation for task 3.1 to ensure dynamic URI building
works correctly for different environments with proper scheme determination and
host/port resolution.

Enhanced tests for task 3.4 production URI generation with HTTPS enforcement.

Requirements tested: 1.1, 1.2, 1.3, 3.1, 3.2, 3.3, 3.4, 5.1, 5.2, 5.4
"""

import os
import unittest
from unittest.mock import MagicMock
from flask import Flask
from oauth_uri_manager import (
    URIGenerator,
    EnvironmentDetector,
    EnvironmentType,
    EnvironmentContext,
    ValidationError,
    EnvironmentError,
    OAuthConfig
)


class TestURIGenerator(unittest.TestCase):
    """Test URIGenerator functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.app = Flask(__name__)
        self.app.config['TESTING'] = True
        
        # Add test route
        @self.app.route('/callback')
        def callback():
            return 'OAuth callback'
        
        # Create mock environment detector
        self.mock_env_detector = MagicMock()
        self.uri_generator = URIGenerator(self.app, self.mock_env_detector)
    
    def tearDown(self):
        """Clean up after tests"""
        # Clean up environment variables
        env_vars_to_clean = [
            'OAUTH_PROD_DOMAIN', 'OAUTH_PROD_DOMAINS', 'OAUTH_STAGING_DOMAIN', 
            'OAUTH_FORCE_HTTPS', 'OAUTH_PROD_HTTPS_PORT', 'OAUTH_ADDITIONAL_REDIRECT_URIS'
        ]
        for var in env_vars_to_clean:
            if var in os.environ:
                del os.environ[var]
    
    def test_generate_development_uri(self):
        """Test URI generation for development environment"""
        # Mock development context
        context = EnvironmentContext(
            environment_type=EnvironmentType.DEVELOPMENT,
            host='localhost',
            port=5000,
            scheme='http',
            is_behind_proxy=False,
            proxy_headers={}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        
        with self.app.app_context():
            uri = self.uri_generator.generate_redirect_uri('callback')
            
        self.assertEqual(uri, 'http://localhost:5000/callback')
    
    def test_generate_production_uri(self):
        """Test URI generation for production environment"""
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.com'
        
        # Mock production context
        context = EnvironmentContext(
            environment_type=EnvironmentType.PRODUCTION,
            host='secure-app.com',
            port=None,
            scheme='https',
            is_behind_proxy=True,
            proxy_headers={'X-Forwarded-Proto': 'https'}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        self.mock_env_detector.is_https_available.return_value = True
        
        with self.app.app_context():
            uri = self.uri_generator.generate_redirect_uri('callback')
            
        self.assertEqual(uri, 'https://secure-app.com/callback')
    
    def test_production_uri_rejects_http(self):
        """Test that production URI generation rejects HTTP scheme"""
        # Mock production context with HTTP scheme (should be rejected)
        context = EnvironmentContext(
            environment_type=EnvironmentType.PRODUCTION,
            host='app.com',
            port=None,
            scheme='http',  # This should cause validation error
            is_behind_proxy=False,
            proxy_headers={}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        self.mock_env_detector.is_https_available.return_value = True
        
        with self.app.app_context():
            with self.assertRaises(ValidationError) as cm:
                self.uri_generator.generate_redirect_uri('callback')
            
            self.assertIn("HTTP scheme rejected", str(cm.exception))
    
    def test_production_uri_https_unavailable(self):
        """Test production URI generation when HTTPS is unavailable"""
        os.environ['OAUTH_PROD_DOMAIN'] = 'app.com'
        
        # Mock production context but HTTPS not available
        context = EnvironmentContext(
            environment_type=EnvironmentType.PRODUCTION,
            host='app.com',
            port=None,
            scheme='https',
            is_behind_proxy=False,
            proxy_headers={}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        self.mock_env_detector.is_https_available.return_value = False  # HTTPS not available
        
        with self.app.app_context():
            with self.assertRaises(EnvironmentError) as cm:
                self.uri_generator.generate_redirect_uri('callback')
            
            self.assertIn("HTTPS is not available in production", str(cm.exception))
    
    def test_production_uri_custom_https_port(self):
        """Test production URI generation with custom HTTPS port"""
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.com'
        os.environ['OAUTH_PROD_HTTPS_PORT'] = '8443'
        
        # Mock production context
        context = EnvironmentContext(
            environment_type=EnvironmentType.PRODUCTION,
            host='secure-app.com',
            port=8443,
            scheme='https',
            is_behind_proxy=True,
            proxy_headers={'X-Forwarded-Proto': 'https'}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        self.mock_env_detector.is_https_available.return_value = True
        
        with self.app.app_context():
            uri = self.uri_generator.generate_redirect_uri('callback')
            
        self.assertEqual(uri, 'https://secure-app.com:8443/callback')
    
    def test_production_uri_multiple_domains(self):
        """Test production URI generation with multiple domains"""
        os.environ['OAUTH_PROD_DOMAINS'] = 'primary.app.com,secondary.app.com,tertiary.app.com'
        
        # Mock production context
        context = EnvironmentContext(
            environment_type=EnvironmentType.PRODUCTION,
            host='primary.app.com',
            port=None,
            scheme='https',
            is_behind_proxy=True,
            proxy_headers={'X-Forwarded-Proto': 'https'}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        self.mock_env_detector.is_https_available.return_value = True
        
        with self.app.app_context():
            uri = self.uri_generator.generate_redirect_uri('callback')
            
        # Should use the first domain as primary
        self.assertEqual(uri, 'https://primary.app.com/callback')
    
    def test_production_uri_invalid_host_rejection(self):
        """Test that production URI rejects localhost/127.0.0.1 hosts"""
        # Mock production context with localhost (should be rejected)
        context = EnvironmentContext(
            environment_type=EnvironmentType.PRODUCTION,
            host='localhost',
            port=None,
            scheme='https',
            is_behind_proxy=False,
            proxy_headers={}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        self.mock_env_detector.is_https_available.return_value = True
        
        with self.app.app_context():
            with self.assertRaises(ValidationError) as cm:
                self.uri_generator.generate_redirect_uri('callback')
            
            self.assertIn("Invalid production host", str(cm.exception))
    
    def test_staging_uri_generation(self):
        """Test URI generation for staging environment"""
        os.environ['OAUTH_STAGING_DOMAIN'] = 'staging.app.com'
        
        # Mock staging context
        context = EnvironmentContext(
            environment_type=EnvironmentType.STAGING,
            host='staging.app.com',
            port=None,
            scheme='https',
            is_behind_proxy=True,
            proxy_headers={'X-Forwarded-Proto': 'https'}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        
        with self.app.app_context():
            uri = self.uri_generator.generate_redirect_uri('callback')
            
        self.assertEqual(uri, 'https://staging.app.com/callback')
    
    def test_development_with_custom_port(self):
        """Test development URI with custom port"""
        # Mock development context with custom port
        context = EnvironmentContext(
            environment_type=EnvironmentType.DEVELOPMENT,
            host='127.0.0.1',
            port=8080,
            scheme='http',
            is_behind_proxy=False,
            proxy_headers={}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        
        with self.app.app_context():
            uri = self.uri_generator.generate_redirect_uri('callback')
            
        self.assertEqual(uri, 'http://127.0.0.1:8080/callback')
    
    def test_base_url_override(self):
        """Test URI generation with base URL override"""
        # Mock context with base URL override
        context = EnvironmentContext(
            environment_type=EnvironmentType.DEVELOPMENT,
            host='localhost',
            port=5000,
            scheme='http',
            is_behind_proxy=False,
            proxy_headers={},
            base_url_override='https://custom.domain.com'
        )
        self.mock_env_detector.get_environment_context.return_value = context
        
        with self.app.app_context():
            uri = self.uri_generator.generate_redirect_uri('callback')
            
        self.assertEqual(uri, 'https://custom.domain.com/callback')
    
    def test_production_base_url_override_validation(self):
        """Test that production base URL override must use HTTPS"""
        # Mock production context with HTTP base URL override (should be rejected)
        context = EnvironmentContext(
            environment_type=EnvironmentType.PRODUCTION,
            host='app.com',
            port=None,
            scheme='https',
            is_behind_proxy=False,
            proxy_headers={},
            base_url_override='http://insecure.app.com'  # HTTP override in production
        )
        self.mock_env_detector.get_environment_context.return_value = context
        self.mock_env_detector.is_https_available.return_value = True
        
        with self.app.app_context():
            with self.assertRaises(ValidationError) as cm:
                self.uri_generator.generate_redirect_uri('callback')
            
            self.assertIn("Production base URL override must use HTTPS", str(cm.exception))
    
    def test_get_all_valid_uris_development(self):
        """Test getting all valid URIs for development environment"""
        # Mock development context
        context = EnvironmentContext(
            environment_type=EnvironmentType.DEVELOPMENT,
            host='localhost',
            port=5000,
            scheme='http',
            is_behind_proxy=False,
            proxy_headers={}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        
        with self.app.app_context():
            uris = self.uri_generator.get_all_valid_uris()
            
        # Should include primary URI and alternative hosts
        self.assertGreater(len(uris), 0)
        self.assertIn('http://localhost:5000/callback', uris)
        # Should also include 127.0.0.1 alternative
        self.assertIn('http://127.0.0.1:5000/callback', uris)
    
    def test_get_all_valid_uris_production_single_domain(self):
        """Test getting all valid URIs for production environment with single domain"""
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.com'
        
        # Mock production context
        context = EnvironmentContext(
            environment_type=EnvironmentType.PRODUCTION,
            host='secure-app.com',
            port=None,
            scheme='https',
            is_behind_proxy=True,
            proxy_headers={'X-Forwarded-Proto': 'https'}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        self.mock_env_detector.is_https_available.return_value = True
        
        with self.app.app_context():
            uris = self.uri_generator.get_all_valid_uris()
            
        # Should include only the production URI
        self.assertEqual(len(uris), 1)
        self.assertEqual(uris[0], 'https://secure-app.com/callback')
    
    def test_get_all_valid_uris_production_multiple_domains(self):
        """Test getting all valid URIs for production environment with multiple domains"""
        os.environ['OAUTH_PROD_DOMAINS'] = 'primary.app.com,secondary.app.com,tertiary.app.com'
        
        # Mock production context
        context = EnvironmentContext(
            environment_type=EnvironmentType.PRODUCTION,
            host='primary.app.com',
            port=None,
            scheme='https',
            is_behind_proxy=True,
            proxy_headers={'X-Forwarded-Proto': 'https'}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        self.mock_env_detector.is_https_available.return_value = True
        
        with self.app.app_context():
            uris = self.uri_generator.get_all_valid_uris()
            
        # Should include URIs for all configured domains
        self.assertEqual(len(uris), 3)
        self.assertIn('https://primary.app.com/callback', uris)
        self.assertIn('https://secondary.app.com/callback', uris)
        self.assertIn('https://tertiary.app.com/callback', uris)
    
    def test_get_all_valid_uris_with_custom_uris(self):
        """Test getting all valid URIs with additional custom URIs"""
        os.environ['OAUTH_ADDITIONAL_REDIRECT_URIS'] = 'https://custom1.com/callback,https://custom2.com/auth'
        
        # Mock development context
        context = EnvironmentContext(
            environment_type=EnvironmentType.DEVELOPMENT,
            host='localhost',
            port=5000,
            scheme='http',
            is_behind_proxy=False,
            proxy_headers={}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        
        with self.app.app_context():
            uris = self.uri_generator.get_all_valid_uris()
            
        # Should include custom URIs in addition to generated ones
        self.assertIn('https://custom1.com/callback', uris)
        self.assertIn('https://custom2.com/auth', uris)
    
    def test_get_all_valid_uris_production_filters_http_custom_uris(self):
        """Test that production environment filters out HTTP custom URIs"""
        os.environ['OAUTH_PROD_DOMAIN'] = 'secure-app.com'
        os.environ['OAUTH_ADDITIONAL_REDIRECT_URIS'] = 'https://secure-custom.com/callback,http://insecure-custom.com/callback'
        
        # Mock production context
        context = EnvironmentContext(
            environment_type=EnvironmentType.PRODUCTION,
            host='secure-app.com',
            port=None,
            scheme='https',
            is_behind_proxy=True,
            proxy_headers={'X-Forwarded-Proto': 'https'}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        self.mock_env_detector.is_https_available.return_value = True
        
        with self.app.app_context():
            uris = self.uri_generator.get_all_valid_uris()
            
        # Should include HTTPS custom URI but not HTTP custom URI
        self.assertIn('https://secure-custom.com/callback', uris)
        self.assertNotIn('http://insecure-custom.com/callback', uris)
    
    def test_endpoint_path_resolution(self):
        """Test endpoint path resolution for different endpoint formats"""
        # Mock development context
        context = EnvironmentContext(
            environment_type=EnvironmentType.DEVELOPMENT,
            host='localhost',
            port=5000,
            scheme='http',
            is_behind_proxy=False,
            proxy_headers={}
        )
        self.mock_env_detector.get_environment_context.return_value = context
        
        with self.app.app_context():
            # Test standard callback endpoint
            uri1 = self.uri_generator.generate_redirect_uri('callback')
            self.assertEqual(uri1, 'http://localhost:5000/callback')
            
            # Test auth.callback endpoint (should work the same)
            uri2 = self.uri_generator.generate_redirect_uri('auth.callback')
            self.assertEqual(uri2, 'http://localhost:5000/callback')


if __name__ == '__main__':
    unittest.main()