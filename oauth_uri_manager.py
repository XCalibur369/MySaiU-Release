"""
OAuth URI Management Infrastructure

This module provides dynamic OAuth redirect URI generation that adapts to different
environments (development, production, staging) without requiring hardcoded URIs.
Addresses OAuth redirect_uri_mismatch errors by providing environment-aware URI
generation that works consistently across deployment contexts.

Requirements addressed: 1.1, 2.1, 6.1
"""

import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple, Union
from urllib.parse import urlparse, urlunparse
from flask import Flask, request, url_for


# Configure logging for OAuth URI management
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Create console handler if not already configured
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(name)s: %(message)s'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)


class EnvironmentType(Enum):
    """Environment types for OAuth URI generation"""
    DEVELOPMENT = "development"
    PRODUCTION = "production"
    STAGING = "staging"
    TESTING = "testing"


class ValidationErrorType(Enum):
    """Types of validation errors that can occur"""
    INVALID_URI_FORMAT = "invalid_uri_format"
    MISSING_CONFIGURATION = "missing_configuration"
    OAUTH_CLIENT_MISMATCH = "oauth_client_mismatch"
    HTTPS_REQUIRED = "https_required"
    ENVIRONMENT_MISMATCH = "environment_mismatch"
    PORT_DETECTION_FAILED = "port_detection_failed"


@dataclass
class EnvironmentContext:
    """Data structure representing the current environment context"""
    environment_type: EnvironmentType
    host: str
    port: Optional[int]
    scheme: str
    is_behind_proxy: bool
    proxy_headers: Dict[str, str]
    base_url_override: Optional[str] = None
    
    def to_base_url(self) -> str:
        """Convert context to base URL"""
        if self.base_url_override:
            return self.base_url_override
        
        # Build URL from components
        if self.port and not self._is_default_port():
            return f"{self.scheme}://{self.host}:{self.port}"
        else:
            return f"{self.scheme}://{self.host}"
    
    def is_development(self) -> bool:
        """Check if this is a development environment"""
        return self.environment_type == EnvironmentType.DEVELOPMENT
    
    def requires_https(self) -> bool:
        """Check if HTTPS is required for this environment"""
        return self.environment_type == EnvironmentType.PRODUCTION
    
    def _is_default_port(self) -> bool:
        """Check if port is default for the scheme"""
        if self.scheme == "https" and self.port == 443:
            return True
        if self.scheme == "http" and self.port == 80:
            return True
        return False


@dataclass
class ValidationIssue:
    """Structure for validation errors"""
    error_type: ValidationErrorType
    message: str
    suggested_fix: Optional[str] = None
    config_key: Optional[str] = None


@dataclass
class ValidationResult:
    """Structure for validation results and error reporting"""
    is_valid: bool
    errors: List[ValidationIssue]
    warnings: List[str]
    suggested_fixes: List[str]
    
    def has_errors(self) -> bool:
        """Check if validation found any errors"""
        return len(self.errors) > 0
    
    def get_error_summary(self) -> str:
        """Get human-readable error summary"""
        if not self.has_errors():
            return "No errors found"
        
        summary_lines = ["OAuth URI Configuration Errors:"]
        for i, error in enumerate(self.errors, 1):
            summary_lines.append(f"  {i}. {error.message}")
            if error.suggested_fix:
                summary_lines.append(f"     Fix: {error.suggested_fix}")
        
        if self.warnings:
            summary_lines.append("\nWarnings:")
            for warning in self.warnings:
                summary_lines.append(f"  - {warning}")
        
        return "\n".join(summary_lines)


class OAuthURIError(Exception):
    """Base exception for OAuth URI related errors"""
    def __init__(self, message: str, error_code: str, suggested_fix: Optional[str] = None):
        self.message = message
        self.error_code = error_code
        self.suggested_fix = suggested_fix
        super().__init__(message)


class ConfigurationError(OAuthURIError):
    """Configuration-related errors"""
    pass


class ValidationError(OAuthURIError):
    """URI validation errors"""
    pass


class EnvironmentError(OAuthURIError):
    """Environment detection errors"""
    pass


class OAuthConfig:
    """Configuration schema for OAuth URI management"""
    
    # Base configuration
    OAUTH_REDIRECT_ENDPOINT: str = 'auth.callback'
    OAUTH_VALIDATE_ON_STARTUP: bool = True
    
    # Development settings
    OAUTH_DEV_ALLOWED_HOSTS: List[str] = ['localhost', '127.0.0.1']
    OAUTH_DEV_DEFAULT_PORT: int = 5000
    
    # Production settings  
    OAUTH_PROD_FORCE_HTTPS: bool = True
    OAUTH_PROD_DOMAIN: Optional[str] = None
    
    # Validation settings
    OAUTH_STRICT_VALIDATION: bool = False
    OAUTH_LOG_URI_GENERATION: bool = True
    
    @classmethod
    def from_environment(cls) -> 'OAuthConfig':
        """Create configuration from environment variables"""
        config = cls()
        
        # Override with environment variables if present
        config.OAUTH_REDIRECT_ENDPOINT = os.getenv(
            'OAUTH_REDIRECT_ENDPOINT', 
            config.OAUTH_REDIRECT_ENDPOINT
        )
        
        config.OAUTH_VALIDATE_ON_STARTUP = os.getenv(
            'OAUTH_VALIDATE_ON_STARTUP', 
            str(config.OAUTH_VALIDATE_ON_STARTUP)
        ).lower() == 'true'
        
        # Development settings
        dev_hosts = os.getenv('OAUTH_DEV_ALLOWED_HOSTS')
        if dev_hosts:
            config.OAUTH_DEV_ALLOWED_HOSTS = [h.strip() for h in dev_hosts.split(',')]
        
        dev_port = os.getenv('OAUTH_DEV_DEFAULT_PORT')
        if dev_port:
            config.OAUTH_DEV_DEFAULT_PORT = int(dev_port)
        
        # Production settings
        config.OAUTH_PROD_FORCE_HTTPS = os.getenv(
            'OAUTH_PROD_FORCE_HTTPS', 
            str(config.OAUTH_PROD_FORCE_HTTPS)
        ).lower() == 'true'
        
        config.OAUTH_PROD_DOMAIN = os.getenv('OAUTH_PROD_DOMAIN')
        
        # Validation settings
        config.OAUTH_STRICT_VALIDATION = os.getenv(
            'OAUTH_STRICT_VALIDATION', 
            str(config.OAUTH_STRICT_VALIDATION)
        ).lower() == 'true'
        
        config.OAUTH_LOG_URI_GENERATION = os.getenv(
            'OAUTH_LOG_URI_GENERATION', 
            str(config.OAUTH_LOG_URI_GENERATION)
        ).lower() == 'true'
        
        return config


class EnvironmentDetectorInterface(ABC):
    """Interface for environment detection"""
    
    @abstractmethod
    def get_environment_type(self) -> EnvironmentType:
        """Detect if running in development, production, or staging"""
        pass
    
    @abstractmethod
    def is_behind_proxy(self) -> bool:
        """Check if application is behind a reverse proxy"""
        pass
    
    @abstractmethod
    def get_current_host(self) -> str:
        """Get the current host (considering proxy headers)"""
        pass
    
    @abstractmethod
    def get_current_port(self) -> Optional[int]:
        """Get the current port (considering proxy setup)"""
        pass
    
    @abstractmethod
    def should_use_https(self) -> bool:
        """Determine if HTTPS should be used based on environment"""
        pass
    
    @abstractmethod
    def is_https_available(self) -> bool:
        """Check if HTTPS is available in the current environment"""
        pass
    
    @abstractmethod
    def validate_https_requirements(self) -> ValidationResult:
        """Validate HTTPS requirements for the current environment"""
        pass


class URIGeneratorInterface(ABC):
    """Interface for URI generation"""
    
    @abstractmethod
    def generate_redirect_uri(self, endpoint: str) -> str:
        """Generate redirect URI for the specified endpoint"""
        pass
    
    @abstractmethod
    def get_all_valid_uris(self) -> List[str]:
        """Get all valid redirect URIs for current environment"""
        pass


