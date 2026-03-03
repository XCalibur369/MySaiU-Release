@echo off
REM Service Account Setup Script for Windows

echo Getting current project configuration...
for /f "tokens=*" %%i in ('gcloud config get-value project 2^>nul') do set PROJECT_ID=%%i

if "%PROJECT_ID%"=="" (
    echo No project set in gcloud config. Please run 'gcloud init' first.
    pause
    exit /b 1
)

echo Using project: %PROJECT_ID%

set SERVICE_ACCOUNT_NAME=mysaiu-app
set SERVICE_ACCOUNT_EMAIL=%SERVICE_ACCOUNT_NAME%@%PROJECT_ID%.iam.gserviceaccount.com

echo Setting up service account for MySaiU application...

REM Create service account
gcloud iam service-accounts create %SERVICE_ACCOUNT_NAME% --display-name="MySaiU Application Service Account" --description="Service account for MySaiU Flask application"

if %ERRORLEVEL% neq 0 (
    echo Failed to create service account
    pause
    exit /b 1
)

REM Grant necessary permissions
echo Granting permissions...

REM Cloud SQL Client (to connect to database)
gcloud projects add-iam-policy-binding %PROJECT_ID% --member="serviceAccount:%SERVICE_ACCOUNT_EMAIL%" --role="roles/cloudsql.client"

REM Secret Manager Secret Accessor (to read secrets)
gcloud projects add-iam-policy-binding %PROJECT_ID% --member="serviceAccount:%SERVICE_ACCOUNT_EMAIL%" --role="roles/secretmanager.secretAccessor"

REM Cloud Run Invoker (for health checks)
gcloud projects add-iam-policy-binding %PROJECT_ID% --member="serviceAccount:%SERVICE_ACCOUNT_EMAIL%" --role="roles/run.invoker"

echo.
echo Service account setup complete!
echo Service account email: %SERVICE_ACCOUNT_EMAIL%
echo.
echo Next step: Run deploy.bat to deploy your application
pause