# Design Document: OAuth Redirect URI Fix

## Overview

This design implements a dynamic OAuth redirect URI generation system for Flask applications that automatically adapts to different environments (development, production, staging) without requiring hardcoded URIs. The solution addresses the common OAuth redirect_uri_mismatch error by providing environment-aware URI generation that works consistently across deployment contexts.

The design leverages Flask's built-in configuration system and url_for functionality while adding intelligent environment detection and URI validation to ensure OAuth compatibility across all deployment scenarios.

## Architecture

The solution follows a modular architecture with three main components:

```mermaid
graph TB
    A[Flask Application] --> B[OAuth URI Manager]
    B --> C[Environment Detector]
    B --> D[URI Generator]
    B --> E[Configuration Validator]
    
    C --> F[Development Context]
    C --> G[Production Context]
    C --> H[Staging Context]
    
    D --> I[Dynamic URI Builder]
    D --> J[Scheme Handler]
    D --> K[Port Manager]
    
    E --> L[URI Validator]
    E --> M[OAuth Config Checker]
```

### Component Responsibilities

- **OAuth URI Manager**: Central coordinator that orchestrates URI generation
- **Environment Detector**: Identifies current deployment context and configuration
- **URI Generator**: Creates appropriate redirect URIs based on environment and configuration
- **Configuration Validator**: Ensures generated URIs are valid and compatible with OAuth settings

## Components and Interfaces

### OAuth URI Manager

The central component that provides a clean interface for OAuth redirect URI generation:

```python
class OAuthURIManager:
    def __init__(self, app: Flask):
        self.app = app
        self.env_detector = EnvironmentDetector(app)
        self.uri_generator = URIGenerator(app, self.env_detector)
        self.validator = ConfigurationValidator(app)
    
    def get_redirect_uri(self, endpoint: str = 'auth.callback') -> str:
        """Generate OAuth redirect URI for the given endpoint"""
        
    def validate_configuration(self) -> ValidationResult:
        """Validate current OAuth URI configuration"""
        
    def get_all_valid_uris(self) -> List[str]:
        """Get all valid redirect URIs for current environment"""
```

### Environment Detector

Detects the current deployment environment and provides context-specific configuration:

```python
class EnvironmentDetector:
    def __init__(self, app: Flask):
        self.app = app
    
    def get_environment_type(self) -> EnvironmentType:
        """Detect if running in development, production, or staging"""
        
    def is_behind_proxy(self) -> bool:
        """Check if application is behind a reverse proxy"""
        
    def get_current_host(self) -> str:
        """Get the current host (considering proxy headers)"""
        
    def get_current_port(self) -> Optional[int]:
        """Get the current port (considering proxy setup)"""
        
    def should_use_https(self) -> bool:
        """Determine if HTTPS should be used based on environment"""
```

### URI Generator

Generates appropriate redirect URIs based on environment context:

```python
class URIGenerator:
    def __init__(self, app: Flask, env_detector: EnvironmentDetector):
        self.app = app
        self.env_detector = env_detector
    
    def generate_redirect_uri(self, endpoint: str) -> str:
        """Generate redirect URI for the specified endpoint"""
        
    def _build_development_uri(self, endpoint: str) -> str:
        """Build URI for development environment"""
        
    def _build_production_uri(self, endpoint: str) -> str:
        """Build URI for production environment"""
        
    def _determine_scheme(self) -> str:
        """Determine appropriate URL scheme (http/https)"""
        
    def _get_host_and_port(self) -> Tuple[str, Optional[int]]:
        """Get host and port for current environment"""
```

### Configuration Validator

Validates OAuth configuration and generated URIs:

```python
class ConfigurationValidator:
    def __init__(self, app: Flask):
        self.app = app
    
    def validate_uri_format(self, uri: str) -> bool:
        """Validate URI format compliance with OAuth standards"""
        
    def check_oauth_client_config(self, uri: str) -> ValidationResult:
        """Check if URI matches OAuth client configuration"""
        
    def validate_environment_config(self) -> List[ValidationError]:
        """Validate environment-specific configuration"""
        
    def suggest_fixes(self, errors: List[ValidationError]) -> List[str]:
        """Provide suggestions for fixing configuration issues"""
```

## Data Models

### Configuration Schema

Environment variables and Flask configuration for OAuth URI management:

```python
# Environment Variables
OAUTH_REDIRECT_BASE_URL: Optional[str]  # Override base URL
OAUTH_ALLOWED_HOSTS: Optional[str]      # Comma-separated allowed hosts
OAUTH_FORCE_HTTPS: Optional[bool]       # Force HTTPS in all environments
OAUTH_DEFAULT_PORT: Optional[int]       # Default port for development

# Flask Configuration
class OAuthConfig:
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
```

### Environment Context

Data structure representing the current environment context:

```python
@dataclass
class EnvironmentContext:
    environment_type: EnvironmentType
    host: str
    port: Optional[int]
    scheme: str
    is_behind_proxy: bool
    proxy_headers: Dict[str, str]
    base_url_override: Optional[str]
    
    def to_base_url(self) -> str:
        """Convert context to base URL"""
        
    def is_development(self) -> bool:
        """Check if this is a development environment"""
        
    def requires_https(self) -> bool:
        """Check if HTTPS is required for this environment"""
```

### Validation Result

Structure for validation results and error reporting:

