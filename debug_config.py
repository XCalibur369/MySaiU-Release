#!/usr/bin/env python3
"""
Debug configuration loading
"""

import os
from dotenv import load_dotenv
from config import config
from urllib.parse import quote_plus

# Load environment variables
load_dotenv()

def debug_config():
    """Debug configuration loading"""
    print("=== Environment Variables ===")
    env_vars = ['DB_USER', 'DB_PASSWORD', 'DB_HOST', 'DB_PORT', 'DB_NAME', 'FLASK_ENV']
    for var in env_vars:
        value = os.getenv(var)
        if var == 'DB_PASSWORD':
            print(f"{var}: {'*' * len(value) if value else '(empty)'}")
        else:
            print(f"{var}: {value}")
    
    print(f"\n=== Flask Configuration ===")
    env = os.getenv('FLASK_ENV', 'development')
    print(f"Environment: {env}")
    
    config_obj = config[env]
    if hasattr(config_obj, '__call__'):
        # It's a class, instantiate it
        config_instance = config_obj()
    else:
        # It's already an instance
        config_instance = config_obj
    
    print(f"Config class: {type(config_instance).__name__}")
    
    # Check if it has the database URI
    if hasattr(config_instance, 'SQLALCHEMY_DATABASE_URI'):
        uri = config_instance.SQLALCHEMY_DATABASE_URI
        print(f"Database URI: {uri}")
    else:
        print("No SQLALCHEMY_DATABASE_URI found")
        
        # Check individual components
        if hasattr(config_instance, 'DB_USER'):
            print(f"DB_USER: {config_instance.DB_USER}")
        if hasattr(config_instance, 'DB_PASSWORD'):
            print(f"DB_PASSWORD: {'*' * len(config_instance.DB_PASSWORD) if config_instance.DB_PASSWORD else '(empty)'}")
        if hasattr(config_instance, 'DB_HOST'):
            print(f"DB_HOST: {config_instance.DB_HOST}")
        if hasattr(config_instance, 'DB_PORT'):
            print(f"DB_PORT: {config_instance.DB_PORT}")
        if hasattr(config_instance, 'DB_NAME'):
            print(f"DB_NAME: {config_instance.DB_NAME}")

if __name__ == '__main__':
    debug_config()