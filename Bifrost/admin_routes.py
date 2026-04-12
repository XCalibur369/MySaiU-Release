from flask import Blueprint, render_template, session, redirect, url_for, flash, request, current_app, jsonify
import csv
import io
import uuid
import secrets
from datetime import datetime, time

admin_bp = Blueprint('admin_bp', __name__)

def admin_required():
    """Dec                        # Create user if doesn't exist (default to student role for lunch participants)
                        existing_user = User.query.filter_by(email=email).first()
                        if not existing_user:
                            new_user = User(
                                email=email,
                                role='student'  # Default for lunch participants
                            )
                            db.session.add(new_user)
                            print(f"Created user for: {email}")
                        
                        # Create batch member (supports any user type)
                        new_member = LunchBatchMember(eck if user is admin"""
    if 'user_role' not in session or session['user_role'] != 'admin':
        flash('Admin access required.', 'error')
        return redirect(url_for('landing'))
    return None

@admin_bp.route('/')
@admin_bp.route('/dashboard')
def admin_main():
    check = admin_required()
    if check:
        return check
    
    return render_template('admin/admin_main_menu.html', 
                         user_email=session.get('user_email'))

@admin_bp.route('/manage-staff')
def manage_staff():
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import Staff, Course
    
    # Get all staff members
    staff_members = Staff.query.all()
    
    # Get course assignments for each staff member (using many-to-many relationship)
    staff_with_courses = []
    for staff in staff_members:
        assigned_courses = list(staff.taught_courses)
        staff_with_courses.append({
            'staff': staff,
            'courses': assigned_courses,
            'course_count': len(assigned_courses)
        })
    
    return render_template('admin/manage_staff.html',
                         user_email=session.get('user_email'),
                         staff_with_courses=staff_with_courses)

@admin_bp.route('/create-staff', methods=['GET', 'POST'])
def create_staff():
    check = admin_required()
    if check:
        return check
    
    if request.method == 'POST':
        # Import here to avoid circular import
        from models import db, Staff, User
        
        name = request.form.get('name')
        email = request.form.get('email')
        department = request.form.get('department')
    
        if name and email and department:
            try:
                # Create staff record
                new_staff = Staff(
                    name=name,
                    email=email,
                    department=department,
                    courses=""  # Empty initially
                )
                db.session.add(new_staff)
                
                # Create user record for login access
                new_user = User(
                    email=email,
                    role='staff'
                )
                db.session.add(new_user)
                
                db.session.commit()
                flash(f'Staff member {name} created successfully!', 'success')
                return redirect(url_for('admin_bp.manage_staff'))
                
            except Exception as e:
                db.session.rollback()
                flash(f'Error creating staff member: {str(e)}', 'error')
        else:
            flash('All fields are required!', 'error')
    
    return render_template('admin/create_staff.html',
                         user_email=session.get('user_email'))

