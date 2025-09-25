"""
Migration script to add Course and CourseStudent tables
Run this script to create the course management tables
"""

import sys
import os

# Add the parent directory to sys.path to import from models
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import db, Course, CourseStudent, Staff
from app import app

def create_course_tables():
    """Create the courses and course_students tables"""
    try:
        with app.app_context():
            # Create the tables
            db.create_all()
            print("✅ Course and CourseStudent tables created successfully!")
            
            # Verify the tables were created
            inspector = db.inspect(db.engine)
            tables_created = []
            
            if 'courses' in inspector.get_table_names():
                print("✅ courses table verified in database")
                tables_created.append('courses')
                
                # Show courses table structure
                columns = inspector.get_columns('courses')
                print("📋 Courses table structure:")
                for column in columns:
                    print(f"   - {column['name']}: {column['type']}")
                print()
            
            if 'course_students' in inspector.get_table_names():
                print("✅ course_students table verified in database")
                tables_created.append('course_students')
                
                # Show course_students table structure
                columns = inspector.get_columns('course_students')
                print("📋 Course Students table structure:")
                for column in columns:
                    print(f"   - {column['name']}: {column['type']}")
                print()
                
            return len(tables_created) == 2
            
    except Exception as e:
        print(f"❌ Error creating course tables: {str(e)}")
        return False

if __name__ == "__main__":
    print("🚀 Creating course management tables...")
    
    success = create_course_tables()
    
    if success:
        print("🎉 Course tables migration completed successfully!")
        print("\n📝 You can now:")
        print("   - Create courses through the admin panel")
        print("   - Upload student lists via CSV")
        print("   - Assign instructors to courses")
        print("   - View course enrollments")
    else:
        print("💥 Migration failed! Check the error messages above.")
        sys.exit(1)