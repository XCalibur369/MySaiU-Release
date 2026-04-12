from flask import Flask, render_template, session, request
from authlib.integrations.flask_client import OAuth
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta, time, date
from models import db, User, LunchBatch, LunchBatchMember, Course, CourseStudent, CourseInstructor, Staff
import pymysql
from config import get_config
from oauth_uri_manager import create_oauth_uri_manager, OAuthURIManager

from Bifrost.admin_routes import admin_bp
from Bifrost.staff_routes import staff_bp
from Bifrost.student_routes import student_bp
from Bifrost.auth_routes import auth_bp

# Load environment variables only in development
if os.getenv('FLASK_ENV') != 'production':
    load_dotenv()

def create_app():
    """Application factory pattern"""
    app = Flask(__name__)
    
    # Load configuration based on environment (after env vars are loaded)
    env = os.getenv('FLASK_ENV', 'development')
    config_obj = get_config(env)
    app.config.from_object(config_obj)
    
    # Initialize extensions
    db.init_app(app)
    oauth = OAuth(app)
    
    # Google OAuth Configuration
    google_client_id = getattr(app.config, 'GOOGLE_CLIENT_ID', None) or os.getenv('GOOGLE_CLIENT_ID')
    google_client_secret = getattr(app.config, 'GOOGLE_CLIENT_SECRET', None) or os.getenv('GOOGLE_CLIENT_SECRET')
    
    if google_client_id and google_client_secret:
        google = oauth.register(
            name='google',
            client_id=google_client_id,
            client_secret=google_client_secret,
            server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
            client_kwargs={
                'scope': 'openid email profile'
            }
        )
    
    # Store OAuth instance for blueprint access
    app.extensions['authlib.integrations.flask_client'] = oauth
    
    # Initialize OAuth URI Manager for dynamic redirect URI generation
    try:
        oauth_uri_manager = create_oauth_uri_manager(app)
        app.extensions['oauth_uri_manager'] = oauth_uri_manager
        
        # Log configuration summary if enabled
        if oauth_uri_manager.config.OAUTH_LOG_URI_GENERATION:
            print("OAuth URI Manager initialized successfully")
            print(oauth_uri_manager.get_configuration_summary())
    except Exception as e:
        print(f"Warning: Failed to initialize OAuth URI Manager: {e}")
        print("OAuth will fall back to hardcoded redirect URIs")
        # Don't store a failed manager in extensions
        app.extensions['oauth_uri_manager'] = None
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(staff_bp, url_prefix='/staff')
    app.register_blueprint(student_bp, url_prefix='/student')

    # Run migrations on every startup
    with app.app_context():
        from sqlalchemy import text
        print("🔧 Running startup migrations...")

        try:
            with db.engine.connect() as conn:
                # Add session_number column if missing
                try:
                    conn.execute(text(
                        'ALTER TABLE course_attendance_sessions '
                        'ADD COLUMN session_number INT NOT NULL DEFAULT 1'
                    ))
                    conn.commit()
                    print("✅ Migration: added session_number column")
                except Exception as e:
                    print(f"   session_number column: {e}")
                    conn.rollback()

                # Drop old (course_code, date) unique constraint
                try:
                    conn.execute(text(
                        'ALTER TABLE course_attendance_sessions '
                        'DROP INDEX unique_course_date_session'
                    ))
                    conn.commit()
                    print("✅ Migration: dropped unique_course_date_session")
                except Exception as e:
                    print(f"   drop old constraint: {e}")
                    conn.rollback()

                # Add new (course_code, date, session_number) unique constraint
                try:
                    conn.execute(text(
                        'ALTER TABLE course_attendance_sessions '
                        'ADD CONSTRAINT unique_course_date_session_num '
                        'UNIQUE (course_code, `date`, session_number)'
                    ))
                    conn.commit()
                    print("✅ Migration: added unique_course_date_session_num")
                except Exception as e:
                    print(f"   add new constraint: {e}")
                    conn.rollback()

        except Exception as e:
            print(f"❌ Migration failed to connect: {e}")

    return app

app = create_app()

# Add headers for external access
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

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

@app.route('/health')
def health_check():
    """Health check endpoint for Cloud Run"""
    try:
        # Test database connection with proper SQLAlchemy syntax
        from sqlalchemy import text
        with app.app_context():
            db.session.execute(text('SELECT 1'))
        return {'status': 'healthy', 'database': 'connected'}, 200
    except Exception as e:
        return {'status': 'unhealthy', 'error': str(e)}, 500

@app.route('/debug-config')
def debug_config():
    """Debug configuration endpoint"""
    import os
    config_info = {
        'flask_env': os.getenv('FLASK_ENV'),
        'debug': app.config.get('DEBUG'),
        'database_uri': app.config.get('SQLALCHEMY_DATABASE_URI', 'Not set')[:50] + '...',
        'google_client_id': app.config.get('GOOGLE_CLIENT_ID', 'Not set')[:20] + '...',
        'cloud_sql_connection': os.getenv('CLOUD_SQL_CONNECTION_NAME'),
        'db_user': os.getenv('DB_USER'),
        'db_name': os.getenv('DB_NAME'),
        'environment_vars': {
            'FLASK_ENV': os.getenv('FLASK_ENV'),
            'OAUTH_PROD_DOMAIN': os.getenv('OAUTH_PROD_DOMAIN'),
            'CLOUD_SQL_CONNECTION_NAME': os.getenv('CLOUD_SQL_CONNECTION_NAME'),
        }
    }
    return config_info

