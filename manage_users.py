#!/usr/bin/env python3
"""
Manage users in the production database
"""

import requests
import json

def check_existing_users():
    """Check what users currently exist"""
    print("🔍 Checking Existing Users")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    try:
        response = requests.get(f"{base_url}/init-db", timeout=30)
        if response.status_code == 200:
            result = response.json()
            print("✅ Database accessible")
            print(f"Total users: {result.get('total_users', 'Unknown')}")
            
            if 'all_users' in result:
                print("\n📋 Current users:")
                for user in result['all_users']:
                    print(f"  - {user['email']} ({user['role']})")
            else:
                print("User list not available in response")
                
        else:
            print("❌ Cannot access database")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def create_user_cleanup_endpoint():
    """Instructions for cleaning up users"""
    print("\n🔧 User Management:")
    print("-" * 40)
    
    print("The error shows that 'mohan.abhinav.kumar@gmail.com' already exists in the users table.")
    print("This means:")
    print("1. The user was created earlier (possibly as admin)")
    print("2. You're trying to create them again as staff")
    print("3. Email must be unique, so it's failing")
    print()
    print("Solutions:")
    print("A. Update the existing user's role from admin to staff")
    print("B. Delete the existing user and recreate as staff")
    print("C. Use a different email for the staff member")
    print()
    print("The database currently has the user, so OAuth login should work.")

if __name__ == '__main__':
    check_existing_users()
    create_user_cleanup_endpoint()