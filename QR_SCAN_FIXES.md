# QR Scan Issues - Diagnosis and Fixes

## Issues Identified

### Issue 1: Token Validity Too Long (30 seconds)
**Problem:** The system was accepting QR codes that were up to 30 seconds old, allowing potential fraud where students could share screenshots of QR codes.

**Root Cause:** The `validate_course_qr_token` function was checking tokens from the last 30 seconds in 10-second intervals, accepting any match.

**Fix Applied:** Changed validation to only accept the current token (6 seconds validity). Old tokens are immediately rejected.

**Code Changes:**
- `utils/course_qr.py`: Modified `validate_course_qr_token` to only check current token
- `Bifrost/student_routes.py`: Updated validation call to use `max_age_seconds=6`

**Security Impact:** Now students must scan the live QR code displayed by the instructor. Screenshots or shared codes will expire within 6 seconds, making fraud nearly impossible.

---

### Issue 2: Students Unable to Scan QR Codes
**Problem:** Students were clicking "Scan QR Code" but their scans weren't being processed.

**Root Cause:** The JavaScript was sending attendance data to the wrong endpoint.

**Technical Details:**
- JavaScript was POSTing to: `/student/submit-attendance`
- Actual endpoint in Flask: `/student/scan-attendance-qr/<course_code>`
- Result: 404 Not Found errors (silently failing in browser)

**Fix Applied:** Updated JavaScript to use the correct endpoint with the course code parameter.

**Code Changes:**
- `static/js/course-scanner.js`: Changed fetch URL from `/student/submit-attendance` to `/student/scan-attendance-qr/${currentCourseCode}`
- Added both `code` and `qr_data` parameters for compatibility

---

## Why Students Couldn't Scan - Detailed Analysis

### Hypothesis 1: Wrong Endpoint (CONFIRMED ✅)
The JavaScript was calling a non-existent endpoint. When students scanned, the request failed with 404, but the error handling wasn't showing clear feedback to users.

**Evidence:**
- Reviewing `student_routes.py` shows no route for `/student/submit-attendance`
- The actual route is `@student_bp.route('/scan-attendance-qr/<course_code>', methods=['POST'])`
- JavaScript was missing the course code parameter entirely

### Hypothesis 2: Camera Permission Issues (POSSIBLE)
Some students may have denied camera permissions or are using browsers that don't support camera access.

**Mitigation Already in Place:**
- The code includes fallback to manual entry
- Error messages guide users to manual entry if camera fails
- Multiple constraint attempts for camera access

### Hypothesis 3: QR Code Format Issues (UNLIKELY)
The QR codes contain JSON data that might not parse correctly on some devices.

**Mitigation Already in Place:**
- Code handles both JSON format and raw token format
- Try-catch blocks prevent parsing errors from breaking the flow

### Hypothesis 4: Network Latency (ADDRESSED)
With 30-second validity, network delays weren't an issue. With 6-second validity, this could become a problem.

**Current Status:**
- 6-second window is tight but should work for local network
- QR refreshes every 10 seconds, so students have a 6-second window per refresh
- If issues persist, may need to increase to 10 seconds

---

## Testing Recommendations

### Test 1: Verify Endpoint Fix
1. Have a student open browser developer tools (F12)
2. Click "Scan QR Code"
3. Scan the instructor's QR code
4. Check Network tab for the POST request
5. Should see: `POST /student/scan-attendance-qr/CS101` with 200 OK response

### Test 2: Verify Token Expiration
1. Instructor starts attendance session
2. Student takes screenshot of QR code
3. Wait 10 seconds
4. Student tries to scan the screenshot
5. Should fail with "Invalid or expired QR code" message

### Test 3: Verify Manual Entry Works
1. Student clicks "Scan QR Code"
2. Instead of scanning, manually type/paste the QR data
3. Click "Submit Attendance"
4. Should successfully mark attendance

### Test 4: Verify Camera Fallback
1. Student denies camera permission
2. Should see error message about using manual entry
3. Manual entry field should still work

---

## Deployment Steps

1. **Deploy Updated Files:**
   - `utils/course_qr.py` (token validation)
   - `Bifrost/student_routes.py` (validation call)
   - `static/js/course-scanner.js` (endpoint fix)

2. **Clear Browser Cache:**
   - Students may have cached the old JavaScript file
   - Recommend hard refresh (Ctrl+Shift+R) or clear cache

3. **Test in Production:**
   - Have instructor start a test attendance session
   - Have a few students test scanning
   - Monitor server logs for any errors

4. **Monitor for Issues:**
   - Watch for "Invalid or expired QR code" errors
   - If too many students report this, may need to increase validity window to 10 seconds

---

## Configuration Options

If 6-second validity proves too strict, you can adjust:

**In `utils/course_qr.py`:**
```python
def validate_course_qr_token(course_code, provided_token, max_age_seconds=10):
```

**In `Bifrost/student_routes.py`:**
```python
is_valid, valid_timestamp = validate_course_qr_token(course_code, token, max_age_seconds=10)
```

**Recommended Values:**
- 6 seconds: Maximum security, may have occasional timing issues
- 10 seconds: Balanced security and usability (matches QR refresh rate)
- 15 seconds: More forgiving, but allows 1.5 refresh cycles

---

## Additional Improvements Made

### Better Error Messages
The validation now provides clearer feedback:
- "Invalid or expired QR code" instead of generic errors
- Instructs students to scan the current code from instructor

### Logging
Added detailed debug logging to track:
- Token generation timestamps
- Validation attempts
- Match/no-match results

### Race Condition Protection
The attendance submission includes multiple checks to prevent duplicate entries even with concurrent requests.

---

## Summary

**Fixed Issues:**
1. ✅ Token validity reduced from 30 seconds to 6 seconds (configurable)
2. ✅ JavaScript endpoint corrected to match Flask route
3. ✅ Added both `code` and `qr_data` parameters for compatibility

**Expected Results:**
- Students can now successfully scan QR codes
- Old/shared QR codes expire within 6 seconds
- Manual entry still works as fallback
- Clear error messages guide users

**Next Steps:**
1. Deploy the changes
2. Test with real students
3. Monitor for any timing issues
4. Adjust validity window if needed (6→10 seconds)