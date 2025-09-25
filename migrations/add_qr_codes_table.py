"""
Migration script to add QRCode table for random token storage
Run this script to create the qr_codes table for secure QR code management
"""

import sys
import os

# Add the parent directory to sys.path to import from models
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import db, QRCode
from app import app
import sys

def create_qr_codes_table():
    """Create the qr_codes table"""
    try:
        with app.app_context():
            # Create the table
            db.create_all()
            print("✅ QRCode table created successfully!")
            
            # Verify the table was created
            inspector = db.inspect(db.engine)
            if 'qr_codes' in inspector.get_table_names():
                print("✅ qr_codes table verified in database")
                
                # Show table structure
                columns = inspector.get_columns('qr_codes')
                print("\nTable structure:")
                for column in columns:
                    print(f"  - {column['name']}: {column['type']}")
            else:
                print("❌ Failed to create qr_codes table")
                return False
                
        return True
        
    except Exception as e:
        print(f"❌ Error creating QRCode table: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = create_qr_codes_table()
    sys.exit(0 if success else 1)
