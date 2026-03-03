"""
Authentication routes for Heimdall Alpha
Handles Google OAuth login/logout and development login
"""

from flask import Blueprint, session, redirect, url_for, flash, request, render_template, make_response
from models import User
import os
import secrets
import hashlib
from datetime import datetime, timedelta
from oauth_uri_manager import OAuthURIManager, create_oauth_uri_manager

auth_bp = Blueprint('auth', __name__)

# Global OAuth URI Manager instance (will be initialized when app is available)
_oauth_uri_manager = None

def create_user_session(email, role, is_special_case=False):
    """Create user session and optionally set remember me cookie"""
    session['user_email'] = email
    session['user_role'] = role
    if is_special_case:
        session['is_special_case'] = is_special_case

def set_remember_me_cookie(response, email, role):
    """Set a persistent remember me cookie"""
    # Create a secure token
    from flask import current_app
    
    # Store in session for now (in production, you'd store this in database)
    # For simplicity, we'll use a secure hash of email + secret
    secret_key = current_app.config.get('SECRET_KEY', 'fallback-key')
    secure_token = hashlib.sha256(f"{email}:{role}:{secret_key}".encode()).hexdigest()
    
    # Set cookie for 140 days
    response.set_cookie(
        'remember_me',
        f"{email}:{role}:{secure_token}",
        max_age=140*24*60*60,  # 140 days
        secure=True,  # Set to True in production with HTTPS
        httponly=True,
        samesite='Lax'
    )
    return response

def verify_remember_me_cookie():
    """Check if user has valid remember me cookie and log them in"""
    remember_me = request.cookies.get('remember_me')
    if not remember_me:
        return False
    
    try:
        parts = remember_me.split(':')
        if len(parts) != 3:
            return False
        
        email, role, provided_token = parts
        
        # Verify token
        from flask import current_app
        secret_key = current_app.config.get('SECRET_KEY', 'fallback-key')
        expected_token = hashlib.sha256(f"{email}:{role}:{secret_key}".encode()).hexdigest()
        
        if provided_token == expected_token:
            # Valid cookie - create session
            create_user_session(email, role)
            return True
    except Exception as e:
        print(f"Cookie verification error: {e}")
    
    return False

def get_google_oauth():
    """Get Google OAuth client from main app"""
    from flask import current_app
    oauth = current_app.extensions.get('authlib.integrations.flask_client')
    return oauth

def get_oauth_uri_manager():
    """Get OAuth URI Manager instance from app extensions"""
    from flask import current_app
    
    # Try to get from app extensions first
    uri_manager = current_app.extensions.get('oauth_uri_manager')
    if uri_manager:
        return uri_manager
    
    # Fall back to creating a new instance (shouldn't normally happen)
    global _oauth_uri_manager
    if _oauth_uri_manager is None:
        try:
            _oauth_uri_manager = create_oauth_uri_manager(current_app)
        except Exception as e:
            # Log error but don't fail completely - fall back to hardcoded URIs
            print(f"Warning: Failed to initialize OAuth URI Manager: {e}")
            _oauth_uri_manager = None
    
    return _oauth_uri_manager

def get_dynamic_redirect_uri():
    """Get dynamic redirect URI using OAuthURIManager or fall back to hardcoded"""
    try:
        uri_manager = get_oauth_uri_manager()
        if uri_manager:
            return uri_manager.get_redirect_uri('auth.callback')
    except Exception as e:
        print(f"Warning: Failed to generate dynamic redirect URI: {e}")
    
    # Fall back to original hardcoded logic for backward compatibility
    from flask import current_app
    if current_app.config.get('DEBUG', False):
        # Development - use localhost
        return 'http://localhost:5000/callback'
    else:
        # Production - use HTTPS for security
        return url_for('auth.callback', _external=True, _scheme='https')

@auth_bp.route('/login')
def login():
    """Initiate Google OAuth login with account selection"""
    oauth = get_google_oauth()
    if oauth and hasattr(oauth, 'google'):
        # Use dynamic redirect URI generation
        redirect_uri = get_dynamic_redirect_uri()
        
        print(f"DEBUG: Using redirect URI: {redirect_uri}")
        
        # Add prompt=select_account to force account selection even with single account
        return oauth.google.authorize_redirect(
            redirect_uri, 
            prompt='select_account'
        )
    else:
        flash('OAuth not configured properly', 'error')
        return redirect(url_for('landing'))