```python
@dataclass
class ValidationResult:
    is_valid: bool
    errors: List[ValidationError]
    warnings: List[str]
    suggested_fixes: List[str]
    
    def has_errors(self) -> bool:
        """Check if validation found any errors"""
        
    def get_error_summary(self) -> str:
        """Get human-readable error summary"""

@dataclass  
class ValidationError:
    error_type: ValidationErrorType
    message: str
    suggested_fix: Optional[str]
    config_key: Optional[str]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Let me analyze the acceptance criteria to determine which ones are testable as properties.

Based on the prework analysis, I can consolidate the testable acceptance criteria into comprehensive correctness properties:

**Property 1: Environment-aware URI generation**
*For any* environment context (development, production, staging), the URI_Generator should generate redirect URIs that match the environment's requirements: development uses detected host and port, production uses configured domain with HTTPS, and all URIs follow OAuth format requirements.
**Validates: Requirements 1.1, 1.2, 1.4, 3.4, 5.1**

**Property 2: Dynamic port handling**
*For any* port configuration or detection scenario, the URI_Generator should correctly handle ports by auto-detecting current ports, supporting overrides, omitting default HTTPS ports in production, handling non-standard ports in development, and falling back to defaults when detection fails.
**Validates: Requirements 1.3, 4.1, 4.2, 4.3, 4.4, 4.5**

**Property 3: Multi-host environment support**
*For any* host configuration (localhost, 127.0.0.1, custom domains, production domains), the URI_Generator should support the host appropriately for the current environment context.
**Validates: Requirements 3.1, 3.2, 3.3, 3.5, 2.4**

**Property 4: Configuration management consistency**
*For any* configuration source (environment variables, defaults, multiple URIs), the Configuration_Manager should read settings correctly, apply appropriate defaults when values are missing, and support multiple URI configurations per environment.
**Validates: Requirements 2.1, 2.2, 2.3**

**Property 5: URI validation and format compliance**
*For any* generated or configured URI, the system should validate that it follows OAuth format requirements, matches OAuth client configuration, and is properly formatted before use.
**Validates: Requirements 1.5, 2.5, 5.3**

**Property 6: HTTPS enforcement in production**
*For any* production environment context, the URI_Generator should enforce HTTPS schemes, reject HTTP schemes, and handle HTTPS unavailability by preventing OAuth initialization.
**Validates: Requirements 5.2, 5.4, 5.5**

**Property 7: Startup validation behavior**
*For any* application startup scenario, the Configuration_Manager should validate all configured URIs, verify OAuth client compatibility, log appropriate errors with fixes when validation fails, and prevent OAuth initialization with invalid configuration.
**Validates: Requirements 6.1, 6.2, 6.3, 6.5**

**Property 8: Dry-run testing capability**
*For any* dry-run mode execution, the Configuration_Manager should generate and validate URIs without initializing OAuth components.
**Validates: Requirements 6.4**

**Property 9: Backward compatibility support**
*For any* legacy configuration scenario, the URI_Generator should maintain compatibility with existing hardcoded patterns, log deprecation warnings, provide migration guidance, support gradual migration, and prioritize new configuration when both exist.
**Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5**

## Error Handling

The system implements comprehensive error handling for OAuth URI generation failures:

### Error Categories

1. **Configuration Errors**
   - Missing required environment variables
   - Invalid URI formats in configuration
   - Conflicting environment settings
   - OAuth client configuration mismatches

2. **Environment Detection Errors**
   - Unable to detect current host/port
   - Proxy configuration issues
   - SSL/HTTPS availability problems
   - Network connectivity issues

3. **Validation Errors**
   - URI format validation failures
   - OAuth client compatibility issues
   - Security requirement violations
   - Environment-specific constraint violations

### Error Handling Strategy

```python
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
```

### Error Recovery

- **Graceful Degradation**: Fall back to safe defaults when possible
- **Detailed Logging**: Provide actionable error messages with suggested fixes
- **Validation Mode**: Support dry-run validation without affecting application startup
- **Configuration Guidance**: Offer specific configuration examples for common scenarios

## Testing Strategy

The testing approach combines unit tests for specific scenarios with property-based tests for comprehensive coverage across all input variations.

### Unit Testing Focus

Unit tests will cover specific examples and edge cases:

- **Configuration Examples**: Test specific environment variable combinations
- **Error Scenarios**: Test specific error conditions and recovery paths  
- **Integration Points**: Test OAuth library integration and Flask url_for compatibility
- **Edge Cases**: Test boundary conditions like missing ports, invalid schemes, etc.

### Property-Based Testing Focus

Property tests will verify universal correctness properties:

- **Environment Adaptation**: Test URI generation across all environment types and configurations
- **Format Compliance**: Test OAuth URI format compliance across all generated URIs
- **Configuration Handling**: Test configuration management across all possible input combinations
- **Validation Consistency**: Test validation behavior across all URI and configuration variations

### Testing Configuration

- **Minimum 100 iterations** per property test to ensure comprehensive input coverage
- **Test Environment Isolation**: Each test runs with clean configuration state
- **Mock OAuth Clients**: Use mock OAuth configurations to test client compatibility
- **Network Isolation**: Test without external dependencies where possible

### Property Test Tags

Each property-based test will include a comment tag referencing the design document:

```python
# Feature: oauth-redirect-uri-fix, Property 1: Environment-aware URI generation
def test_environment_aware_uri_generation(environment_context, oauth_config):
    # Test implementation
```

The combination of unit and property tests ensures both concrete scenario validation and comprehensive correctness verification across all possible system states and inputs.