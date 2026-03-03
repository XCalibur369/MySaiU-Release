"""
Configuration settings for different environments
"""
import os
from urllib.parse import quote_plus

class Config:
    """Base configuration"""
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    
    def __init__(self):
        """Initialize configuration with dynamic database URI"""
        super().__init__()
        
        # Local MySQL configuration
        db_user = os.getenv('DB_USER', 'root')
        db_password = os.getenv('DB_PASSWORD', '')
        db_host = os.getenv('DB_HOST', 'localhost')
        db_port = os.getenv('DB_PORT', '3306')
        db_name = os.getenv('DB_NAME', 'heimdall_alpha')
        
        # URL-encode the password to handle special characters
        self.SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{db_user}:{quote_plus(db_password)}@{db_host}:{db_port}/{db_name}'

class ProductionConfig(Config):
    """Production configuration for GCP"""
    DEBUG = False
    SECRET_KEY = os.getenv('SECRET_KEY', 'production-secret-key')
    
    # Google OAuth from environment variables
    GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID')
    GOOGLE_CLIENT_SECRET = os.getenv('GOOGLE_CLIENT_SECRET')
    
    # Cloud SQL connection - as a regular attribute, not property
    def __init__(self):
        super().__init__()
        db_user = os.getenv('DB_USER', 'mysaiu_user')
        db_password = os.getenv('DB_PASSWORD', 'Sai@123')
        db_name = os.getenv('DB_NAME', 'Heimdall_Alpha')
        connection_name = os.getenv('CLOUD_SQL_CONNECTION_NAME')
        
        print(f"Production Config Debug:")
        print(f"  DB_USER: {db_user}")
        print(f"  DB_PASSWORD: {'***' if db_password else 'None'}")
        print(f"  DB_NAME: {db_name}")
        print(f"  CLOUD_SQL_CONNECTION_NAME: {connection_name}")
        
        if connection_name:
            # Cloud Run with Cloud SQL Proxy - URL encode password
            self.SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{db_user}:{quote_plus(db_password)}@/{db_name}?unix_socket=/cloudsql/{connection_name}'
            print(f"  Using Cloud SQL connection: {connection_name}")
            print(f"  Database URI: mysql+pymysql://{db_user}:***@/{db_name}?unix_socket=/cloudsql/{connection_name}")
        else:
            # Fallback - URL encode password
            self.SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{db_user}:{quote_plus(db_password)}@localhost:3306/{db_name}'
            print(f"  WARNING: No Cloud SQL connection name found, using localhost fallback")
            print(f"  Database URI: mysql+pymysql://{db_user}:***@localhost:3306/{db_name}")

# Configuration mapping - will be populated after environment variables are loaded
config = {}

def get_config(env='development'):
    """Get configuration for the specified environment"""
    if env == 'development':
        return DevelopmentConfig()
    elif env == 'production':
        return ProductionConfig()
    else:
        return DevelopmentConfig()

def init_config():
    """Initialize configuration mapping after environment variables are loaded"""
    global config
    config = {
        'development': DevelopmentConfig(),
        'production': ProductionConfig(),
        'default': DevelopmentConfig()
    }
    return config