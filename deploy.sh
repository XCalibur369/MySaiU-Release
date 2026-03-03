#!/bin/bash

# Deployment script for GCP Cloud Run
# Make sure you've run setup-gcp.sh first and have gcloud CLI configured

# Configuration
PROJECT_ID=$(gcloud config get-value project)

if [ -z "$PROJECT_ID" ]; then
    echo "No project set in gcloud config. Please run 'gcloud init' first."
    exit 1
fi

echo "Using project: $PROJECT_ID"
REGION="us-central1"
SERVICE_NAME="mysaiu-app"
DB_INSTANCE_NAME="mysaiu-db"

echo "Deploying MySaiU application to Google Cloud Run..."

# Set the project
gcloud config set project $PROJECT_ID

# Get the Cloud SQL connection name
CONNECTION_NAME=$(gcloud sql instances describe $DB_INSTANCE_NAME --format="value(connectionName)")

echo "Using Cloud SQL connection: $CONNECTION_NAME"

# Build and deploy to Cloud Run
gcloud run deploy $SERVICE_NAME \
    --source . \
    --platform managed \
    --region $REGION \
    --allow-unauthenticated \
    --port 8080 \
    --memory 1Gi \
    --cpu 1 \
    --min-instances 1 \
    --max-instances 10 \
    --set-env-vars "FLASK_ENV=production,DB_NAME=Heimdall_Alpha,DB_USER=mysaiu_user,CLOUD_SQL_CONNECTION_NAME=$CONNECTION_NAME" \
    --add-cloudsql-instances $CONNECTION_NAME \
    --service-account "mysaiu-app@$PROJECT_ID.iam.gserviceaccount.com"

echo "Deployment complete!"
echo "Your application should be available at:"
gcloud run services describe $SERVICE_NAME --platform managed --region $REGION --format "value(status.url)"