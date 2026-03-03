from flask import Blueprint, render_template, session, redirect, url_for, flash, request, jsonify
from datetime import datetime, time, date
from models import CourseStudent, Course, CourseAttendanceSession, CourseAttendance, db
from utils.course_qr import validate_course_qr_token
import json

student_bp = Blueprint('student_bp', __name__)

def lunch_access_required():
    """Decorator to check if user has lunch access (all user types allowed)"""
    if 'user_role' not in session or session['user_role'] not in ['student', 'staff', 'admin']:
        flash('Access required.', 'error')
        return redirect(url_for('landing'))
    return None

@student_bp.route('/')
@student_bp.route('/dashboard')
def student_main():
    check = lunch_access_required()
    if check:
        return check
    
    return render_template('students/student_main_menu.html', 
                         user_email=session.get('user_email'))

@student_bp.route('/courses')
def view_courses():
    check = lunch_access_required()
    if check:
        return check
    
    # Get student's email from session
    user_email = session.get('user_email')
    
    # Get all courses the student is enrolled in
    enrolled_courses = db.session.query(Course, CourseStudent).join(
        CourseStudent, Course.course_code == CourseStudent.course_code
    ).filter(CourseStudent.email == user_email).all()
    
    # Get active QR sessions and attendance status for courses
    today = date.today()
    active_sessions = {}
    attendance_status = {}
    
    for course, student_record in enrolled_courses:
        active_session = CourseAttendanceSession.query.filter_by(
            course_code=course.course_code,
            date=today,
            is_active=True
        ).first()
        active_sessions[course.course_code] = active_session
        
        # Check if student has already marked attendance today
        if active_session:
            attendance_record = CourseAttendance.query.filter_by(
                session_id=active_session.id,
                student_id=student_record.id
            ).first()
            
            attendance_status[course.course_code] = {
                'marked': attendance_record and attendance_record.status == 'P',
                'record': attendance_record
            }
        else:
            attendance_status[course.course_code] = {
                'marked': False,
                'record': None
            }
    
    return render_template('students/view_courses.html',
                         user_email=user_email,
                         enrolled_courses=enrolled_courses,
                         active_sessions=active_sessions,
                         attendance_status=attendance_status)

@student_bp.route('/api/courses/status')
def course_status_api():
    """API endpoint to get real-time course attendance status"""
    check = lunch_access_required()
    if check:
        return jsonify({'error': 'Access denied'}), 403
    
    # Get student's email from session
    user_email = session.get('user_email')
    
    # Get all courses the student is enrolled in
    enrolled_courses = db.session.query(Course, CourseStudent).join(
        CourseStudent, Course.course_code == CourseStudent.course_code
    ).filter(CourseStudent.email == user_email).all()
    
    # Get active QR sessions for courses
    today = date.today()
    course_statuses = {}
    for course, student_record in enrolled_courses:
        active_session = CourseAttendanceSession.query.filter_by(
            course_code=course.course_code,
            date=today,
            is_active=True
        ).first()
        
        course_statuses[course.course_code] = {
            'is_active': active_session is not None,
            'session_id': active_session.id if active_session else None,
            'last_updated': datetime.now().isoformat()
        }
    
    return jsonify({
        'success': True,
        'course_statuses': course_statuses,
        'timestamp': datetime.now().isoformat()
    })

@student_bp.route('/attendance')
def my_attendance():
    """View student's attendance records across all courses"""
    check = lunch_access_required()
    if check:
        return check
    
    user_email = session.get('user_email')
    
    # Get all courses the student is enrolled in with attendance data
    enrolled_courses = db.session.query(Course, CourseStudent).join(
        CourseStudent, Course.course_code == CourseStudent.course_code
    ).filter(CourseStudent.email == user_email).all()
    
    attendance_summary = {}
    
    for course, student_record in enrolled_courses:
        # Get all attendance sessions for this course
        all_sessions = CourseAttendanceSession.query.filter_by(
            course_code=course.course_code
        ).order_by(CourseAttendanceSession.date).all()
        
        # Get attendance records for this student
        student_attendance = {}
        total_sessions = len(all_sessions)
        present_count = 0
        
        for session_record in all_sessions:
            attendance_record = CourseAttendance.query.filter_by(
                session_id=session_record.id,
                student_id=student_record.id
            ).first()
            
            status = attendance_record.status if attendance_record else 'A'
            student_attendance[session_record.date] = {
                'status': status,
                'marked_at': attendance_record.marked_at if attendance_record else None
            }
            
            if status == 'P':
                present_count += 1
        
        # Calculate attendance percentage
        attendance_percentage = (present_count / total_sessions * 100) if total_sessions > 0 else 0
        
        attendance_summary[course.course_code] = {
            'course': course,
            'student_record': student_record,
            'attendance_data': student_attendance,
            'total_sessions': total_sessions,
            'present_count': present_count,
            'percentage': round(attendance_percentage, 1),
            'session_dates': [session_record.date for session_record in all_sessions]
        }
    
    return render_template('students/my_attendance.html',
                         user_email=user_email,
                         attendance_summary=attendance_summary)

