# Simple GCP Setup Guide for Beginners

Follow these steps exactly to deploy your Flask app to Google Cloud Platform.

## Step 1: Create Google Cloud Account (5 minutes)

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Sign in with your Google account
3. Accept terms and conditions
4. You'll get $300 free credits (no charges initially)

## Step 2: Create a Project (2 minutes)

1. Click the project dropdown at the top of the page
2. Click "New Project"
3. Project name: `MySaiU Application`
4. Click "Create"
5. **Write down your Project ID** (looks like `mysaiu-application-123456`)

## Step 3: Enable Billing (3 minutes)

1. In the left menu, click "Billing"
2. Click "Link a billing account"
3. Add your credit card (you won't be charged with free credits)
4. Complete the setup

## Step 4: Install Google Cloud CLI (10 minutes)

### For Windows:
1. Download from: https://cloud.google.com/sdk/docs/install
2. Run the installer
3. Open Command Prompt as Administrator
4. Run: `gcloud init`
5. Follow the prompts:
   - Login to your Google account (browser will open)
   - Select your project
   - Choose a default region: `us-central1-a`

### Verify it works:
```cmd
gcloud --version
gcloud auth list
```

## Step 5: Set Up Google OAuth (5 minutes)

1. In Google Cloud Console, go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth 2.0 Client IDs"
3. Choose "Web application"
4. Name: `MySaiU OAuth`
5. Authorized redirect URIs: `http://localhost:5000/auth/callback` (for now)
6. Click "Create"
7. **Copy the Client ID and Client Secret** - you'll need these!

## Step 6: Run Setup Scripts (15 minutes)

Open Command Prompt in your project folder and run:

```cmd
# Run the GCP setup (creates database, enables services)
setup-gcp.bat

# Run the service account setup (creates permissions)
setup-service-account.bat
```

**Important**: Save the database passwords that are displayed!

## Step 7: Update OAuth Credentials (2 minutes)

Replace the placeholder OAuth credentials with your real ones:

```cmd
echo your-actual-client-id | gcloud secrets versions add google-client-id --data-file=-
echo your-actual-client-secret | gcloud secrets versions add google-client-secret --data-file=-
```

## Step 8: Deploy Your App (10 minutes)

```cmd
deploy.bat
```

This will:
- Build your app in a container
- Upload it to Google Cloud
- Start your application
- Give you a public URL

## Step 9: Update OAuth Redirect URI (2 minutes)

1. Go back to Google Cloud Console > APIs & Services > Credentials
2. Edit your OAuth client
3. Add your new Cloud Run URL to authorized redirect URIs:
   - `https://your-app-url/auth/callback`
4. Save

## Step 10: Test Your App

Visit the URL provided after deployment. Your app should be live!

## If Something Goes Wrong

### Common Issues:

**"Project not found"**
- Run: `gcloud config set project YOUR_PROJECT_ID`

**"Billing not enabled"**
- Go to Google Cloud Console > Billing and link a payment method

**"Permission denied"**
- Make sure you ran `setup-service-account.bat`

**"Database connection failed"**
- Check that the Cloud SQL instance was created successfully
- Verify the database passwords were set correctly

### Get Help:
```cmd
# Check your current configuration
gcloud config list

# View your project
gcloud projects describe YOUR_PROJECT_ID

# Check if services are enabled
gcloud services list --enabled

# View logs from your app
gcloud run logs tail mysaiu-app --region us-central1
```

## Costs

With the free tier and $300 credits:
- **Cloud Run**: Free for first 2 million requests/month
- **Cloud SQL**: ~$7/month for smallest instance
- **Secret Manager**: Free for first 6 secrets

Your app should run for months without charges!

## Next Steps

Once deployed:
1. Test all features of your app
2. Set up a custom domain (optional)
3. Configure monitoring and alerts
4. Set up automated backups

That's it! Your Flask app is now running on Google Cloud Platform with a professional setup including managed database, secrets management, and auto-scaling.