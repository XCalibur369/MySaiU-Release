# Multiple Instructors per Course - Implementation Summary

## Overview
This update enables courses to have multiple instructors instead of just one, implementing a many-to-many relationship between courses and staff members.

## Changes Made

### 1. Database Model Changes (`models.py`)
- **Added `CourseInstructor` association table**: A new model that creates a many-to-many relationship between courses and staff
- **Updated `Course` model**: 
  - Added `instructors` relationship using the `course_instructors` table
  - Kept `instructor_id` for backwards compatibility during migration
  - Old single instructor relationship now called `legacy_taught_courses`

### 2. Migration Script (`migrations/add_multiple_instructors.py`)
- Creates the `course_instructors` table
- Migrates existing `instructor_id` data to the new association table
- Includes rollback functionality for testing
- **To run the migration**: `python migrations/add_multiple_instructors.py`
- **To rollback**: `python migrations/add_multiple_instructors.py rollback`

### 3. Admin Routes Updates (`Bifrost/admin_routes.py`)
- **`create_course`**: Now accepts multiple instructor IDs via `instructor_ids[]` parameter
- **`manage_staff`**: Uses `staff.taught_courses.all()` instead of filtering by `instructor_id`
- **`delete_staff`**: Uses the new relationship to find assigned courses
- **`manage_users`**: Updated to use `staff.taught_courses.all()`

### 4. Staff Routes Updates (`Bifrost/staff_routes.py`)
- **All authorization checks updated**: Changed from `Course.query.filter_by(course_code=course_code, instructor_id=staff.id)` to checking if staff is in `course.instructors.all()`
- Updated functions:
  - `manage_classes`: Gets courses via `staff.taught_courses.all()`
  - `view_class`: Checks if staff in course instructors list
  - `start_attendance`: Verifies staff authorization via instructors list
  - `stop_attendance`: Verifies staff authorization via instructors list
  - `get_course_qr`: Checks staff in instructors list
  - `mark_attendance_exception`: Verifies authorization
  - `add_student_to_course`: Verifies authorization
  - `remove_student_from_course`: Verifies authorization
  - `export_attendance_excel`: Verifies authorization

### 5. Template Updates
- **`templates/admin/create_course.html`**:
  - Changed from single select dropdown to multiple select
  - Field name changed from `instructor_id` to `instructor_ids[]`
  - Added help text: "Hold Ctrl (Windows) or Cmd (Mac) to select multiple instructors"

- **`templates/admin/manage_courses.html`**:
  - Displays all instructors (comma-separated)
  - Shows all departments (comma-separated)

- **`templates/admin/view_course.html`**:
  - Shows multiple instructors in header subtitle
  - Stats section displays all instructors and departments (line-separated)
  - Pluralizes "Instructor(s)" and "Department(s)" based on count

- **`templates/students/view_courses.html`**:
  - Shows all instructors (comma-separated)
  - Pluralizes "Instructor(s)" based on count

## How to Use

### Creating a Course with Multiple Instructors
1. Go to Admin → Create Course
2. Fill in course details
3. In the "Course Instructor(s)" field, hold Ctrl (Windows) or Cmd (Mac) and click to select multiple instructors
4. Upload student CSV and submit

### Viewing Courses
- All course views now show all assigned instructors
- Templates automatically handle single or multiple instructors
- Staff members can only see and manage courses they're assigned to

### Authorization
- Any instructor assigned to a course can:
  - View the course
  - Start/stop attendance sessions
  - Mark attendance
  - Add/remove students
  - Export attendance data

## Migration Steps

1. **Backup your database** before running migration
2. Run the migration script:
   ```powershell
   python migrations/add_multiple_instructors.py
   ```
3. Verify the migration:
   - Check that `course_instructors` table was created
   - Verify existing courses have their instructors in the new table
4. Test the application:
   - Create new courses with multiple instructors
   - Verify staff can access courses they're assigned to
   - Test all attendance and student management features

## Backwards Compatibility
- The old `instructor_id` field is kept but marked as nullable
- The first instructor in the list is still stored in `instructor_id` for compatibility
- You can remove the `instructor_id` column later after ensuring everything works

## Database Schema

### New `course_instructors` Table
```sql
CREATE TABLE course_instructors (
    id INTEGER PRIMARY KEY,
    course_code VARCHAR(20) REFERENCES courses(course_code),
    staff_id INTEGER REFERENCES staff(id),
    created_at DATETIME,
    UNIQUE(course_code, staff_id)
);
```

## Notes
- The relationship is bidirectional:
  - `Course.instructors` → list of Staff
  - `Staff.taught_courses` → list of Courses
- All authorization checks now use the many-to-many relationship
- Templates automatically adjust for single or multiple instructors