class URIGenerator(URIGeneratorInterface):
    """
    Generates appropriate redirect URIs based on environment context
    
    This class implements dynamic URI building for different environments,
    scheme determination logic (HTTP/HTTPS), and host/port resolution
    as specified in the design document.
    
    Requirements addressed: 1.1, 1.2, 1.3, 3.1, 3.2, 3.3
    """
    
    def __init__(self, app: Flask, env_detector: EnvironmentDetectorInterface, config_manager: Optional['Configuration_Manager'] = None):
        """
        Initialize URI Generator
        
        Args:
            app: Flask application instance
            env_detector: Environment detector for context information
            config_manager: Optional Configuration_Manager for enhanced configuration support
        """
        self.app = app
        self.env_detector = env_detector
        self.config_manager = config_manager
        self.config = OAuthConfig.from_environment()
        
    def generate_redirect_uri(self, endpoint: str) -> str:
        """
        Generate redirect URI for the specified endpoint
        
        Creates appropriate redirect URIs based on environment context,
        handling development, production, and staging environments with
        proper scheme determination and host/port resolution.
        
        Args:
            endpoint: Flask endpoint name for the redirect URI
            
        Returns:
            Generated redirect URI string
            
        Raises:
            ConfigurationError: If URI generation fails due to configuration issues
            EnvironmentError: If environment detection fails
            ValidationError: If generated URI doesn't meet requirements
        """
        try:
            # Get environment context
            context = self.env_detector.get_environment_context()
            
            # Generate URI based on environment type
            if context.environment_type == EnvironmentType.DEVELOPMENT:
                return self._build_development_uri(endpoint, context)
            elif context.environment_type == EnvironmentType.PRODUCTION:
                return self._build_production_uri(endpoint, context)
            elif context.environment_type == EnvironmentType.STAGING:
                return self._build_staging_uri(endpoint, context)
            else:
                # Default to development behavior for unknown environments
                logger.warning(f"Unknown environment type: {context.environment_type}, defaulting to development")
                return self._build_development_uri(endpoint, context)
                
        except (ValidationError, EnvironmentError):
            # Re-raise validation and environment errors as-is
            raise
        except Exception as e:
            logger.error(f"Failed to generate redirect URI for endpoint '{endpoint}': {str(e)}")
            raise ConfigurationError(
                f"URI generation failed for endpoint '{endpoint}'",
                "URI_GENERATION_FAILED",
                "Check environment configuration and Flask endpoint registration"
            )
    
    def _build_development_uri(self, endpoint: str, context: EnvironmentContext) -> str:
        """
        Build URI for development environment
        
        Development URIs support localhost and 127.0.0.1 with any port,
        and typically use HTTP unless HTTPS is explicitly configured.
        
        Args:
            endpoint: Flask endpoint name
            context: Environment context information
            
        Returns:
            Development redirect URI
        """
        # Use context base URL if available
        if context.base_url_override:
            base_url = context.base_url_override
        else:
            # Build development URI with detected/configured host and port
            scheme = self._determine_scheme(context)
            host, port = self._get_host_and_port(context)
            
            if port and not self._is_default_port(scheme, port):
                base_url = f"{scheme}://{host}:{port}"
            else:
                base_url = f"{scheme}://{host}"
        
        # Get endpoint path
        endpoint_path = self._get_endpoint_path(endpoint)
        
        # Combine base URL with endpoint path
        redirect_uri = f"{base_url}{endpoint_path}"
        
        if self.config.OAUTH_LOG_URI_GENERATION:
            logger.info(f"Generated development URI: {redirect_uri}")
        
        return redirect_uri
    
    def _build_production_uri(self, endpoint: str, context: EnvironmentContext) -> str:
        """
        Build URI for production environment
        
        Production URIs enforce HTTPS, use configured production domains,
        and handle custom HTTPS ports when required. Enhanced with comprehensive
        HTTPS enforcement and multiple domain support.
        
        Args:
            endpoint: Flask endpoint name
            context: Environment context information
            
        Returns:
            Production redirect URI
            
        Raises:
            ValidationError: If HTTPS requirements are not met
            EnvironmentError: If HTTPS is not available in production
        """
        # Requirement 5.1: Production always requires HTTPS
        if not context.requires_https():
            raise ValidationError(
                "Production environment requires HTTPS for OAuth redirect URIs",
                "PRODUCTION_HTTPS_REQUIRED",
                "Configure HTTPS properly for production deployment"
            )
        
        # Requirement 5.2: Reject HTTP schemes in production environments
        if context.scheme == 'http':
            raise ValidationError(
                "Production OAuth redirect URI must use HTTPS - HTTP scheme rejected",
                "PRODUCTION_HTTP_REJECTED",
                "Configure HTTPS properly for production deployment or check proxy headers"
            )
        
        # Requirement 5.5: Check if HTTPS is available in production
        if not self.env_detector.is_https_available():
            error_msg = "HTTPS is not available in production environment"
            logger.error(error_msg)
            raise EnvironmentError(
                error_msg,
                "PRODUCTION_HTTPS_UNAVAILABLE",
                "Configure SSL/TLS certificates and HTTPS support for production"
            )
        
        # Use context base URL if available
        if context.base_url_override:
            base_url = context.base_url_override
            # Validate that override URL uses HTTPS in production
            if not base_url.startswith('https://'):
                raise ValidationError(
                    f"Production base URL override must use HTTPS: {base_url}",
                    "PRODUCTION_HTTPS_REQUIRED",
                    "Update OAUTH_REDIRECT_BASE_URL to use HTTPS scheme"
                )
        else:
            # Build production URI with HTTPS enforcement
            scheme = 'https'  # Always HTTPS in production
            host, port = self._get_production_host_and_port(context)
            
            # Requirement 5.4: Handle custom HTTPS ports when required
            if port and port != 443:
                base_url = f"{scheme}://{host}:{port}"
            else:
                base_url = f"{scheme}://{host}"
        
        # Get endpoint path
        endpoint_path = self._get_endpoint_path(endpoint)
        
        # Combine base URL with endpoint path
        redirect_uri = f"{base_url}{endpoint_path}"
        
        # Final validation: ensure production URI uses HTTPS
        if not redirect_uri.startswith('https://'):
            raise ValidationError(
                f"Production OAuth redirect URI must use HTTPS: {redirect_uri}",
                "PRODUCTION_HTTPS_REQUIRED",
                "Fix HTTPS configuration for production environment"
            )
        
        # Additional validation for production URI format
        self._validate_production_uri_format(redirect_uri)
        
        if self.config.OAUTH_LOG_URI_GENERATION:
            logger.info(f"Generated production URI: {redirect_uri}")
        
        return redirect_uri
    
    def _build_staging_uri(self, endpoint: str, context: EnvironmentContext) -> str:
        """
        Build URI for staging environment
        
        Staging URIs prefer HTTPS but can fall back to HTTP if needed,
        and support custom staging domains.
        
        Args:
            endpoint: Flask endpoint name
            context: Environment context information
            
        Returns:
            Staging redirect URI
        """
        # Use context base URL if available
        if context.base_url_override:
            base_url = context.base_url_override
        else:
            # Build staging URI with preferred HTTPS
            scheme = self._determine_scheme(context)
            host, port = self._get_host_and_port(context)
            
            # Check for staging domain configuration
            staging_domain = os.getenv('OAUTH_STAGING_DOMAIN')
            if staging_domain:
                host = staging_domain
            
            if port and not self._is_default_port(scheme, port):
                base_url = f"{scheme}://{host}:{port}"
            else:
                base_url = f"{scheme}://{host}"
        
        # Get endpoint path
        endpoint_path = self._get_endpoint_path(endpoint)
        
        # Combine base URL with endpoint path
        redirect_uri = f"{base_url}{endpoint_path}"
        
        if self.config.OAUTH_LOG_URI_GENERATION:
            logger.info(f"Generated staging URI: {redirect_uri}")
        
        return redirect_uri
    
    def _determine_scheme(self, context: EnvironmentContext) -> str:
        """
        Determine appropriate URL scheme (http/https)
        
        Uses environment context and configuration to determine whether
        HTTP or HTTPS should be used for the redirect URI.
        
        Args:
            context: Environment context information
            
        Returns:
            URL scheme ('http' or 'https')
        """
        # Production always uses HTTPS
        if context.environment_type == EnvironmentType.PRODUCTION:
            return 'https'
        
        # Check for forced HTTPS
        if os.getenv('OAUTH_FORCE_HTTPS', '').lower() == 'true':
            return 'https'
        
        # Use context scheme if available
        if context.scheme:
            return context.scheme
        
        # Check if HTTPS should be used based on environment detector
        if self.env_detector.should_use_https():
            return 'https'
        
        # Default to HTTP for development/staging
        return 'http'
    
    def _get_host_and_port(self, context: EnvironmentContext) -> Tuple[str, Optional[int]]:
        """
        Get host and port for current environment
        
        Determines the appropriate host and port based on environment context,
        configuration, and deployment scenario. Enhanced to use Configuration_Manager
        when available.
        
        Args:
            context: Environment context information
            
        Returns:
            Tuple of (host, port) where port may be None for default ports
        """
        host = context.host
        port = context.port
        
        # Environment-specific host handling
        if context.environment_type == EnvironmentType.DEVELOPMENT:
            # Use Configuration_Manager for development settings if available
            if self.config_manager:
                merged_config = self.config_manager.get_merged_configuration(context.environment_type)
                
                # Get allowed hosts from Configuration_Manager
                allowed_hosts = merged_config.get('OAUTH_DEV_ALLOWED_HOSTS', self.config.OAUTH_DEV_ALLOWED_HOSTS)
                
                # Ensure development host is in allowed list
                if host not in allowed_hosts:
                    # Check if it's a custom development domain
                    custom_dev_hosts = merged_config.get('OAUTH_DEV_CUSTOM_HOSTS', [])
                    
                    if host not in custom_dev_hosts:
                        logger.warning(f"Development host '{host}' not in allowed hosts, using localhost")
                        host = 'localhost'
                
                # Always use Configuration_Manager port for development if configured
                config_port = merged_config.get('OAUTH_DEV_DEFAULT_PORT')
                if config_port:
                    # Configuration_Manager has a port configured, use it
                    port = config_port
                elif port is None:
                    # No port detected, use Configuration_Manager default
                    port = merged_config.get('OAUTH_DEV_DEFAULT_PORT', self.config.OAUTH_DEV_DEFAULT_PORT)
            else:
                # Fallback to original logic without Configuration_Manager
                # Ensure development host is in allowed list
                if host not in self.config.OAUTH_DEV_ALLOWED_HOSTS:
                    # Check if it's a custom development domain
                    custom_dev_hosts = os.getenv('OAUTH_DEV_CUSTOM_HOSTS', '').split(',')
                    custom_dev_hosts = [h.strip() for h in custom_dev_hosts if h.strip()]
                    
                    if host not in custom_dev_hosts:
                        logger.warning(f"Development host '{host}' not in allowed hosts, using localhost")
                        host = 'localhost'
                
                # Use configured development port if not detected
                if port is None:
                    port = self.config.OAUTH_DEV_DEFAULT_PORT
        
        elif context.environment_type == EnvironmentType.PRODUCTION:
            # Use Configuration_Manager for production settings if available
            if self.config_manager:
                merged_config = self.config_manager.get_merged_configuration(context.environment_type)
                
                # Use configured production domain if available
                prod_domain = merged_config.get('OAUTH_PROD_DOMAIN')
                if prod_domain:
                    host = prod_domain
            else:
                # Fallback to original logic
                # Use configured production domain if available
                prod_domain = self.config.OAUTH_PROD_DOMAIN or os.getenv('OAUTH_PROD_DOMAIN')
                if prod_domain:
                    host = prod_domain
            
            # Production typically uses standard ports (80/443)
            # Keep detected port only if it's non-standard
            if port in [80, 443]:
                port = None
        
        return host, port
    
    def _get_production_host_and_port(self, context: EnvironmentContext) -> Tuple[str, Optional[int]]:
        """
        Get host and port specifically for production environment with enhanced support
        for multiple domains and custom HTTPS ports.
        
        Requirement 3.4: Support multiple production domains when configured
        Requirement 5.4: Support custom HTTPS ports when required
        
        Args:
            context: Environment context information
            
        Returns:
            Tuple of (host, port) where port may be None for default HTTPS port
        """
        host = context.host
        port = context.port
        
        # If context already has a specific host (e.g., from alternative domain generation),
        # use it instead of looking up configured domains
        if host and host not in ['localhost', '127.0.0.1']:
            # Use the host from context (for alternative domain generation)
            pass
        else:
            # Check for multiple production domains configuration
            prod_domains = self._get_production_domains()
            
            if prod_domains:
                # Use the first configured production domain as primary
                host = prod_domains[0]
                logger.info(f"Using primary production domain: {host}")
                
                # Log other available domains for reference
                if len(prod_domains) > 1:
                    other_domains = ', '.join(prod_domains[1:])
                    logger.info(f"Additional production domains available: {other_domains}")
            else:
                # Fall back to single domain configuration
                prod_domain = self.config.OAUTH_PROD_DOMAIN or os.getenv('OAUTH_PROD_DOMAIN')
                if prod_domain:
                    host = prod_domain
        
        # Handle custom HTTPS ports (Requirement 5.4)
        custom_https_port = os.getenv('OAUTH_PROD_HTTPS_PORT')
        if custom_https_port:
            try:
                port = int(custom_https_port)
                logger.info(f"Using custom HTTPS port for production: {port}")
            except ValueError:
                logger.warning(f"Invalid OAUTH_PROD_HTTPS_PORT value: {custom_https_port}, ignoring")
        
        # Omit default HTTPS port (443) from URI
        if port == 443:
            port = None
        
        # Validate that we have a proper production host
        if not host or host in ['localhost', '127.0.0.1']:
            logger.warning(f"Production host '{host}' appears to be a development host")
            raise ValidationError(
                f"Invalid production host: {host}. Configure OAUTH_PROD_DOMAIN or OAUTH_PROD_DOMAINS",
                "INVALID_PRODUCTION_HOST",
                "Set OAUTH_PROD_DOMAIN or OAUTH_PROD_DOMAINS environment variable with your production domain"
            )
        
        return host, port
    
    def _get_production_domains(self) -> List[str]:
        """
        Get list of configured production domains
        
        Supports multiple production domains through OAUTH_PROD_DOMAINS environment variable
        (comma-separated list) or single domain through OAUTH_PROD_DOMAIN.
        
        Returns:
            List of production domains, empty if none configured
        """
        # Check for multiple domains first
        domains_env = os.getenv('OAUTH_PROD_DOMAINS', '').strip()
        if domains_env:
            domains = [d.strip() for d in domains_env.split(',') if d.strip()]
            if domains:
                return domains
        
        # Fall back to single domain
        single_domain = self.config.OAUTH_PROD_DOMAIN or os.getenv('OAUTH_PROD_DOMAIN')
        if single_domain:
            return [single_domain.strip()]
        
        return []
    
    def _validate_production_uri_format(self, uri: str) -> None:
        """
        Validate production URI format for OAuth compliance
        
        Performs additional validation specific to production URIs to ensure
        they meet OAuth standards and security requirements.
        
        Args:
            uri: The production URI to validate
            
        Raises:
            ValidationError: If URI format is invalid for production use
        """
        try:
            parsed = urlparse(uri)
            
            # Must use HTTPS scheme
            if parsed.scheme != 'https':
                raise ValidationError(
                    f"Production URI must use HTTPS scheme: {uri}",
                    "INVALID_PRODUCTION_SCHEME",
                    "Ensure production URI uses HTTPS"
                )
            
            # Must have valid hostname
            if not parsed.hostname:
                raise ValidationError(
                    f"Production URI must have valid hostname: {uri}",
                    "INVALID_PRODUCTION_HOSTNAME",
                    "Ensure production URI has a valid domain name"
                )
            
            # Hostname should not be localhost or 127.0.0.1 in production
            if parsed.hostname in ['localhost', '127.0.0.1']:
                raise ValidationError(
                    f"Production URI should not use localhost/127.0.0.1: {uri}",
                    "LOCALHOST_IN_PRODUCTION",
                    "Configure proper production domain instead of localhost"
                )
            
            # Must have valid path
            if not parsed.path:
                raise ValidationError(
                    f"Production URI must have valid path: {uri}",
                    "INVALID_PRODUCTION_PATH",
                    "Ensure production URI includes the OAuth callback path"
                )
            
            # Port validation for HTTPS
            if parsed.port:
                if parsed.port < 1 or parsed.port > 65535:
                    raise ValidationError(
                        f"Production URI has invalid port: {parsed.port}",
                        "INVALID_PRODUCTION_PORT",
                        "Use a valid port number (1-65535) or omit for default HTTPS port"
                    )
                
                # Warn about non-standard HTTPS ports
                if parsed.port not in [443, 8443]:
                    logger.warning(f"Production URI uses non-standard HTTPS port: {parsed.port}")
            
        except ValidationError:
            # Re-raise validation errors
            raise
        except Exception as e:
            raise ValidationError(
                f"Failed to validate production URI format: {uri}",
                "URI_VALIDATION_FAILED",
                f"Check URI format: {str(e)}"
            )
    
    def _get_endpoint_path(self, endpoint: str) -> str:
        """
        Get the URL path for the specified Flask endpoint
        
        Attempts to use Flask's url_for to get the correct path,
        with fallback to manual path construction.
        
        Args:
            endpoint: Flask endpoint name
            
        Returns:
            URL path for the endpoint
        """
        try:
            # Try to use Flask's url_for if we have a request context
            return url_for(endpoint)
        except RuntimeError:
            # Fall back to constructing path manually
            # This handles the case where we're outside a request context
            if endpoint == 'auth.callback' or endpoint == 'callback':
                return '/callback'
            elif endpoint.startswith('auth.'):
                # Handle auth blueprint endpoints
                endpoint_name = endpoint.replace('auth.', '')
                return f'/auth/{endpoint_name}'
            else:
                # For other endpoints, try to construct a reasonable path
                return f'/{endpoint.replace(".", "/")}'
    
    def _is_default_port(self, scheme: str, port: int) -> bool:
        """
        Check if port is default for the scheme
        
        Args:
            scheme: URL scheme ('http' or 'https')
            port: Port number
            
        Returns:
            True if port is default for the scheme
        """
        if scheme == 'https' and port == 443:
            return True
        if scheme == 'http' and port == 80:
            return True
        return False
    
    def get_all_valid_uris(self) -> List[str]:
        """
        Get all valid redirect URIs for current environment
        
        Generates all possible valid redirect URIs based on current
        environment configuration and allowed hosts. Enhanced with
        multiple production domain support.
        
        Returns:
            List of valid redirect URIs
        """
        valid_uris = []
        
        try:
            context = self.env_detector.get_environment_context()
            
            # Get primary redirect URI
            primary_endpoint = self.config.OAUTH_REDIRECT_ENDPOINT
            primary_uri = self.generate_redirect_uri(primary_endpoint)
            valid_uris.append(primary_uri)
            
            # Add alternative URIs based on environment type
            if context.environment_type == EnvironmentType.DEVELOPMENT:
                # Add URIs for all allowed development hosts
                for allowed_host in self.config.OAUTH_DEV_ALLOWED_HOSTS:
                    if allowed_host != context.host:
                        # Create alternative context with different host
                        alt_context = EnvironmentContext(
                            environment_type=context.environment_type,
                            host=allowed_host,
                            port=context.port,
                            scheme=context.scheme,
                            is_behind_proxy=context.is_behind_proxy,
                            proxy_headers=context.proxy_headers,
                            base_url_override=None  # Don't use override for alternatives
                        )
                        
                        try:
                            alt_uri = self._build_development_uri(primary_endpoint, alt_context)
                            if alt_uri not in valid_uris:
                                valid_uris.append(alt_uri)
                        except Exception as e:
                            logger.warning(f"Failed to generate alternative URI for host {allowed_host}: {e}")
            
            elif context.environment_type == EnvironmentType.PRODUCTION:
                # Add URIs for all configured production domains (Requirement 3.4)
                prod_domains = self._get_production_domains()
                
                for domain in prod_domains[1:]:  # Skip first domain (already used in primary URI)
                    # Create alternative context with different production domain
                    alt_context = EnvironmentContext(
                        environment_type=context.environment_type,
                        host=domain,
                        port=context.port,
                        scheme='https',  # Always HTTPS in production
                        is_behind_proxy=context.is_behind_proxy,
                        proxy_headers=context.proxy_headers,
                        base_url_override=None
                    )
                    
                    try:
                        alt_uri = self._build_production_uri(primary_endpoint, alt_context)
                        if alt_uri not in valid_uris:
                            valid_uris.append(alt_uri)
                    except Exception as e:
                        logger.warning(f"Failed to generate alternative production URI for domain {domain}: {e}")
            
            # Add custom URIs from environment configuration
            custom_uris = os.getenv('OAUTH_ADDITIONAL_REDIRECT_URIS', '').split(',')
            for custom_uri in custom_uris:
                custom_uri = custom_uri.strip()
                if custom_uri and custom_uri not in valid_uris:
                    # Validate custom URI format
                    try:
                        parsed = urlparse(custom_uri)
                        if parsed.scheme and parsed.netloc:
                            # Additional validation for production environment
                            if context.environment_type == EnvironmentType.PRODUCTION:
                                if parsed.scheme != 'https':
                                    logger.warning(f"Custom production URI should use HTTPS: {custom_uri}")
                                    continue
                            
                            valid_uris.append(custom_uri)
                        else:
                            logger.warning(f"Invalid custom redirect URI format: {custom_uri}")
                    except Exception as e:
                        logger.warning(f"Failed to parse custom redirect URI {custom_uri}: {e}")
            
        except Exception as e:
            logger.error(f"Failed to generate valid URIs: {str(e)}")
            # Return empty list if generation fails
            return []
        
        if self.config.OAUTH_LOG_URI_GENERATION:
            logger.info(f"Generated {len(valid_uris)} valid redirect URIs")
        
        return valid_uris


