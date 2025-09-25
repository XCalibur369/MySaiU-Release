# Course Management System - Implementation Guide

## Overview
The course management system has been successfully implemented in MySaiU Beta. This system allows administrators to create courses, assign instructors, and upload student lists via CSV files.

## Features Implemented

### 1. Database Tables
- **`courses`** table with `course_code` as primary key
- **`course_students`** table linking students to courses
- Foreign key relationships with the existing `staff` table for instructors

### 2. Admin Interface
- **Create Course** menu item in admin dashboard
- **Manage Courses** menu item to view all courses
- Course creation form with CSV upload functionality
- Course details view with student list and export functionality

### 3. CSV Upload System
The system accepts CSV files with the following format:
```csv
Name,PRN,email
John Doe,2023001,john.doe@student.saiu.edu.in
Jane Smith,2023002,jane.smith@student.saiu.edu.in
```

## Database Schema

### Courses Table
```sql
CREATE TABLE courses (
    course_code VARCHAR(20) PRIMARY KEY,
    course_name VARCHAR(255) NOT NULL,
    instructor_id INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (instructor_id) REFERENCES staff(id)
);
```

### Course Students Table
```sql
CREATE TABLE course_students (
    id INTEGER PRIMARY KEY AUTO_INCREMENT,
    course_code VARCHAR(20) NOT NULL,
    name VARCHAR(255) NOT NULL,
    prn VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_code) REFERENCES courses(course_code),
    UNIQUE KEY unique_course_student (course_code, prn)
);
```

## Usage Instructions

### For Administrators

1. **Access the Admin Panel**
   - Log in as an admin user
   - Navigate to the admin dashboard

2. **Create a New Course**
   - Click "Create Course" from the admin menu
   - Fill in:
     - Course Name (e.g., "Introduction to Computer Science")
     - Course Code (e.g., "CS101" - will be auto-converted to uppercase)
     - Select an Instructor from the dropdown
     - Upload a CSV file with student data

3. **Manage Existing Courses**
   - Click "Manage Courses" from the admin menu
   - View all courses with student counts
   - Click "View Details" to see individual course information
   - Export student lists as CSV files
   - Delete courses if needed (with confirmation)

### CSV File Format Requirements
- **Required columns**: Name, PRN, email
- **File format**: CSV (Comma Separated Values)
- **Example content**:
  ```csv
  Name,PRN,email
  John Doe,2023001,john.doe@student.saiu.edu.in
  Jane Smith,2023002,jane.smith@student.saiu.edu.in
  ```

## Files Created/Modified

### New Files
- `templates/admin/create_course.html` - Course creation form
- `templates/admin/manage_courses.html` - Course management interface
- `templates/admin/view_course.html` - Individual course details view
- `migrations/add_course_tables.py` - Database migration script
- `migrations/add_sample_instructors.py` - Sample data script
- `sample_students.csv` - Example CSV format

### Modified Files
- `models.py` - Added Course and CourseStudent models
- `app.py` - Updated imports to include new models
- `Bifrost/admin_routes.py` - Added course management routes
- `templates/admin/admin_main_menu.html` - Added course menu items

## Routes Added
- `GET/POST /admin/create-course` - Course creation
- `GET /admin/manage-courses` - Course list view
- `GET /admin/view-course/<course_code>` - Individual course view
- `POST /admin/delete-course/<course_code>` - Course deletion

## Security Features
- Admin-only access to course management
- CSRF protection on all forms
- Input validation and sanitization
- Proper error handling and user feedback

## Error Handling
- Duplicate course code detection
- Invalid instructor validation
- CSV format validation
- Database transaction rollback on errors
- User-friendly error messages

## Next Steps / Future Enhancements
1. Add course editing functionality
2. Implement bulk student import/export
3. Add course scheduling features
4. Create student enrollment workflow
5. Add grade management system
6. Implement course analytics and reporting

## Testing
- Database tables created successfully ✅
- Migration scripts tested ✅
- Application starts without errors ✅
- Forms and routes implemented ✅
- CSV upload functionality implemented ✅

The course management system is now ready for use!