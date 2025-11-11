# Student Access Control System

**Hardware:** Raspberry Pi 5  
**OS:** Debian Bookworm (64-bit)  
**Purpose:** QR code authentication with face recognition for turnstile access control

---

## 🎯 System Overview

This system provides secure student access control through a sequential workflow:
1. **QR Code Scanning** - Student presents QR code
2. **Database Validation** - Check if student exists
3. **Face Recognition** - Verify face matches stored embedding
4. **Turnstile Control** - Unlock via GPIO relay

**Performance Targets:**
- Total processing: <2 seconds
- QR detection: <0.3 seconds
- Face verification: <1.5 seconds
- Accuracy: >95%

---

## 🛠️ Hardware Requirements

### Required Components
- **Raspberry Pi 5** (4GB or 8GB RAM)
- **USB Webcam** (640x480 minimum, 1080p recommended)
  - Must support UVC (USB Video Class)
  - Tested with Logitech C270, C920
- **GPIO Relay Module**
  - ACTIVE HIGH or ACTIVE LOW configurable
  - Connected to GPIO Pin 17 (configurable)
- **MicroSD Card** (32GB minimum, Class 10)
- **Power Supply** (5V 5A USB-C for Pi 5)

### Optional Components
- Case with camera mount
- External cooling fan (recommended for 24/7 operation)
- Backup power (UPS)

---

## 📋 Software Stack

### System Dependencies
- **Camera:** `v4l-utils`, `libv4l-dev`
- **QR Detection:** `libzbar0`, `libzbar-dev`
- **GPIO:** `python3-lgpio`, `python3-gpiozero` (Pi 5 compatible)
- **OpenCV:** `libopencv-dev`, `python3-opencv`

### Python Dependencies
- **opencv-python** 4.8.1.78 - Camera capture and image processing
- **pyzbar** 0.1.9 - QR code detection
- **mediapipe** 0.10.8 - Fast face detection
- **tflite-runtime** 2.14.0 - TensorFlow Lite inference
- **numpy** 1.24.3 - Numerical operations
- **gpiozero** 2.0.1 - GPIO abstraction layer
- **lgpio** 0.2.2.0 - Low-level GPIO for Pi 5

### Database
- **SQLite** (built-in) with WAL mode for concurrent access

---

## ⚡ Quick Start

### 1. Clone/Copy Project
```bash
cd ~/
git clone <repository-url> access_control
cd access_control
```

### 2. Run Automated Setup
```bash
chmod +x setup.sh
./setup.sh
```

The setup script will:
- Update system packages
- Install system dependencies
- Create Python virtual environment
- Install Python packages
- Download face recognition model
- Initialize database
- Test camera, GPIO, and libraries
- Optionally create systemd service

### 3. Download FaceNet Model
**Important:** The FaceNet TFLite model must be obtained separately.