class ConfigurationManagerInterface(ABC):
    """Interface for configuration management"""
    
    @abstractmethod
    def read_environment_variables(self) -> Dict[str, str]:
        """Read OAuth-related environment variables"""
        pass
    
    @abstractmethod
    def get_default_configuration(self, env_type: EnvironmentType) -> Dict[str, any]:
        """Get default configuration for environment type"""
        pass
    
    @abstractmethod
    def get_multiple_uri_configurations(self, env_type: EnvironmentType) -> List[str]:
        """Get multiple URI configurations for environment"""
        pass
    
    @abstractmethod
    def parse_configuration_value(self, key: str, value: str, expected_type: type) -> any:
        """Parse configuration value to expected type"""
        pass


class ConfigurationValidatorInterface(ABC):
    """Interface for configuration validation"""
    
    @abstractmethod
    def validate_uri_format(self, uri: str) -> bool:
        """Validate URI format compliance with OAuth standards"""
        pass
    
    @abstractmethod
    def validate_environment_config(self) -> ValidationResult:
        """Validate environment-specific configuration"""
        pass


class Configuration_Manager(ConfigurationManagerInterface):
    """
    Configuration management system for OAuth URI settings
    
    This class implements environment variable reading and parsing, default configuration
    handling, and support for multiple URI configurations per environment as specified
    in the design document.
    
    Requirements addressed: 2.1, 2.2, 2.3, 2.4
    """
    
    def __init__(self, app: Optional[Flask] = None):
        """
        Initialize Configuration Manager
        
        Args:
            app: Optional Flask application instance for configuration context
        """
        self.app = app
        self._cached_config = {}
        self._env_vars_cache = None
        
        # Configuration keys that the manager handles
        self.OAUTH_CONFIG_KEYS = {
            # Base configuration
            'OAUTH_REDIRECT_ENDPOINT': str,
            'OAUTH_VALIDATE_ON_STARTUP': bool,
            'OAUTH_LOG_URI_GENERATION': bool,
            'OAUTH_STRICT_VALIDATION': bool,
            
            # Development settings
            'OAUTH_DEV_ALLOWED_HOSTS': list,
            'OAUTH_DEV_DEFAULT_PORT': int,
            'OAUTH_DEV_CUSTOM_HOSTS': list,
            
            # Production settings
            'OAUTH_PROD_FORCE_HTTPS': bool,
            'OAUTH_PROD_DOMAIN': str,
            'OAUTH_PROD_DOMAINS': list,
            'OAUTH_PROD_HTTPS_PORT': int,
            
            # Staging settings
            'OAUTH_STAGING_DOMAIN': str,
            'OAUTH_STAGING_FORCE_HTTPS': bool,
            
            # URI configuration
            'OAUTH_REDIRECT_BASE_URL': str,
            'OAUTH_ADDITIONAL_REDIRECT_URIS': list,
            'OAUTH_FORCE_HTTPS': bool,
            'OAUTH_DEFAULT_PORT': int,
            
            # Multiple environment support
            'OAUTH_ALLOWED_HOSTS': list,
            'OAUTH_CUSTOM_DOMAINS': list,
        }
        
        # Default configurations per environment
        self._default_configs = {
            EnvironmentType.DEVELOPMENT: {
                'OAUTH_REDIRECT_ENDPOINT': 'auth.callback',
                'OAUTH_VALIDATE_ON_STARTUP': True,
                'OAUTH_LOG_URI_GENERATION': True,
                'OAUTH_STRICT_VALIDATION': False,
                'OAUTH_DEV_ALLOWED_HOSTS': ['localhost', '127.0.0.1'],
                'OAUTH_DEV_DEFAULT_PORT': 5000,
                'OAUTH_FORCE_HTTPS': False,
                'OAUTH_ADDITIONAL_REDIRECT_URIS': [],
            },
            EnvironmentType.PRODUCTION: {
                'OAUTH_REDIRECT_ENDPOINT': 'auth.callback',
                'OAUTH_VALIDATE_ON_STARTUP': True,
                'OAUTH_LOG_URI_GENERATION': False,
                'OAUTH_STRICT_VALIDATION': True,
                'OAUTH_PROD_FORCE_HTTPS': True,
                'OAUTH_FORCE_HTTPS': True,
                'OAUTH_ADDITIONAL_REDIRECT_URIS': [],
            },
            EnvironmentType.STAGING: {
                'OAUTH_REDIRECT_ENDPOINT': 'auth.callback',
                'OAUTH_VALIDATE_ON_STARTUP': True,
                'OAUTH_LOG_URI_GENERATION': True,
                'OAUTH_STRICT_VALIDATION': True,
                'OAUTH_STAGING_FORCE_HTTPS': True,
                'OAUTH_FORCE_HTTPS': True,
                'OAUTH_ADDITIONAL_REDIRECT_URIS': [],
            },
            EnvironmentType.TESTING: {
                'OAUTH_REDIRECT_ENDPOINT': 'auth.callback',
                'OAUTH_VALIDATE_ON_STARTUP': False,
                'OAUTH_LOG_URI_GENERATION': False,
                'OAUTH_STRICT_VALIDATION': False,
                'OAUTH_DEV_ALLOWED_HOSTS': ['localhost', '127.0.0.1', 'testserver'],
                'OAUTH_DEV_DEFAULT_PORT': 5000,
                'OAUTH_FORCE_HTTPS': False,
                'OAUTH_ADDITIONAL_REDIRECT_URIS': [],
            }
        }
    
    def read_environment_variables(self) -> Dict[str, str]:
        """
        Read OAuth-related environment variables
        
        Scans environment variables for OAuth configuration keys and returns
        a dictionary of found values. Implements caching for performance.
        
        Returns:
            Dictionary of environment variable keys and values
        """
        if self._env_vars_cache is not None:
            return self._env_vars_cache
        
        env_vars = {}
        
        # Read all OAuth-related environment variables
        for key in self.OAUTH_CONFIG_KEYS.keys():
            value = os.getenv(key)
            if value is not None:
                env_vars[key] = value
        
        # Also check for common variations and aliases
        aliases = {
            'PORT': 'OAUTH_DEFAULT_PORT',
            'FLASK_ENV': 'ENVIRONMENT',
            'APP_URL': 'OAUTH_REDIRECT_BASE_URL',
            'DOMAIN': 'OAUTH_PROD_DOMAIN',
            'ALLOWED_HOSTS': 'OAUTH_ALLOWED_HOSTS',
        }
        
        for alias, oauth_key in aliases.items():
            if alias not in env_vars and oauth_key not in env_vars:
                value = os.getenv(alias)
                if value is not None:
                    env_vars[oauth_key] = value
        
        # Cache the result
        self._env_vars_cache = env_vars
        
        logger.debug(f"Read {len(env_vars)} OAuth environment variables")
        return env_vars
    
    def get_default_configuration(self, env_type: EnvironmentType) -> Dict[str, any]:
        """
        Get default configuration for environment type
        
        Provides sensible defaults for each environment type when environment
        variables are not set, as required by Requirement 2.2.
        
        Args:
            env_type: Environment type to get defaults for
            
        Returns:
            Dictionary of default configuration values
        """
        if env_type not in self._default_configs:
            logger.warning(f"No default configuration for environment type: {env_type}")
            # Fall back to development defaults
            env_type = EnvironmentType.DEVELOPMENT
        
        defaults = self._default_configs[env_type].copy()
        
        # Add Flask app-specific defaults if available
        if self.app:
            # Use Flask app's debug mode to influence defaults
            if hasattr(self.app, 'config'):
                if self.app.config.get('DEBUG', False):
                    defaults['OAUTH_LOG_URI_GENERATION'] = True
                    defaults['OAUTH_STRICT_VALIDATION'] = False
                else:
                    defaults['OAUTH_LOG_URI_GENERATION'] = False
                    defaults['OAUTH_STRICT_VALIDATION'] = True
        
        logger.debug(f"Using default configuration for {env_type.value}")
        return defaults
    
    def get_multiple_uri_configurations(self, env_type: EnvironmentType) -> List[str]:
        """
        Get multiple URI configurations for environment
        
        Supports configuration of multiple allowed redirect URIs for different
        environments as required by Requirement 2.3.
        
        Args:
            env_type: Environment type to get URI configurations for
            
        Returns:
            List of configured redirect URIs for the environment
        """
        uris = []
        env_vars = self.read_environment_variables()
        
        # Get additional redirect URIs from environment
        additional_uris_str = env_vars.get('OAUTH_ADDITIONAL_REDIRECT_URIS', '')
        if additional_uris_str:
            additional_uris = self.parse_configuration_value(
                'OAUTH_ADDITIONAL_REDIRECT_URIS', 
                additional_uris_str, 
                list
            )
            uris.extend(additional_uris)
        
        # Environment-specific URI configurations
        if env_type == EnvironmentType.DEVELOPMENT:
            # Development supports localhost and 127.0.0.1 configurations (Requirement 2.4)
            dev_hosts = self.parse_configuration_value(
                'OAUTH_DEV_ALLOWED_HOSTS',
                env_vars.get('OAUTH_DEV_ALLOWED_HOSTS', 'localhost,127.0.0.1'),
                list
            )
            
            # Get development port
            dev_port = self.parse_configuration_value(
                'OAUTH_DEV_DEFAULT_PORT',
                env_vars.get('OAUTH_DEV_DEFAULT_PORT', '5000'),
                int
            )
            
            # Generate URIs for each allowed development host
            for host in dev_hosts:
                if dev_port and dev_port != 80:
                    uris.append(f"http://{host}:{dev_port}/callback")
                else:
                    uris.append(f"http://{host}/callback")
            
            # Add custom development hosts if configured
            custom_hosts_str = env_vars.get('OAUTH_DEV_CUSTOM_HOSTS', '')
            if custom_hosts_str:
                custom_hosts = self.parse_configuration_value(
                    'OAUTH_DEV_CUSTOM_HOSTS',
                    custom_hosts_str,
                    list
                )
                for host in custom_hosts:
                    if dev_port and dev_port != 80:
                        uris.append(f"http://{host}:{dev_port}/callback")
                    else:
                        uris.append(f"http://{host}/callback")
        
        elif env_type == EnvironmentType.PRODUCTION:
            # Production supports multiple domains when configured
            prod_domains_str = env_vars.get('OAUTH_PROD_DOMAINS', '')
            if prod_domains_str:
                prod_domains = self.parse_configuration_value(
                    'OAUTH_PROD_DOMAINS',
                    prod_domains_str,
                    list
                )
            else:
                # Fall back to single domain
                single_domain = env_vars.get('OAUTH_PROD_DOMAIN')
                prod_domains = [single_domain] if single_domain else []
            
            # Get custom HTTPS port if configured
            https_port_str = env_vars.get('OAUTH_PROD_HTTPS_PORT')
            https_port = None
            if https_port_str:
                https_port = self.parse_configuration_value(
                    'OAUTH_PROD_HTTPS_PORT',
                    https_port_str,
                    int
                )
            
            # Generate HTTPS URIs for each production domain
            for domain in prod_domains:
                if https_port and https_port != 443:
                    uris.append(f"https://{domain}:{https_port}/callback")
                else:
                    uris.append(f"https://{domain}/callback")
        
        elif env_type == EnvironmentType.STAGING:
            # Staging domain configuration
            staging_domain = env_vars.get('OAUTH_STAGING_DOMAIN')
            if staging_domain:
                # Check if HTTPS is forced for staging
                staging_https = self.parse_configuration_value(
                    'OAUTH_STAGING_FORCE_HTTPS',
                    env_vars.get('OAUTH_STAGING_FORCE_HTTPS', 'true'),
                    bool
                )
                scheme = 'https' if staging_https else 'http'
                uris.append(f"{scheme}://{staging_domain}/callback")
        
        # Remove duplicates while preserving order
        unique_uris = []
        for uri in uris:
            if uri not in unique_uris:
                unique_uris.append(uri)
        
        logger.debug(f"Generated {len(unique_uris)} URI configurations for {env_type.value}")
        return unique_uris
    
    def parse_configuration_value(self, key: str, value: str, expected_type: type) -> any:
        """
        Parse configuration value to expected type
        
        Handles type conversion and validation for configuration values,
        supporting common types used in OAuth configuration.
        
        Args:
            key: Configuration key name (for error reporting)
            value: String value from environment variable
            expected_type: Expected Python type
            
        Returns:
            Parsed value in expected type
            
        Raises:
            ConfigurationError: If value cannot be parsed to expected type
        """
        if value is None:
            return None
        
        try:
            if expected_type == bool:
                # Handle boolean values
                return value.lower() in ('true', '1', 'yes', 'on', 'enabled')
            
            elif expected_type == int:
                # Handle integer values
                return int(value)
            
            elif expected_type == float:
                # Handle float values
                return float(value)
            
            elif expected_type == list:
                # Handle comma-separated lists
                if not value.strip():
                    return []
                return [item.strip() for item in value.split(',') if item.strip()]
            
            elif expected_type == str:
                # Handle string values (no conversion needed)
                return value.strip()
            
            else:
                # For other types, try direct conversion
                return expected_type(value)
        
        except (ValueError, TypeError) as e:
            raise ConfigurationError(
                f"Failed to parse configuration value for '{key}': {value}",
                "CONFIGURATION_PARSE_ERROR",
                f"Ensure '{key}' is a valid {expected_type.__name__} value"
            )
    
    def get_merged_configuration(self, env_type: EnvironmentType) -> Dict[str, any]:
        """
        Get merged configuration combining defaults and environment variables
        
        Merges default configuration with environment variable overrides,
        providing a complete configuration for the specified environment.
        
        Args:
            env_type: Environment type to get configuration for
            
        Returns:
            Dictionary of merged configuration values
        """
        # Start with defaults
        config = self.get_default_configuration(env_type)
        
        # Override with environment variables
        env_vars = self.read_environment_variables()
        
        for key, value in env_vars.items():
            if key in self.OAUTH_CONFIG_KEYS:
                expected_type = self.OAUTH_CONFIG_KEYS[key]
                try:
                    parsed_value = self.parse_configuration_value(key, value, expected_type)
                    config[key] = parsed_value
                except ConfigurationError as e:
                    logger.warning(f"Failed to parse {key}: {e.message}")
                    # Keep default value
        
        # Cache the merged configuration
        cache_key = f"merged_{env_type.value}"
        self._cached_config[cache_key] = config
        
        return config
    
    def validate_configuration_completeness(self, env_type: EnvironmentType) -> ValidationResult:
        """
        Validate that configuration is complete for the environment
        
        Checks that all required configuration values are present and valid
        for the specified environment type.
        
        Args:
            env_type: Environment type to validate
            
        Returns:
            ValidationResult indicating configuration completeness
        """
        errors = []
        warnings = []
        suggested_fixes = []
        
        config = self.get_merged_configuration(env_type)
        
        # Required configuration keys per environment
        required_keys = {
            EnvironmentType.DEVELOPMENT: [
                'OAUTH_REDIRECT_ENDPOINT',
                'OAUTH_DEV_ALLOWED_HOSTS',
                'OAUTH_DEV_DEFAULT_PORT'
            ],
            EnvironmentType.PRODUCTION: [
                'OAUTH_REDIRECT_ENDPOINT',
                'OAUTH_PROD_FORCE_HTTPS'
            ],
            EnvironmentType.STAGING: [
                'OAUTH_REDIRECT_ENDPOINT'
            ],
            EnvironmentType.TESTING: [
                'OAUTH_REDIRECT_ENDPOINT'
            ]
        }
        
        # Check required keys
        for key in required_keys.get(env_type, []):
            if key not in config or config[key] is None:
                errors.append(ValidationIssue(
                    ValidationErrorType.MISSING_CONFIGURATION,
                    f"Required configuration '{key}' is missing for {env_type.value} environment",
                    f"Set environment variable '{key}' or ensure default is available",
                    key
                ))
        
        # Environment-specific validation
        if env_type == EnvironmentType.PRODUCTION:
            # Production should have domain configured
            if not config.get('OAUTH_PROD_DOMAIN') and not config.get('OAUTH_PROD_DOMAINS'):
                warnings.append(
                    "Production environment should have OAUTH_PROD_DOMAIN or OAUTH_PROD_DOMAINS configured"
                )
                suggested_fixes.append(
                    "Set OAUTH_PROD_DOMAIN or OAUTH_PROD_DOMAINS environment variable"
                )
            
            # Production should enforce HTTPS
            if not config.get('OAUTH_PROD_FORCE_HTTPS', True):
                warnings.append(
                    "Production environment should enforce HTTPS for security"
                )
                suggested_fixes.append("Set OAUTH_PROD_FORCE_HTTPS=true")
        
        elif env_type == EnvironmentType.DEVELOPMENT:
            # Development should have allowed hosts
            allowed_hosts = config.get('OAUTH_DEV_ALLOWED_HOSTS', [])
            if not allowed_hosts:
                errors.append(ValidationIssue(
                    ValidationErrorType.MISSING_CONFIGURATION,
                    "Development environment must have allowed hosts configured",
                    "Ensure OAUTH_DEV_ALLOWED_HOSTS includes localhost and/or 127.0.0.1",
                    'OAUTH_DEV_ALLOWED_HOSTS'
                ))
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            suggested_fixes=suggested_fixes
        )
    
    def get_configuration_summary(self, env_type: EnvironmentType) -> str:
        """
        Get human-readable configuration summary
        
        Provides a formatted summary of the current configuration for
        debugging and validation purposes.
        
        Args:
            env_type: Environment type to summarize
            
        Returns:
            Formatted configuration summary string
        """
        config = self.get_merged_configuration(env_type)
        env_vars = self.read_environment_variables()
        
        summary_lines = [
            f"OAuth Configuration Summary - {env_type.value.upper()} Environment",
            "=" * 60,
            "",
            "Configuration Values:",
        ]
        
        # Show key configuration values
        key_configs = [
            'OAUTH_REDIRECT_ENDPOINT',
            'OAUTH_FORCE_HTTPS',
            'OAUTH_VALIDATE_ON_STARTUP',
            'OAUTH_LOG_URI_GENERATION',
        ]
        
        if env_type == EnvironmentType.DEVELOPMENT:
            key_configs.extend([
                'OAUTH_DEV_ALLOWED_HOSTS',
                'OAUTH_DEV_DEFAULT_PORT'
            ])
        elif env_type == EnvironmentType.PRODUCTION:
            key_configs.extend([
                'OAUTH_PROD_DOMAIN',
                'OAUTH_PROD_DOMAINS',
                'OAUTH_PROD_FORCE_HTTPS'
            ])
        
        for key in key_configs:
            value = config.get(key, 'Not set')
            source = "Environment" if key in env_vars else "Default"
            summary_lines.append(f"  {key}: {value} ({source})")
        
        # Show multiple URI configurations
        uris = self.get_multiple_uri_configurations(env_type)
        if uris:
            summary_lines.extend([
                "",
                f"Multiple URI Configurations ({len(uris)}):",
            ])
            for i, uri in enumerate(uris, 1):
                summary_lines.append(f"  {i}. {uri}")
        
        # Show environment variables
        if env_vars:
            summary_lines.extend([
                "",
                f"Environment Variables ({len(env_vars)}):",
            ])
            for key, value in sorted(env_vars.items()):
                # Mask sensitive values
                display_value = value
                if 'SECRET' in key or 'PASSWORD' in key or 'TOKEN' in key:
                    display_value = '*' * len(value) if value else 'Not set'
                summary_lines.append(f"  {key}: {display_value}")
        
        return "\n".join(summary_lines)
    
    def clear_cache(self):
        """Clear cached configuration values"""
        self._cached_config.clear()
        self._env_vars_cache = None
        logger.debug("Configuration cache cleared")


