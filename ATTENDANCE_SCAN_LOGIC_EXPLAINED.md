# Attendance QR Scan Logic Explained
## Complete Flow from Student, Instructor, and System Perspectives

---

## Overview

The MySaiU attendance system uses time-based QR codes that refresh every 10 seconds to prevent fraud. Here's how the entire process works from each perspective.

---

## 1. INSTRUCTOR PERSPECTIVE

### Starting an Attendance Session

When an instructor clicks "Start Attendance" for their course, the system performs these actions:

**Step 1: Session Creation**
The system creates a new CourseAttendanceSession record in the database with today's date and marks it as active. This session acts as the container for all attendance records for that class period.

**Step 2: Token Generation**
The system generates a unique cryptographic token based on the course code and current timestamp rounded to the nearest 10 seconds. This token is stored in the session record along with the timestamp of when it was created.

**Step 3: Pre-marking Students**
For every student enrolled in the course, the system creates a CourseAttendance record with status 'A' (Absent) by default. This ensures that students who don't scan will automatically be marked absent without any additional action needed.

**Step 4: QR Code Display**
The instructor's browser receives a base64-encoded QR code image containing JSON data with the course code, token, timestamp, and session ID. This QR code is displayed on their screen for students to scan.

### QR Code Auto-Refresh

Every 10 seconds, the instructor's browser automatically requests a new QR code from the server. The system checks if 10 seconds have passed since the last token generation. If yes, it generates a completely new token and QR code. If no, it returns the existing stored token to maintain consistency. This prevents timing issues where the instructor's QR might show a different token than what the server expects during validation.

The QR code contains this JSON structure:
```json
{
  "type": "course_attendance",
  "course_code": "CS101",
  "token": "a1b2c3d4e5f6g7h8",
  "timestamp": "2025-02-15T10:30:00",
  "session_id": 42
}
```

### Ending the Session

When the instructor clicks "End Attendance Session," the system marks the session as inactive, records the end time, and clears the current QR token. Students can no longer check in after this point, and the attendance records are finalized.

---

## 2. STUDENT PERSPECTIVE

### Viewing Available Courses

When a student navigates to "My Courses," the system queries the database to find all courses they're enrolled in. For each course, it checks if there's an active attendance session today and whether the student has already marked attendance. The UI shows different states: "Scan to Check In" if session is active and they haven't scanned, "Already Marked" if they've checked in, or "No Active Session" if the instructor hasn't started attendance.

### Scanning the QR Code

The student opens the check-in page for their course and uses their phone camera to scan the instructor's QR code. The browser's camera captures the QR code and decodes the JSON data embedded within it. This decoded data is immediately sent to the server via an AJAX POST request to the `/scan-attendance-qr/<course_code>` endpoint.

### What Happens During the Scan

**Client Side:**
The student's browser captures the QR code image, extracts the JSON string, and sends it to the server without any validation. All security checks happen server-side to prevent tampering.

**Server Side - Validation Chain:**

First, the system verifies the student is actually enrolled in the course by checking the CourseStudent table. If not enrolled, the request is rejected immediately.

Second, it checks if there's an active attendance session for this course today. If the instructor hasn't started attendance or has already ended it, the scan is rejected.

Third, it checks if the student has already marked attendance for this session. If they have a record with status 'P' (Present), the system rejects the scan with a message saying they've already checked in. This prevents students from scanning multiple times.

Fourth, the system validates the QR token. It extracts the token from the JSON data and calls the `validate_course_qr_token` function. This function generates what the token should be for the current time and the past 30 seconds (checking in 10-second intervals). If the scanned token matches any of these expected tokens, it's considered valid. This 30-second window accounts for network delays and the time it takes to scan.

**Token Validation Logic:**
The validation function works backwards in time, checking tokens at 0 seconds ago, 10 seconds ago, 20 seconds ago, and 30 seconds ago. It generates the expected token for each time window using the same algorithm (SHA256 hash of course_code + rounded_timestamp + "course_attendance"). If any match is found, the token is valid.

### Marking Attendance

Once all validations pass, the system updates the student's CourseAttendance record from status 'A' (Absent) to status 'P' (Present) and records the exact timestamp when they checked in. The database commit includes race condition protection - if another request somehow created a duplicate record between the check and the commit, the system detects this and handles it gracefully.

The student's browser receives a success message, and the UI updates to show "Already Marked" with a disabled scan button, preventing any further check-in attempts for that session.

---

## 3. SYSTEM PERSPECTIVE

### Security Architecture

**Time-Based Token Generation:**
The system uses a deterministic algorithm to generate tokens. For any given course code and 10-second time window, the same token is always generated. The token is created by hashing the string "course_code:rounded_timestamp:course_attendance" using SHA256 and taking the first 16 characters. This makes tokens unpredictable but verifiable.

**Token Expiration:**
Tokens are only valid for 30 seconds after generation. This short window prevents students from sharing QR codes with absent classmates. By the time a screenshot could be shared, the token would likely be expired.

**Duplicate Prevention:**
The system has multiple layers to prevent duplicate attendance:

Layer 1: UI Prevention - Once marked, the scan button is disabled on the student's device.

