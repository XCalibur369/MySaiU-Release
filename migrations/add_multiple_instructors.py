"""
Migration script to add support for multiple instructors per course
Creates course_instructors association table and migrates existing data
"""

import sys
import os
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from models import db, Course, CourseInstructor

def migrate_multiple_instructors():
    """Migrate from single instructor to multiple instructors support"""
    with app.app_context():
        print("Starting multiple instructors migration...")
        
        # Create the new course_instructors table
        print("Creating course_instructors table...")
        db.create_all()
        print("✓ course_instructors table created")
        
        # Migrate existing instructor_id data to course_instructors table
        print("\nMigrating existing instructor assignments...")
        courses = Course.query.all()
        migrated_count = 0
        
        for course in courses:
            if course.instructor_id:
                # Check if already migrated
                existing = CourseInstructor.query.filter_by(
                    course_code=course.course_code,
                    staff_id=course.instructor_id
                ).first()
                
                if not existing:
                    course_instructor = CourseInstructor(
                        course_code=course.course_code,
                        staff_id=course.instructor_id
                    )
                    db.session.add(course_instructor)
                    migrated_count += 1
                    print(f"  ✓ Migrated {course.course_code} -> instructor {course.instructor_id}")
        
        db.session.commit()
        print(f"\n✓ Migration complete! Migrated {migrated_count} instructor assignments")
        print("\nNote: The old instructor_id column is kept for backwards compatibility")
        print("You can remove it manually later if needed")

def rollback_migration():
    """Rollback the migration (for testing purposes)"""
    with app.app_context():
        print("Rolling back multiple instructors migration...")
        
        # Delete all course instructor assignments
        deleted = CourseInstructor.query.delete()
        db.session.commit()
        
        print(f"✓ Deleted {deleted} course instructor assignments")
        print("\nNote: To fully rollback, you need to manually drop the course_instructors table")
        print("Run: DROP TABLE course_instructors;")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'rollback':
        rollback_migration()
    else:
        migrate_multiple_instructors()
