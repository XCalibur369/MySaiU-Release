#!/usr/bin/env python3
"""
Test MySQL database connection
"""

import os
import pymysql
from dotenv import load_dotenv
from urllib.parse import quote_plus

# Load environment variables
load_dotenv()

def test_mysql_connection():
    """Test MySQL connection with current configuration"""
    print("Testing MySQL connection...")
    
    # Get configuration from environment
    db_user = os.getenv('DB_USER', 'root')
    db_password = os.getenv('DB_PASSWORD', '')
    db_host = os.getenv('DB_HOST', 'localhost')
    db_port = int(os.getenv('DB_PORT', '3306'))
    db_name = os.getenv('DB_NAME', 'Heimdall_Alpha')
    
    print(f"Configuration:")
    print(f"  User: {db_user}")
    print(f"  Password: {'*' * len(db_password) if db_password else '(empty)'}")
    print(f"  Host: {db_host}")
    print(f"  Port: {db_port}")
    print(f"  Database: {db_name}")
    
    # Test connection without database first
    print(f"\n1. Testing connection to MySQL server...")
    try:
        connection = pymysql.connect(
            host=db_host,
            port=db_port,
            user=db_user,
            password=db_password
        )
        print("✓ Successfully connected to MySQL server")
        
        # Check if database exists
        print(f"\n2. Checking if database '{db_name}' exists...")
        cursor = connection.cursor()
        cursor.execute("SHOW DATABASES")
        databases = [db[0] for db in cursor.fetchall()]
        
        if db_name in databases:
            print(f"✓ Database '{db_name}' exists")
        else:
            print(f"✗ Database '{db_name}' does not exist")
            print(f"Available databases: {', '.join(databases)}")
            
            # Create database
            print(f"\n3. Creating database '{db_name}'...")
            cursor.execute(f"CREATE DATABASE {db_name}")
            print(f"✓ Database '{db_name}' created successfully")
        
        cursor.close()
        connection.close()
        
        # Test connection with database
        print(f"\n4. Testing connection to database '{db_name}'...")
        connection = pymysql.connect(
            host=db_host,
            port=db_port,
            user=db_user,
            password=db_password,
            database=db_name
        )
        print(f"✓ Successfully connected to database '{db_name}'")
        connection.close()
        
        # Test SQLAlchemy URI
        print(f"\n5. Testing SQLAlchemy URI format...")
        uri = f'mysql+pymysql://{db_user}:{quote_plus(db_password)}@{db_host}:{db_port}/{db_name}'
        print(f"SQLAlchemy URI: {uri}")
        
        return True
        
    except pymysql.err.OperationalError as e:
        error_code, error_message = e.args
        print(f"✗ MySQL connection failed: {error_message}")
        
        if error_code == 1045:
            print("\nPossible solutions:")
            print("1. Check if MySQL server is running")
            print("2. Verify username and password are correct")
            print("3. Make sure the user has proper permissions")
            print("4. Try connecting with MySQL Workbench or command line first")
        elif error_code == 2003:
            print("\nPossible solutions:")
            print("1. Start MySQL server")
            print("2. Check if MySQL is installed")
            print("3. Verify the host and port are correct")
        
        return False
        
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False

if __name__ == '__main__':
    success = test_mysql_connection()
    
    if success:
        print("\n🎉 MySQL connection test passed! You can now run your Flask app.")
    else:
        print("\n❌ MySQL connection test failed. Please fix the database connection first.")