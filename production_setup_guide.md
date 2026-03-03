# Production OAuth Setup Guide

## 🚀 Setting Up OAuth for Production

Your OAuth redirect URI system is already built and ready for production. Here's how to configure it:

### 1. Production Environment Variables

Set these environment variables in your production deployment:

```bash
# Required: Set environment to production
FLASK_ENV=production

# Required: Your production domain (replace with your actual domain)
OAUTH_PROD_DOMAIN=yourdomain.com

# Optional: Force HTTPS (default: true in production)
OAUTH_PROD_FORCE_HTTPS=true

# Optional: Enable detailed logging
OAUTH_LOG_URI_GENERATION=true

# Google OAuth credentials (same as development)
GOOGLE_CLIENT_ID=226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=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

# Production database configuration
DB_USER=your_prod_db_user
DB_PASSWORD=your_prod_db_password
DB_HOST=your_prod_db_host
DB_NAME=your_prod_db_name
```

### 2. What the System Will Generate

With `OAUTH_PROD_DOMAIN=yourdomain.com`, the system will automatically generate:

```
https://yourdomain.com/callback
```

### 3. Google Cloud Console Configuration

Add this production redirect URI to your Google OAuth client:

1. Go to: https://console.cloud.google.com/
2. Navigate to: **APIs & Services → Credentials**
3. Find your OAuth 2.0 Client ID: `226750197422-cr5alkokkhr5kfcmc5tv4u9d5umf0fpl.apps.googleusercontent.com`
4. Click **"Edit"**
5. In **"Authorized redirect URIs"**, add:
   ```
   https://yourdomain.com/callback
   ```
   (Replace `yourdomain.com` with your actual domain)

6. Keep your development URI too:
   ```
   http://localhost:5000/callback
   ```

7. **Save** and wait 2-3 minutes

### 4. Multiple Domains (Optional)

If you have multiple production domains, use:

```bash
OAUTH_PROD_DOMAINS=yourdomain.com,www.yourdomain.com,api.yourdomain.com
```

This will generate redirect URIs for all domains:
- `https://yourdomain.com/callback`
- `https://www.yourdomain.com/callback`
- `https://api.yourdomain.com/callback`

### 5. Custom HTTPS Port (Optional)

If you use a custom HTTPS port:

```bash
OAUTH_PROD_HTTPS_PORT=8443
```

This will generate: `https://yourdomain.com:8443/callback`

### 6. Deployment Examples

#### Google App Engine (app.yaml)
```yaml
env_variables:
  FLASK_ENV: production
  OAUTH_PROD_DOMAIN: your-app-id.appspot.com
  OAUTH_PROD_FORCE_HTTPS: true
  GOOGLE_CLIENT_ID: your_client_id
  GOOGLE_CLIENT_SECRET: your_client_secret
```

#### Docker Environment
```bash
docker run -e FLASK_ENV=production \
           -e OAUTH_PROD_DOMAIN=yourdomain.com \
           -e OAUTH_PROD_FORCE_HTTPS=true \
           -e GOOGLE_CLIENT_ID=your_client_id \
           -e GOOGLE_CLIENT_SECRET=your_client_secret \
           your-app
```

#### Heroku
```bash
heroku config:set FLASK_ENV=production
heroku config:set OAUTH_PROD_DOMAIN=yourapp.herokuapp.com
heroku config:set OAUTH_PROD_FORCE_HTTPS=true
heroku config:set GOOGLE_CLIENT_ID=your_client_id
heroku config:set GOOGLE_CLIENT_SECRET=your_client_secret
```

### 7. Testing Production Configuration

To test what URI will be generated for your domain:

```python
import os
os.environ['FLASK_ENV'] = 'production'
os.environ['OAUTH_PROD_DOMAIN'] = 'yourdomain.com'

from app import create_app
app = create_app()

with app.app_context():
    from Bifrost.auth_routes import get_dynamic_redirect_uri
    uri = get_dynamic_redirect_uri()
    print(f"Production URI: {uri}")
```

### 8. Security Features

The production configuration automatically:

✅ **Enforces HTTPS** - All production URIs use HTTPS  
✅ **Validates domains** - Only configured domains are allowed  
✅ **Rejects HTTP** - HTTP schemes are blocked in production  
✅ **Validates certificates** - HTTPS availability is checked  

### 9. Troubleshooting

#### Common Issues:

**"redirect_uri_mismatch" in production:**
- Check that your `OAUTH_PROD_DOMAIN` matches your actual domain
- Ensure the generated URI is added to Google OAuth client
- Wait 2-3 minutes after updating Google OAuth client

**"HTTPS required" errors:**
- Ensure your production server has HTTPS configured
- Check that `OAUTH_PROD_FORCE_HTTPS=true`
- Verify SSL certificates are valid

**URI not generating correctly:**
- Check that `FLASK_ENV=production` is set
- Verify `OAUTH_PROD_DOMAIN` is your actual domain
- Check application logs for OAuth URI Manager messages

### 10. Example Production URIs

| Domain | Generated URI |
|--------|---------------|
| `myapp.com` | `https://myapp.com/callback` |
| `www.myapp.com` | `https://www.myapp.com/callback` |
| `myapp.herokuapp.com` | `https://myapp.herokuapp.com/callback` |
| `my-app.appspot.com` | `https://my-app.appspot.com/callback` |

## 🎯 Quick Setup Checklist

- [ ] Set `FLASK_ENV=production`
- [ ] Set `OAUTH_PROD_DOMAIN=yourdomain.com`
- [ ] Deploy to production
- [ ] Add `https://yourdomain.com/callback` to Google OAuth client
- [ ] Test OAuth login
- [ ] Monitor logs for any issues

Your OAuth redirect URI system is production-ready! 🚀