class EnvironmentDetector(EnvironmentDetectorInterface):
    """
    Detects the current deployment environment and provides context-specific configuration
    
    This class implements environment type detection (development/production/staging),
    proxy detection, and host/port detection methods as required by the design.
    
    Requirements addressed: 1.1, 1.2, 4.1
    """
    
    def __init__(self, app: Flask):
        """
        Initialize Environment Detector
        
        Args:
            app: Flask application instance
        """
        self.app = app
        self._cached_context = None
        
    def get_environment_type(self) -> EnvironmentType:
        """
        Detect if running in development, production, or staging
        
        Detection logic:
        1. Check FLASK_ENV environment variable
        2. Check Flask app debug mode
        3. Check common deployment environment variables
        4. Fall back to development if uncertain
        
        Returns:
            EnvironmentType enum value
        """
        # Check explicit environment variable
        flask_env = os.getenv('FLASK_ENV', '').lower()
        if flask_env == 'production':
            return EnvironmentType.PRODUCTION
        elif flask_env == 'staging':
            return EnvironmentType.STAGING
        elif flask_env == 'development':
            return EnvironmentType.DEVELOPMENT
        elif flask_env == 'testing':
            return EnvironmentType.TESTING
        
        # Check other common environment indicators
        env_var = os.getenv('ENVIRONMENT', '').lower()
        if env_var in ['prod', 'production']:
            return EnvironmentType.PRODUCTION
        elif env_var in ['stage', 'staging']:
            return EnvironmentType.STAGING
        elif env_var in ['test', 'testing']:
            return EnvironmentType.TESTING
        
        # Check deployment platform indicators
        if os.getenv('GAE_ENV'):  # Google App Engine
            return EnvironmentType.PRODUCTION
        elif os.getenv('HEROKU_APP_NAME'):  # Heroku
            return EnvironmentType.PRODUCTION
        elif os.getenv('AWS_EXECUTION_ENV'):  # AWS Lambda/ECS
            return EnvironmentType.PRODUCTION
        
        # Check Flask debug mode
        if self.app.config.get('DEBUG', False):
            return EnvironmentType.DEVELOPMENT
        
        # Default to development for safety
        return EnvironmentType.DEVELOPMENT
    
    def is_behind_proxy(self) -> bool:
        """
        Check if application is behind a reverse proxy
        
        Detects common proxy headers and deployment scenarios that indicate
        the application is running behind a reverse proxy or load balancer.
        
        Returns:
            True if behind proxy, False otherwise
        """
        if not request:
            return False
        
        # Check for common proxy headers
        proxy_headers = [
            'X-Forwarded-For',
            'X-Forwarded-Proto',
            'X-Forwarded-Host',
            'X-Real-IP',
            'X-Forwarded-Port',
            'CF-Connecting-IP',  # Cloudflare
            'X-Cluster-Client-IP',  # Cluster environments
        ]
        
        for header in proxy_headers:
            if request.headers.get(header):
                return True
        
        # Check for load balancer indicators
        if request.headers.get('Via'):  # HTTP proxy/cache
            return True
        
        # Check deployment environment indicators
        if os.getenv('GAE_ENV') or os.getenv('HEROKU_APP_NAME'):
            return True
        
        return False
    
    def get_current_host(self) -> str:
        """
        Get the current host (considering proxy headers)
        
        Determines the correct host by checking proxy headers first,
        then falling back to Flask request host or configured defaults.
        
        Returns:
            Current host as string
        """
        if request:
            # Check proxy headers first
            if self.is_behind_proxy():
                # X-Forwarded-Host takes precedence
                forwarded_host = request.headers.get('X-Forwarded-Host')
                if forwarded_host:
                    # Handle comma-separated list (take first)
                    return forwarded_host.split(',')[0].strip()
                
                # Check other host headers
                real_host = request.headers.get('X-Real-Host')
                if real_host:
                    return real_host.strip()
            
            # Use Flask request host
            if request.host:
                # Extract host without port
                host_with_port = request.host
                if ':' in host_with_port:
                    return host_with_port.split(':')[0]
                return host_with_port
        
        # Fall back to environment-based detection
        env_type = self.get_environment_type()
        
        if env_type == EnvironmentType.PRODUCTION:
            # Check for configured production domain
            prod_domain = os.getenv('OAUTH_PROD_DOMAIN')
            if prod_domain:
                return prod_domain
            
            # Check common production environment variables
            app_url = os.getenv('APP_URL')
            if app_url:
                parsed = urlparse(app_url)
                if parsed.hostname:
                    return parsed.hostname
        
        # Development fallback
        return 'localhost'
    
    def get_current_port(self) -> Optional[int]:
        """
        Get the current port (considering proxy setup)
        
        Detects the current port by checking proxy headers, Flask request,
        environment variables, and deployment context.
        
        Returns:
            Current port as integer, or None if using default port
        """
        if request:
            # Check proxy headers first
            if self.is_behind_proxy():
                forwarded_port = request.headers.get('X-Forwarded-Port')
                if forwarded_port:
                    try:
                        return int(forwarded_port.split(',')[0].strip())
                    except (ValueError, AttributeError):
                        pass
                
                # If behind HTTPS proxy, assume 443
                forwarded_proto = request.headers.get('X-Forwarded-Proto', '').lower()
                if forwarded_proto == 'https':
                    return 443
                elif forwarded_proto == 'http':
                    return 80
            
            # Use Flask request port
            if hasattr(request, 'environ'):
                server_port = request.environ.get('SERVER_PORT')
                if server_port:
                    try:
                        port = int(server_port)
                        # Don't return default ports for HTTPS/HTTP
                        if port not in [80, 443]:
                            return port
                    except (ValueError, TypeError):
                        pass
        
        # Check environment variables
        port_env = os.getenv('PORT')
        if port_env:
            try:
                return int(port_env)
            except ValueError:
                pass
        
        # Check Flask configuration
        if hasattr(self.app, 'config'):
            flask_port = self.app.config.get('PORT')
            if flask_port:
                try:
                    return int(flask_port)
                except (ValueError, TypeError):
                    pass
        
        # Environment-specific defaults
        env_type = self.get_environment_type()
        
        if env_type == EnvironmentType.DEVELOPMENT:
            # Development default
            return 5000
        elif env_type == EnvironmentType.PRODUCTION:
            # Production typically uses standard ports (80/443)
            return None
        
        # No specific port detected
        return None
    
    def should_use_https(self) -> bool:
        """
        Determine if HTTPS should be used based on environment
        
        Checks environment type, proxy headers, and configuration to determine
        if HTTPS should be enforced for the current context.
        
        Returns:
            True if HTTPS should be used, False otherwise
        """
        env_type = self.get_environment_type()
        
        # Production always requires HTTPS
        if env_type == EnvironmentType.PRODUCTION:
            return True
        
        # Check for explicit HTTPS enforcement
        force_https = os.getenv('OAUTH_FORCE_HTTPS', '').lower() == 'true'
        if force_https:
            return True
        
        # Check proxy headers for HTTPS
        if request and self.is_behind_proxy():
            forwarded_proto = request.headers.get('X-Forwarded-Proto', '').lower()
            if forwarded_proto == 'https':
                return True
        
        # Check if request is already HTTPS
        if request and request.is_secure:
            return True
        
        # Development and staging default to HTTP unless explicitly configured
        return False
    
    def is_https_available(self) -> bool:
        """
        Check if HTTPS is available in the current environment
        
        Performs availability checking for SSL/HTTPS by examining the current
        request context, proxy headers, and environment configuration.
        
        Returns:
            True if HTTPS is available, False otherwise
        """
        # Check if current request is already HTTPS
        if request and request.is_secure:
            return True
        
        # Check proxy headers for HTTPS termination
        if request and self.is_behind_proxy():
            forwarded_proto = request.headers.get('X-Forwarded-Proto', '').lower()
            if forwarded_proto == 'https':
                return True
            
            # Check for SSL termination headers
            ssl_headers = [
                'X-Forwarded-SSL',
                'X-Forwarded-Scheme',
                'X-SSL-Termination'
            ]
            
            for header in ssl_headers:
                value = request.headers.get(header, '').lower()
                if value in ['on', 'true', '1', 'https']:
                    return True
        
        # Check environment indicators for HTTPS availability
        env_type = self.get_environment_type()
        
        # Production environments typically have HTTPS available
        if env_type == EnvironmentType.PRODUCTION:
            # Check for cloud platform HTTPS indicators
            if os.getenv('GAE_ENV'):  # Google App Engine has HTTPS
                return True
            elif os.getenv('HEROKU_APP_NAME'):  # Heroku has HTTPS
                return True
            elif os.getenv('AWS_EXECUTION_ENV'):  # AWS typically has HTTPS
                return True
            
            # Check for configured production domain (assume HTTPS available)
            if os.getenv('OAUTH_PROD_DOMAIN'):
                return True
        
        # Check for explicit HTTPS configuration
        if os.getenv('OAUTH_FORCE_HTTPS', '').lower() == 'true':
            return True
        
        # For development, HTTPS is typically not available unless configured
        return False
    
    def validate_https_requirements(self) -> ValidationResult:
        """
        Validate HTTPS requirements for the current environment
        
        Performs production HTTPS enforcement validation and checks that
        HTTPS requirements are met based on environment and configuration.
        
        Returns:
            ValidationResult indicating if HTTPS requirements are satisfied
        """
        errors = []
        warnings = []
        suggested_fixes = []
        
        env_type = self.get_environment_type()
        
        # Production HTTPS enforcement
        if env_type == EnvironmentType.PRODUCTION:
            if not self.is_https_available():
                errors.append(ValidationIssue(
                    ValidationErrorType.HTTPS_REQUIRED,
                    "HTTPS is required in production but not available",
                    "Configure HTTPS/SSL for your production deployment",
                    "OAUTH_PROD_FORCE_HTTPS"
                ))
            
            # Validate that we're not accidentally using HTTP in production
            if not self.should_use_https():
                errors.append(ValidationIssue(
                    ValidationErrorType.HTTPS_REQUIRED,
                    "Production environment detected but HTTPS is not being used",
                    "Ensure HTTPS is properly configured and proxy headers are set",
                    "X-Forwarded-Proto"
                ))
        
        # Check for forced HTTPS configuration
        force_https = os.getenv('OAUTH_FORCE_HTTPS', '').lower() == 'true'
        if force_https and not self.is_https_available():
            errors.append(ValidationIssue(
                ValidationErrorType.HTTPS_REQUIRED,
                "HTTPS is forced via OAUTH_FORCE_HTTPS but not available",
                "Either configure HTTPS or remove OAUTH_FORCE_HTTPS setting",
                "OAUTH_FORCE_HTTPS"
            ))
        
        # Warn about HTTP in staging
        if env_type == EnvironmentType.STAGING and not self.should_use_https():
            warnings.append(
                "Staging environment is using HTTP. Consider enabling HTTPS for better security testing."
            )
            suggested_fixes.append("Set OAUTH_FORCE_HTTPS=true for staging environment")
        
        # Warn about development HTTPS issues
        if env_type == EnvironmentType.DEVELOPMENT:
            if force_https and not self.is_https_available():
                warnings.append(
                    "HTTPS is forced in development but may not be available. "
                    "This could cause OAuth redirect issues."
                )
                suggested_fixes.append(
                    "For development, either set up local HTTPS or set OAUTH_FORCE_HTTPS=false"
                )
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            suggested_fixes=suggested_fixes
        )
    
    def get_environment_context(self) -> EnvironmentContext:
        """
        Get complete environment context
        
        Combines all environment detection methods to provide a comprehensive
        context object for URI generation.
        
        Returns:
            EnvironmentContext with all detected information
        """
        if self._cached_context:
            return self._cached_context
        
        env_type = self.get_environment_type()
        host = self.get_current_host()
        port = self.get_current_port()
        is_proxy = self.is_behind_proxy()
        use_https = self.should_use_https()
        scheme = 'https' if use_https else 'http'
        
        # Collect proxy headers
        proxy_headers = {}
        if request and is_proxy:
            for header_name in request.headers:
                if header_name.lower().startswith('x-forwarded-') or \
                   header_name.lower().startswith('x-real-'):
                    proxy_headers[header_name] = request.headers.get(header_name)
        
        # Check for base URL override
        base_url_override = os.getenv('OAUTH_REDIRECT_BASE_URL')
        
        context = EnvironmentContext(
            environment_type=env_type,
            host=host,
            port=port,
            scheme=scheme,
            is_behind_proxy=is_proxy,
            proxy_headers=proxy_headers,
            base_url_override=base_url_override
        )
        
        # Cache context for this request
        self._cached_context = context
        
        return context