**Option 1: Pre-converted Model**
- Download from: [TensorFlow Hub](https://tfhub.dev/google/facenet/1)
- Place in: `models/facenet.tflite`

**Option 2: Convert from Source**
```bash
# Install TensorFlow Model Optimization Toolkit
pip install tensorflow tensorflow-hub

# Convert model (example script)
python3 scripts/convert_facenet_to_tflite.py
```

**Model Requirements:**
- Input: 160x160 RGB image
- Output: 128-dimensional embedding vector
- Format: TensorFlow Lite (.tflite)

### 4. Register Students
```bash
source venv/bin/activate

# Register a new student (captures 10 face images)
python3 registration_module.py register ST001 "John Doe"

# Register with custom image count
python3 registration_module.py register ST002 "Jane Smith" --images 15

# List all registered students
python3 registration_module.py list

# Delete a student
python3 registration_module.py delete ST001
```

### 5. Run Access Control System
```bash
# Manual run
python3 main_access_control.py

# Or use systemd service (if created during setup)
sudo systemctl start access-control
sudo systemctl status access-control
```

---

## 📁 Project Structure

```
access_control/
├── config.py                   # Configuration (camera, GPIO, thresholds)
├── database_manager.py         # SQLite operations
├── qr_scanner.py              # QR code detection
├── face_recognizer.py         # Face detection & recognition
├── turnstile_control.py       # GPIO relay control
├── main_access_control.py     # Main sequential loop
├── registration_module.py     # Student registration CLI
├── requirements.txt           # Python dependencies
├── setup.sh                   # Automated setup script
├── README.md                  # This file
├── models/
│   └── facenet.tflite        # FaceNet face recognition model
├── data/
│   └── access_control.db     # SQLite database
└── logs/
    └── access_control.log    # System logs
```

---

## ⚙️ Configuration

Edit `config.py` to customize system behavior:

### Camera Settings
```python
CAMERA_DEVICE_ID = 0           # /dev/video0 (change if using different camera)
CAMERA_WIDTH = 640             # Resolution width
CAMERA_HEIGHT = 480            # Resolution height
CAMERA_FPS = 30                # Frame rate
```

### GPIO Settings
```python
GPIO_RELAY_PIN = 17            # BCM pin number
RELAY_ACTIVE_HIGH = True       # True for ACTIVE HIGH, False for ACTIVE LOW
UNLOCK_DURATION = 3.0          # Seconds turnstile stays unlocked
SAFETY_TIMEOUT = 5.0           # Max unlock time (safety)
```

### Face Recognition Settings
```python
FACE_MATCH_THRESHOLD = 0.85    # Lower = stricter (range: 0.7-0.95)
USE_MEDIAPIPE = True           # MediaPipe (fast) or Haar Cascade (fallback)
```

### QR Code Settings
```python
QR_RATE_LIMIT_SECONDS = 5      # Minimum time between same QR scans
QR_FORMAT_PATTERN = r'^ST\d{3,6}$'  # Regex for valid student IDs
```

### Performance Tuning
```python
PERFORMANCE_LOGGING = True     # Enable detailed timing logs
PERFORMANCE_LOG_INTERVAL = 10  # Log every N access attempts
```

---

## 🔧 Usage Guide

### Registration Workflow
1. Run registration module
2. Student looks at camera
3. System captures 10 face images (adjustable)
4. Average embedding is calculated and stored
5. Optional verification with live capture
6. Student record saved to database

### Access Control Workflow
1. System continuously scans for QR codes
2. Student presents QR code
3. System validates QR format and rate limit
4. Database lookup for student record
5. Face detection in current frame
6. Face embedding extraction
7. Cosine similarity comparison with stored embedding
8. If match (confidence > threshold):
   - Log successful access
   - Unlock turnstile for 3 seconds
   - Auto-lock after timeout
9. If no match:
   - Log failed attempt
   - Display denial message

### Manual Override
Create a file `manual_override.flag` in the project directory to manually unlock the turnstile:
```bash
touch manual_override.flag
```
Remove the file to disable override:
```bash
rm manual_override.flag
```

---

## 📊 Database Schema

### Students Table
```sql
CREATE TABLE students (
    student_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    face_embedding_json TEXT NOT NULL,  -- JSON array of 128 floats
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Access Logs Table
```sql
CREATE TABLE access_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL,  -- 'SUCCESS' or 'FAILURE'
    confidence_score REAL,
    details TEXT
);
```

### Indexes
```sql
CREATE INDEX idx_students_id ON students(student_id);
CREATE INDEX idx_access_logs_student_id ON access_logs(student_id);
CREATE INDEX idx_access_logs_timestamp ON access_logs(timestamp);
```

---

## 🐛 Troubleshooting

### Camera Issues

**Problem:** `Failed to open camera`
```bash
# Check if camera is detected
ls -la /dev/video*

# Test camera with v4l-utils
v4l2-ctl --list-devices
v4l2-ctl -d /dev/video0 --list-formats-ext

# Check permissions
sudo usermod -a -G video $USER
# Log out and back in
```

**Problem:** `Camera opens but no frames`
```bash
# Test with OpenCV
python3 -c "
import cv2
cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
print('Camera open:', cap.isOpened())
ret, frame = cap.read()
print('Frame read:', ret)
if ret:
    print('Frame shape:', frame.shape)
