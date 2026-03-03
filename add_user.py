#!/usr/bin/env python3
"""
Add user to the production database
"""

import requests
import json

def add_user(email, role):
    """Add a user with specified role"""
    print(f"🔧 Adding User: {email} as {role}")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    try:
        response = requests.get(f"{base_url}/add-user/{email}/{role}", timeout=30)
        
        if response.status_code == 200:
            result = response.json()
            print("✅ User operation successful!")
            print(f"Action: {result.get('action', 'unknown')}")
            print(f"Message: {result.get('message', 'No message')}")
            print(f"User: {result.get('user', {})}")
            return True
        else:
            print("❌ User operation failed!")
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def check_all_users():
    """Check all users after operation"""
    print(f"\n📋 Checking All Users:")
    print("-" * 40)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    try:
        response = requests.get(f"{base_url}/init-db", timeout=30)
        if response.status_code == 200:
            result = response.json()
            print(f"Total users: {result.get('total_users', 'Unknown')}")
            
            if 'all_users' in result:
                for user in result['all_users']:
                    print(f"  - {user['email']} ({user['role']})")
            
    except Exception as e:
        print(f"❌ Error checking users: {e}")

if __name__ == '__main__':
    # Add mohan.abhinav.kumar@gmail.com as staff
    success = add_user('mohan.abhinav.kumar@gmail.com', 'staff')
    
    if success:
        check_all_users()
        print(f"\n🎉 User added successfully!")
        print("You can now use this email to login as staff.")
    else:
        print(f"\n❌ Failed to add user.")
        print("Check the error message above for details.")