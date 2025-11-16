from flask import Blueprint, render_template, session, redirect, url_for, flash, jsonify, request
from models import Staff, Course, CourseStudent, CourseAttendanceSession, CourseAttendance, db
from utils.course_qr import generate_course_qr_token, generate_course_qr_image, is_qr_token_expired, validate_course_qr_token
from datetime import date, datetime
import json

staff_bp = Blueprint('staff_bp', __name__)

def staff_required():
    """Decorator to check if user is staff"""
    if 'user_role' not in session or session['user_role'] not in ['staff', 'admin']:
        flash('Staff access required.', 'error')
        return redirect(url_for('landing'))
    return None

@staff_bp.route('/')
@staff_bp.route('/dashboard')
def staff_main():
    check = staff_required()
    if check:
        return check
    
    return render_template('staff/staff_main_menu.html', 
                         user_email=session.get('user_email'))

@staff_bp.route('/classes')
def manage_classes():
    check = staff_required()
    if check:
        return check
    
    from models import Staff, Course
    
    # Get the current staff member's courses
    user_email = session.get('user_email')
    staff = Staff.query.filter_by(email=user_email).first()
    
    courses = []
    if staff:
        # Get all courses taught by this staff member (using many-to-many relationship)
        courses = list(staff.taught_courses)
    
    return render_template('staff/manage_classes.html',
                         user_email=session.get('user_email'),
                         courses=courses,
                         staff=staff)

@staff_bp.route('/view-class/<string:course_code>')
def view_class(course_code):
    check = staff_required()
    if check:
        return check
    
    # Get the current staff member
    user_email = session.get('user_email')
    staff = Staff.query.filter_by(email=user_email).first()
    
    if not staff:
        flash('Staff profile not found. Please contact administrator.', 'error')
        return redirect(url_for('staff_bp.manage_classes'))
    
    # Get the course and verify the staff member teaches it (check many-to-many relationship)
    course = Course.query.filter_by(course_code=course_code).first_or_404()
    if staff not in course.instructors.all():
        flash('You are not authorized to view this course.', 'error')
        return redirect(url_for('staff_bp.manage_classes'))
    
    # Get all students in this course
    students = CourseStudent.query.filter_by(course_code=course_code).all()
    
    # Get today's attendance session if it exists
    today = date.today()
    attendance_session = CourseAttendanceSession.query.filter_by(
        course_code=course_code, 
        date=today
    ).first()
    
    # Get attendance data for displaying
    attendance_data = {}
    attendance_dates = []
    
    if students:
        # Get all attendance sessions for this course (for date columns)
        all_sessions = CourseAttendanceSession.query.filter_by(course_code=course_code).order_by(CourseAttendanceSession.date).all()
        attendance_dates = [session_record.date for session_record in all_sessions]
        
        # Get attendance records for all students
        for student in students:
            student_attendance = {}
            for session_record in all_sessions:
                attendance_record = CourseAttendance.query.filter_by(
                    session_id=session_record.id,
                    student_id=student.id
                ).first()
                student_attendance[session_record.date] = attendance_record.status if attendance_record else 'A'
            
            # Calculate attendance percentage
            total_days = len(attendance_dates)
            present_days = sum(1 for status in student_attendance.values() if status == 'P')
            attendance_percentage = (present_days / total_days * 100) if total_days > 0 else 0
            
            attendance_data[student.id] = {
                'attendance': student_attendance,
                'percentage': round(attendance_percentage, 1)
            }
    
    return render_template('staff/view_class.html',
                         user_email=session.get('user_email'),
                         course=course,
                         students=students,
                         staff=staff,
                         attendance_session=attendance_session,
                         attendance_data=attendance_data,
                         attendance_dates=attendance_dates)