@admin_bp.route('/delete-staff/<int:staff_id>', methods=['POST'])
def delete_staff(staff_id):
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import db, Staff, User, Course, CourseStudent, CourseAttendance, CourseAttendanceSession
    
    try:
        # Find staff member
        staff_member = Staff.query.get_or_404(staff_id)
        email = staff_member.email
        staff_name = staff_member.name
        
        # Find all courses this staff member is assigned to (using many-to-many relationship)
        assigned_courses = list(staff_member.taught_courses)
        deleted_courses = []
        
        # Delete all courses and their associated data
        for course in assigned_courses:
            course_code = course.course_code
            course_name = course.course_name
            deleted_courses.append(f"{course_name} ({course_code})")
            
            # Delete attendance records first
            CourseAttendance.query.filter_by(course_code=course_code).delete()
            
            # Delete attendance sessions
            CourseAttendanceSession.query.filter_by(course_code=course_code).delete()
            
            # Delete course instructor assignments
            from models import CourseInstructor
            CourseInstructor.query.filter_by(course_code=course_code).delete()
            
            # Delete enrolled students
            CourseStudent.query.filter_by(course_code=course_code).delete()
            
            # Delete the course
            db.session.delete(course)
        
        # Delete from staff table
        db.session.delete(staff_member)
        
        # Delete from users table
        user = User.query.filter_by(email=email).first()
        if user:
            db.session.delete(user)
        
        db.session.commit()
        
        # Create success message
        success_msg = f'Staff member {staff_name} deleted successfully!'
        if deleted_courses:
            success_msg += f' The following courses were also deleted: {", ".join(deleted_courses)}'
        
        flash(success_msg, 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting staff: {str(e)}', 'error')
    
    return redirect(url_for('admin_bp.manage_staff'))

@admin_bp.route('/users')
def manage_users():
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import User, Staff, Course, CourseStudent
    from sqlalchemy import func
    
    # Get all users with their roles
    users = User.query.order_by(User.role, User.email).all()
    
    # Get course enrollment data for students
    user_data = []
    for user in users:
        user_info = {
            'id': user.id,
            'email': user.email,
            'role': user.role,
            'courses': [],
            'staff_info': None
        }
        
        if user.role == 'student':
            # Get courses this student is enrolled in
            enrollments = CourseStudent.query.filter_by(email=user.email).all()
            for enrollment in enrollments:
                course = Course.query.get(enrollment.course_code)
                if course:
                    user_info['courses'].append({
                        'code': course.course_code,
                        'name': course.course_name,
                        'prn': enrollment.prn,
                        'student_name': enrollment.name
                    })
        elif user.role == 'staff':
            # Get staff information
            staff = Staff.query.filter_by(email=user.email).first()
            if staff:
                user_info['staff_info'] = {
                    'name': staff.name,
                    'department': staff.department
                }
                # Get courses this staff member teaches (using many-to-many relationship)
                taught_courses = list(staff.taught_courses)
                for course in taught_courses:
                    user_info['courses'].append({
                        'code': course.course_code,
                        'name': course.course_name,
                        'role': 'Instructor'
                    })
        
        user_data.append(user_info)
    
    # Get some statistics
    stats = {
        'total_users': len(users),
        'students': len([u for u in users if u.role == 'student']),
        'staff': len([u for u in users if u.role == 'staff']),
        'admins': len([u for u in users if u.role == 'admin']),
        'total_courses': Course.query.count(),
        'total_enrollments': CourseStudent.query.count()
    }
    
    return render_template('admin/manage_users.html',
                         user_email=session.get('user_email'),
                         users=user_data,
                         stats=stats)

@admin_bp.route('/settings')
def admin_settings():
    check = admin_required()
    if check:
        return check
    
    return render_template('admin/admin_settings.html',
                         user_email=session.get('user_email'))

@admin_bp.route('/create-course', methods=['GET', 'POST'])
def create_course():
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import db, Course, CourseStudent, CourseInstructor, Staff, User
    
    if request.method == 'POST':
        course_name = request.form.get('course_name')
        course_code = request.form.get('course_code').upper()  # Ensure uppercase
        instructor_ids = request.form.getlist('instructor_ids[]')  # Get multiple instructor IDs
        students_csv = request.files.get('students_csv')
        
        if course_name and course_code and instructor_ids and students_csv:
            try:
                # Check if course code already exists
                existing_course = Course.query.get(course_code)
                if existing_course:
                    flash(f'Course code {course_code} already exists!', 'error')
                    return redirect(url_for('admin_bp.create_course'))
                
                # Validate all instructors exist
                instructors = []
                for instructor_id in instructor_ids:
                    instructor = Staff.query.get(instructor_id)
                    if not instructor:
                        flash(f'Selected instructor with ID {instructor_id} not found!', 'error')
                        return redirect(url_for('admin_bp.create_course'))
                    instructors.append(instructor)
                
                # Create course (keep first instructor in legacy field for compatibility)
                new_course = Course(
                    course_code=course_code,
                    course_name=course_name,
                    instructor_id=instructor_ids[0] if instructor_ids else None  # Legacy field
                )
                db.session.add(new_course)
                db.session.flush()  # Get the course_code for students
                
                # Add all instructors to course_instructors table
                for instructor_id in instructor_ids:
                    course_instructor = CourseInstructor(
                        course_code=course_code,
                        staff_id=instructor_id
                    )
                    db.session.add(course_instructor)
                db.session.flush()
                
                # Process CSV file
                csv_content = students_csv.read().decode('utf-8')
                csv_reader = csv.DictReader(io.StringIO(csv_content))
                
                # Debug: Check available columns
                available_columns = csv_reader.fieldnames
                print(f"Available CSV columns: {available_columns}")
                
                students_added = 0
                students_with_errors = []
                
                for row_num, row in enumerate(csv_reader, start=2):
                    try:
                        print(f"Processing row {row_num}: {row}")
                        
                        # Flexible column name matching (case insensitive)
                        name = None
                        prn = None
                        email = None
                        
                        # Check for name variations
                        for col in ['Name', 'name', 'NAME', 'Names', 'names', 'NAMES', 'Student Name', 'student_name']:
                            if col in row and row[col] and row[col].strip():
                                name = row[col].strip()
                                break
                        
                        # Check for PRN variations
                        for col in ['PRN', 'prn', 'PrN', 'Prn', 'PRN Number', 'prn_number']:
                            if col in row and row[col] and row[col].strip():
                                prn = row[col].strip()
                                break
                        
                        # Check for email variations
                        for col in ['Email', 'email', 'EMAIL', 'emails', 'EMAILS', 'EMail', 'Email Address', 'email_address']:
                            if col in row and row[col] and row[col].strip():
                                email = row[col].strip()
                                break
                        
                        print(f"Extracted: name='{name}', prn='{prn}', email='{email}'")
                        
                        if not name or not prn or not email:
                            missing_fields = []
                            if not name: missing_fields.append("Name")
                            if not prn: missing_fields.append("PRN") 
                            if not email: missing_fields.append("Email")
                            students_with_errors.append(f"Row {row_num}: Missing required fields: {', '.join(missing_fields)}")
                            continue
                        
                        # Create student record for this course
                        course_student = CourseStudent(
                            course_code=course_code,
                            name=name,
                            prn=prn,
                            email=email
                        )
                        db.session.add(course_student)
                        
                        # Create user record if doesn't exist (for login access)
                        existing_user = User.query.filter_by(email=email).first()
                        if not existing_user:
                            new_user = User(
                                email=email,
                                role='student'
                            )
                            db.session.add(new_user)
                        
                        students_added += 1
                        
                    except Exception as student_error:
                        students_with_errors.append(f"Row {row_num}: Error processing {name or 'Unknown'}: {str(student_error)}")
                        continue
                
                db.session.commit()
                
                # Show success message
                success_msg = f'Course "{course_name}" ({course_code}) created successfully with {students_added} students!'
                if students_with_errors:
                    success_msg += f' Note: {len(students_with_errors)} rows had errors and were skipped.'
                
                flash(success_msg, 'success')
                
                # Show detailed errors if any
                if students_with_errors:
                    error_details = '; '.join(students_with_errors[:5])  # Show first 5 errors
                    if len(students_with_errors) > 5:
                        error_details += f' ... and {len(students_with_errors) - 5} more errors'
                    flash(f'CSV Import Errors: {error_details}', 'error')
                
                return redirect(url_for('admin_bp.admin_main'))
                
            except Exception as e:
                db.session.rollback()
                flash(f'Error creating course: {str(e)}', 'error')
        else:
            flash('All fields are required!', 'error')
    
    # Get all staff members to populate instructor dropdown
    instructors = Staff.query.order_by(Staff.name).all()
    
    return render_template('admin/create_course.html',
                         user_email=session.get('user_email'),
                         instructors=instructors)

@admin_bp.route('/manage-courses')
def manage_courses():
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import Course, Staff
    
    # Get all courses with their relationships
    courses = Course.query.order_by(Course.created_at.desc()).all()
    
    # Get all staff members for instructor dropdown
    all_staff = Staff.query.order_by(Staff.name).all()
    
    return render_template('admin/manage_courses.html',
                         user_email=session.get('user_email'),
                         courses=courses,
                         all_staff=all_staff)

@admin_bp.route('/view-course/<string:course_code>')
def view_course(course_code):
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import Course
    
    # Get course with its students
    course = Course.query.get_or_404(course_code)
    
    return render_template('admin/view_course.html',
                         user_email=session.get('user_email'),
                         course=course)

@admin_bp.route('/delete-course/<string:course_code>', methods=['POST'])
def delete_course(course_code):
    check = admin_required()
    if check:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    # Import here to avoid circular import
    from models import db, Course, CourseStudent, CourseAttendance, CourseAttendanceSession, CourseInstructor
    
    try:
        # Find course
        course = Course.query.get(course_code)
        if not course:
            return jsonify({'success': False, 'error': 'Course not found'}), 404
            
        course_name = course.course_name
        
        # Step 1: Delete all attendance records first (to avoid foreign key constraint)
        attendance_records = CourseAttendance.query.filter_by(course_code=course_code).all()
        for attendance in attendance_records:
            db.session.delete(attendance)
        
        # Step 2: Delete all attendance sessions for this course
        attendance_sessions = CourseAttendanceSession.query.filter_by(course_code=course_code).all()
        for session in attendance_sessions:
            db.session.delete(session)
        
        # Step 3: Delete all course instructor assignments
        CourseInstructor.query.filter_by(course_code=course_code).delete()
        
        # Step 4: Delete all students enrolled in the course
        CourseStudent.query.filter_by(course_code=course_code).delete()
        
        # Step 5: Finally delete the course
        db.session.delete(course)
        
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'Course "{course_name}" ({course_code}) deleted successfully'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/update-course-instructors/<string:course_code>', methods=['POST'])
def update_course_instructors(course_code):
    """Update the instructors assigned to a course"""
    check = admin_required()
    if check:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    from models import db, Course, CourseInstructor, Staff
    
    try:
        data = request.get_json()
        instructor_ids = data.get('instructor_ids', [])
        
        if not instructor_ids:
            return jsonify({'success': False, 'error': 'At least one instructor is required'}), 400
        
        # Find the course
        course = Course.query.get(course_code)
        if not course:
            return jsonify({'success': False, 'error': 'Course not found'}), 404
        
        # Validate all instructor IDs exist
        for instructor_id in instructor_ids:
            staff = Staff.query.get(instructor_id)
            if not staff:
                return jsonify({'success': False, 'error': f'Instructor with ID {instructor_id} not found'}), 404
        
        # Remove all existing instructor assignments for this course
        CourseInstructor.query.filter_by(course_code=course_code).delete()
        
        # Add new instructor assignments
        for instructor_id in instructor_ids:
            course_instructor = CourseInstructor(
                course_code=course_code,
                staff_id=instructor_id
            )
            db.session.add(course_instructor)
        
        # Update legacy instructor_id field (for backwards compatibility)
        course.instructor_id = instructor_ids[0] if instructor_ids else None
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Instructors updated for course {course_code}'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@admin_bp.route('/delete-course-student/<string:course_code>/<int:student_id>', methods=['POST'])
def delete_course_student(course_code, student_id):
    """Delete a student from a specific course"""
    check = admin_required()
    if check:
        return check
    
    from models import db, CourseStudent
    
    try:
        # Find and delete the course student
        student = CourseStudent.query.filter_by(course_code=course_code, id=student_id).first_or_404()
        student_name = student.name
        
        db.session.delete(student)
        db.session.commit()
        
        flash(f'Student "{student_name}" has been removed from course {course_code} successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error removing student: {str(e)}', 'error')
    
    return redirect(url_for('admin_bp.view_course', course_code=course_code))

@admin_bp.route('/add-course-student/<string:course_code>', methods=['POST'])
def add_course_student(course_code):
    """Add a single student to a specific course"""
    check = admin_required()
    if check:
        return check
    
    from models import db, Course, CourseStudent
    
    try:
        # Get form data
        name = request.form.get('name', '').strip()
        prn = request.form.get('prn', '').strip()
        email = request.form.get('email', '').strip()
        
        if not all([name, prn, email]):
            flash('All fields (name, PRN, email) are required!', 'error')
            return redirect(url_for('admin_bp.view_course', course_code=course_code))
        
        # Check if course exists
        course = Course.query.get_or_404(course_code)
        
        # Check if student already exists in this course
        existing = CourseStudent.query.filter_by(course_code=course_code, prn=prn).first()
        if existing:
            flash(f'Student with PRN "{prn}" is already enrolled in this course!', 'error')
            return redirect(url_for('admin_bp.view_course', course_code=course_code))
        
        # Create new course student
        new_student = CourseStudent(
            course_code=course_code,
            name=name,
            prn=prn,
            email=email
        )
        
        db.session.add(new_student)
        db.session.commit()
        
        flash(f'Student "{name}" has been added to course {course_code} successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding student: {str(e)}', 'error')
    
    return redirect(url_for('admin_bp.view_course', course_code=course_code))

@admin_bp.route('/lunch-batches')
def lunch_batches():
    check = admin_required()
    if check:
        return check
    
    # Auto-reset daily status if needed
    auto_daily_reset_check()
    
    # Import here to avoid circular import
    from models import LunchBatch, LunchBatchMember
    
    # Get all lunch batches from database
    batches = LunchBatch.query.all()
    
    # Calculate master counts across all batches and add checked-in info to each batch
    total_students_across_all_batches = 0
    total_checked_in_across_all_batches = 0
    
    # Add checked-in count information to each batch
    for batch in batches:
        batch_members = LunchBatchMember.query.filter_by(batch_id=batch.id).all()
        batch.checked_in_count = len([m for m in batch_members if m.status == 'checked_in'])
        total_students_across_all_batches += len(batch_members)
        total_checked_in_across_all_batches += batch.checked_in_count
    
    return render_template('admin/lunch_batches.html',
                         user_email=session.get('user_email'),
                         batches=batches,
                         total_students_across_all_batches=total_students_across_all_batches,
                         total_checked_in_across_all_batches=total_checked_in_across_all_batches)

@admin_bp.route('/create-lunch-batch', methods=['GET', 'POST'])
def create_lunch_batch():
    check = admin_required()
    if check:
        return check
    
    if request.method == 'POST':
        # Import here to avoid circular import
        from models import db, LunchBatch, LunchBatchMember
        
        # Get form data
        batch_name = request.form.get('batch_name')
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')
        max_students = request.form.get('max_students')
        
        print(f"Form data received - batch_name: {batch_name}, start_time: {start_time_str}, end_time: {end_time_str}, max_students: {max_students}")
        
        if batch_name and start_time_str and end_time_str and max_students:
            try:
                print(f"Processing batch creation...")
                # Parse base start and end times
                base_start_time = datetime.strptime(start_time_str, '%H:%M').time()
                base_end_time = datetime.strptime(end_time_str, '%H:%M').time()
                
                print(f"Parsed times - start: {base_start_time}, end: {base_end_time}")
                
                # Create base datetime objects for today (will be updated per member)
                today = datetime.now().date()
                batch_start_datetime = datetime.combine(today, base_start_time)
                batch_end_datetime = datetime.combine(today, base_end_time)
                
                print(f"Combined datetime - start: {batch_start_datetime}, end: {batch_end_datetime}")
                
                # Check if this is an add/drop period batch
                is_add_drop = 'add_drop_period' in batch_name.lower() or 'add drop period' in batch_name.lower()
                
                # Create lunch batch
                new_batch = LunchBatch(
                    batch_name=batch_name,
                    start_time=batch_start_datetime,
                    end_time=batch_end_datetime,
                    max_students=int(max_students),
                    is_add_drop=is_add_drop
                )
                db.session.add(new_batch)
                db.session.flush()  # Get the batch ID
                print(f"Created batch with ID: {new_batch.id}")
                
                members_added = 0
                errors = []
                
                # CSV Import Method
                csv_file = request.files.get('csv_file')
                if not csv_file:
                    flash('CSV file is required.', 'error')
                    return render_template('admin/create_lunch_batch.html', user_email=session.get('user_email'))
                
                # Process CSV file
                try:
                    csv_content = csv_file.read().decode('utf-8-sig')  # Handle BOM for Excel CSV files
                except UnicodeDecodeError:
                    csv_content = csv_file.read().decode('utf-8')
                
                # Clean up any extra whitespace and normalize line endings
                csv_content = csv_content.strip().replace('\r\n', '\n').replace('\r', '\n')
                
                csv_reader = csv.DictReader(io.StringIO(csv_content))
                
                # Debug: Check available columns
                available_columns = csv_reader.fieldnames
                print(f"Available CSV columns: {available_columns}")
                print(f"CSV content first 200 chars: {csv_content[:200]}")
                
                # Clean column names (remove extra spaces and normalize)
                if available_columns:
                    cleaned_fieldnames = [col.strip() for col in available_columns]
                    csv_reader.fieldnames = cleaned_fieldnames
                    print(f"Cleaned CSV columns: {cleaned_fieldnames}")
                
                for row_num, row in enumerate(csv_reader, start=2):
                    try:
                        print(f"Processing row {row_num}: {row}")
                        
                        # Try different column name variations (case insensitive)
                        email = None
                        
                        # Check for email variations
                        for col in ['Email', 'email', 'EMAIL', 'Email Address', 'email_address']:
                            if col in row and row[col] and row[col].strip():
                                email = row[col].strip()
                                break
                        
                        print(f"Extracted: email='{email}'")
                        
                        if not email:
                            errors.append(f"Row {row_num}: Missing required field (Email)")
                            continue
                        
                        # Use batch times for all members (from the form fields)
                        member_start_datetime = batch_start_datetime
                        member_end_datetime = batch_end_datetime
                        
                        # Create or update user record for student access
                        from models import User
                        existing_user = User.query.filter_by(email=email).first()
                        if not existing_user:
                            new_user = User(
                                email=email,
                                role='student'
                            )
                            db.session.add(new_user)
                            print(f"Created student user for: {email}")
                        
                        # Create batch member
                        new_member = LunchBatchMember(
                            batch_id=new_batch.id,
                            email=email,
                            start_time=member_start_datetime,
                            end_time=member_end_datetime,
                            status='pending'
                        )
                        db.session.add(new_member)
                        members_added += 1
                        
                    except ValueError as e:
                        errors.append(f"Row {row_num}: Invalid time format - {str(e)}")
                    except Exception as e:
                        errors.append(f"Row {row_num}: {str(e)}")
                
                if members_added > 0:
                    db.session.commit()
                    success_msg = f'Lunch batch "{batch_name}" created successfully with {members_added} members!'
                    if errors:
                        success_msg += f' ({len(errors)} rows had errors)'
                    flash(success_msg, 'success')
                    
                    if errors:
                        flash('Errors encountered: ' + '; '.join(errors[:5]), 'info')
                    
                    return redirect(url_for('admin_bp.lunch_batches'))
                else:
                    db.session.rollback()
                    error_msg = 'No valid members were added. Please check your CSV file.'
                    flash(error_msg, 'error')
                    if errors:
                        flash('Errors: ' + '; '.join(errors[:5]), 'error')
                
            except Exception as e:
                db.session.rollback()
                print(f"Exception during batch creation: {str(e)}")
                flash(f'Error creating lunch batch: {str(e)}', 'error')
        else:
            print(f"Form validation failed - batch_name: {batch_name}, start_time: {start_time_str}, end_time: {end_time_str}, max_students: {max_students}")
            missing_fields = []
            if not batch_name:
                missing_fields.append("Batch Name")
            if not start_time_str:
                missing_fields.append("Start Time")
            if not end_time_str:
                missing_fields.append("End Time")
            if not max_students:
                missing_fields.append("Maximum Students")
            
            flash(f'Please fill in all required fields: {", ".join(missing_fields)}', 'error')
    
    return render_template('admin/create_lunch_batch.html',
                         user_email=session.get('user_email'))

@admin_bp.route('/view-batch/<int:batch_id>')
def view_batch(batch_id):
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import LunchBatch, LunchBatchMember
    
    batch = LunchBatch.query.get_or_404(batch_id)
    members = LunchBatchMember.query.filter_by(batch_id=batch_id).all()
    
    # Calculate statistics
    total_members = len(members)
    checked_in_count = len([m for m in members if m.status == 'checked_in'])
    
    # Calculate capacity info for add/drop batches
    spots_left = 0
    if batch.is_add_drop and batch.max_students:
        spots_left = max(0, batch.max_students - checked_in_count)
    
    return render_template('admin/view_batch.html',
                         user_email=session.get('user_email'),
                         batch=batch,
                         members=members,
                         total_members=total_members,
                         checked_in_count=checked_in_count,
                         spots_left=spots_left)

@admin_bp.route('/api/batch-data/<int:batch_id>')
def get_batch_data(batch_id):
    """API endpoint to get updated batch data for auto-refresh"""
    check = admin_required()
    if check:
        return jsonify({'success': False, 'error': 'Unauthorized'})
    
    from flask import jsonify
    from models import LunchBatch, LunchBatchMember
    
    try:
        batch = LunchBatch.query.get_or_404(batch_id)
        members = LunchBatchMember.query.filter_by(batch_id=batch_id).all()
        
        # Convert members to JSON-serializable format
        members_data = []
        for member in members:
            members_data.append({
                'id': member.id,
                'email': member.email,
                'status': member.status,
                'checked_in_at': member.checked_in_at.strftime('%Y-%m-%d %H:%M') if member.checked_in_at else None,
                'created_at': member.created_at.strftime('%Y-%m-%d %H:%M') if member.created_at else 'N/A'
            })
        
        return jsonify({
            'success': True,
            'batch': {
                'id': batch.id,
                'batch_name': batch.batch_name,
                'start_time': batch.start_time.strftime('%H:%M'),
                'end_time': batch.end_time.strftime('%H:%M'),
                'date': batch.start_time.strftime('%Y-%m-%d')
            },
            'members': members_data,
            'total_members': len(members_data)
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@admin_bp.route('/delete-batch/<int:batch_id>', methods=['GET', 'POST'])
def delete_batch(batch_id):
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import db, LunchBatch
    
    try:
        batch = LunchBatch.query.get_or_404(batch_id)
        batch_name = batch.batch_name
        
        # Delete batch (members will be deleted automatically due to cascade)
        db.session.delete(batch)
        db.session.commit()
        
        flash(f'Lunch batch "{batch_name}" and associated QR codes deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting batch: {str(e)}', 'error')
    
    return redirect(url_for('admin_bp.lunch_batches'))

@admin_bp.route('/add-batch-member/<int:batch_id>', methods=['POST'])
def add_batch_member(batch_id):
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import db, LunchBatch, LunchBatchMember
    
    try:
        email = request.form.get('email', '').strip()
        
        if not email:
            flash('Email is required', 'error')
            return redirect(url_for('admin_bp.view_batch', batch_id=batch_id))
        
        # Check if batch exists
        batch = LunchBatch.query.get_or_404(batch_id)
        
        # Check if member already exists in this batch
        existing_member = LunchBatchMember.query.filter_by(
            batch_id=batch_id,
            email=email.lower()
        ).first()
        
        if existing_member:
            flash('This user is already in the batch', 'error')
            return redirect(url_for('admin_bp.view_batch', batch_id=batch_id))
        
        # Create new member (any user type: student, staff, admin)
        new_member = LunchBatchMember(
            batch_id=batch_id,
            email=email.lower(),
            start_time=batch.start_time,
            end_time=batch.end_time,
            status='pending'
        )
        
        db.session.add(new_member)
        db.session.commit()
        
        flash(f'User {email} added to batch successfully', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding user: {str(e)}', 'error')
    
    return redirect(url_for('admin_bp.view_batch', batch_id=batch_id))

@admin_bp.route('/add-special-case/<int:batch_id>', methods=['POST'])
def add_special_case(batch_id):
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import db, LunchBatch, LunchBatchMember
    
    try:
        email = request.form.get('email', '').strip()
        
        if not email:
            flash('Email is required', 'error')
            return redirect(url_for('admin_bp.view_batch', batch_id=batch_id))
        
        # Check if batch exists
        batch = LunchBatch.query.get_or_404(batch_id)
        
        # Create special case email format by appending special marker
        special_email = f"{email.lower()}(specialcase)"
        
        # Check if member already exists in this batch
        existing_member = LunchBatchMember.query.filter_by(
            batch_id=batch_id,
            email=special_email
        ).first()
        
        if existing_member:
            flash('This special case user is already in the batch', 'error')
            return redirect(url_for('admin_bp.view_batch', batch_id=batch_id))
        
        # Create new special case member
        new_member = LunchBatchMember(
            batch_id=batch_id,
            email=special_email,
            start_time=batch.start_time,
            end_time=batch.end_time,
            status='pending'
        )
        
        db.session.add(new_member)
        db.session.commit()
        
        flash(f'Special case user {email} added to batch successfully', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding special case user: {str(e)}', 'error')
    
    return redirect(url_for('admin_bp.view_batch', batch_id=batch_id))

@admin_bp.route('/import-special-case-csv/<int:batch_id>', methods=['POST'])
def import_special_case_csv(batch_id):
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import db, LunchBatch, LunchBatchMember
    import csv
    from io import StringIO
    
    try:
        # Check if batch exists
        batch = LunchBatch.query.get_or_404(batch_id)
        
        # Get the uploaded file
        csv_file = request.files.get('csv_file')
        if not csv_file or csv_file.filename == '':
            flash('Please select a CSV file to upload', 'error')
            return redirect(url_for('admin_bp.view_batch', batch_id=batch_id))
        
        # Read the CSV content
        try:
            csv_content = csv_file.read().decode('utf-8-sig')  # Handle BOM for Excel CSV files
        except UnicodeDecodeError:
            csv_content = csv_file.read().decode('utf-8')
        
        # Clean up any extra whitespace and normalize line endings
        csv_content = csv_content.strip().replace('\r\n', '\n').replace('\r', '\n')
        
        csv_reader = csv.DictReader(StringIO(csv_content))
        
        # Debug: Check available columns
        available_columns = csv_reader.fieldnames
        print(f"Special case CSV columns: {available_columns}")
        
        # Clean column names (remove extra spaces and normalize)
        if available_columns:
            cleaned_fieldnames = [col.strip() for col in available_columns]
            csv_reader.fieldnames = cleaned_fieldnames
            print(f"Cleaned special case CSV columns: {cleaned_fieldnames}")
        
        added_count = 0
        error_count = 0
        error_messages = []
        
        for row_num, row in enumerate(csv_reader, start=2):  # Start at 2 since row 1 is headers
            try:
                print(f"Processing special case row {row_num}: {row}")
                
                # Try different column name variations (case insensitive)
                email = None
                
                # Check for email variations
                for col in ['Email', 'email', 'EMAIL', 'Email Address', 'email_address']:
                    if col in row and row[col] and row[col].strip():
                        email = row[col].strip()
                        break
                
                print(f"Extracted special case: email='{email}'")
                
                if not email:
                    error_messages.append(f"Row {row_num}: Missing required field (Email)")
                    error_count += 1
                    continue
                
                # Create special case email format
                special_email = f"{email.lower()}(specialcase)"
                
                # Check if member already exists in this batch
                existing_member = LunchBatchMember.query.filter_by(
                    batch_id=batch_id,
                    email=special_email
                ).first()
                
                if existing_member:
                    error_messages.append(f"Row {row_num}: Special case student {email} already exists in batch")
                    error_count += 1
                    continue
                
                # Create new special case member
                new_member = LunchBatchMember(
                    batch_id=batch_id,
                    email=special_email,
                    start_time=batch.start_time,
                    end_time=batch.end_time,
                    status='pending'
                )
                
                db.session.add(new_member)
                added_count += 1
                
            except Exception as e:
                error_messages.append(f"Row {row_num}: {str(e)}")
                error_count += 1
        
        # Commit all successful additions
        db.session.commit()
        
        # Prepare flash messages
        if added_count > 0:
            flash(f'Successfully added {added_count} special case users to batch', 'success')
        
        if error_count > 0:
            flash(f'{error_count} errors occurred during import. First few errors: {"; ".join(error_messages[:3])}', 'error')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error processing CSV file: {str(e)}', 'error')
    
    return redirect(url_for('admin_bp.view_batch', batch_id=batch_id))

@admin_bp.route('/delete-batch-member/<int:batch_id>/<int:member_id>', methods=['POST'])
def delete_batch_member(batch_id, member_id):
    check = admin_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import db, LunchBatchMember
    
    try:
        # Verify the member belongs to the batch
        member = LunchBatchMember.query.filter_by(
            id=member_id,
            batch_id=batch_id
        ).first_or_404()
        
        email = member.email
        
        db.session.delete(member)
        db.session.commit()
        
        flash(f'User {email} removed from batch successfully', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error removing student: {str(e)}', 'error')
    
    return redirect(url_for('admin_bp.view_batch', batch_id=batch_id))

@admin_bp.route('/generate-qr')
def generate_qr_page():
    """Display the QR code generation page"""
    # Check authentication
    if 'user_email' not in session or session.get('user_role') != 'admin':
        flash('Please log in as an admin to access this page.', 'error')
        return redirect(url_for('auth.login'))
    
    from utils.daily_code import generate_daily_code
    from datetime import date
    import qrcode
    import io
    import base64
    import json
    
    try:
        # Generate today's code with current reset counter
        today = date.today()
        reset_counter = get_daily_reset_counter()
        daily_token = generate_daily_code(today, reset_counter)
        
        # Create QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        
        # QR code data
        qr_data = {
            'type': 'daily_lunch',
            'token': daily_token,
            'date': today.isoformat()
        }
        
        qr.add_data(json.dumps(qr_data))
        qr.make(fit=True)
        
        # Create QR code image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return render_template('admin/generate_qr.html', 
                             qr_code=img_str, 
                             daily_code=daily_token,
                             date=today)
        
    except Exception as e:
        flash(f'Error generating QR code: {str(e)}', 'error')
        return redirect(url_for('admin_bp.lunch_batches'))

@admin_bp.route('/reset-daily-status', methods=['POST'])
def reset_daily_status():
    """Reset all batch member statuses for a new day and remove special case students"""
    from flask import jsonify
    
    # Check authentication for AJAX requests
    if 'user_email' not in session or session.get('user_role') != 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized access'})
    
    try:
        from models import db, LunchBatchMember
        from datetime import datetime, timedelta
        
        # Reset statuses for all members (since batches are now daily recurring)
        all_members = LunchBatchMember.query.all()
        
        reset_count = 0
        for member in all_members:
            if member.status == 'checked_in':
                member.status = 'pending'
                member.checked_in_at = None
                reset_count += 1
        
        # Remove special case students (those with (specialcase) in email)
        special_case_members = LunchBatchMember.query.filter(
            LunchBatchMember.email.like('%(specialcase)')
        ).all()
        
        removed_count = len(special_case_members)
        for special_member in special_case_members:
            db.session.delete(special_member)
        
        # Increment the daily reset counter for new QR code generation
        reset_counter = increment_daily_reset_counter()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Reset {reset_count} member statuses and removed {removed_count} special case students for the new day',
            'new_qr_needed': True,
            'reset_counter': reset_counter
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        })

def get_daily_reset_counter():
    """Get current reset counter for today"""
    from datetime import date
    import os
    
    today = date.today().isoformat()
    counter_file = os.path.join(os.path.dirname(__file__), '..', 'reset_counters.txt')
    
    try:
        if os.path.exists(counter_file):
            with open(counter_file, 'r') as f:
                lines = f.readlines()
                for line in lines:
                    if line.startswith(today + ':'):
                        return int(line.split(':')[1].strip())
        return 0
    except:
        return 0

def increment_daily_reset_counter():
    """Increment and return the reset counter for today"""
    from datetime import date
    import os
    
    today = date.today().isoformat()
    counter_file = os.path.join(os.path.dirname(__file__), '..', 'reset_counters.txt')
    
    # Get current counter
    current_counter = get_daily_reset_counter()
    new_counter = current_counter + 1
    
    # Update file
    try:
        lines = []
        if os.path.exists(counter_file):
            with open(counter_file, 'r') as f:
                lines = f.readlines()
        
        # Remove old entry for today if exists
        lines = [line for line in lines if not line.startswith(today + ':')]
        
        # Add new entry
        lines.append(f"{today}:{new_counter}\n")
        
        # Keep only last 7 days of entries
        if len(lines) > 7:
            lines = lines[-7:]
        
        with open(counter_file, 'w') as f:
            f.writelines(lines)
            
        return new_counter
    except:
        return 1

def auto_daily_reset_check():
    """Automatically reset daily status if needed - called on app startup/requests"""
    try:
        from models import db, LunchBatchMember, LunchBatch
        from datetime import datetime, date
        
        # Check if we need to reset (if any member has a check-in from a previous day)
        today = date.today()
        
        # Find members checked in on previous days
        old_checkins = LunchBatchMember.query.filter(
            LunchBatchMember.checked_in_at.isnot(None),
            db.func.date(LunchBatchMember.checked_in_at) < today
        ).all()
        
        if old_checkins:
            print(f"Auto-resetting {len(old_checkins)} old check-ins")
            
            # Reset all statuses
            all_members = LunchBatchMember.query.all()
            for member in all_members:
                if member.status == 'checked_in':
                    member.status = 'pending'
                    member.checked_in_at = None
            
            # Remove special case students
            special_case_members = LunchBatchMember.query.filter(
                LunchBatchMember.email.like('%(specialcase)')
            ).all()
            
            for special_member in special_case_members:
                db.session.delete(special_member)
            
            db.session.commit()
            print(f"Auto-reset completed: removed {len(special_case_members)} special cases")
        
        # Daily QR codes are now generated on-demand using utils/daily_code.py
        # No database storage needed - codes are deterministic based on date
        
    except Exception as e:
        print(f"Auto reset error: {e}")
        db.session.rollback()
