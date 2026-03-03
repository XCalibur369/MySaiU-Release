#!/bin/bash

# Service Account Setup Script
PROJECT_ID=$(gcloud config get-value project)

if [ -z "$PROJECT_ID" ]; then
    echo "No project set in gcloud config. Please run 'gcloud init' first."
    exit 1
fi

echo "Using project: $PROJECT_ID"
SERVICE_ACCOUNT_NAME="mysaiu-app"
SERVICE_ACCOUNT_EMAIL="$SERVICE_ACCOUNT_NAME@$PROJECT_ID.iam.gserviceaccount.com"

echo "Setting up service account for MySaiU application..."

# Set the project
gcloud config set project $PROJECT_ID

# Create service account
gcloud iam service-accounts create $SERVICE_ACCOUNT_NAME \
    --display-name "MySaiU Application Service Account" \
    --description "Service account for MySaiU Flask application"

# Grant necessary permissions
echo "Granting permissions..."

# Cloud SQL Client (to connect to database)
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member "serviceAccount:$SERVICE_ACCOUNT_EMAIL" \
    --role "roles/cloudsql.client"

# Secret Manager Secret Accessor (to read secrets)
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member "serviceAccount:$SERVICE_ACCOUNT_EMAIL" \
    --role "roles/secretmanager.secretAccessor"

# Cloud Run Invoker (for health checks)
gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member "serviceAccount:$SERVICE_ACCOUNT_EMAIL" \
    --role "roles/run.invoker"

echo "Service account setup complete!"
echo "Service account email: $SERVICE_ACCOUNT_EMAIL"