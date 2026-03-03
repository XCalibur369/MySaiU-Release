#!/usr/bin/env python3
"""
Check Cloud SQL database and manage users
"""

import requests
import json

def check_cloud_database():
    """Check the Cloud SQL database status and users"""
    print("🔍 Checking Cloud SQL Database")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    # Test 1: Check database configuration
    print("\n1. Database Configuration:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/debug-config", timeout=10)
        if response.status_code == 200:
            config = response.json()
            print("✅ Configuration accessible")
            print(f"Database URI: {config.get('database_uri', 'Not found')}")
            print(f"Cloud SQL Connection: {config.get('cloud_sql_connection', 'Not found')}")
            print(f"DB Name: {config.get('db_name', 'Not found')}")
            print(f"DB User: {config.get('db_user', 'Not found')}")
            
            # Check if using Cloud SQL
            db_uri = config.get('database_uri', '')
            if 'unix_socket=/cloudsql/' in db_uri:
                print("✅ Using Cloud SQL (production database)")
            elif 'localhost' in db_uri:
                print("❌ Using localhost (local database)")
            else:
                print("❓ Unknown database configuration")
        else:
            print("❌ Cannot access configuration")
            
    except Exception as e:
        print(f"❌ Configuration error: {e}")
    
    # Test 2: Initialize database with correct users
    print("\n2. Database Initialization:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/init-db", timeout=30)
        if response.status_code == 200:
            result = response.json()
            print("✅ Database initialization successful")
            print(f"Response: {json.dumps(result, indent=2)}")
        else:
            print("❌ Database initialization failed")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Database init error: {e}")

def create_user_management_endpoint():
    """Create a script to add the correct user"""
    print("\n3. User Management:")
    print("-" * 40)
    
    print("The application should only have:")
    print("- abhinav.k-28@scds.saiuniversity.edu.in (admin)")
    print()
    print("If you need to add mohan.abhinav.kumar@gmail.com as admin,")
    print("we can create an endpoint to manage users.")

if __name__ == '__main__':
    check_cloud_database()
    create_user_management_endpoint()