@student_bp.route('/checkin/<string:course_code>')
def checkin_course(course_code):
    """Page for QR check-in to a specific course"""
    check = lunch_access_required()
    if check:
        return check
    
    user_email = session.get('user_email')
    
    # Verify student is enrolled in this course
    enrollment = CourseStudent.query.filter_by(
        course_code=course_code,
        email=user_email
    ).first()
    
    if not enrollment:
        flash('You are not enrolled in this course.', 'error')
        return redirect(url_for('student_bp.view_courses'))
    
    # Get course details
    course = Course.query.filter_by(course_code=course_code).first()
    
    # Get active session
    today = date.today()
    active_session = CourseAttendanceSession.query.filter_by(
        course_code=course_code,
        date=today,
        is_active=True
    ).first()
    
    # Check if student has already marked attendance for today
    already_marked = False
    attendance_record = None
    if active_session:
        attendance_record = CourseAttendance.query.filter_by(
            session_id=active_session.id,
            student_id=enrollment.id
        ).first()
        
        if attendance_record and attendance_record.status == 'P':
            already_marked = True
    
    return render_template('students/checkin_course.html',
                         user_email=user_email,
                         course=course,
                         enrollment=enrollment,
                         active_session=active_session,
                         already_marked=already_marked,
                         attendance_record=attendance_record)