cap.release()
"
```

### GPIO Issues

**Problem:** `GPIO permission denied`
```bash
# Add user to gpio group
sudo usermod -a -G gpio $USER

# Or run with sudo (not recommended for production)
sudo python3 main_access_control.py
```

**Problem:** `GPIO pins not working on Pi 5`
- **Cause:** Pi 5 uses RP1 I/O controller, requires `lgpio`
- **Solution:** Ensure `lgpio` is installed and `LGPIOFactory` is used
```bash
sudo apt-get install python3-lgpio
pip install lgpio
```

### QR Code Detection Issues

**Problem:** `QR codes not detected`
```bash
# Check if libzbar is installed
dpkg -l | grep libzbar

# Reinstall if needed
sudo apt-get install --reinstall libzbar0 libzbar-dev

# Test pyzbar
python3 -c "from pyzbar import pyzbar; print('pyzbar OK')"
```

**Problem:** `Invalid QR format error`
- Check `QR_FORMAT_PATTERN` in `config.py`
- Default pattern: `^ST\d{3,6}$` (ST + 3-6 digits)
- Adjust regex to match your QR code format

### Face Recognition Issues

**Problem:** `Failed to load model`
- Ensure `models/facenet.tflite` exists
- Verify model format (TensorFlow Lite)
- Check model input/output dimensions

**Problem:** `Low face recognition accuracy`
- Increase `FACE_MATCH_THRESHOLD` (e.g., 0.80)
- Re-register students with more images (15-20)
- Ensure good lighting during registration and access
- Check camera focus and resolution

**Problem:** `Face detection too slow`
- Switch from Haar Cascade to MediaPipe:
  ```python
  USE_MEDIAPIPE = True  # in config.py
  ```
- Reduce camera resolution (e.g., 640x480)

### Database Issues

**Problem:** `Database locked error`
- WAL mode should prevent this
- Check if multiple processes are accessing database
- Restart system if persistent

**Problem:** `Corrupted database`
```bash
# Backup current database
cp data/access_control.db data/access_control.db.backup

# Check integrity
sqlite3 data/access_control.db "PRAGMA integrity_check;"

# If corrupted, restore from backup or recreate
rm data/access_control.db
python3 -c "from database_manager import DatabaseManager; db = DatabaseManager(); db.close()"
```

### Performance Issues

**Problem:** `Access control takes >2 seconds`
- Check `PERFORMANCE_LOGGING` in config.py
- Review logs for bottleneck (QR, DB, or Face)
- **QR slow:** Reduce camera resolution
- **DB slow:** Check indexes, optimize queries
- **Face slow:** Use MediaPipe, reduce image size

**Problem:** `High CPU usage`
- Add small delay in main loop (already included: 0.01s)
- Reduce camera FPS
- Close unnecessary background processes

---

## 📝 Logs and Monitoring

### Log Files
- **Location:** `logs/access_control.log`
- **Format:** Timestamp, module, level, message
- **Rotation:** Manual (consider `logrotate` for production)

### Log Levels
- **DEBUG:** Detailed diagnostic information
- **INFO:** General system events
- **WARNING:** Potential issues (failed detection, low confidence)
- **ERROR:** Serious problems (camera failure, GPIO error)
- **CRITICAL:** System failure (database corruption, fatal error)

### Monitoring Access Logs
```bash
# View recent access attempts
sqlite3 data/access_control.db "SELECT * FROM access_logs ORDER BY timestamp DESC LIMIT 10;"

# Count successful accesses today
sqlite3 data/access_control.db "SELECT COUNT(*) FROM access_logs WHERE status='SUCCESS' AND DATE(timestamp)=DATE('now');"

