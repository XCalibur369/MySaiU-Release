@echo off
REM GCP Setup Script for Windows
REM Run this after setting up gcloud CLI and authenticating

echo Getting current project configuration...
for /f "tokens=*" %%i in ('gcloud config get-value project 2^>nul') do set PROJECT_ID=%%i

if "%PROJECT_ID%"=="" (
    echo No project set in gcloud config. Please run 'gcloud init' first.
    pause
    exit /b 1
)

echo Using project: %PROJECT_ID%
set /p CONFIRM="Is this correct? (y/n): "
if /i not "%CONFIRM%"=="y" (
    echo Please run 'gcloud config set project YOUR_PROJECT_ID' first
    pause
    exit /b 1
)

set REGION=us-central1
set DB_INSTANCE_NAME=mysaiu-db
set DB_NAME=Heimdall_Alpha
set DB_USER=mysaiu_user

echo Setting up GCP project: %PROJECT_ID%

REM Enable required APIs
echo Enabling required APIs...
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable sqladmin.googleapis.com
gcloud services enable secretmanager.googleapis.com
gcloud services enable containerregistry.googleapis.com

echo APIs enabled successfully!

REM Generate a random password for root
echo Generating secure passwords...
set ROOT_PASSWORD=%RANDOM%%RANDOM%%RANDOM%
set DB_PASSWORD=%RANDOM%%RANDOM%%RANDOM%

REM Create Cloud SQL instance (MySQL 8.0)
echo Creating Cloud SQL instance (this may take several minutes)...
gcloud sql instances create %DB_INSTANCE_NAME% --database-version=MYSQL_8_0 --tier=db-f1-micro --region=%REGION% --root-password=%ROOT_PASSWORD%

if %ERRORLEVEL% neq 0 (
    echo Failed to create Cloud SQL instance
    pause
    exit /b 1
)

REM Create database
echo Creating database...
gcloud sql databases create %DB_NAME% --instance=%DB_INSTANCE_NAME%

REM Create database user
echo Creating database user...
gcloud sql users create %DB_USER% --instance=%DB_INSTANCE_NAME% --password=%DB_PASSWORD%

echo Database password: %DB_PASSWORD%
echo Root password: %ROOT_PASSWORD%
echo IMPORTANT: Please save these passwords securely!

REM Create secrets in Secret Manager
echo Creating secrets in Secret Manager...
echo %RANDOM%%RANDOM%%RANDOM% | gcloud secrets create secret-key --data-file=-
echo %DB_PASSWORD% | gcloud secrets create db-password --data-file=-
echo your-google-client-id | gcloud secrets create google-client-id --data-file=-
echo your-google-client-secret | gcloud secrets create google-client-secret --data-file=-

echo.
echo Setup complete!
echo.
echo IMPORTANT - Save these details:
echo Database Root Password: %ROOT_PASSWORD%
echo Database User Password: %DB_PASSWORD%
echo.
echo Next steps:
echo 1. Update your Google OAuth credentials in Secret Manager
echo 2. Run setup-service-account.bat
echo 3. Build and deploy your application with deploy.bat
echo.
pause