@staff_bp.route('/start-attendance/<string:course_code>', methods=['POST'])
def start_attendance(course_code):
    """Start attendance session for a course"""
    check = staff_required()
    if check:
        return check
    
    try:
        # Get the current staff member
        user_email = session.get('user_email')
        staff = Staff.query.filter_by(email=user_email).first()
        
        if not staff:
            flash('Staff profile not found.', 'error')
            return redirect(url_for('staff_bp.view_class', course_code=course_code))
        
        # Verify the staff member teaches this course (check many-to-many relationship)
        course = Course.query.filter_by(course_code=course_code).first()
        if not course or staff not in course.instructors.all():
            flash('You are not authorized to manage attendance for this course.', 'error')
            return redirect(url_for('staff_bp.manage_classes'))
        
        today = date.today()
        
        # Check if session already exists for today
        existing_session = CourseAttendanceSession.query.filter_by(
            course_code=course_code,
            date=today
        ).first()
        
        if existing_session:
            if existing_session.is_active:
                flash('Attendance session is already active for today.', 'warning')
            else:
                # Reactivate existing session
                existing_session.is_active = True
                existing_session.started_at = datetime.now()
                token, timestamp = generate_course_qr_token(course_code)
                existing_session.current_qr_token = token
                existing_session.qr_last_updated = timestamp
                db.session.commit()
                flash('Attendance session reactivated!', 'success')
        else:
            # Create new session
            token, timestamp = generate_course_qr_token(course_code)
            new_session = CourseAttendanceSession(
                course_code=course_code,
                date=today,
                is_active=True,
                started_at=datetime.now(),
                current_qr_token=token,
                qr_last_updated=timestamp
            )
            db.session.add(new_session)
            db.session.flush()  # Get the session ID
            
            # Create attendance records for all students (default 'A')
            students = CourseStudent.query.filter_by(course_code=course_code).all()
            for student in students:
                attendance_record = CourseAttendance(
                    session_id=new_session.id,
                    course_code=course_code,
                    student_id=student.id,
                    status='A'
                )
                db.session.add(attendance_record)
            
            db.session.commit()
            flash(f'Attendance session started! New column added for {today.strftime("%Y-%m-%d")}.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error starting attendance session: {str(e)}', 'error')
    
    return redirect(url_for('staff_bp.view_class', course_code=course_code))

@staff_bp.route('/stop-attendance/<string:course_code>', methods=['POST'])
def stop_attendance(course_code):
    """Stop attendance session for a course"""
    check = staff_required()
    if check:
        return check
    
    try:
        # Get the current staff member
        user_email = session.get('user_email')
        staff = Staff.query.filter_by(email=user_email).first()
        
        if not staff:
            flash('Staff profile not found.', 'error')
            return redirect(url_for('staff_bp.view_class', course_code=course_code))
        
        # Verify the staff member teaches this course (check many-to-many relationship)
        course = Course.query.filter_by(course_code=course_code).first()
        if not course or staff not in course.instructors.all():
            flash('You are not authorized to manage attendance for this course.', 'error')
            return redirect(url_for('staff_bp.manage_classes'))
        
        today = date.today()
        
        # Find and stop the session
        session_record = CourseAttendanceSession.query.filter_by(
            course_code=course_code,
            date=today
        ).first()
        
        if session_record and session_record.is_active:
            session_record.is_active = False
            session_record.ended_at = datetime.now()
            session_record.current_qr_token = None
            db.session.commit()
            flash('Attendance session stopped.', 'success')
        else:
            flash('No active attendance session found for today.', 'warning')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error stopping attendance session: {str(e)}', 'error')
    
    return redirect(url_for('staff_bp.view_class', course_code=course_code))

