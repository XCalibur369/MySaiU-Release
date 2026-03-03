#!/usr/bin/env python3
"""
Database initialization job for Cloud Run
This will run as a one-time job to create tables
"""

import os
import sys
from flask import Flask
from models import db, User
from config import get_config

def main():
    """Initialize database tables"""
    print("🔧 Initializing Database Tables")
    print("=" * 50)
    
    # Create minimal Flask app
    app = Flask(__name__)
    
    # Use production config
    config_obj = get_config('production')
    app.config.from_object(config_obj)
    
    # Initialize database
    db.init_app(app)
    
    with app.app_context():
        try:
            print("Creating all tables...")
            db.create_all()
            print("✅ Tables created successfully")
            
            # Create admin user
            admin_email = 'abhinav.k-28@scds.saiuniversity.edu.in'
            admin_user = User.query.filter_by(email=admin_email).first()
            
            if not admin_user:
                admin_user = User(email=admin_email, role='admin')
                db.session.add(admin_user)
                db.session.commit()
                print(f"✅ Admin user created: {admin_email}")
            else:
                print(f"✅ Admin user already exists: {admin_email}")
            
            # Also add the user who just logged in
            current_user_email = 'mohan.abhinav.kumar@gmail.com'
            current_user = User.query.filter_by(email=current_user_email).first()
            
            if not current_user:
                current_user = User(email=current_user_email, role='admin')
                db.session.add(current_user)
                db.session.commit()
                print(f"✅ Current user added as admin: {current_user_email}")
            else:
                print(f"✅ Current user already exists: {current_user_email}")
            
            print("🎉 Database initialization completed!")
            return True
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)