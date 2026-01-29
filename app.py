from flask import Flask, render_template, session, request
from authlib.integrations.flask_client import OAuth
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta, time, date
from models import db, User, LunchBatch, LunchBatchMember, Course, CourseStudent, CourseInstructor, Staff
import pymysql

from Bifrost.admin_routes import admin_bp
from Bifrost.staff_routes import staff_bp
from Bifrost.student_routes import student_bp
from Bifrost.auth_routes import auth_bp


# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-here')

# Get database configuration from environment variables
DB_USER = os.getenv('DB_USER', 'root')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '3306')
DB_NAME = os.getenv('DB_NAME', 'Heimdall_Alpha')

# MySQL Database Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Add headers for external access
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# Initialize extensions
db.init_app(app)
oauth = OAuth(app)

# Google OAuth Configuration
google = oauth.register(
    name='google',
    client_id=os.getenv('GOOGLE_CLIENT_ID'),
    client_secret=os.getenv('GOOGLE_CLIENT_SECRET'),
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={
        'scope': 'openid email profile'
    }
)

# Import blueprints

# Store OAuth instance for blueprint access
app.extensions['authlib.integrations.flask_client'] = oauth

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp, url_prefix='/admin')
app.register_blueprint(staff_bp, url_prefix='/staff')
app.register_blueprint(student_bp, url_prefix='/student')

# Auto-login from remember me cookie
@app.before_request
def check_remember_me():
    """Check for remember me cookie and auto-login user"""
    # Skip for auth routes and static files
    if request.endpoint and (
        request.endpoint.startswith('auth.') or 
        request.endpoint.startswith('static') or
        'user_email' in session
    ):
        return
    
    # Try to login from remember me cookie
    from Bifrost.auth_routes import verify_remember_me_cookie
    verify_remember_me_cookie()

# Simple cleanup on request - only check for auth routes to improve performance
@app.before_request
def minimal_request_handler():
    """Minimal request handler for performance"""
    # Skip for static files to avoid unnecessary processing
    if request.endpoint and request.endpoint.startswith('static'):
        return

# Main routes
@app.route('/')
def landing():
    return render_template('landing.html')

def init_db():
    """Initialize database with admin user"""
    # First, create the database if it doesn't exist
    try:
        connection = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            port=int(DB_PORT)
        )
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
        connection.commit()
        cursor.close()
        connection.close()
        print(f"Database '{DB_NAME}' ready")
    except Exception as e:
        print(f"Error creating database: {str(e)}")
        raise
    
    # Now initialize tables and admin user
    with app.app_context():
        db.create_all()
        
        # Check if admin user exists
        admin_user = User.query.filter_by(email='abhinav.k-28@scds.saiuniversity.edu.in').first()
        if not admin_user:
            admin_user = User(
                email='abhinav.k-28@scds.saiuniversity.edu.in',
                role='admin'
            )
            db.session.add(admin_user)
            db.session.commit()
            print("Admin user created successfully!")

def reset_daily_checkin_status():
    """Reset all check-in statuses to pending for a new day"""
    with app.app_context():
        try:
            current_date = date.today()
            
            # Find all members who were checked in on previous days
            members_to_reset = LunchBatchMember.query.filter(
                LunchBatchMember.status == 'checked_in',
                db.func.date(LunchBatchMember.checked_in_at) < current_date
            ).all()
            
            if members_to_reset:
                print(f"[DAILY_RESET] Resetting {len(members_to_reset)} check-in statuses from previous days")
                for member in members_to_reset:
                    member.status = 'pending'
                    member.checked_in_at = None
                
                db.session.commit()
                print(f"[DAILY_RESET] Successfully reset check-in statuses")
            else:
                print("[DAILY_RESET] No check-in statuses to reset")
                
        except Exception as e:
            print(f"[DAILY_RESET] Error resetting check-in statuses: {str(e)}")
            db.session.rollback()

def cleanup_expired_add_drop_batches():
    """Delete add/drop batches older than 2 weeks"""
    with app.app_context():
        try:
            current_datetime = datetime.now()
            two_weeks_ago = current_datetime - timedelta(weeks=2)
            
            # Find expired add/drop batches
            expired_batches = LunchBatch.query.filter(
                LunchBatch.is_add_drop == True,
                LunchBatch.created_at < two_weeks_ago
            ).all()
            
            if expired_batches:
                print(f"[CLEANUP] Found {len(expired_batches)} expired add/drop batches to delete")
                for expired_batch in expired_batches:
                    age_days = (current_datetime - expired_batch.created_at).days
                    print(f"[CLEANUP] Deleting expired add/drop batch: {expired_batch.batch_name} (age: {age_days} days)")
                    db.session.delete(expired_batch)  # Cascade delete members
                
                db.session.commit()
                print(f"[CLEANUP] Successfully deleted {len(expired_batches)} expired add/drop batches")
            else:
                print("[CLEANUP] No expired add/drop batches found")
                
        except Exception as e:
            print(f"[CLEANUP] Error during add/drop batch cleanup: {str(e)}")
            db.session.rollback()

# Daily status reset
@app.before_request
def daily_status_reset():
    """Handle daily check-in status reset"""
    # Skip for static files and auth routes
    if request.endpoint and (
        request.endpoint.startswith('static') or 
        request.endpoint.startswith('auth.')
    ):
        return
    
    # Only check once per hour to avoid excessive database calls
    last_check_key = 'last_daily_reset_check'
    current_hour = datetime.now().replace(minute=0, second=0, microsecond=0)
    
    if last_check_key not in session or session[last_check_key] != current_hour.isoformat():
        reset_daily_checkin_status()
        cleanup_expired_add_drop_batches()
        session[last_check_key] = current_hour.isoformat()

if __name__ == '__main__':
    print("Starting MySaiU application...")
    init_db()
    print("Database initialized, starting Flask server...")
    app.run(host='0.0.0.0', port=5000, debug=True)
