# Current QR Token Validation Logic

## Overview
The system now uses a **strict 6-second validation window** where only the current token is accepted. Old tokens are immediately rejected.

---

## Token Generation Process

### Step 1: Time Rounding
When a token is generated, the current time is rounded to the nearest 10-second interval.

**Example:**
```
Current time: 2025-02-15 10:30:47.234
Rounded time: 2025-02-15 10:30:40.000
```

This means:
- 10:30:40 - 10:30:49 → All round to 10:30:40
- 10:30:50 - 10:30:59 → All round to 10:30:50
- 10:31:00 - 10:31:09 → All round to 10:31:00

### Step 2: Token Creation
A unique token is created using SHA256 hash:

**Input String:**
```
"CS101:2025-02-15T10:30:40:course_attendance"
```

**Hash Process:**
```python
token_data = f"{course_code}:{rounded_timestamp.isoformat()}:course_attendance"
token = hashlib.sha256(token_data.encode()).hexdigest()[:16]
```

**Output Token (first 16 chars of hash):**
```
"a1b2c3d4e5f6g7h8"
```

### Step 3: QR Code Embedding
The token is embedded in a JSON structure within the QR code:

```json
{
  "type": "course_attendance",
  "course_code": "CS101",
  "token": "a1b2c3d4e5f6g7h8",
  "timestamp": "2025-02-15T10:30:40",
  "session_id": 42
}
```

---

## Token Validation Process

### When Student Scans

**Step 1: Extract Token**
The system receives the QR data and extracts the token from the JSON.

**Step 2: Get Current Time**
```python
current_time = datetime.now()  # e.g., 2025-02-15 10:30:43.567
```

**Step 3: Generate Expected Token**
The system generates what the token SHOULD be right now:
```python
expected_token, rounded_time = generate_course_qr_token(course_code, current_time)
```

This rounds the current time to the nearest 10 seconds and generates the expected token.

**Step 4: Compare Tokens**
```python
if provided_token == expected_token:
    return True  # Valid!
else:
    return False  # Expired or invalid!
```

---

## Validation Window Explained

### Current Behavior (6-second validation)

The validation **only accepts the current token** based on the current 10-second window.

**Timeline Example:**

```
Time Window: 10:30:40 - 10:30:49 (10 seconds)
Token Generated: "a1b2c3d4e5f6g7h8"

10:30:40 ─────────────────────── 10:30:49 ─────────────────────── 10:30:59
    │                                 │                                 │
    │◄──── Valid Window (10s) ────►│                                 │
    │                                 │                                 │
    QR Generated                      QR Expires                        New Token
    Token: a1b2                       Token: a1b2                       Token: x9y8
                                      becomes invalid
```

**What happens at different times:**

| Time | Rounded Time | Expected Token | Scanned Token | Valid? |
|------|--------------|----------------|---------------|--------|
| 10:30:40 | 10:30:40 | a1b2c3d4 | a1b2c3d4 | ✅ YES |
| 10:30:45 | 10:30:40 | a1b2c3d4 | a1b2c3d4 | ✅ YES |
| 10:30:49 | 10:30:40 | a1b2c3d4 | a1b2c3d4 | ✅ YES |
| 10:30:50 | 10:30:50 | x9y8z7w6 | a1b2c3d4 | ❌ NO (expired) |
| 10:30:55 | 10:30:50 | x9y8z7w6 | a1b2c3d4 | ❌ NO (expired) |

**Key Point:** Once the clock hits 10:30:50, the old token (a1b2c3d4) is immediately invalid, even if it's only 1 second old.

---

## Why "6 seconds" if tokens last 10 seconds?

The `max_age_seconds=6` parameter is actually **not used** in the current implementation. The validation only checks the current token, regardless of this parameter.

**Current Code:**
```python
def validate_course_qr_token(course_code, provided_token, max_age_seconds=6):
    current_time = datetime.now()
    
    # Only check current token (0 seconds ago) - no old tokens accepted
    expected_token, rounded_time = generate_course_qr_token(course_code, current_time)
    
    if provided_token == expected_token:
        return True, current_time
    
    return False, None
```

The parameter exists for documentation purposes but isn't actually used in the logic. The real validation window is determined by the 10-second rounding.

---