class OAuthURIManager:
    """
    Central coordinator for OAuth redirect URI generation
    
    This class orchestrates environment detection, URI generation, and validation
    to provide dynamic OAuth redirect URIs that work across different deployment
    contexts.
    
    Requirements addressed: 1.1, 2.1, 6.1
    """
    
    def __init__(self, app: Flask, config: Optional[OAuthConfig] = None, config_manager: Optional[Configuration_Manager] = None):
        """
        Initialize OAuth URI Manager
        
        Args:
            app: Flask application instance
            config: Optional OAuth configuration (defaults to environment-based config)
            config_manager: Optional Configuration_Manager instance
        """
        self.app = app
        self.config = config or OAuthConfig.from_environment()
        
        # Initialize configuration manager
        self.config_manager = config_manager or Configuration_Manager(app)
        
        # Initialize components
        self._env_detector = EnvironmentDetector(app)
        self._uri_generator = URIGenerator(app, self._env_detector, self.config_manager)
        self._validator = None      # Will be implemented in subsequent tasks
        
        # Log initialization
        if self.config.OAUTH_LOG_URI_GENERATION:
            logger.info("OAuth URI Manager initialized with Configuration_Manager")
    
    def get_redirect_uri(self, endpoint: str = None) -> str:
        """
        Generate OAuth redirect URI for the given endpoint
        
        Args:
            endpoint: Flask endpoint name (defaults to configured redirect endpoint)
            
        Returns:
            Generated redirect URI
            
        Raises:
            ConfigurationError: If URI generation fails due to configuration issues
            EnvironmentError: If environment detection fails
            ValidationError: If HTTPS requirements are not met
        """
        if endpoint is None:
            # Get endpoint from configuration manager
            env_type = self._env_detector.get_environment_type()
            merged_config = self.config_manager.get_merged_configuration(env_type)
            endpoint = merged_config.get('OAUTH_REDIRECT_ENDPOINT', self.config.OAUTH_REDIRECT_ENDPOINT)
        
        try:
            # Validate configuration completeness first
            env_type = self._env_detector.get_environment_type()
            config_validation = self.config_manager.validate_configuration_completeness(env_type)
            
            if config_validation.has_errors():
                error_summary = config_validation.get_error_summary()
                logger.error(f"Configuration validation failed: {error_summary}")
                raise ConfigurationError(
                    "OAuth configuration is incomplete",
                    "CONFIGURATION_INCOMPLETE",
                    "Fix configuration issues before generating OAuth URIs"
                )
            
            # Log configuration warnings if any
            if config_validation.warnings:
                for warning in config_validation.warnings:
                    logger.warning(f"Configuration warning: {warning}")
            
            # Validate HTTPS requirements before generating URI
            https_validation = self._env_detector.validate_https_requirements()
            if https_validation.has_errors():
                error_summary = https_validation.get_error_summary()
                logger.error(f"HTTPS validation failed: {error_summary}")
                raise ValidationError(
                    "HTTPS requirements not met for OAuth redirect URI generation",
                    "HTTPS_VALIDATION_FAILED",
                    "Fix HTTPS configuration issues before generating OAuth URIs"
                )
            
            # Log HTTPS warnings if any
            if https_validation.warnings:
                for warning in https_validation.warnings:
                    logger.warning(f"HTTPS warning: {warning}")
            
            # Use URI generator to create the redirect URI
            redirect_uri = self._uri_generator.generate_redirect_uri(endpoint)
            
            if self.config.OAUTH_LOG_URI_GENERATION:
                context = self._env_detector.get_environment_context()
                logger.info(f"Generated redirect URI: {redirect_uri} (env: {context.environment_type.value})")
            
            return redirect_uri
            
        except (ConfigurationError, ValidationError, EnvironmentError):
            # Re-raise our custom exceptions
            raise
        except Exception as e:
            logger.error(f"Failed to generate redirect URI: {str(e)}")
            raise ConfigurationError(
                f"Failed to generate redirect URI for endpoint '{endpoint}'",
                "URI_GENERATION_FAILED",
                "Check Flask configuration and ensure the endpoint exists"
            )
    
    def validate_configuration(self) -> ValidationResult:
        """
        Validate current OAuth URI configuration
        
        Returns:
            ValidationResult with any errors or warnings found
        """
        errors = []
        warnings = []
        suggested_fixes = []
        
        # Check if Flask app is configured
        if not self.app:
            errors.append(ValidationIssue(
                ValidationErrorType.MISSING_CONFIGURATION,
                "Flask application not provided",
                "Ensure OAuthURIManager is initialized with a Flask app instance"
            ))
        
        # Validate configuration completeness using Configuration_Manager
        env_type = self._env_detector.get_environment_type()
        config_validation = self.config_manager.validate_configuration_completeness(env_type)
        errors.extend(config_validation.errors)
        warnings.extend(config_validation.warnings)
        suggested_fixes.extend(config_validation.suggested_fixes)
        
        # Check if endpoint exists (only in development/testing, not in production)
        merged_config = self.config_manager.get_merged_configuration(env_type)
        endpoint = merged_config.get('OAUTH_REDIRECT_ENDPOINT', self.config.OAUTH_REDIRECT_ENDPOINT)
        
        # Only validate endpoint existence in strict validation mode or production
        if merged_config.get('OAUTH_STRICT_VALIDATION', False) or env_type == EnvironmentType.PRODUCTION:
            try:
                with self.app.app_context():
                    url_for(endpoint)
            except Exception:
                errors.append(ValidationIssue(
                    ValidationErrorType.MISSING_CONFIGURATION,
                    f"Endpoint '{endpoint}' not found",
                    f"Ensure the endpoint '{endpoint}' is registered in your Flask app"
                ))
        else:
            # In non-strict mode, just warn about endpoint validation
            try:
                with self.app.app_context():
                    url_for(endpoint)
            except Exception:
                warnings.append(f"Endpoint '{endpoint}' validation skipped (not in strict mode)")
                suggested_fixes.append(f"Ensure the endpoint '{endpoint}' is registered in your Flask app")
        
        # Validate HTTPS requirements
        https_validation = self._env_detector.validate_https_requirements()
        errors.extend(https_validation.errors)
        warnings.extend(https_validation.warnings)
        suggested_fixes.extend(https_validation.suggested_fixes)
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            suggested_fixes=suggested_fixes
        )
    
    def get_all_valid_uris(self) -> List[str]:
        """
        Get all valid redirect URIs for current environment
        
        Uses Configuration_Manager to get multiple URI configurations
        and combines them with URI generator results.
        
        Returns:
            List of valid redirect URIs
        """
        try:
            # Get URIs from URI generator
            generator_uris = self._uri_generator.get_all_valid_uris()
            
            # Get additional URIs from configuration manager
            env_type = self._env_detector.get_environment_type()
            config_uris = self.config_manager.get_multiple_uri_configurations(env_type)
            
            # Combine and deduplicate
            all_uris = generator_uris + config_uris
            unique_uris = []
            for uri in all_uris:
                if uri not in unique_uris:
                    unique_uris.append(uri)
            
            if self.config.OAUTH_LOG_URI_GENERATION:
                logger.info(f"Generated {len(unique_uris)} total valid redirect URIs")
            
            return unique_uris
            
        except Exception as e:
            logger.warning(f"Failed to generate valid URIs: {str(e)}")
            return []
    
    def get_configuration_summary(self) -> str:
        """
        Get human-readable configuration summary
        
        Returns:
            Formatted configuration summary from Configuration_Manager
        """
        env_type = self._env_detector.get_environment_type()
        return self.config_manager.get_configuration_summary(env_type)
    
    def validate_https_configuration(self) -> ValidationResult:
        """
        Validate HTTPS configuration specifically
        
        Provides a focused validation of HTTPS requirements and availability
        for the current environment.
        
        Returns:
            ValidationResult with HTTPS-specific validation results
        """
        return self._env_detector.validate_https_requirements()
    
    def is_https_enforced(self) -> bool:
        """
        Check if HTTPS is enforced for the current environment
        
        Returns:
            True if HTTPS is required/enforced, False otherwise
        """
        return self._env_detector.should_use_https()
    
    def check_https_availability(self) -> bool:
        """
        Check if HTTPS is available in the current environment
        
        Returns:
            True if HTTPS is available, False otherwise
        """
        return self._env_detector.is_https_available()
    
    def _get_dev_port(self) -> int:
        """Get development port from configuration manager or environment"""
        env_type = self._env_detector.get_environment_type()
        merged_config = self.config_manager.get_merged_configuration(env_type)
        
        # Try configuration manager first
        dev_port = merged_config.get('OAUTH_DEV_DEFAULT_PORT')
        if dev_port:
            return dev_port
        
        # Fall back to environment variable
        port_env = os.getenv('PORT')
        if port_env:
            try:
                return int(port_env)
            except ValueError:
                pass
        
        # Final fallback to config default
        return self.config.OAUTH_DEV_DEFAULT_PORT


