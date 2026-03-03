#!/usr/bin/env python3
"""
Script to set up custom domain mapping for Cloud Run service
"""

import subprocess
import sys
import time

def run_command(command):
    """Run a shell command and return the result"""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def setup_domain_mapping():
    """Set up domain mapping for Cloud Run service"""
    
    # Configuration
    SERVICE_NAME = "mysaiu-app"
    DOMAIN = "mysaiu.saiuniversity.edu.in"  # Change this to your chosen subdomain
    REGION = "us-central1"
    
    print(f"Setting up domain mapping for {DOMAIN}")
    print(f"Service: {SERVICE_NAME}")
    print(f"Region: {REGION}")
    print("-" * 50)
    
    # Step 1: Create domain mapping
    print("1. Creating domain mapping...")
    command = f"gcloud run domain-mappings create --service={SERVICE_NAME} --domain={DOMAIN} --region={REGION}"
    
    success, stdout, stderr = run_command(command)
    
    if success:
        print("✅ Domain mapping created successfully!")
        print(stdout)
    else:
        print("❌ Failed to create domain mapping:")
        print(stderr)
        return False
    
    # Step 2: Check mapping status
    print("\n2. Checking domain mapping status...")
    command = f"gcloud run domain-mappings describe {DOMAIN} --region={REGION}"
    
    success, stdout, stderr = run_command(command)
    
    if success:
        print("✅ Domain mapping status:")
        print(stdout)
    else:
        print("❌ Failed to check domain mapping:")
        print(stderr)
    
    # Step 3: Instructions for next steps
    print("\n" + "="*60)
    print("NEXT STEPS:")
    print("="*60)
    print(f"1. Your custom domain will be: https://{DOMAIN}")
    print("2. SSL certificate will be automatically provisioned (takes 10-15 minutes)")
    print("3. Update your OAuth redirect URI in Google Cloud Console:")
    print(f"   FROM: https://mysaiu-app-977458188916.us-central1.run.app/callback")
    print(f"   TO:   https://{DOMAIN}/callback")
    print("4. Test your application at the new domain")
    
    return True

if __name__ == "__main__":
    print("Google Cloud Run Custom Domain Setup")
    print("="*40)
    
    # Check if user wants to proceed
    domain = input("Enter your desired subdomain (e.g., mysaiu.saiuniversity.edu.in): ").strip()
    
    if not domain:
        print("❌ No domain provided. Exiting.")
        sys.exit(1)
    
    # Update the domain in the script
    print(f"\nSetting up domain mapping for: {domain}")
    confirm = input("Proceed? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("Setup cancelled.")
        sys.exit(0)
    
    # Run the setup
    if setup_domain_mapping():
        print("\n✅ Domain mapping setup completed!")
    else:
        print("\n❌ Domain mapping setup failed!")
        sys.exit(1)