@auth_bp.route('/callback')
def callback():
    """Handle Google OAuth callback"""
    oauth = get_google_oauth()
    if not oauth or not hasattr(oauth, 'google'):
        flash('OAuth not configured properly', 'error')
        return redirect(url_for('landing'))
    
    # Check for OAuth error parameters first
    error = request.args.get('error')
    if error:
        error_description = request.args.get('error_description', 'Unknown OAuth error')
        flash(f'OAuth error: {error_description}', 'error')
        return redirect(url_for('landing'))
    
    # Check for required OAuth code parameter
    code = request.args.get('code')
    if not code:
        flash('OAuth authorization code not received. Please try logging in again.', 'error')
        return redirect(url_for('landing'))
    
    try:
        token = oauth.google.authorize_access_token()
        user_info = token.get('userinfo')
        
        if user_info:
            email = user_info['email']
            
            # First: Check if user exists in User table (explicit role assignment)
            user = User.query.filter_by(email=email).first()
            
            if user:
                # User found in User table - use their assigned role
                create_user_session(email, user.role)
                
                flash(f'Welcome back, {email}!', 'success')
                
                # Create response with remember me cookie
                if user.role == 'admin':
                    response = make_response(redirect(url_for('admin_bp.admin_main')))
                elif user.role == 'staff':
                    response = make_response(redirect(url_for('staff_bp.staff_main')))
                elif user.role == 'student':
                    response = make_response(redirect(url_for('student_bp.student_main')))
                else:
                    flash('Invalid user role. Please contact administrator.', 'error')
                    return redirect(url_for('landing'))
                
                # Set remember me cookie
                return set_remember_me_cookie(response, email, user.role)
            else:
                # Second: Check if email exists in any batch table (automatic student recognition)
                from models import LunchBatchMember, CourseStudent
                batch_member = LunchBatchMember.query.filter_by(email=email).first()
                
                # Also check CourseStudent table for course enrollment
                course_student = CourseStudent.query.filter_by(email=email).first()
                
                # Also check for special case format - email with (specialcase) suffix
                if not batch_member and not course_student:
                    special_case_email = f"{email.lower()}(specialcase)"
                    batch_member = LunchBatchMember.query.filter_by(email=special_case_email).first()
                
                if batch_member or course_student:
                    # User found in batch tables or course enrollment - they are a student
                    # Determine if this is a special case student
                    is_special_case = batch_member and "(specialcase)" in batch_member.email
                    create_user_session(email, 'student', is_special_case)
                    
                    welcome_msg = f'Welcome {"special case " if is_special_case else ""}student, {email}!'
                    flash(welcome_msg, 'success')
                    
                    # Create response with remember me cookie
                    response = make_response(redirect(url_for('student_bp.student_main')))
                    return set_remember_me_cookie(response, email, 'student')
                else:
                    # User not found anywhere - access denied
                    flash(f'Access denied for {email}. Please contact administrator to register your account or add you to a batch.', 'error')
                    return redirect(url_for('landing'))
        else:
            flash('Failed to get user information from Google. Please try again.', 'error')
            return redirect(url_for('landing'))
            
    except Exception as e:
        # Handle specific OAuth errors
        error_msg = str(e)
        if 'mismatching_state' in error_msg or 'CSRF' in error_msg:
            flash('Security validation failed. Please clear your browser cookies and try again.', 'error')
        elif 'invalid_grant' in error_msg:
            flash('OAuth authorization expired. Please try logging in again.', 'error')
        elif 'access_denied' in error_msg:
            flash('Access was denied. Please try logging in again.', 'error')
        else:
            flash(f'Authentication error: {error_msg}', 'error')
        
        return redirect(url_for('landing'))

@auth_bp.route('/callback-debug')
def callback_debug():
    """Debug version of callback route to diagnose OAuth issues"""
    import json
    from flask import request
    
    debug_info = {
        'method': request.method,
        'url': request.url,
        'args': dict(request.args),
        'headers': {k: v for k, v in request.headers if k.lower() not in ['authorization', 'cookie']},
        'form': dict(request.form),
        'json': request.get_json() if request.is_json else None,
        'content_length': request.content_length,
        'content_type': request.content_type,
        'has_code': 'code' in request.args,
        'has_state': 'state' in request.args,
        'has_error': 'error' in request.args,
    }
    
    if 'error' in request.args:
        debug_info['oauth_error'] = request.args.get('error')
        debug_info['oauth_error_description'] = request.args.get('error_description')
    
    return f"<pre>{json.dumps(debug_info, indent=2)}</pre>"

@auth_bp.route('/logout')
def logout():
    """Clear session and logout user"""
    user_email = session.get('user_email')
    session.clear()
    
    if user_email:
        flash(f'You have been logged out successfully.', 'success')
    else:
        flash('You have been logged out.', 'info')
    
    # Create response and clear remember me cookie
    response = make_response(redirect(url_for('landing')))
    response.set_cookie('remember_me', '', expires=0)
    return response

@auth_bp.route('/unauthorized')
def unauthorized():
    """Page shown when user tries to access unauthorized area"""
    return render_template('errors/unauthorized.html'), 403

# Helper functions for route protection
def login_required(f):
    """Decorator to require login for a route"""
    from functools import wraps
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_email' not in session:
            # Check for remember me cookie
            if verify_remember_me_cookie():
                # Cookie was valid and session created
                return f(*args, **kwargs)
            else:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(required_role):
    """Decorator to require specific role for a route"""
    from functools import wraps
    
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_email' not in session:
                # Check for remember me cookie
                if not verify_remember_me_cookie():
                    flash('Please log in to access this page.', 'warning')
                    return redirect(url_for('auth.login'))
            
            if session.get('user_role') != required_role:
                flash('You do not have permission to access this page.', 'error')
                return redirect(url_for('auth.unauthorized'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def admin_required(f):
    """Decorator to require admin role"""
    return role_required('admin')(f)

def staff_required(f):
    """Decorator to require staff role"""
    return role_required('staff')(f)

def student_required(f):
    """Decorator to require student role"""
    return role_required('student')(f)