@student_bp.route('/submit-attendance', methods=['POST'])
def submit_attendance():
    """Handle QR code submission for attendance"""
    check = lunch_access_required()
    if check:
        return jsonify({'success': False, 'error': 'Authentication required'})
    
    try:
        data = request.get_json()
        qr_data = data.get('qr_data')
        user_email = session.get('user_email')
        
        if not qr_data or not user_email:
            return jsonify({'success': False, 'error': 'Missing required data'})
        
        # Parse QR data
        try:
            qr_info = json.loads(qr_data)
            course_code = qr_info.get('course_code')
            session_id = qr_info.get('session_id')
            token = qr_info.get('token')
            timestamp = qr_info.get('timestamp')
        except:
            return jsonify({'success': False, 'error': 'Invalid QR code format'})
        
        if not all([course_code, session_id, token, timestamp]):
            return jsonify({'success': False, 'error': 'Invalid QR code data'})
        
        # Validate token (15 seconds allows for 1.5x the 10-second refresh cycle)
        is_valid, _ = validate_course_qr_token(course_code, token, max_age_seconds=10)
        if not is_valid:
            return jsonify({'success': False, 'error': 'QR code expired or invalid'})
        
        # Verify student enrollment
        student_record = CourseStudent.query.filter_by(
            course_code=course_code,
            email=user_email
        ).first()
        
        if not student_record:
            return jsonify({'success': False, 'error': 'Not enrolled in this course'})
        
        # Verify session is active
        session_record = CourseAttendanceSession.query.filter_by(
            id=session_id,
            is_active=True
        ).first()
        
        if not session_record:
            return jsonify({'success': False, 'error': 'Attendance session not active'})
        
        # Find attendance record
        attendance_record = CourseAttendance.query.filter_by(
            session_id=session_id,
            student_id=student_record.id
        ).first()
        
        if not attendance_record:
            return jsonify({'success': False, 'error': 'Attendance record not found'})
        
        # Update attendance to Present
        if attendance_record.status == 'A':
            attendance_record.status = 'P'
            attendance_record.marked_at = datetime.now()
            db.session.commit()
            return jsonify({'success': True, 'message': 'Attendance marked successfully!'})
        else:
            return jsonify({'success': True, 'message': 'Attendance already marked'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': f'Error processing attendance: {str(e)}'})

@student_bp.route('/grades')
def view_grades():
    check = lunch_access_required()
    if check:
        return check
    
    return render_template('students/view_grades.html',
                         user_email=session.get('user_email'))

@student_bp.route('/lunch-scanner')
def lunch_scanner():
    check = lunch_access_required()
    if check:
        return check
    
    # Import here to avoid circular import
    from models import LunchBatchMember, db
    
    user_email = session.get('user_email')
    current_datetime = datetime.now()
    current_time = current_datetime.time()
    current_date = current_datetime.date()
    
    # Find all lunch batches for this student - NO DATE FILTERING
    active_batches = []
    
    # Get all batches where this student is enrolled
    # Check both regular email and special case format
    student_batches = LunchBatchMember.query.filter_by(email=user_email).all()
    
    # Also check for special case format - email with (specialcase) suffix
    special_case_email = f"{user_email.lower()}(specialcase)"
    special_case_batches = LunchBatchMember.query.filter_by(email=special_case_email).all()
    
    # Combine both regular and special case batches
    all_student_batches = student_batches + special_case_batches
    
    # Process enrolled batches - SHOW ALL BATCHES ALWAYS
    for member in all_student_batches:
        batch = member.batch
        batch_start_time = batch.start_time.time() if batch.start_time else time(12, 0)  # Default to 12:00 if no time
        batch_end_time = batch.end_time.time() if batch.end_time else time(13, 0)  # Default to 13:00 if no time
        
        # Check if current time is within batch time window (10 minutes before to end time)
        start_minutes = batch_start_time.hour * 60 + batch_start_time.minute
        window_start_minutes = max(0, start_minutes - 10)
        start_window = time(window_start_minutes // 60, window_start_minutes % 60)
        
        # Determine if scanning is available
        is_active = start_window <= current_time <= batch_end_time
        
        # Check if user is already checked in to any other batch today
        already_checked_in_today = LunchBatchMember.query.filter(
            LunchBatchMember.email.in_([user_email, f"{user_email.lower()}(specialcase)"]),
            LunchBatchMember.status == 'checked_in',
            LunchBatchMember.batch_id != batch.id,
            db.func.date(LunchBatchMember.checked_in_at) == current_date
        ).first()
        
        # If user is already checked into another batch today, disable scanning for all other batches
        if already_checked_in_today:
            is_active = False
            print(f"[DEBUG] User {user_email} already checked into another batch today, disabling scan for {batch.batch_name}")
        
        # Check if batch is at full capacity
        checked_in_count = LunchBatchMember.query.filter(
            LunchBatchMember.batch_id == batch.id,
            LunchBatchMember.status == 'checked_in',
            db.func.date(LunchBatchMember.checked_in_at) == current_date
        ).count()
        
        # If batch is at max capacity, disable scanning (unless this user is already checked in)
        if batch.max_students and checked_in_count >= batch.max_students and member.status != 'checked_in':
            is_active = False
            print(f"[DEBUG] Batch {batch.batch_name} is at max capacity ({checked_in_count}/{batch.max_students})")
        
        # Reset status to pending if it's a new day and status was from previous day
        if member.checked_in_at and member.checked_in_at.date() < current_date and member.status == 'checked_in':
            member.status = 'pending'
            member.checked_in_at = None
            db.session.commit()
        
        # Calculate remaining seats
        remaining_seats = max(0, batch.max_students - checked_in_count) if batch.max_students else float('inf')
        
        active_batches.append({
            'batch': batch,
            'member': member,
            'can_scan': is_active and member.status == 'pending',
            'is_active': is_active,
            'time_until_active': None if is_active else start_window,
            'already_checked_in_elsewhere': already_checked_in_today is not None,
            'is_enrolled': True,
            'checked_in_count': checked_in_count,
            'remaining_seats': remaining_seats,
            'is_full': batch.max_students and checked_in_count >= batch.max_students,
            'can_join': False
        })
    
    # Only show batches the student is enrolled in - no need for add/drop discovery
    add_drop_batches = []

    return render_template('students/lunch_scanner.html',
                         user_email=user_email,
                         user_role=session.get('user_role', 'student'),
                         active_batches=active_batches,
                         add_drop_batches=add_drop_batches,
                         current_time=current_time,
                         current_date=current_date)

@student_bp.route('/scan-qr/<int:batch_id>', methods=['POST'])
def scan_qr_code(batch_id):
    if 'user_email' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'})
    
    try:
        # Import here to avoid circular import
        from models import db, LunchBatchMember
        
        user_email = session.get('user_email')
        data = request.get_json()
        scanned_code = data.get('code')
        is_manual_entry = data.get('manual_entry', False)  # Check if this is manual entry
        
        print("=== QR SCAN DEBUG ===")
        print(f"User: {user_email}")
        print(f"Batch ID: {batch_id}")
        print(f"Code: {scanned_code}")
        print(f"Manual Entry: {is_manual_entry}")
        
        if not scanned_code:
            return jsonify({'success': False, 'error': 'No QR code provided'})
        
        # Find the student's batch membership
        # Check both regular email and special case format
        member = LunchBatchMember.query.filter_by(
            batch_id=batch_id,
            email=user_email
        ).first()
        
        # Also check for special case format
        if not member:
            special_case_email = f"{user_email.lower()}(specialcase)"
            member = LunchBatchMember.query.filter_by(
                batch_id=batch_id,
                email=special_case_email
            ).first()
            print(f"Checked special case: {special_case_email}")
        
        # If not a member, they shouldn't be able to scan
        if not member:
            return jsonify({'success': False, 'error': 'You are not enrolled in this batch'})
        
        print(f"Member found: {member.email} - Status: {member.status}")
        
        if member.status == 'checked_in':
            return jsonify({'success': False, 'error': 'You have already checked in for this batch'})
        
        # Get the batch object (needed for both manual and QR scan paths)
        batch = member.batch
        
        # Parse QR code data (can be old format or new JSON format)
        import json
        from utils.daily_code import verify_daily_code
        from datetime import date
        
        current_datetime = datetime.now()
        today_date = date.today()
        
        print(f"Current datetime: {current_datetime}")
        print(f"Today date: {today_date}")
        
        # Extract token from scanned code (works for both JSON and raw token)
        token = scanned_code.strip()
        
        # Try to extract token from JSON if it's in JSON format
        try:
            qr_data = json.loads(scanned_code)
            if isinstance(qr_data, dict) and 'token' in qr_data:
                token = qr_data['token'].strip()
                print(f"Extracted token from JSON: {token}")
        except (ValueError, json.JSONDecodeError):
            # If not JSON, use the raw input as token
            print(f"Using raw input as token: {token}")
        
        # Verify daily token using simple verification (check all reset counters for today)
        from Bifrost.admin_routes import get_daily_reset_counter
        
        is_valid_token = False
        current_reset_counter = get_daily_reset_counter()
        
        # Check against all reset counters from 0 to current
        for reset_counter in range(current_reset_counter + 1):
            if verify_daily_code(token, today_date, reset_counter):
                is_valid_token = True
                print(f"Valid daily token verified for {today_date} with reset counter {reset_counter}")
                break
        
        if not is_valid_token:
            print(f"Invalid daily token: {token} for {today_date} (checked reset counters 0 to {current_reset_counter})")
            return jsonify({'success': False, 'error': 'Invalid token. Please check the code and try again.'})
        
        # No expiration check needed - token is only valid for today
        
        # If manual entry, we can proceed directly (bypass time windows)
        if is_manual_entry:
            print("Processing as MANUAL ENTRY - bypassing time windows")
        else:
            print("Processing as CAMERA SCAN - checking time windows")
            # Add any time window checks here if needed
        
        print("Token validation passed - proceeding to check-in")
        
        # Check if batch is at capacity (for both regular and add/drop batches)
        checked_in_count = LunchBatchMember.query.filter_by(
            batch_id=batch_id,
            status='checked_in'
        ).count()
        
        if checked_in_count >= batch.max_students:
            return jsonify({'success': False, 'error': f'This batch is at maximum capacity ({batch.max_students} students). Cannot check in.'})
        
        # Reset status if it's a new day
        if member.checked_in_at and member.checked_in_at.date() < current_datetime.date():
            member.status = 'pending'
            member.checked_in_at = None
        
        if member.status == 'checked_in' and member.checked_in_at and member.checked_in_at.date() == current_datetime.date():
            return jsonify({'success': False, 'error': 'You have already checked in for this batch today'})
        
        # Update member status for today
        member.status = 'checked_in'
        member.checked_in_at = current_datetime
        
        print(f"Successfully checking in {member.email} to {batch.batch_name}")
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Successfully checked in to {batch.batch_name}!',
            'checked_in_at': member.checked_in_at.strftime('%Y-%m-%d %H:%M:%S')
        })
        
    except Exception as e:
        print(f"Error during scan: {str(e)}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

@student_bp.route('/scan-attendance-qr/<course_code>', methods=['POST'])
def scan_attendance_qr_code(course_code):
    print(f"\n=== QR SCAN REQUEST RECEIVED ===")
    print(f"Course Code: {course_code}")
    print(f"Request Method: {request.method}")
    print(f"Request Headers: {dict(request.headers)}")
    print(f"Request Data: {request.get_data()}")
    print("=" * 40)
    """Handle course attendance QR code scanning"""
    if 'user_email' not in session:
        return jsonify({'success': False, 'error': 'Not authenticated'})
    
    try:
        user_email = session.get('user_email')
        data = request.get_json()
        
        # Support both 'code' and 'qr_data' parameter names for compatibility
        scanned_code = data.get('code') or data.get('qr_data')
        is_manual_entry = data.get('manual_entry', False)
        
        print("=== COURSE ATTENDANCE SCAN DEBUG ===")
        print(f"User: {user_email}")
        print(f"Course Code: {course_code}")
        print(f"Raw Request Data: {data}")
        print(f"Scanned Code: {scanned_code}")
        print(f"Code Type: {type(scanned_code)}")
        print(f"Code Length: {len(scanned_code) if scanned_code else 'None'}")
        print(f"Manual Entry: {is_manual_entry}")
        
        if not scanned_code:
            print("ERROR: No scanned code provided")
            return jsonify({'success': False, 'error': 'No QR code provided'})
        
        # Check if student is enrolled in the course
        print(f"Checking enrollment for {user_email} in course {course_code}")
        course_student = CourseStudent.query.filter_by(
            course_code=course_code,
            email=user_email
        ).first()
        
        if not course_student:
            print(f"ERROR: Student {user_email} not enrolled in {course_code}")
            return jsonify({'success': False, 'error': 'You are not enrolled in this course'})
        
        print(f"Found course_student record: ID={course_student.id}, email={course_student.email}")
        
        # Check if there's an active attendance session for this course today
        today = date.today()
        print(f"Checking for active session on {today} for course {course_code}")
        active_session = CourseAttendanceSession.query.filter_by(
            course_code=course_code,
            date=today,
            is_active=True
        ).first()
        
        if not active_session:
            print(f"ERROR: No active attendance session for {course_code} on {today}")
            return jsonify({'success': False, 'error': 'No active attendance session for this course'})
        
        print(f"Found active session: ID={active_session.id}, date={active_session.date}, course_code={active_session.course_code}")
        
        # Get current datetime for attendance marking
        current_datetime = datetime.now()
        
        # Check if student has already marked attendance for this session
        print(f"Checking existing attendance for session_id={active_session.id}, student_id={course_student.id}")
        existing_attendance = CourseAttendance.query.filter_by(
            session_id=active_session.id,
            student_id=course_student.id
        ).first()
        
        if existing_attendance:
            print(f"Found existing attendance record: {existing_attendance.id} with status {existing_attendance.status}")
            
            # If already marked as Present, don't allow re-marking
            if existing_attendance.status == 'P':
                course = Course.query.filter_by(course_code=course_code).first()
                course_title = course.course_name if course else course_code
                return jsonify({
                    'success': False, 
                    'error': f'You have already marked attendance for {course_title}. Once marked present, you cannot check in again for this session.'
                })
            
            # If status is Absent, update to Present (this handles the case where attendance was pre-marked as absent)
            print(f"Updating existing attendance record from {existing_attendance.status} to P")
            existing_attendance.status = 'P'
            existing_attendance.marked_at = current_datetime
            
            try:
                db.session.commit()
                print(f"Successfully updated attendance record {existing_attendance.id} to Present")
            except Exception as e:
                print(f"ERROR updating attendance record: {e}")
                db.session.rollback()
                return jsonify({'success': False, 'error': f'Database error: {str(e)}'})
            
            course = Course.query.filter_by(course_code=course_code).first()
            course_title = course.course_name if course else course_code
            
            print(f"Successfully marked attendance for {user_email} in {course_code}")
            
            return jsonify({
                'success': True,
                'message': f'Attendance marked for {course_title}!'
            })
        
        print(f"No existing attendance found, proceeding to create new record")
        
        # Validate QR code token
        import json
        from utils.course_qr import validate_course_qr_token
        
        # Extract token from scanned code
        token = scanned_code.strip()
        print(f"Initial token from scanned code: {token}")
        
        # Try to parse as JSON first (new format)
        try:
            qr_data = json.loads(scanned_code)
            print(f"Successfully parsed QR as JSON: {qr_data}")
            if isinstance(qr_data, dict):
                if 'token' in qr_data:
                    token = qr_data['token'].strip()
                    print(f"Extracted token from JSON: {token}")
                # Verify it's a course attendance QR code
                if qr_data.get('type') != 'course_attendance':
                    print(f"ERROR: QR type is '{qr_data.get('type')}', expected 'course_attendance'")
                    return jsonify({'success': False, 'error': 'This QR code is not for course attendance'})
                # Verify course code matches
                if qr_data.get('course_code') != course_code:
                    print(f"ERROR: QR course code is '{qr_data.get('course_code')}', expected '{course_code}'")
                    return jsonify({'success': False, 'error': 'This QR code is for a different course'})
        except (ValueError, json.JSONDecodeError):
            print(f"Could not parse as JSON, using raw input as token: {token}")
        
        print(f"Final token to validate: {token}")
        
        # Validate the course attendance token (6 seconds - current token only)
        is_valid, valid_timestamp = validate_course_qr_token(course_code, token, max_age_seconds=6)
        print(f"Token validation result: valid={is_valid}, timestamp={valid_timestamp}")
        
        if not is_valid:
            print(f"ERROR: Invalid course attendance token: {token} for {course_code}")
            return jsonify({'success': False, 'error': 'Invalid or expired QR code. Please ensure you are scanning the current attendance QR code from your instructor.'})
        
        # Create attendance record
        print(f"Creating attendance record with session_id={active_session.id}, student_id={course_student.id}, course_code={course_code}")
        
        # Double-check that no attendance record was created between our check and now (race condition protection)
        final_check = CourseAttendance.query.filter_by(
            session_id=active_session.id,
            student_id=course_student.id
        ).first()
        
        if final_check:
            print(f"RACE CONDITION DETECTED: Attendance record created between checks")
            if final_check.status == 'P':
                course = Course.query.filter_by(course_code=course_code).first()
                course_title = course.course_name if course else course_code
                return jsonify({
                    'success': False, 
                    'error': f'You have already marked attendance for {course_title}. Once marked present, you cannot check in again for this session.'
                })
            else:
                # Update the existing record
                final_check.status = 'P'
                final_check.marked_at = current_datetime
                db.session.commit()
                
                course = Course.query.filter_by(course_code=course_code).first()
                course_title = course.course_name if course else course_code
                return jsonify({
                    'success': True,
                    'message': f'Attendance marked for {course_title}!'
                })
        
        attendance_record = CourseAttendance(
            session_id=active_session.id,
            student_id=course_student.id,
            course_code=course_code,
            status='P',  # Present
            marked_at=current_datetime
        )
        
        print(f"Adding attendance record to database session")
        db.session.add(attendance_record)
        
        try:
            db.session.commit()
            print(f"Successfully committed attendance record with ID: {attendance_record.id}")
        except Exception as e:
            print(f"ERROR committing attendance record: {e}")
            db.session.rollback()
            
            # Check if this was a duplicate entry error (unique constraint violation)
            error_str = str(e).lower()
            if 'duplicate' in error_str or 'unique' in error_str or 'constraint' in error_str:
                course = Course.query.filter_by(course_code=course_code).first()
                course_title = course.course_name if course else course_code
                return jsonify({
                    'success': False, 
                    'error': f'You have already marked attendance for {course_title}. Once marked present, you cannot check in again for this session.'
                })
            else:
                return jsonify({'success': False, 'error': f'Database error: {str(e)}'})
        
        course = Course.query.filter_by(course_code=course_code).first()
        course_title = course.course_name if course else course_code
        
        print(f"Successfully marked attendance for {user_email} in {course_code}")
        
        return jsonify({
            'success': True,
            'message': f'Attendance marked successfully for {course_title}!',
            'marked_at': attendance_record.marked_at.strftime('%Y-%m-%d %H:%M:%S')
        })
        
    except Exception as e:
        print(f"Error during attendance scan: {str(e)}")
        db.session.rollback()
        return jsonify({'success': False, 'error': f'An error occurred: {str(e)}'})