Layer 2: Status Check - Before processing any scan, the system checks if the student's attendance record already has status 'P'.

Layer 3: Race Condition Protection - Just before committing to the database, the system does a final check to ensure no duplicate record was created by a concurrent request.

Layer 4: Database Constraints - The database has a unique constraint on (session_id, student_id) to prevent duplicate records at the database level.

### Database Flow

**Tables Involved:**

CourseAttendanceSession: Stores information about each attendance session (one per course per day). Contains the active status, current QR token, and timestamps.

CourseAttendance: Stores individual student attendance records. Each record links a student to a session with a status ('A' for Absent, 'P' for Present) and timestamp.

CourseStudent: Stores course enrollment information, linking students to courses.

**Transaction Flow:**

When an instructor starts attendance, a transaction creates one CourseAttendanceSession record and multiple CourseAttendance records (one per enrolled student, all marked 'A'). This happens atomically.

When a student scans, a transaction updates their specific CourseAttendance record from 'A' to 'P'. If this fails due to a constraint violation, the transaction rolls back and returns an appropriate error.

When an instructor ends attendance, a transaction updates the CourseAttendanceSession to mark it inactive. No further scans are accepted after this point.

### Performance Considerations

**QR Code Caching:**
The system stores the current token in the database session record. When the instructor's browser requests a new QR code, the system first checks if the stored token is still valid (less than 10 seconds old). If yes, it reuses the stored token instead of generating a new one. This ensures consistency between what the instructor displays and what the server expects during validation.

**Token Validation Efficiency:**
Instead of storing all valid tokens in a database, the system regenerates expected tokens on-demand during validation. This is computationally cheap (simple hashing) and avoids database overhead.

**Concurrent Request Handling:**
Multiple students can scan simultaneously without conflicts. Each student's attendance record is independent, and database row-level locking prevents race conditions during updates.

### Error Handling

**Invalid Token:**
If a student scans an expired or incorrect QR code, the validation fails and returns a user-friendly error message asking them to scan the current code from their instructor.

**No Active Session:**
If a student tries to scan when the instructor hasn't started attendance or has already ended it, the system rejects the scan with a clear message.

**Already Marked:**
If a student tries to scan after already checking in, the system prevents the duplicate and informs them they've already marked attendance.

**Network Failures:**
If the scan request fails due to network issues, the student can simply try scanning again. The idempotent design ensures that retries won't create duplicate records.

---

## 4. COMPLETE FLOW DIAGRAM

**Instructor Actions:**
1. Instructor logs in and navigates to their course
2. Instructor clicks "Start Attendance"
3. System creates session and pre-marks all students absent
4. System generates initial token and QR code
5. Instructor displays QR code to class
6. Every 10 seconds, browser requests new QR code
7. System checks if token expired, generates new one if needed
8. Instructor clicks "End Attendance" when done
9. System marks session inactive

**Student Actions:**
1. Student logs in and navigates to "My Courses"
2. Student sees course has active attendance session
3. Student clicks "Check In" for the course
4. Student points camera at instructor's QR code
5. Browser decodes QR and sends data to server
6. System validates enrollment, session, token, and duplicate status
7. System updates attendance record from Absent to Present
8. Student sees success message and disabled scan button

**System Processing:**
1. Receive scan request with QR data
2. Parse JSON to extract token, course code, session ID
3. Verify student enrollment in course
4. Verify active session exists for today
5. Check if student already marked present
6. Validate token against expected tokens for last 30 seconds
7. Update attendance record with Present status and timestamp
8. Commit transaction with race condition protection
9. Return success or error response

---

## 5. SECURITY FEATURES

**Token Unpredictability:**
Tokens use cryptographic hashing (SHA256) making them impossible to guess or forge without knowing the exact timestamp and course code.

**Short Validity Window:**
30-second validity prevents sharing of QR codes. By the time a student could screenshot and send to an absent friend, the code would be expired.

**Server-Side Validation:**
All security checks happen on the server. Students cannot bypass validation by modifying client-side code.

**Enrollment Verification:**
Only students actually enrolled in the course can mark attendance, preventing unauthorized access.

**Single Check-In Enforcement:**
Multiple layers ensure students can only check in once per session, preventing attendance fraud.

**Session Control:**
Only instructors can start and stop sessions, preventing students from creating fake attendance sessions.

---

## 6. EDGE CASES HANDLED

**Clock Skew:**
The 30-second validation window accounts for minor time differences between instructor and student devices.

**Slow Network:**
Students have 30 seconds to complete the scan after the QR code is displayed, accommodating slow connections.

**Concurrent Scans:**
Multiple students can scan simultaneously without conflicts due to proper database transaction handling.

**Browser Refresh:**
If instructor refreshes their page during an active session, the session continues and the QR code resumes updating.

**Late Arrivals:**
Students can scan anytime during the active session, even if they arrive late to class.

**Instructor Disconnect:**
If instructor loses connection, the session remains active in the database and students can continue scanning.

**Duplicate Scan Attempts:**
If a student accidentally scans twice quickly, the system detects the duplicate and prevents double-marking.

---

This architecture provides a secure, reliable, and user-friendly attendance system that prevents fraud while being tolerant of real-world network and timing issues.