# Export access logs to CSV
sqlite3 -header -csv data/access_control.db "SELECT * FROM access_logs;" > access_logs.csv
```

---

## 🔒 Security Considerations

### Face Anti-Spoofing
**Current Limitation:** This system does NOT include liveness detection.

**Vulnerabilities:**
- Photo/video replay attacks
- 3D printed masks

**Mitigation Options:**
1. Add liveness detection (blink detection, head movement)
2. Use depth camera (Intel RealSense)
3. Combine with RFID/NFC card
4. Implement challenge-response (random head pose)

### Data Privacy
- Face embeddings are stored as 128D vectors (not raw images)
- Database is local (no cloud storage)
- Consider encrypting database for production
- Implement GDPR-compliant data retention policy

### Physical Security
- Secure Raspberry Pi in locked enclosure
- Protect camera from tampering
- Use tamper-evident seals on case
- Implement camera disconnect detection

### Network Security
- If adding network features, use HTTPS/TLS
- Implement rate limiting for API endpoints
- Use strong authentication for remote access
- Keep system updated with security patches

---

## 🚀 Advanced Features (Optional)

### 1. Web Dashboard
Add Flask/FastAPI web interface:
- Real-time access monitoring
- Student management
- Access log visualization
- System health metrics

### 2. Email/SMS Notifications
Integrate notification service:
- Alert on suspicious activity
- Daily access reports
- System health alerts

### 3. Multi-Camera Support
Extend for multiple entry points:
- Shared database across cameras
- Centralized logging
- Load balancing

### 4. Liveness Detection
Add anti-spoofing:
- Blink detection
- Head movement analysis
- Texture analysis (photo vs real face)

### 5. Backup and Recovery
Implement automated backups:
- Database snapshots
- Configuration backups
- Model versioning

---

## 🧪 Testing

### Unit Tests
```bash
# Test individual modules
python3 -m pytest tests/

# Test specific module
python3 qr_scanner.py      # Built-in test code
python3 face_recognizer.py # Built-in test code
python3 turnstile_control.py
```

### Integration Tests
```bash
# Test full workflow
python3 tests/integration_test.py
```

### Hardware Tests
```bash
# Camera test
python3 -c "from qr_scanner import QRScanner; qr = QRScanner(); print('Camera OK'); qr.release()"

# GPIO test (relay will click)
python3 -c "from turnstile_control import TurnstileController; tc = TurnstileController(); tc.test_relay(); tc.release()"
```

---

## 📞 Support and Contribution

### Common Issues
See **Troubleshooting** section above.

### Getting Help
1. Check logs: `tail -f logs/access_control.log`
2. Review configuration in `config.py`
3. Test individual components
4. Search issues in project repository

### Contributing
Contributions welcome! Areas for improvement:
- Liveness detection implementation
- Web dashboard
- Performance optimizations
- Additional camera support
- Unit tests
- Documentation improvements

---

## 📜 License

[Specify your license here - MIT, GPL, etc.]

---

## 🙏 Acknowledgments

- **OpenCV** - Computer vision library
- **pyzbar** - QR code detection
- **MediaPipe** - Face detection
- **TensorFlow Lite** - Efficient inference
- **gpiozero** - GPIO abstraction
- **FaceNet** - Face recognition model

---

## 📅 Version History

**v1.0.0** - Initial Release
- QR code scanning with USB webcam
- Face recognition with FaceNet
- GPIO turnstile control (Pi 5 compatible)
- SQLite database with WAL mode
- Automated setup script
- Comprehensive documentation

---

## 🔄 Maintenance

### Regular Tasks
- **Daily:** Review access logs for anomalies
- **Weekly:** Check system logs for errors
- **Monthly:** Clean camera lens, verify GPIO connections
- **Quarterly:** Update system packages, backup database

### Update System
```bash
cd ~/access_control
git pull origin main
source venv/bin/activate
pip install -r requirements.txt --upgrade
sudo systemctl restart access-control
```

### Database Backup
```bash
# Manual backup
sqlite3 data/access_control.db ".backup data/backup_$(date +%Y%m%d).db"

# Automated daily backup (add to crontab)
0 2 * * * sqlite3 /home/pi/access_control/data/access_control.db ".backup /home/pi/backups/access_control_$(date +\%Y\%m\%d).db"
```

---

**System Ready!** Follow the Quick Start guide to begin using the access control system.