@staff_bp.route('/get-qr/<string:course_code>')
def get_course_qr(course_code):
    """Get current QR code for course attendance"""
    check = staff_required()
    if check:
        return check
    
    try:
        # Get the current staff member
        user_email = session.get('user_email')
        staff = Staff.query.filter_by(email=user_email).first()
        
        if not staff:
            return jsonify({'success': False, 'error': 'Staff profile not found'})
        
        # Verify the staff member teaches this course (check many-to-many relationship)
        course = Course.query.filter_by(course_code=course_code).first()
        if not course or staff not in course.instructors.all():
            return jsonify({'success': False, 'error': 'Unauthorized'})
        
        today = date.today()
        session_record = CourseAttendanceSession.query.filter_by(
            course_code=course_code,
            date=today,
            is_active=True
        ).first()
        
        if not session_record:
            return jsonify({'success': False, 'error': 'No active session'})
        
        # Check if QR needs refresh (every 10 seconds)
        if is_qr_token_expired(session_record.qr_last_updated, 10) or not session_record.current_qr_token:
            # Generate new QR
            img_str, token, timestamp = generate_course_qr_image(course_code, session_record.id)
            
            print(f"QR GENERATION DEBUG: Generated NEW token for {course_code}")
            print(f"QR GENERATION DEBUG: Token: {token}")
            print(f"QR GENERATION DEBUG: Timestamp: {timestamp}")
            
            # Update session with new token
            session_record.current_qr_token = token
            session_record.qr_last_updated = timestamp
            db.session.commit()
        else:
            # Use existing stored token for consistency
            token = session_record.current_qr_token
            timestamp = session_record.qr_last_updated
            
            print(f"QR GENERATION DEBUG: Using STORED token for {course_code}")
            print(f"QR GENERATION DEBUG: Token: {token}")
            print(f"QR GENERATION DEBUG: Timestamp: {timestamp}")
            print(f"QR GENERATION DEBUG: Last updated: {session_record.qr_last_updated}")
            
            # Generate QR image with the stored token
            from utils.course_qr import generate_course_qr_token
            import qrcode
            import io
            import base64
            import json
            
            # Create QR data using stored token
            qr_data = {
                'type': 'course_attendance',
                'course_code': course_code,
                'token': token,
                'timestamp': timestamp.isoformat() if timestamp else None,
                'session_id': session_record.id
            }
            
            # Create QR code
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            
            qr.add_data(json.dumps(qr_data))
            qr.make(fit=True)
            
            # Create QR code image
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Convert to base64
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            img_str = base64.b64encode(buffer.getvalue()).decode()
        
        if img_str:
            return jsonify({
                'success': True,
                'qr_image': img_str,
                'course_code': course_code,
                'timestamp': timestamp.isoformat() if timestamp else None
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to generate QR code'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@staff_bp.route('/reports')
def staff_reports():
    check = staff_required()
    if check:
        return check
    
    return render_template('staff/staff_reports.html',
                         user_email=session.get('user_email'))

@staff_bp.route('/mark-attendance-exception/<string:course_code>', methods=['POST'])
def mark_attendance_exception(course_code):
    check = staff_required()
    if check:
        return check
        
    try:
        data = json.loads(request.data) if request.data else {}
        student_email = data.get('student_email', '').strip()
        
        if not student_email:
            return jsonify({'success': False, 'error': 'Student email is required'})
        
        # Verify the course exists and belongs to this staff member
        user_email = session.get('user_email')
        staff = Staff.query.filter_by(email=user_email).first()
        if not staff:
            return jsonify({'success': False, 'error': 'Staff not found'})
            
        course = Course.query.filter_by(course_code=course_code).first()
        if not course or staff not in course.instructors.all():
            return jsonify({'success': False, 'error': 'Course not found or access denied'})
        
        # Check if there's an active attendance session
        active_session = CourseAttendanceSession.query.filter_by(
            course_code=course_code,
            is_active=True,
            date=date.today()
        ).first()
        
        if not active_session:
            return jsonify({'success': False, 'error': 'No active attendance session found'})
        
        # Find the student enrolled in this course
        student_enrollment = CourseStudent.query.filter(
            CourseStudent.course_code == course_code,
            CourseStudent.email == student_email
        ).first()
        
        if not student_enrollment:
            return jsonify({'success': False, 'error': f'Student {student_email} not found in this course'})
        
        # Check if attendance already exists for this student today
        existing_attendance = CourseAttendance.query.filter_by(
            session_id=active_session.id,
            student_id=student_enrollment.id
        ).first()
        
        if existing_attendance:
            # Update existing attendance to Present
            existing_attendance.status = 'P'
            existing_attendance.submitted_at = datetime.now()
            action_message = f"Updated {student_enrollment.name}'s attendance to Present"
        else:
            # Create new attendance record
            attendance = CourseAttendance(
                session_id=active_session.id,
                student_id=student_enrollment.id,
                status='P',  # Present
                submitted_at=datetime.now()
            )
            db.session.add(attendance)
            action_message = f"Marked {student_enrollment.name} as Present (Exception)"
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': action_message,
            'student_name': student_enrollment.name,
            'student_email': student_email
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'})

@staff_bp.route('/add-student/<string:course_code>', methods=['POST'])
def add_student_to_course(course_code):
    check = staff_required()
    if check:
        return check
        
    try:
        data = json.loads(request.data) if request.data else {}
        name = data.get('name', '').strip()
        prn = data.get('prn', '').strip()
        email = data.get('email', '').strip()
        
        if not all([name, prn, email]):
            return jsonify({'success': False, 'error': 'All fields are required'})
        
        # Verify the course exists and belongs to this staff member
        user_email = session.get('user_email')
        staff = Staff.query.filter_by(email=user_email).first()
        if not staff:
            return jsonify({'success': False, 'error': 'Staff not found'})
            
        course = Course.query.filter_by(course_code=course_code).first()
        if not course or staff not in course.instructors.all():
            return jsonify({'success': False, 'error': 'Course not found or access denied'})
        
        # Check if student already exists in this course
        existing_student = CourseStudent.query.filter_by(
            course_code=course_code,
            email=email
        ).first()
        
        if existing_student:
            return jsonify({'success': False, 'error': f'Student {email} is already enrolled in this course'})
        
        # Check if PRN is already used in this course
        existing_prn = CourseStudent.query.filter_by(
            course_code=course_code,
            prn=prn
        ).first()
        
        if existing_prn:
            return jsonify({'success': False, 'error': f'PRN {prn} is already used in this course'})
        
        # Add new student
        new_student = CourseStudent(
            course_code=course_code,
            name=name,
            prn=prn,
            email=email
        )
        
        db.session.add(new_student)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Successfully added {name} to the course',
            'student_name': name,
            'student_email': email
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'})

@staff_bp.route('/remove-student/<string:course_code>', methods=['POST'])
def remove_student_from_course(course_code):
    check = staff_required()
    if check:
        return check
        
    try:
        data = json.loads(request.data) if request.data else {}
        email = data.get('email', '').strip()
        
        if not email:
            return jsonify({'success': False, 'error': 'Student email is required'})
        
        # Verify the course exists and belongs to this staff member
        user_email = session.get('user_email')
        staff = Staff.query.filter_by(email=user_email).first()
        if not staff:
            return jsonify({'success': False, 'error': 'Staff not found'})
            
        course = Course.query.filter_by(course_code=course_code).first()
        if not course or staff not in course.instructors.all():
            return jsonify({'success': False, 'error': 'Course not found or access denied'})
        
        # Find the student
        student = CourseStudent.query.filter_by(
            course_code=course_code,
            email=email
        ).first()
        
        if not student:
            return jsonify({'success': False, 'error': f'Student {email} not found in this course'})
        
        # Remove related attendance records first
        CourseAttendance.query.filter_by(student_id=student.id).delete()
        
        # Remove the student
        student_name = student.name
        db.session.delete(student)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Successfully removed {student_name} from the course',
            'student_name': student_name,
            'student_email': email
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'})

@staff_bp.route('/export-excel/<string:course_code>')
def export_attendance_excel(course_code):
    check = staff_required()
    if check:
        return check
        
    try:
        from io import BytesIO
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        
        # Verify the course exists and belongs to this staff member
        user_email = session.get('user_email')
        staff = Staff.query.filter_by(email=user_email).first()
        if not staff:
            return jsonify({'success': False, 'error': 'Staff not found'})
            
        course = Course.query.filter_by(course_code=course_code).first()
        if not course or staff not in course.instructors.all():
            return jsonify({'success': False, 'error': 'Course not found or access denied'})
        
        # Get all students and attendance data (reuse existing logic)
        students = CourseStudent.query.filter_by(course_code=course_code).all()
        
        # Get attendance sessions for the course
        sessions = CourseAttendanceSession.query.filter_by(course_code=course_code).all()
        attendance_dates = [session.date for session in sessions]
        attendance_dates.sort()
        
        # Get attendance data
        attendance_data = {}
        for student in students:
            student_attendance = {}
            present_days = 0
            
            for session_date in attendance_dates:
                # Find session for this date
                session = next((s for s in sessions if s.date == session_date), None)
                if session:
                    # Check if student attended
                    attendance = CourseAttendance.query.filter_by(
                        session_id=session.id,
                        student_id=student.id
                    ).first()
                    status = attendance.status if attendance else 'A'
                    student_attendance[session_date] = status
                    if status == 'P':
                        present_days += 1
                else:
                    student_attendance[session_date] = 'A'
            
            # Calculate percentage
            total_days = len(attendance_dates)
            percentage = round((present_days / total_days) * 100, 1) if total_days > 0 else 0
            
            attendance_data[student.id] = {
                'attendance': student_attendance,
                'percentage': percentage
            }
        
        # Create Excel workbook
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = f"{course_code} Attendance"
        
        # Add title row
        ws.merge_cells('A1:Z1')
        title_cell = ws['A1']
        title_cell.value = f"{course_code} - Attendance Record"
        title_cell.font = Font(bold=True, size=14, color="FFFFFF")
        title_cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Header row (starting at row 2)
        headers = ['Name', 'PRN', 'Email'] + [date.strftime('%m/%d/%Y') for date in attendance_dates] + ['Attendance %']
        
        # Add headers with styling
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=2, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(horizontal="center")
        
        # Add student data
        for row, student in enumerate(students, 3):
            ws.cell(row=row, column=1, value=student.name)
            ws.cell(row=row, column=2, value=student.prn)
            ws.cell(row=row, column=3, value=student.email)
            
            # Add attendance data
            col = 4
            for date in attendance_dates:
                status = attendance_data[student.id]['attendance'][date]
                cell = ws.cell(row=row, column=col, value=status)
                # Color coding
                if status == 'P':
                    cell.fill = PatternFill(start_color="90EE90", end_color="90EE90", fill_type="solid")
                else:
                    cell.fill = PatternFill(start_color="FFB6C1", end_color="FFB6C1", fill_type="solid")
                cell.alignment = Alignment(horizontal="center")
                col += 1
            
            # Add percentage
            percentage_cell = ws.cell(row=row, column=col, value=f"{attendance_data[student.id]['percentage']}%")
            percentage_cell.alignment = Alignment(horizontal="center")
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Save to BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        return output.getvalue(), 200, {
            'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'Content-Disposition': f'attachment; filename={course_code}_attendance.xlsx'
        }
        
    except ImportError:
        return jsonify({'success': False, 'error': 'Excel export requires openpyxl package. Please install it.'})
    except Exception as e:
        return jsonify({'success': False, 'error': f'Export error: {str(e)}'})
