// Course QR Scanner JavaScript
let currentCourseCode = null;
let videoStream = null;
let isScanning = false;
let scanningInterval = null;

function openCourseScanner(courseCode, courseName) {
    currentCourseCode = courseCode;
    document.getElementById('modalTitle').textContent = `Scan QR Code - ${courseName}`;
    document.getElementById('qrCode').value = '';
    document.getElementById('scannerModal').classList.add('show');
    document.body.classList.add('modal-open');
    
    // Reset camera state
    stopCamera();
    
    // Automatically start camera
    startCamera();
    document.getElementById('cameraContainer').classList.remove('hidden');
    isScanning = true;
    
    // Focus input as fallback
    setTimeout(() => {
        document.getElementById('qrCode').focus();
    }, 100);
}

function closeCourseScanner() {
    document.getElementById('scannerModal').classList.remove('show');
    document.body.classList.remove('modal-open');
    
    // Stop camera
    stopCamera();
    
    currentCourseCode = null;
}

async function startCamera() {
    try {
        const video = document.getElementById('videoElement');
        
        // Check for camera support
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            showErrorFeedback('Camera not supported in this browser. Please use manual entry.');
            return;
        }
        
        // Request camera access
        const constraints = {
            video: {
                facingMode: { ideal: 'environment' }, // Prefer back camera
                width: { ideal: 640, max: 1280 },
                height: { ideal: 480, max: 720 }
            }
        };
        
        try {
            videoStream = await navigator.mediaDevices.getUserMedia(constraints);
        } catch (firstError) {
            console.log('Trying fallback constraints...', firstError);
            try {
                videoStream = await navigator.mediaDevices.getUserMedia({
                    video: { facingMode: 'environment' }
                });
            } catch (secondError) {
                console.log('Trying basic constraints...', secondError);
                videoStream = await navigator.mediaDevices.getUserMedia({ video: true });
            }
        }
        
        video.srcObject = videoStream;
        await video.play();
        
        // Add scanning visual indicator
        video.classList.add('scanning');
        
        // Start scanning
        startScanning();
        
    } catch (error) {
        console.error('Camera error:', error);
        showErrorFeedback('Camera access denied or unavailable. Please use manual entry.');
    }
}

function startScanning() {
    const video = document.getElementById('videoElement');
    const canvas = document.getElementById('canvasElement');
    const context = canvas.getContext('2d');
    
    function scan() {
        if (video.readyState === video.HAVE_ENOUGH_DATA) {
            canvas.height = video.videoHeight;
            canvas.width = video.videoWidth;
            context.drawImage(video, 0, 0, canvas.width, canvas.height);
            const imageData = context.getImageData(0, 0, canvas.width, canvas.height);
            
            // Use jsQR to detect QR codes with better options
            const code = jsQR(imageData.data, imageData.width, imageData.height, {
                inversionAttempts: "attemptBoth"
            });
            
            if (code && code.data) {
                console.log("QR Code detected:", code.data);
                
                // Use the entire QR data as-is (let backend handle parsing)
                let qrData = code.data.trim();
                
                console.log("QR Data to submit:", qrData);
                
                if (qrData && qrData.length >= 6) {
                    // Fill the input with QR data
                    document.getElementById('qrCode').value = qrData;
                    
                    // Stop camera and scanning
                    stopCamera();
                    isScanning = false;
                    
                    // Auto-submit after successful scan
                    setTimeout(() => {
                        submitCourseQRCode();
                    }, 500);
                    return;
                }
            }
        }
        
        if (isScanning) {
            scanningInterval = requestAnimationFrame(scan);
        }
    }
    scan();
}

function stopCamera() {
    if (videoStream) {
        videoStream.getTracks().forEach(track => track.stop());
        videoStream = null;
    }
    if (scanningInterval) {
        cancelAnimationFrame(scanningInterval);
        scanningInterval = null;
    }
    
    const video = document.getElementById('videoElement');
    if (video) {
        video.classList.remove('scanning');
    }
}

