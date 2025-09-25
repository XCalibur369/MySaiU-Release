"""
Migration script to add attendance tracking tables
Run this script to add the new attendance tracking functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from models import db, CourseAttendanceSession, CourseAttendance

def create_attendance_tables():
    """Create the attendance tracking tables"""
    with app.app_context():
        try:
            # Create the new tables
            db.create_all()
            print("✅ Attendance tracking tables created successfully!")
            
            # Print table info
            print("\n📋 Tables created:")
            print("- course_attendance_sessions: Tracks active QR sessions for courses")
            print("- course_attendance: Tracks individual student attendance records")
            
        except Exception as e:
            print(f"❌ Error creating tables: {str(e)}")
            return False
    
    return True

if __name__ == "__main__":
    print("🚀 Creating attendance tracking tables...")
    success = create_attendance_tables()
    if success:
        print("\n✅ Migration completed successfully!")
        print("You can now use the attendance tracking system.")
    else:
        print("\n❌ Migration failed. Please check the error messages above.")