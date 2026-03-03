#!/bin/bash

# GCP Setup Script
# Run this after setting up gcloud CLI and authenticating

# Get the current project ID from gcloud config
PROJECT_ID=$(gcloud config get-value project)

if [ -z "$PROJECT_ID" ]; then
    echo "No project set in gcloud config. Please run 'gcloud init' first."
    exit 1
fi

echo "Using project: $PROJECT_ID"
read -p "Is this correct? (y/n): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Please run 'gcloud config set project YOUR_PROJECT_ID' first"
    exit 1
fi
REGION="us-central1"
DB_INSTANCE_NAME="mysaiu-db"
DB_NAME="Heimdall_Alpha"
DB_USER="mysaiu_user"

echo "Setting up GCP project: $PROJECT_ID"

# Set the project
gcloud config set project $PROJECT_ID

# Enable required APIs
echo "Enabling required APIs..."
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable sqladmin.googleapis.com
gcloud services enable secretmanager.googleapis.com
gcloud services enable containerregistry.googleapis.com

# Create Cloud SQL instance (MySQL 8.0)
echo "Creating Cloud SQL instance..."
gcloud sql instances create $DB_INSTANCE_NAME \
    --database-version=MYSQL_8_0 \
    --tier=db-f1-micro \
    --region=$REGION \
    --root-password="$(openssl rand -base64 32)"

# Create database
echo "Creating database..."
gcloud sql databases create $DB_NAME --instance=$DB_INSTANCE_NAME

# Create database user
echo "Creating database user..."
DB_PASSWORD=$(openssl rand -base64 32)
gcloud sql users create $DB_USER \
    --instance=$DB_INSTANCE_NAME \
    --password=$DB_PASSWORD

echo "Database password: $DB_PASSWORD"
echo "Please save this password securely!"

# Create secrets in Secret Manager
echo "Creating secrets..."
echo -n "$(openssl rand -base64 32)" | gcloud secrets create secret-key --data-file=-
echo -n "$DB_PASSWORD" | gcloud secrets create db-password --data-file=-
echo -n "your-google-client-id" | gcloud secrets create google-client-id --data-file=-
echo -n "your-google-client-secret" | gcloud secrets create google-client-secret --data-file=-

echo "Setup complete!"
echo "Next steps:"
echo "1. Update your Google OAuth credentials in Secret Manager"
echo "2. Build and deploy your application"
echo "3. Configure Cloud SQL connection in your app"