function showFeedback(success, message) {
    const overlay = document.getElementById('feedbackOverlay');
    const icon = document.getElementById('feedbackIcon');
    
    // Clear any existing classes
    overlay.className = 'feedback-overlay show';
    
    if (success) {
        overlay.classList.add('success');
        icon.innerHTML = `
            <svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
                <circle cx="50" cy="50" r="45" fill="#ffffff" stroke="#2E7D32" stroke-width="3"/>
                <path d="M25 50 L40 65 L75 30" stroke="#4CAF50" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
            </svg>
            <div class="success-text">${message || 'Attendance marked successfully!'}</div>
        `;
    } else {
        overlay.classList.add('error');
        icon.innerHTML = `
            <svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
                <circle cx="50" cy="50" r="45" fill="#ffffff" stroke="#c62828" stroke-width="3"/>
                <path d="M30 30 L70 70 M70 30 L30 70" stroke="#f44336" stroke-width="8" stroke-linecap="round"/>
            </svg>
            <div class="error-text">${message || 'Failed to mark attendance'}</div>
        `;
    }
    
    setTimeout(() => {
        overlay.classList.remove('show', 'success', 'error');
        if (success) {
            // Redirect back to courses after successful attendance
            window.location.href = '/student/courses';
        }
    }, 3000);  // 3 seconds
}

function showErrorFeedback(errorMessage) {
    const overlay = document.getElementById('feedbackOverlay');
    const icon = document.getElementById('feedbackIcon');
    
    // Clear any existing classes and add error styling
    overlay.className = 'feedback-overlay show error';
    
    icon.innerHTML = `
        <div class="error-message-container">
            <svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" class="error-icon">
                <circle cx="50" cy="50" r="45" fill="#ffffff" stroke="#c62828" stroke-width="3"/>
                <path d="M30 30 L70 70 M70 30 L30 70" stroke="#f44336" stroke-width="8" stroke-linecap="round"/>
            </svg>
            <div class="error-text">${errorMessage}</div>
        </div>
    `;
    
    setTimeout(() => {
        overlay.classList.remove('show', 'error');
    }, 5000);  // 5 seconds
}

function submitCourseQRCode() {
    const qrCode = document.getElementById('qrCode').value.trim();
    
    if (!qrCode) {
        showErrorFeedback('Please scan or enter a QR code');
        return;
    }
    
    if (!currentCourseCode) {
        showErrorFeedback('No course selected');
        return;
    }
    
    // Disable submit button
    const submitBtn = document.querySelector('#scanForm .btn-primary');
    const originalText = submitBtn.textContent;
    submitBtn.textContent = 'Processing...';
    submitBtn.disabled = true;
    
    // Determine if this is manual entry - if camera is not scanning, it's manual
    const isManualEntry = !isScanning;
    
    console.log('Submitting Course QR Code:', qrCode);
    console.log('Course Code:', currentCourseCode);
    console.log('Is Manual Entry:', isManualEntry);
    console.log('Is Scanning:', isScanning);
    
    // Submit to server - use the correct endpoint with course code
    fetch(`/student/scan-attendance-qr/${currentCourseCode}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            code: qrCode,
            qr_data: qrCode,  // Send both for compatibility
            manual_entry: isManualEntry  // Flag camera vs manual entry
        })
    })
    .then(response => response.json())
    .then(data => {
        console.log('Server response:', data);
        closeCourseScanner();
        showFeedback(data.success, data.message || data.error);
    })
    .catch(error => {
        console.error('Error:', error);
        closeCourseScanner();
        showErrorFeedback('Network error occurred');
    })
    .finally(() => {
        submitBtn.textContent = originalText;
        submitBtn.disabled = false;
    });
}

// Event listeners
document.addEventListener('DOMContentLoaded', function() {
    // Handle form submission
    const scanForm = document.getElementById('scanForm');
    if (scanForm) {
        scanForm.addEventListener('submit', function(e) {
            e.preventDefault();
            submitCourseQRCode();
        });
    }
    
    // Allow Enter key to submit
    const qrCodeInput = document.getElementById('qrCode');
    if (qrCodeInput) {
        qrCodeInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                submitCourseQRCode();
            }
        });
    }
    
    // Close modal on escape key
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            closeCourseScanner();
        }
    });
    
    // Close modal on backdrop click
    const scannerModal = document.getElementById('scannerModal');
    if (scannerModal) {
        scannerModal.addEventListener('click', function(e) {
            if (e.target === this) {
                closeCourseScanner();
            }
        });
    }
});