def create_oauth_uri_manager(app: Flask, config: Optional[OAuthConfig] = None, config_manager: Optional[Configuration_Manager] = None) -> OAuthURIManager:
    """
    Factory function to create and configure OAuth URI Manager
    
    Args:
        app: Flask application instance
        config: Optional OAuth configuration
        config_manager: Optional Configuration_Manager instance
        
    Returns:
        Configured OAuthURIManager instance
    """
    manager = OAuthURIManager(app, config, config_manager)
    
    # Validate configuration if enabled
    if manager.config.OAUTH_VALIDATE_ON_STARTUP:
        validation_result = manager.validate_configuration()
        if validation_result.has_errors():
            logger.error("OAuth URI configuration validation failed:")
            logger.error(validation_result.get_error_summary())
            
            # In strict mode, raise an exception
            env_type = manager._env_detector.get_environment_type()
            merged_config = manager.config_manager.get_merged_configuration(env_type)
            if merged_config.get('OAUTH_STRICT_VALIDATION', False):
                raise ConfigurationError(
                    "OAuth URI configuration validation failed",
                    "CONFIGURATION_VALIDATION_FAILED",
                    "Fix configuration errors before starting the application"
                )
        
        # Log warnings
        if validation_result.warnings:
            for warning in validation_result.warnings:
                logger.warning(f"OAuth configuration warning: {warning}")
    
    return manager