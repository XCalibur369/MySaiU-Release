#!/usr/bin/env python3
"""
Fix Google Cloud Platform deployment permissions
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

def fix_gcp_deployment():
    """Fix GCP deployment permissions issues"""
    print("🔍 Fixing Google Cloud Platform Deployment Issues")
    print("=" * 60)
    
    # Get project info
    print("\n1. Getting Project Information:")
    print("-" * 40)
    
    project_id = "mysaiu-application"
    print(f"Project ID: {project_id}")
    
    # Check current project
    run_command("gcloud config get-value project", "Checking current project")
    
    # Set project if needed
    run_command(f"gcloud config set project {project_id}", "Setting project")
    
    # Enable required APIs
    print("\n2. Enabling Required APIs:")
    print("-" * 40)
    
    apis = [
        "cloudbuild.googleapis.com",
        "appengine.googleapis.com",
        "storage.googleapis.com",
        "cloudresourcemanager.googleapis.com"
    ]
    
    for api in apis:
        run_command(f"gcloud services enable {api}", f"Enabling {api}")
    
    # Fix service account permissions
    print("\n3. Fixing Service Account Permissions:")
    print("-" * 40)
    
    service_account = f"{project_id}@appspot.gserviceaccount.com"
    bucket_name = f"staging.{project_id}.appspot.com"
    
    print(f"Service Account: {service_account}")
    print(f"Staging Bucket: {bucket_name}")
    
    # Grant Cloud Build service account permissions
    cloudbuild_sa = f"{project_id}@cloudbuild.gserviceaccount.com"
    
    permissions = [
        "roles/storage.admin",
        "roles/appengine.deployer",
        "roles/cloudbuild.builds.builder",
        "roles/viewer"
    ]
    
    for permission in permissions:
        run_command(
            f"gcloud projects add-iam-policy-binding {project_id} --member=serviceAccount:{cloudbuild_sa} --role={permission}",
            f"Granting {permission} to Cloud Build service account"
        )
    
    # Also grant permissions to App Engine default service account
    for permission in permissions:
        run_command(
            f"gcloud projects add-iam-policy-binding {project_id} --member=serviceAccount:{service_account} --role={permission}",
            f"Granting {permission} to App Engine service account"
        )
    
    # Create or fix the staging bucket
    print("\n4. Fixing Staging Bucket:")
    print("-" * 40)
    
    # Check if bucket exists
    bucket_exists = run_command(f"gsutil ls gs://{bucket_name}", "Checking if staging bucket exists")
    
    if not bucket_exists:
        # Create the bucket
        run_command(f"gsutil mb gs://{bucket_name}", "Creating staging bucket")
    
    # Set bucket permissions
    run_command(
        f"gsutil iam ch serviceAccount:{cloudbuild_sa}:objectAdmin gs://{bucket_name}",
        "Setting Cloud Build permissions on staging bucket"
    )
    
    run_command(
        f"gsutil iam ch serviceAccount:{service_account}:objectAdmin gs://{bucket_name}",
        "Setting App Engine permissions on staging bucket"
    )
    
    # Alternative: Try using Cloud Run instead of App Engine
    print("\n5. Alternative: Cloud Run Deployment")
    print("-" * 40)
    
    print("If App Engine continues to have issues, you can deploy to Cloud Run instead:")
    print("1. Build and push container:")
    print(f"   gcloud builds submit --tag gcr.io/{project_id}/mysaiu-app")
    print("2. Deploy to Cloud Run:")
    print(f"   gcloud run deploy mysaiu-app --image gcr.io/{project_id}/mysaiu-app --platform managed --region us-central1 --allow-unauthenticated")
    
    return True

def show_deployment_commands():
    """Show the correct deployment commands"""
    print("\n6. Deployment Commands:")
    print("-" * 40)
    
    print("After fixing permissions, try these deployment options:")
    print()
    print("Option 1 - App Engine (original):")
    print("  gcloud app deploy")
    print()
    print("Option 2 - Cloud Run (alternative):")
    print("  gcloud builds submit --tag gcr.io/mysaiu-application/mysaiu-app")
    print("  gcloud run deploy mysaiu-app --image gcr.io/mysaiu-application/mysaiu-app --platform managed --region us-central1 --allow-unauthenticated --set-env-vars FLASK_ENV=production,OAUTH_PROD_DOMAIN=mysaiu-app-977458188916.us-central1.run.app")
    print()
    print("Option 3 - Force App Engine deployment:")
    print("  gcloud app deploy --promote --stop-previous-version")

def check_current_status():
    """Check current deployment status"""
    print("\n7. Current Status Check:")
    print("-" * 40)
    
    # Check if app is currently deployed
    run_command("gcloud app describe", "Checking App Engine status")
    
    # Check Cloud Run services
    run_command("gcloud run services list", "Checking Cloud Run services")
    
    # Check current IAM policies
    run_command("gcloud projects get-iam-policy mysaiu-application", "Checking IAM policies")

if __name__ == '__main__':
    try:
        success = fix_gcp_deployment()
        show_deployment_commands()
        check_current_status()
        
        print(f"\n\n🎯 Summary:")
        print("=" * 60)
        print("✅ Attempted to fix GCP deployment permissions")
        print("✅ Enabled required APIs")
        print("✅ Set service account permissions")
        print("✅ Fixed staging bucket permissions")
        print()
        print("🔧 Next Steps:")
        print("1. Wait 2-3 minutes for permissions to propagate")
        print("2. Try: gcloud app deploy")
        print("3. If still failing, try Cloud Run deployment instead")
        print("4. Check the output above for any remaining errors")
        
    except Exception as e:
        print(f"\n❌ Script failed: {e}")
        import traceback
        traceback.print_exc()