@app.route('/init-db')
def init_db_endpoint():
    """Initialize database tables manually"""
    try:
        print("Manual database initialization requested...")
        db.create_all()
        
        # Create only the correct admin user
        admin_email = 'abhinav.k-28@scds.saiuniversity.edu.in'
        admin_user = User.query.filter_by(email=admin_email).first()
        
        created_users = []
        if not admin_user:
            admin_user = User(email=admin_email, role='admin')
            db.session.add(admin_user)
            created_users.append(admin_email)
        
        incorrect_user = User.query.filter_by(email = 'mohan.abhinav.kumar@gmail.com').first()
        if incorrect_user:
            db.session.delete(incorrect_user)
            print("Removed incorrect user: mohan.abhinav.kumar@gmail.com")
        
        db.session.commit()
        
        total_users = User.query.count()
        all_users = User.query.all()
        user_list = [{'email': user.email, 'role': user.role} for user in all_users]
        
        return {
            'status': 'success',
            'message': 'Database initialized successfully',
            'tables_created': True,
            'users_created': created_users,
            'total_users': total_users,
            'all_users': user_list,
            'database_type': 'Cloud SQL (Production)'
        }
        
    except Exception as e:
        return {
            'status': 'error',
            'message': str(e),
            'tables_created': False
        }, 500

@app.route('/add-user/<email>/<role>')
def add_user_endpoint(email, role):
    """Add a user with specified role"""
    try:
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        
        if existing_user:
            # Update existing user's role
            old_role = existing_user.role
            existing_user.role = role
            db.session.commit()
            
            return {
                'status': 'success',
                'message': f'User role updated from {old_role} to {role}',
                'user': {'email': email, 'role': role},
                'action': 'updated'
            }
        else:
            # Create new user
            new_user = User(email=email, role=role)
            db.session.add(new_user)
            db.session.commit()
            
            return {
                'status': 'success',
                'message': f'User created successfully',
                'user': {'email': email, 'role': role},
                'action': 'created'
            }
            
    except Exception as e:
        return {
            'status': 'error',
            'message': str(e)
        }, 500

@app.route('/init-db')
def init_database():
    """Initialize database tables and admin user - alias kept for compatibility"""
    return init_db_endpoint()

def init_db():
    """Initialize database with admin user"""
    # Get database configuration from app config
    config_obj = app.config
    
    # Extract connection details for database creation
    db_uri = config_obj['SQLALCHEMY_DATABASE_URI']
    
    # For Cloud SQL, we don't need to create the database manually
    # as it should already exist
    if 'unix_socket' not in db_uri:
        # Only try to create database for local development
        try:
            # Parse connection string to get individual components
            if 'mysql+pymysql://' in db_uri:
                # Extract components for local MySQL
                import re
                match = re.match(r'mysql\+pymysql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)', db_uri)
                if match:
                    db_user, db_password, db_host, db_port, db_name = match.groups()
                    
                    connection = pymysql.connect(
                        host=db_host,
                        user=db_user,
                        password=db_password,
                        port=int(db_port)
                    )
                    cursor = connection.cursor()
                    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
                    connection.commit()
                    cursor.close()
                    connection.close()
                    print(f"Database '{db_name}' ready")
        except Exception as e:
            print(f"Note: Could not create database (this is normal for Cloud SQL): {str(e)}")
    
    # Now initialize tables and admin user
    with app.app_context():
        try:
            print("Creating database tables...")
            db.create_all()
            print("✅ Database tables created successfully")

            # Migration: add session_number to course_attendance_sessions if missing
            try:
                from sqlalchemy import text, inspect
                inspector = inspect(db.engine)
                cols = [c['name'] for c in inspector.get_columns('course_attendance_sessions')]
                if 'session_number' not in cols:
                    db.session.execute(text(
                        'ALTER TABLE course_attendance_sessions '
                        'ADD COLUMN session_number INT NOT NULL DEFAULT 1'
                    ))
                    db.session.commit()
                    print("✅ Migration: added session_number column")
            except Exception as me:
                print(f"Migration note: {me}")
            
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
            
            # Remove incorrect user if it exists
            incorrect_user = User.query.filter_by(email='mohan.abhinav.kumar@gmail.com').first()
            if incorrect_user:
                db.session.delete(incorrect_user)
                db.session.commit()
                print("Removed incorrect user: mohan.abhinav.kumar@gmail.com")
                
        except Exception as e:
            print(f"Database initialization error: {str(e)}")
            # Don't fail the app startup if database init fails
            pass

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
    
    # Get port from environment variable (Cloud Run uses PORT)
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') != 'production'
    
    app.run(host='0.0.0.0', port=port, debug=debug)
