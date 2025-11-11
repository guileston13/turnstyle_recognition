# Student Access Control System Implementation Plan

## Role Context
As a senior Python developer with 5 years of experience in computer vision, IoT systems, and access control implementations on embedded hardware, I will implement this system on Raspberry Pi 5 with 8GB RAM, Pi Camera Module or USB Camera, QR Code Scanner (integrated with camera), and Turnstile with GPIO control relay.

## Use Case
The system is a real-time student access control program for educational institutions. The workflow is:
1. Student scans QR code containing their Student ID
2. System validates Student ID against database (if exists, proceed)
3. Camera activates and captures student's face
4. Face recognition verifies if face matches the Student ID in database
5. If face and ID match: trigger GPIO pin to unlock turnstile for 3 seconds
6. If no match: display error message and deny access
7. Log all access attempts with timestamp, student ID, and result (success/fail)

Performance targets: Total processing time under 2 seconds, face recognition accuracy >95%, QR detection under 0.3 seconds, face verification under 1.5 seconds.

## Plugins/Libraries to Use
Based on the requirements and Raspberry Pi 5 capabilities:

### Core Libraries
- **OpenCV (opencv-contrib-python)**: For USB webcam capture (cv2.VideoCapture with V4L2 backend), image processing, and fallback QR detection
- **pyzbar**: For fast QR code detection (lightweight, optimized for barcode/QR detection)
- **gpiozero** with **lgpio** provider: For GPIO control of the turnstile relay (lgpio required for Pi 5 support)
- **sqlite3**: Built-in Python module for lightweight embedded database storage with WAL mode
- **logging**: Built-in Python module for audit trail and debugging
- **numpy**: For array operations with face embeddings
- **TensorFlow Lite**: For face recognition using FaceNet model (128D embeddings, 98%+ accuracy, 100-300ms on Pi 5)
- **MediaPipe** (optional): For faster face detection (5-15ms vs Haar's 30-80ms)

### Optional/Alternative Libraries
- **Haar Cascade (OpenCV)**: Alternative for face detection if MediaPipe unavailable (slower: 30-80ms vs 5-15ms)
- **json**: Built-in Python module for embedding storage as an alternative to SQLite BLOB

### Why These Choices
- **OpenCV with V4L2 backend**: Reliable USB webcam capture on Pi 5 (cv2.VideoCapture with CAP_V4L2 backend handles UVC devices properly)
- **pyzbar**: Fastest QR detection (under 0.3s)
- **TensorFlow Lite with FaceNet**: 128D face embeddings achieving >95% accuracy (100-300ms on Pi 5)
- **MediaPipe Face Detection**: 3-5x faster than Haar Cascade (5-15ms vs 30-80ms)
- **Avoided**: dlib's face_recognition (too slow), LBPH (only 85-92% accuracy), unoptimized deep CNN models, picamera2 (only for CSI cameras)
- **GPIO**: gpiozero with lgpio provider for Pi 5 compatibility
- **Database**: SQLite with WAL mode to prevent locking on concurrent access

## Implementation Plan

### Phase 1: Environment Setup and Configuration
1. Install Raspberry Pi OS (64-bit, Bookworm or later) on Raspberry Pi 5
2. Update system: `sudo apt update && sudo apt upgrade`
3. Install system dependencies:
   - `sudo apt install python3-pip v4l-utils libzbar0 libzbar-dev python3-lgpio`
4. Install Python packages:
   - `pip3 install opencv-contrib-python pyzbar gpiozero numpy tflite-runtime mediapipe`
5. Download required model files:
   - FaceNet TFLite model: `wget https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.tflite -P models/`
   - Haar Cascade (backup): `wget https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/haarcascade_frontalface_default.xml -P models/`
6. Test USB webcam:
   - Check if detected: `v4l2-ctl --list-devices` (should show /dev/video0 or similar)
   - Test capture: `ffmpeg -f v4l2 -i /dev/video0 -frames 1 test.jpg`
   - Set camera parameters: `v4l2-ctl -d /dev/video0 --set-fmt-video=width=640,height=480,pixelformat=MJPG --set-parm=30`
   - Disable auto-exposure/focus: `v4l2-ctl -d /dev/video0 -c exposure_auto=1 -c focus_auto=0`
7. Set up GPIO pins: Configure relay pin (GPIO 17) and test relay logic (verify if ACTIVE HIGH or ACTIVE LOW)
8. Create project directory structure
9. Create config.py with tunable parameters (model paths, camera device ID, GPIO pins, relay logic, timeouts, embedding threshold)

### Phase 2: Database Design and Setup
1. Design SQLite schema:
   - students table: id, student_id (UNIQUE), face_embedding_json (TEXT), enrollment_date
   - access_logs table: id, student_id, timestamp, result, confidence_score, details
2. Enable WAL mode: `PRAGMA journal_mode=WAL` to prevent database locking
3. Implement database_manager.py with CRUD operations
4. Add data validation and error handling
5. Create indexes on student_id for fast lookups

### Phase 3: QR Scanner Module (qr_scanner.py)
1. Initialize USB webcam with OpenCV at startup using V4L2 backend:
   - `cap = cv2.VideoCapture(0, cv2.CAP_V4L2)` (0 = /dev/video0)
   - Set properties: `cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)`, `cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)`, `cap.set(cv2.CAP_PROP_FPS, 30)`
   - Set codec to MJPEG for speed: `cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))`
   - Discard first 5-10 frames to let camera stabilize (avoid black/dark frames)
2. Keep camera open continuously (pre-initialized to avoid delay)
3. Capture frames continuously in a loop using `cap.read()`
4. Resize frames to 400-640 pixels width for speed (if needed)
5. Convert to grayscale for faster QR detection
6. Use pyzbar.decode() for QR detection
7. Validate QR code format: check if data matches expected Student ID pattern (e.g., numeric, alphanumeric)
8. Implement rate limiting: reject same QR code if scanned within 5 seconds
9. Return decoded Student ID or None if not found
10. Optimize: Process every frame, target <0.3s detection time
11. Handle camera errors: check if `cap.isOpened()`, retry connection if failed

### Phase 4: Face Recognition Module (face_recognizer.py)
1. Use MediaPipe Face Detection for fast face detection (5-15ms) - fallback to Haar Cascade if MediaPipe unavailable
2. Implement TensorFlow Lite with FaceNet model for face recognition (128D embeddings)
3. Pre-load face recognition model at startup (avoid loading delay during runtime)
4. After QR scan: capture face region immediately (no frame skipping - must meet <1.5s budget)
5. Detect face in frame, crop to face bounding box
6. Preprocess face: resize to model input size (e.g., 160x160), normalize pixel values
7. Run TFLite inference to extract 128D face embedding
8. Load stored embeddings from database (parse JSON to numpy array)
9. Compare embeddings using cosine similarity (threshold: 0.6-0.8 for match)
10. Return confidence score and matched Student ID
11. Optimize: Use float16 quantized model for 2x speed boost

### Phase 5: Turnstile Control Module (turnstile_control.py)
1. Use gpiozero library with lgpio provider for GPIO control
2. Configure relay pin (GPIO 17) as output
3. Test relay logic: determine if ACTIVE HIGH (pin HIGH = relay ON) or ACTIVE LOW (pin LOW = relay ON)
4. Implement unlock function: trigger relay for 3 seconds, then return to locked state
5. Add safety timeout: force lock after 5 seconds maximum (in case of failure)
6. Include manual override capability via signal or file flag
7. Log all relay state changes for audit

### Phase 6: Main Access Control Loop (main_access_control.py)
1. Initialize USB webcam (OpenCV with V4L2) at startup and keep running (avoid warmup delay, discard initial frames)
2. Pre-load all models (face detection, face recognition) at startup
3. Enable SQLite WAL mode at startup
4. Main loop (SEQUENTIAL, no threading to avoid race conditions):
   - Continuously scan for QR codes from camera stream (using cap.read())
   - On QR detection: validate format and check rate limiting (5s cooldown per QR)
   - Query database: check if Student ID exists
   - If valid: capture frame immediately from same camera stream, run face detection and recognition
   - If face matches (cosine similarity > threshold): unlock turnstile, log success
   - If no match or low confidence: display error, log failure with confidence score
5. Display status on terminal (or LCD if available)
6. Handle errors: camera failure (check cap.isOpened(), retry/restart), database issues (fallback to file log), GPIO problems (manual override alert)
7. Performance monitoring: log processing time for each step (QR, DB, face, total)
8. Cleanup: release camera with cap.release() on exit

### Phase 7: Student Registration Module (registration_module.py)
1. Command-line interface for student registration
2. Input Student ID with validation (check format, uniqueness)
3. Initialize USB webcam with OpenCV (same setup as main loop)
4. Discard initial frames (5-10 frames) to stabilize camera
5. Capture 5-10 high-quality face images from different angles (not 30-50, wasteful)
6. For each image:
   - Read frame with cap.read()
   - Detect face using MediaPipe/Haar
   - Crop and preprocess face
   - Run TFLite inference to extract 128D embedding
7. Average all embeddings into a single 128D vector (reduces noise, improves accuracy)
8. Store averaged embedding as JSON array in database (TEXT column, not BLOB)
9. Validate recognition: test against stored embedding, ensure cosine similarity is high
10. Release camera with cap.release()
11. Implement hot-reload: send signal to main process to refresh database cache without restart

### Phase 8: Testing and Optimization
1. Unit test each module independently
2. Integration testing with 5-10 students
3. Performance testing: measure and log each step (QR: <0.3s, DB: <0.01s, Face: <1.5s, Total: <2s)
4. Test under various lighting conditions (bright, dim, mixed)
5. Security testing: 
   - Fake QR codes (random data, wrong format)
   - Photo spoofing (print photo of student face - if detected, add liveness detection)
   - Rate limiting bypass attempts
6. Optimize bottlenecks: 
   - Profile with cProfile to find slow functions
   - Reduce camera resolution if needed
   - Use float16 quantized TFLite model
   - Cache database queries if repeated
7. Stress test: 50 consecutive access attempts, check for memory leaks or slowdown

### Phase 9: Documentation and Deployment
1. Create installation guide with dependency setup
2. Write usage instructions for registration and access control
3. Document configuration options in config.py
4. Create performance metrics report
5. Set up auto-start on boot (systemd service)
6. Implement logging and monitoring

## Code Structure
```
main_access_control.py    # Main access control loop
qr_scanner.py            # QR code detection module
face_recognizer.py       # Face detection and recognition module
turnstile_control.py     # GPIO control for turnstile
database_manager.py      # Student database operations
registration_module.py   # Student enrollment and training
config.py               # System configuration and model paths
requirements.txt         # Python dependencies
setup.sh                # Installation script
README.md               # Documentation
```

## Risk Mitigation
- Camera failures: Graceful degradation, error messages
- Database corruption: Backup mechanisms, data validation
- GPIO issues: Safety timeouts, manual override
- Performance bottlenecks: Profiling, optimization techniques
- Security: QR validation, face liveness detection if possible

## Success Criteria
- Total processing time: <2 seconds
- Face recognition accuracy: >95% (with TensorFlow Lite)
- QR detection: <0.3 seconds
- Face verification: <1.5 seconds
- Reliable operation on Raspberry Pi 5
- Seamless student experience like contactless payments

This plan ensures a fast, reliable, and secure access control system prioritizing speed and reliability over maximum accuracy, as specified.