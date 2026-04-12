# Requirements Document

## Introduction

This document covers four enhancements to the MySaiU attendance system (Flask + MySQL + Google OAuth). The system uses Flask blueprints (`admin_bp`, `staff_bp`, `student_bp`, `auth_bp`), SQLAlchemy models, and Jinja2 templates. The four features are:

1. **MyStats page** — a new student-facing page showing per-course attendance statistics with a donut chart.
2. **QR validation window alignment** — synchronise QR regeneration interval and validation window to both be 6 seconds.
3. **Multiple sessions per day** — allow staff to create more than one attendance session for the same course on the same calendar day.
4. **Staff attendance editing** — allow staff to toggle individual P/A cells in the attendance table via AJAX.

---

## Glossary

- **System**: The MySaiU attendance web application.
- **Student**: A user with role `student` authenticated via Google OAuth.
- **Staff**: A user with role `staff` or `admin` authenticated via Google OAuth.
- **CourseAttendanceSession**: The SQLAlchemy model representing one attendance session for a course on a given date, identified by `id`, `course_code`, `date`, `session_number`, and `is_active`.
- **CourseAttendance**: The SQLAlchemy model representing one student's attendance record for a session, with `status` of `P` (Present) or `A` (Absent).
- **CourseStudent**: The SQLAlchemy model representing a student enrolled in a course.
- **QR_Token**: A short-lived HMAC/hash token embedded in the attendance QR code, regenerated on a fixed interval.
- **Validation_Window**: The maximum age in seconds that a scanned QR_Token is accepted as valid.
- **Regeneration_Interval**: The fixed interval in seconds after which a new QR_Token is generated and the QR code image is refreshed.
- **Session_Number**: An integer (starting at 1) that distinguishes multiple sessions on the same course and date.
- **MyStats_Page**: The new student-facing page at `/student/stats` showing per-course attendance statistics.
- **Donut_Chart**: An SVG or Canvas circular chart rendered outline-only (no fill inside the ring) showing the ratio of present to absent sessions.
- **Staff_Course_Page**: The staff view at `/staff/view-class/<course_code>` rendered by `templates/staff/view_class.html`.
- **Attendance_Table**: The HTML table on the Staff_Course_Page showing one row per student and one column per session.
- **AJAX_Edit**: An in-place cell edit that sends a `PATCH` or `POST` request to the server and updates the cell without a full page reload.

---

## Requirements

### Requirement 1: MyStats Page — Navigation Entry

**User Story:** As a student, I want a "MyStats" menu item on my dashboard, so that I can navigate to my attendance statistics without hunting through other pages.

#### Acceptance Criteria

1. THE System SHALL render a "MyStats" menu card in `templates/students/student_main_menu.html` alongside the existing MyLunch and MyAttendance cards.
2. WHEN a student clicks the MyStats menu card, THE System SHALL navigate the browser to the MyStats_Page URL (`/student/stats`).
3. WHEN an unauthenticated user requests the MyStats_Page URL, THE System SHALL redirect the user to the login page.

---

### Requirement 2: MyStats Page — Per-Course Statistics Display

**User Story:** As a student, I want to see my attendance percentage, classes attended, and classes absent for each enrolled course, so that I can monitor my standing at a glance.

#### Acceptance Criteria

1. WHEN a student loads the MyStats_Page, THE System SHALL query all CourseAttendanceSession records for each course the student is enrolled in and compute: total sessions, present count, absent count, and attendance percentage rounded to one decimal place.
2. THE MyStats_Page SHALL display, for each enrolled course: course code, course name, attendance percentage, classes attended count, and classes absent count.
3. IF a student is enrolled in zero courses, THEN THE MyStats_Page SHALL display a message indicating no courses are enrolled.
4. WHILE computing attendance statistics, THE System SHALL count only sessions where a CourseAttendance record exists with `status = 'P'` as present; all other sessions (including those with no record) SHALL be counted as absent.

---

### Requirement 3: MyStats Page — Donut Chart

**User Story:** As a student, I want a visual donut chart per course showing my attendance ratio, so that I can quickly assess my attendance health without reading numbers.

#### Acceptance Criteria

1. THE MyStats_Page SHALL render one Donut_Chart per enrolled course showing the ratio of present sessions to total sessions.
2. THE Donut_Chart SHALL be rendered as an outline ring only, with no solid fill inside the ring area (stroke-only SVG or Canvas arc).
3. WHEN total sessions for a course is zero, THE System SHALL render the Donut_Chart as a full empty ring with no colored arc.
4. THE Donut_Chart SHALL use a distinct color for the present arc and a different color for the absent arc so the two segments are visually distinguishable.

---

### Requirement 4: QR Regeneration Interval Alignment

**User Story:** As a staff member, I want the QR code to regenerate every 6 seconds, so that the regeneration interval matches the validation window and students are never rejected for scanning a QR that was just replaced.

#### Acceptance Criteria

