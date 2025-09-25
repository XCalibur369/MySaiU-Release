"""
Script to add sample staff/instructors for testing course creation
"""

import sys
import os

# Add the parent directory to sys.path to import from models
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import db, Staff, User
from app import app

def add_sample_instructors():
    """Add sample instructors for testing"""
    try:
        with app.app_context():
            
            # Check if we already have staff
            existing_staff = Staff.query.count()
            if existing_staff > 0:
                print(f"✅ {existing_staff} staff members already exist in database")
                staff_list = Staff.query.all()
                for staff in staff_list:
                    print(f"   - {staff.name} ({staff.department}) - {staff.email}")
                return True
            
            # Sample instructors to add
            sample_instructors = [
                {
                    'name': 'Dr. Alice Johnson',
                    'email': 'alice.johnson@saiu.edu.in',
                    'department': 'SCDS'
                },
                {
                    'name': 'Prof. Robert Smith',
                    'email': 'robert.smith@saiu.edu.in',
                    'department': 'SAS'
                },
                {
                    'name': 'Dr. Emily Chen',
                    'email': 'emily.chen@saiu.edu.in',
                    'department': 'SOB'
                },
                {
                    'name': 'Prof. Michael Brown',
                    'email': 'michael.brown@saiu.edu.in',
                    'department': 'SAI'
                },
                {
                    'name': 'Dr. Sarah Davis',
                    'email': 'sarah.davis@saiu.edu.in',
                    'department': 'SOL'
                }
            ]
            
            print("📝 Adding sample instructors...")
            
            for instructor_data in sample_instructors:
                # Create staff record
                staff = Staff(
                    name=instructor_data['name'],
                    email=instructor_data['email'],
                    department=instructor_data['department'],
                    courses=""
                )
                db.session.add(staff)
                
                # Create user record
                user = User(
                    email=instructor_data['email'],
                    role='staff'
                )
                db.session.add(user)
                
                print(f"   ✓ Added {instructor_data['name']} ({instructor_data['department']})")
            
            db.session.commit()
            print("🎉 Sample instructors added successfully!")
            
            return True
            
    except Exception as e:
        print(f"❌ Error adding sample instructors: {str(e)}")
        return False

if __name__ == "__main__":
    print("🚀 Adding sample instructors for course creation...")
    
    success = add_sample_instructors()
    
    if success:
        print("\n✅ Setup complete! You can now:")
        print("   - Access the admin panel")
        print("   - Create courses with instructors")
        print("   - Upload student CSV files")
    else:
        print("💥 Setup failed! Check the error messages above.")
        sys.exit(1)