## Actual Validity Window

### Real-World Timing

A token is valid for **up to 10 seconds** depending on when it's generated:

**Best Case (generated at start of window):**
```
Token generated at: 10:30:40.001
Token expires at:   10:30:50.000
Validity: 9.999 seconds
```

**Worst Case (generated at end of window):**
```
Token generated at: 10:30:49.999
Token expires at:   10:30:50.000
Validity: 0.001 seconds
```

**Average Case:**
```
Token generated at: 10:30:45.000
Token expires at:   10:30:50.000
Validity: 5 seconds
```

---

## QR Code Refresh Cycle

### Instructor's Display

The instructor's browser requests a new QR code every 10 seconds:

```
10:30:40 ──► QR Generated (Token: a1b2)
    │
    │ (10 seconds pass)
    │
10:30:50 ──► QR Refreshed (Token: x9y8)
    │
    │ (10 seconds pass)
    │
10:31:00 ──► QR Refreshed (Token: m5n6)
```

### Token Reuse Logic

When the instructor's browser requests a QR code, the system checks:

```python
if is_qr_token_expired(session_record.qr_last_updated, 10):
    # Generate NEW token
    img_str, token, timestamp = generate_course_qr_image(course_code, session_record.id)
else:
    # Reuse STORED token
    token = session_record.current_qr_token
```

This ensures consistency - the instructor displays the same token that the server expects during validation.

---

## Security Analysis

### Strengths

1. **No Old Token Acceptance:** Once a token expires, it's immediately invalid. No grace period.

2. **Deterministic Generation:** Tokens are generated using a cryptographic hash, making them unpredictable.

3. **Short Validity:** Maximum 10 seconds (average 5 seconds) makes screenshot sharing impractical.

4. **Server-Side Validation:** All checks happen on the server, preventing client-side tampering.

### Potential Issues

1. **Clock Synchronization:** If student's device clock is off by more than a few seconds, validation may fail.

2. **Network Latency:** If scanning takes more than a few seconds, the token might expire before reaching the server.

3. **Boundary Timing:** Students scanning right at the 10-second boundary (e.g., 10:30:49.9) might experience failures if there's any delay.

---

## Comparison: Old vs New

### Old System (30-second window)
```python
# Checked tokens from 0, 10, 20, 30 seconds ago
for i in range(0, 30 + 10, 10):
    check_time = current_time - timedelta(seconds=i)
    expected_token = generate_token(check_time)
    if provided_token == expected_token:
        return True  # Accept any of the last 3 tokens
```

**Problem:** Students could share screenshots for up to 30 seconds.

### New System (current token only)
```python
# Only check current token
expected_token = generate_token(current_time)
if provided_token == expected_token:
    return True  # Only accept current token
```

**Benefit:** Screenshots expire within 10 seconds maximum.

---

## Recommendations

### If Students Report "Expired Token" Errors

**Option 1: Increase Refresh Rate**
Change QR refresh from 10 seconds to 5 seconds:
```python
# In staff_routes.py get_course_qr()
if is_qr_token_expired(session_record.qr_last_updated, 5):  # Changed from 10
```

This gives students a more consistent 5-second window.

**Option 2: Add Small Grace Period**
Allow tokens from the previous window (10 seconds ago):
```python
def validate_course_qr_token(course_code, provided_token, max_age_seconds=6):
    current_time = datetime.now()
    
    # Check current token
    expected_token, _ = generate_course_qr_token(course_code, current_time)
    if provided_token == expected_token:
        return True, current_time
    
    # Check previous token (10 seconds ago)
    previous_time = current_time - timedelta(seconds=10)
    previous_token, _ = generate_course_qr_token(course_code, previous_time)
    if provided_token == previous_token:
        return True, previous_time
    
    return False, None
```

This gives a 10-20 second validity window (current + previous).

---

## Summary

**Current Validation:**
- Only accepts the current token based on 10-second time windows
- Tokens expire immediately when the next 10-second window starts
- Maximum validity: 10 seconds (average: 5 seconds)
- No grace period for old tokens
- Very secure but potentially strict for slow networks

**Key Takeaway:** The system is now very strict about token freshness. Students must scan the live QR code displayed by the instructor. Screenshots or shared codes will fail within seconds.