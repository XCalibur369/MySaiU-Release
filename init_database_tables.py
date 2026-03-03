#!/usr/bin/env python3
"""
Initialize database tables using the manual endpoint
"""

import requests
import json

def init_database():
    """Initialize database tables"""
    print("🔧 Initializing Database Tables")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    try:
        print("Calling database initialization endpoint...")
        response = requests.get(f"{base_url}/init-db", timeout=30)
        
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Database initialization successful!")
            print(f"Response: {json.dumps(result, indent=2)}")
        else:
            print("❌ Database initialization failed!")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == '__main__':
    init_database()