1. THE System SHALL set the Regeneration_Interval to 6 seconds in `utils/course_qr.py` (the `generate_course_qr_token` rounding divisor and `is_qr_token_expired` default `max_age_seconds`).
2. THE System SHALL set the Validation_Window to 6 seconds in `utils/course_qr.py` (the `validate_course_qr_token` default `max_age_seconds`).
3. WHEN the staff QR modal is open, THE System SHALL refresh the displayed QR code image every 6 seconds (the JavaScript `setInterval` in `templates/staff/view_class.html`).
4. THE System SHALL update the countdown timer text in the QR modal to count down from 6 seconds.
5. WHEN a student scans a QR_Token that was generated within the last 6 seconds, THE System SHALL accept the token as valid.
6. WHEN a student scans a QR_Token older than 6 seconds, THE System SHALL reject the token and return an error response.

---

### Requirement 5: Multiple Sessions Per Day — Data Model

**User Story:** As a staff member, I want to create multiple attendance sessions for the same course on the same day, so that I can track attendance for separate lectures or labs held on the same date.

#### Acceptance Criteria

1. THE System SHALL add a `session_number` integer column to the `course_attendance_sessions` table, defaulting to `1`.
2. THE System SHALL remove the unique constraint `unique_course_date_session` (which enforces one session per course per date) and replace it with a unique constraint on `(course_code, date, session_number)`.
3. WHEN a new CourseAttendanceSession is created for a course and date that already has existing sessions, THE System SHALL assign `session_number` equal to the count of existing sessions for that course and date plus one.
4. THE System SHALL provide a database migration script or `ALTER TABLE` statement to add the `session_number` column and update the unique constraint on existing deployments.

---

### Requirement 6: Multiple Sessions Per Day — Create New Session Button

**User Story:** As a staff member, I want a "Create New Session" button on the Staff_Course_Page, so that I can start a second (or subsequent) attendance session for the same course on the same day.

#### Acceptance Criteria

1. THE Staff_Course_Page SHALL display a blue "Create New Session" button in the attendance controls section.
2. WHEN a staff member clicks "Create New Session", THE System SHALL create a new CourseAttendanceSession for the current course and today's date with `is_active = True` and the next available `session_number`.
3. WHEN "Create New Session" is clicked and a session with `is_active = True` already exists for that course and date, THE System SHALL deactivate the currently active session before activating the new one, so that at most one session is active at a time.
4. WHEN a new session is created via "Create New Session", THE System SHALL create CourseAttendance records with `status = 'A'` for all currently enrolled students in that session.
5. WHEN "Create New Session" is clicked, THE System SHALL redirect back to the Staff_Course_Page and display a success flash message indicating the new session number.

---

### Requirement 7: Multiple Sessions Per Day — Attendance Table Column Headers

**User Story:** As a staff member, I want the attendance table column headers to show just the date when only one session exists for that day, but show "date (1)", "date (2)" etc. when multiple sessions exist, so that I can distinguish between sessions on the same day.

#### Acceptance Criteria

1. WHEN the Attendance_Table is rendered and only one CourseAttendanceSession exists for a given date, THE System SHALL display the column header as the date formatted `MM/DD` with no session number suffix.
2. WHEN the Attendance_Table is rendered and two or more CourseAttendanceSessions exist for the same date, THE System SHALL display each column header as `MM/DD (N)` where `N` is the `session_number` of that session.
3. THE System SHALL pass session objects (not just dates) to the template so that `session_number` and `date` are both available for header rendering.

---

### Requirement 8: Staff Attendance Editing — Editable Cells

**User Story:** As a staff member, I want to click a P/A cell in the attendance table to toggle the status, so that I can correct attendance errors without navigating away from the page.

#### Acceptance Criteria

1. THE Attendance_Table SHALL render each P/A status cell with a visual affordance (e.g., a cursor pointer style) indicating it is clickable.
2. WHEN a staff member clicks a P/A cell, THE System SHALL toggle the displayed status between `P` and `A` immediately in the UI.
3. WHEN a staff member clicks a P/A cell, THE System SHALL send an AJAX_Edit request to the server containing the `session_id`, `student_id`, and the new `status` value.
4. WHEN the AJAX_Edit request is received, THE System SHALL update the corresponding CourseAttendance record's `status` field and set `marked_at` to the current server timestamp.
5. IF no CourseAttendance record exists for the given `session_id` and `student_id`, THEN THE System SHALL create a new CourseAttendance record with the provided `status`.
6. IF the AJAX_Edit request fails (network error or server error), THEN THE System SHALL revert the cell display to its previous status and show an inline error indicator to the staff member.
7. THE System SHALL expose a new API endpoint `PATCH /staff/attendance/<int:attendance_id>` (or `POST /staff/update-attendance`) that accepts `session_id`, `student_id`, and `status`, validates staff authorization for the course, and returns a JSON response with `success` and the updated `status`.

---

### Requirement 9: Staff Attendance Editing — Authorization

**User Story:** As a system administrator, I want attendance edits to be restricted to authorized staff only, so that students or unauthorized users cannot manipulate attendance records.

#### Acceptance Criteria

1. WHEN the attendance edit API endpoint receives a request, THE System SHALL verify the requesting user has role `staff` or `admin` and is an instructor of the course associated with the session being edited.
2. IF the requesting user is not authorized, THEN THE System SHALL return an HTTP 403 response with a JSON error message and SHALL NOT modify any attendance record.
3. WHEN a valid edit is saved, THE System SHALL record the `marked_at` timestamp as the server-side current UTC datetime.
