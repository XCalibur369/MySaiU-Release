#!/usr/bin/env python3
"""
Test database initialization
"""

import requests
import json

def test_database_initialization():
    """Test database initialization endpoint"""
    print("🔧 Testing Database Initialization")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    print("\n1. Initializing Database:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/init-db", timeout=30)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Database initialization successful!")
            print(f"Response: {json.dumps(result, indent=2)}")
        else:
            print(f"❌ Database initialization failed")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error calling init-db endpoint: {e}")
    
    print("\n2. Testing Health Check:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Health check passed!")
            print(f"Response: {json.dumps(result, indent=2)}")
        else:
            print(f"❌ Health check failed")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error calling health endpoint: {e}")

if __name__ == '__main__':
    test_database_initialization()