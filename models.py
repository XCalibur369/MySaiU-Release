"""
Database models for Heimdall Alpha application
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Create SQLAlchemy instance
db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    role = db.Column(db.String(50), nullable=False)
    
    def __repr__(self):
        return f'<User {self.email}>'

class Staff(db.Model):
    __tablename__ = 'staff'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    department = db.Column(db.String(255), nullable=False)
    courses = db.Column(db.Text)  # Store courses as comma-separated values or JSON
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    
    def __repr__(self):
        return f'<Staff {self.name}>'

class LunchBatch(db.Model):
    __tablename__ = 'lunch_batches'
    id = db.Column(db.Integer, primary_key=True)
    batch_name = db.Column(db.String(255), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    max_students = db.Column(db.Integer, nullable=False, default=350)
    is_add_drop = db.Column(db.Boolean, default=False)  # Flag for add/drop period batches
    is_template = db.Column(db.Boolean, default=False)  # Flag for template batches (for recurring)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    
    # Relationship to batch members
    members = db.relationship('LunchBatchMember', backref='batch', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<LunchBatch {self.batch_name}>'

class BatchTemplate(db.Model):
    __tablename__ = 'batch_templates'
    id = db.Column(db.Integer, primary_key=True)
    template_name = db.Column(db.String(255), nullable=False)
    start_time = db.Column(db.Time, nullable=False)  # Time only (no date)
    end_time = db.Column(db.Time, nullable=False)    # Time only (no date)
    max_students = db.Column(db.Integer, nullable=False, default=350)
    is_add_drop = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)  # Can disable templates
    members_csv = db.Column(db.Text)  # Store member emails as CSV for recreation
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    def __repr__(self):
        return f'<BatchTemplate {self.template_name}>'

class LunchBatchMember(db.Model):
    __tablename__ = 'lunch_batch_members'
    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.Integer, db.ForeignKey('lunch_batches.id'), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='pending', nullable=False)  # pending, checked_in, absent
    checked_in_at = db.Column(db.DateTime)  # When they scanned the QR code
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    def __repr__(self):
        return f'<LunchBatchMember {self.email}>'

class CourseInstructor(db.Model):
    """Association table for many-to-many relationship between courses and instructors"""
    __tablename__ = 'course_instructors'
    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20), db.ForeignKey('courses.course_code'), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    # Unique constraint to prevent duplicate instructor assignments
    __table_args__ = (db.UniqueConstraint('course_code', 'staff_id', name='unique_course_instructor'),)
    
    def __repr__(self):
        return f'<CourseInstructor {self.course_code} - {self.staff_id}>'

class Course(db.Model):
    __tablename__ = 'courses'
    course_code = db.Column(db.String(20), primary_key=True)  # e.g., "CS101", "MATH201"
    course_name = db.Column(db.String(255), nullable=False)
    instructor_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=True)  # Keep for backwards compatibility during migration
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(), onupdate=db.func.current_timestamp())
    
    # New many-to-many relationship to instructors
    instructors = db.relationship('Staff', secondary='course_instructors', backref='taught_courses', lazy='dynamic')
    # Old single instructor relationship (deprecated, for backwards compatibility)
    instructor = db.relationship('Staff', foreign_keys=[instructor_id], backref='legacy_taught_courses', lazy=True)
    # Relationship to students
    students = db.relationship('CourseStudent', backref='course', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Course {self.course_code}: {self.course_name}>'

class CourseStudent(db.Model):
    __tablename__ = 'course_students'
    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20), db.ForeignKey('courses.course_code'), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    prn = db.Column(db.String(50), nullable=False)  # Student PRN (Personal Registration Number)
    email = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    
    # Composite unique constraints
    __table_args__ = (
        db.UniqueConstraint('course_code', 'prn', name='unique_course_student'),
        db.UniqueConstraint('course_code', 'email', name='unique_course_student_email'),
    )
    
    def __repr__(self):
        return f'<CourseStudent {self.name} ({self.prn}) in {self.course_code}>'

class CourseAttendanceSession(db.Model):
    __tablename__ = 'course_attendance_sessions'
    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20), db.ForeignKey('courses.course_code'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    session_number = db.Column(db.Integer, nullable=False, default=1)
    is_active = db.Column(db.Boolean, default=False)
    started_at = db.Column(db.DateTime, nullable=True)
    ended_at = db.Column(db.DateTime, nullable=True)
    current_qr_token = db.Column(db.String(100), nullable=True)
    qr_last_updated = db.Column(db.DateTime, nullable=True)
    
    # Relationship
    course = db.relationship('Course', backref='attendance_sessions', lazy=True)
    attendances = db.relationship('CourseAttendance', backref='session', lazy=True, cascade='all, delete-orphan')
    
    # One session per course per date per session_number
    __table_args__ = (db.UniqueConstraint('course_code', 'date', 'session_number', name='unique_course_date_session_num'),)
    
    def __repr__(self):
        return f'<AttendanceSession {self.course_code} on {self.date}>'

class CourseAttendance(db.Model):
    __tablename__ = 'course_attendance'
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('course_attendance_sessions.id'), nullable=False)
    course_code = db.Column(db.String(20), db.ForeignKey('courses.course_code'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('course_students.id'), nullable=False)
    status = db.Column(db.String(10), default='A')  # 'A' for Absent, 'P' for Present
    marked_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    student = db.relationship('CourseStudent', backref='attendances', lazy=True)
    course = db.relationship('Course', backref='attendances', lazy=True)
    
    # Unique constraint to prevent duplicate attendance records
    __table_args__ = (db.UniqueConstraint('session_id', 'student_id', name='unique_session_student_attendance'),)
    
    def __repr__(self):
        return f'<Attendance {self.course_code} - {self.student_id} - {self.status}>'
