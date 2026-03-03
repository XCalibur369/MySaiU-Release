#!/usr/bin/env python3
"""
Deploy to Cloud Run (simpler than App Engine)
"""

import subprocess
import sys
import os

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n🔧 {description}")
    print(f"Command: {command}")
    
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Success: {description}")
            if result.stdout.strip():
                print(f"Output: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ Failed: {description}")
            print(f"Error: {result.stderr.strip()}")
            return False
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

def deploy_to_cloud_run():
    """Deploy to Cloud Run instead of App Engine"""
    print("🚀 Deploying to Cloud Run")
    print("=" * 60)
    
    project_id = "mysaiu-application"
    service_name = "mysaiu-app"
    region = "us-central1"
    image_name = f"gcr.io/{project_id}/{service_name}"
    
    print(f"Project: {project_id}")
    print(f"Service: {service_name}")
    print(f"Region: {region}")
    print(f"Image: {image_name}")
    
    # Step 1: Build and push the container
    print("\n1. Building and Pushing Container:")
    print("-" * 40)
    
    build_success = run_command(
        f"gcloud builds submit --tag {image_name}",
        "Building and pushing container image"
    )
    
    if not build_success:
        print("❌ Container build failed. Trying alternative approach...")
        
        # Alternative: Build locally and push
        print("\nTrying local Docker build...")
        
        # Build locally
        local_build = run_command(
            f"docker build -t {image_name} .",
            "Building container locally"
        )
        
        if local_build:
            # Push to registry
            run_command(
                f"docker push {image_name}",
                "Pushing container to registry"
            )
    
    # Step 2: Deploy to Cloud Run
    print("\n2. Deploying to Cloud Run:")
    print("-" * 40)
    
    # Environment variables for production
    env_vars = [
        "FLASK_ENV=production",
        "OAUTH_PROD_DOMAIN=mysaiu-app-977458188916.us-central1.run.app",
        "GOOGLE_CLIENT_ID=226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com",
        "GOOGLE_CLIENT_SECRET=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",
        "SECRET_KEY=mysaiu-production-secret-key-2024-secure-random-string-change-this-in-production",
        "DB_USER=mysaiu_user",
        "DB_PASSWORD=Sai@123",
        "DB_NAME=Heimdall_Alpha",
        "CLOUD_SQL_CONNECTION_NAME=mysaiu-application:us-central1:mysaiu-db"
    ]
    
    env_vars_str = ",".join(env_vars)
    
    deploy_command = f"""gcloud run deploy {service_name} \\
        --image {image_name} \\
        --platform managed \\
        --region {region} \\
        --allow-unauthenticated \\
        --set-env-vars "{env_vars_str}" \\
        --memory 1Gi \\
        --cpu 1 \\
        --max-instances 10 \\
        --port 8080"""
    
    deploy_success = run_command(
        deploy_command,
        "Deploying to Cloud Run"
    )
    
    if deploy_success:
        print(f"\n✅ Deployment successful!")
        print(f"🌐 Your app is available at: https://mysaiu-app-977458188916.us-central1.run.app")
        print(f"🔗 OAuth login: https://mysaiu-app-977458188916.us-central1.run.app/login")
        print(f"🔍 Debug callback: https://mysaiu-app-977458188916.us-central1.run.app/callback-debug")
    
    return deploy_success

def check_deployment():
    """Check if deployment is working"""
    print("\n3. Checking Deployment:")
    print("-" * 40)
    
    # Check Cloud Run service
    run_command(
        "gcloud run services list --filter='mysaiu-app'",
        "Checking Cloud Run service status"
    )
    
    # Check if the app is responding
    print("\n🔍 Testing Application:")
    print("-" * 40)
    
    import requests
    
    try:
        response = requests.get("https://mysaiu-app-977458188916.us-central1.run.app/health", timeout=10)
        if response.status_code == 200:
            print("✅ Health check passed")
            print(f"Response: {response.json()}")
        else:
            print(f"❌ Health check failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Health check error: {e}")
    
    # Test OAuth redirect URI generation
    try:
        response = requests.get("https://mysaiu-app-977458188916.us-central1.run.app/callback-debug", timeout=10)
        if response.status_code == 200:
            print("✅ Debug callback route accessible")
        else:
            print(f"❌ Debug callback route failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Debug callback route error: {e}")

def show_next_steps():
    """Show what to do after deployment"""
    print("\n4. Next Steps:")
    print("-" * 40)
    
    print("✅ Your app is deployed to Cloud Run!")
    print()
    print("🔧 Now you need to:")
    print("1. Add the redirect URI to Google OAuth client:")
    print("   https://console.cloud.google.com/apis/credentials")
    print("   Add: https://mysaiu-app-977458188916.us-central1.run.app/callback")
    print()
    print("2. Test the OAuth flow:")
    print("   Visit: https://mysaiu-app-977458188916.us-central1.run.app/login")
    print()
    print("3. If you get errors, check the debug route:")
    print("   Visit: https://mysaiu-app-977458188916.us-central1.run.app/callback-debug")
    print()
    print("4. View logs if needed:")
    print("   gcloud logs read --service=mysaiu-app --limit=50")

if __name__ == '__main__':
    try:
        success = deploy_to_cloud_run()
        
        if success:
            check_deployment()
            show_next_steps()
        else:
            print("\n❌ Deployment failed!")
            print("Check the errors above and try again.")
        
    except Exception as e:
        print(f"\n❌ Deployment script failed: {e}")
        import traceback
        traceback.print_exc()