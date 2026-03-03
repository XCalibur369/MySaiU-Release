@echo off
REM Deployment script for GCP Cloud Run (Windows)

echo Getting current project configuration...
for /f "tokens=*" %%i in ('gcloud config get-value project 2^>nul') do set PROJECT_ID=%%i

if "%PROJECT_ID%"=="" (
    echo No project set in gcloud config. Please run 'gcloud init' first.
    pause
    exit /b 1
)

echo Using project: %PROJECT_ID%

set REGION=us-central1
set SERVICE_NAME=mysaiu-app
set DB_INSTANCE_NAME=mysaiu-db

echo Deploying MySaiU application to Google Cloud Run...

REM Get the Cloud SQL connection name
for /f "tokens=*" %%i in ('gcloud sql instances describe %DB_INSTANCE_NAME% --format="value(connectionName)" 2^>nul') do set CONNECTION_NAME=%%i

if "%CONNECTION_NAME%"=="" (
    echo Could not get Cloud SQL connection name. Make sure the database instance exists.
    pause
    exit /b 1
)

echo Using Cloud SQL connection: %CONNECTION_NAME%

REM Build and deploy to Cloud Run
echo Building and deploying application...
gcloud run deploy %SERVICE_NAME% --source . --platform managed --region %REGION% --allow-unauthenticated --port 8080 --memory 1Gi --cpu 1 --min-instances 1 --max-instances 10 --set-env-vars "FLASK_ENV=production,DB_NAME=Heimdall_Alpha,DB_USER=mysaiu_user,CLOUD_SQL_CONNECTION_NAME=%CONNECTION_NAME%" --add-cloudsql-instances %CONNECTION_NAME% --service-account "mysaiu-app@%PROJECT_ID%.iam.gserviceaccount.com"

if %ERRORLEVEL% neq 0 (
    echo Deployment failed!
    pause
    exit /b 1
)

echo.
echo Deployment complete!
echo Your application should be available at:
for /f "tokens=*" %%i in ('gcloud run services describe %SERVICE_NAME% --platform managed --region %REGION% --format="value(status.url)" 2^>nul') do echo %%i

echo.
pause