# MySaiU GCP Deployment Guide

This guide will walk you through deploying your Flask application to Google Cloud Platform using Cloud Run and Cloud SQL.

## Prerequisites

1. **Google Cloud Account** with billing enabled
2. **Google Cloud SDK (gcloud CLI)** installed and configured
3. **Docker** installed (for local testing)
4. **Git** for version control

## Step 1: Initial GCP Setup

### 1.1 Create a GCP Project
```bash
# Create a new project (replace with your desired project ID)
gcloud projects create your-project-id-here --name="MySaiU Application"

# Set as default project
gcloud config set project your-project-id-here
```

### 1.2 Enable Billing
- Go to [Google Cloud Console](https://console.cloud.google.com)
- Navigate to Billing and link a billing account to your project

### 1.3 Run Setup Scripts
```bash
# Make scripts executable
chmod +x setup-gcp.sh setup-service-account.sh deploy.sh

# Update PROJECT_ID in all scripts first!
# Edit setup-gcp.sh, setup-service-account.sh, and deploy.sh
# Replace "your-project-id-here" with your actual project ID

# Run the GCP setup
./setup-gcp.sh

# Run the service account setup
./setup-service-account.sh
```

## Step 2: Configure Secrets

### 2.1 Update Google OAuth Credentials
```bash
# Update your Google OAuth credentials in Secret Manager
echo -n "your-actual-google-client-id" | gcloud secrets versions add google-client-id --data-file=-
echo -n "your-actual-google-client-secret" | gcloud secrets versions add google-client-secret --data-file=-
```

### 2.2 Update OAuth Redirect URIs
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Navigate to APIs & Services > Credentials
3. Edit your OAuth 2.0 Client ID
4. Add your Cloud Run URL to authorized redirect URIs:
   - `https://your-service-url/auth/callback`

## Step 3: Database Migration

### 3.1 Export Local Database (if you have existing data)
```bash
# Export your local database
mysqldump -u root -p Heimdall_Alpha > database_backup.sql
```

### 3.2 Import to Cloud SQL
```bash
# Upload to Cloud Storage bucket first
gsutil mb gs://your-project-id-database-backup
gsutil cp database_backup.sql gs://your-project-id-database-backup/

# Import to Cloud SQL
gcloud sql import sql mysaiu-db gs://your-project-id-database-backup/database_backup.sql --database=Heimdall_Alpha
```

## Step 4: Deploy Application

### 4.1 Test Locally with Docker
```bash
# Build the Docker image
docker build -t mysaiu-app .

# Run locally (make sure to set environment variables)
docker run -p 8080:8080 \
  -e FLASK_ENV=development \
  -e DB_HOST=your-local-db-host \
  -e DB_USER=root \
  -e DB_PASSWORD=your-password \
  -e DB_NAME=Heimdall_Alpha \
  -e GOOGLE_CLIENT_ID=your-client-id \
  -e GOOGLE_CLIENT_SECRET=your-client-secret \
  mysaiu-app
```

### 4.2 Deploy to Cloud Run
```bash
# Run the deployment script
./deploy.sh
```

## Step 5: Post-Deployment Configuration

### 5.1 Set Up Custom Domain (Optional)
```bash
# Map a custom domain
gcloud run domain-mappings create --service mysaiu-app --domain your-domain.com --region us-central1
```

### 5.2 Configure SSL Certificate
Cloud Run automatically provides SSL certificates for custom domains.

### 5.3 Set Up Monitoring
```bash
# Enable Cloud Monitoring
gcloud services enable monitoring.googleapis.com

# Set up uptime checks in the Cloud Console
```

## Step 6: Environment Variables Reference

### Production Environment Variables (set in Cloud Run)
- `FLASK_ENV=production`
- `GOOGLE_CLOUD_PROJECT=your-project-id`
- `DB_NAME=Heimdall_Alpha`
- `DB_USER=mysaiu_user`
- `CLOUD_SQL_CONNECTION_NAME=your-project:region:instance-name`

### Secrets (stored in Secret Manager)
- `secret-key`: Flask secret key
- `db-password`: Database password
- `google-client-id`: Google OAuth client ID
- `google-client-secret`: Google OAuth client secret

## Step 7: Maintenance and Updates

### 7.1 Deploy Updates
```bash
# Simply run the deploy script again
./deploy.sh
```

### 7.2 View Logs
```bash
# View application logs
gcloud run logs tail mysaiu-app --region us-central1
```

### 7.3 Scale the Application
```bash
# Update scaling settings
gcloud run services update mysaiu-app \
  --region us-central1 \
  --min-instances 2 \
  --max-instances 20
```

## Troubleshooting

### Common Issues

1. **Database Connection Errors**
   - Check Cloud SQL instance is running
   - Verify service account has `cloudsql.client` role
   - Ensure Cloud SQL connection name is correct

2. **OAuth Errors**
   - Verify redirect URIs in Google Cloud Console
   - Check OAuth credentials in Secret Manager
   - Ensure domain is authorized

3. **Permission Errors**
   - Verify service account has necessary roles
   - Check IAM permissions in Cloud Console

### Useful Commands
```bash
# Check service status
gcloud run services describe mysaiu-app --region us-central1

# View service account permissions
gcloud projects get-iam-policy your-project-id

# Test database connection
gcloud sql connect mysaiu-db --user=mysaiu_user

# View secrets
gcloud secrets list
```

## Cost Optimization

1. **Use minimum instances**: Set `--min-instances 0` for development
2. **Right-size resources**: Start with 1 CPU and 1Gi memory
3. **Use Cloud SQL proxy**: More efficient than public IP connections
4. **Monitor usage**: Use Cloud Monitoring to track resource usage

## Security Best Practices

1. **Use service accounts**: Never use personal credentials
2. **Principle of least privilege**: Grant minimal necessary permissions
3. **Rotate secrets regularly**: Update passwords and keys periodically
4. **Enable audit logging**: Track access and changes
5. **Use VPC**: Consider VPC for additional network security

Your application should now be successfully deployed to Google Cloud Platform!