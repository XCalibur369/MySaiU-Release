#!/usr/bin/env python3
"""
Debug production configuration and database connection
"""

import requests
import json

def test_production_config():
    """Test production configuration"""
    print("🔍 Testing Production Configuration")
    print("=" * 60)
    
    base_url = "https://mysaiu-app-977458188916.us-central1.run.app"
    
    # Create a debug endpoint to check configuration
    debug_config_endpoint = f"{base_url}/debug-config"
    
    print("\n1. Testing Configuration Debug:")
    print("-" * 40)
    
    try:
        response = requests.get(debug_config_endpoint, timeout=10)
        if response.status_code == 200:
            print("✅ Debug config endpoint accessible")
            print("Configuration info:")
            print(response.text)
        elif response.status_code == 404:
            print("❓ Debug config endpoint not found (expected)")
        else:
            print(f"❌ Debug config endpoint failed: {response.status_code}")
            print(f"Response: {response.text[:300]}...")
    except Exception as e:
        print(f"❌ Debug config endpoint error: {e}")
    
    # Test health endpoint to see database connection
    print("\n2. Testing Health Endpoint:")
    print("-" * 40)
    
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            health_data = response.json()
            print(f"✅ Health check response: {json.dumps(health_data, indent=2)}")
        else:
            print(f"❌ Health check failed")
            print(f"Response: {response.text[:500]}...")
    except Exception as e:
        print(f"❌ Health check error: {e}")

def show_cloud_sql_troubleshooting():
    """Show Cloud SQL troubleshooting steps"""
    print("\n3. Cloud SQL Troubleshooting:")
    print("-" * 40)
    
    print("If database connection is failing:")
    print()
    print("1. Check Cloud SQL instance status:")
    print("   gcloud sql instances describe mysaiu-db --project=mysaiu-application")
    print()
    print("2. Check Cloud Run service configuration:")
    print("   gcloud run services describe mysaiu-app --region=us-central1 --project=mysaiu-application")
    print()
    print("3. Check Cloud SQL connection name:")
    print("   Should be: mysaiu-application:us-central1:mysaiu-db")
    print()
    print("4. Verify database exists:")
    print("   gcloud sql databases list --instance=mysaiu-db --project=mysaiu-application")
    print()
    print("5. Check if database name case matches:")
    print("   Database should be: Heimdall_Alpha (with capital H and A)")

if __name__ == '__main__':
    try:
        test_production_config()
        show_cloud_sql_troubleshooting()
        
        print(f"\n\n🎯 Summary:")
        print("=" * 60)
        print("The database connection error suggests:")
        print("1. Cloud SQL Proxy might not be working")
        print("2. Environment variables might not be set correctly")
        print("3. Database configuration might be falling back to localhost")
        print()
        print("Check the health endpoint response above for more details.")
        
    except Exception as e:
        print(f"\n❌ Debug failed: {e}")
        import traceback
        traceback.print_exc()