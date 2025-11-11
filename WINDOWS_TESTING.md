# Testing Face Recognition on Windows

This guide explains how to test the face recognition system on your Windows computer before deploying to Raspberry Pi.

---

## 🖥️ Windows Testing Setup

### Prerequisites
- Windows 10/11
- Python 3.9 or higher
- Webcam (built-in or USB)
- Internet connection

---

## 📋 Step-by-Step Installation

### Step 1: Check Python Installation
Open PowerShell and verify Python is installed:
```powershell
python --version
```
If not installed, download from: https://www.python.org/downloads/

### Step 2: Create Project Directory
```powershell
cd C:\Users\Jhunes\OneDrive\Documents\DEVELOPMENT\programming\recognition_turnstyle
```

### Step 3: Create Virtual Environment
```powershell
python -m venv venv
```

### Step 4: Activate Virtual Environment
```powershell
.\venv\Scripts\Activate.ps1
```

**If you get an execution policy error:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
Then try activating again.

### Step 5: Install Core Dependencies (Windows Version)
```powershell
pip install --upgrade pip
pip install opencv-python==4.8.1.78
pip install numpy==1.24.3
pip install mediapipe==0.10.8
pip install pyzbar==0.1.9
```

**For TensorFlow Lite:**
```powershell
# Try tflite-runtime first
pip install tflite-runtime

# If that fails, use full TensorFlow:
pip install tensorflow==2.14.0
```

### Step 6: Skip GPIO Dependencies (Windows)
**Note:** Don't install `gpiozero` or `lgpio` on Windows - they're Linux-only. We'll create mock versions for testing.

---

## 🧪 Testing Without Hardware

### Create Mock GPIO Module

Create `mock_gpio.py` for testing without Raspberry Pi:

```python
"""Mock GPIO module for Windows testing"""
import time
import logging

logger = logging.getLogger(__name__)

class MockOutputDevice:
    """Mock GPIO output device"""
    def __init__(self, pin, **kwargs):
        self.pin = pin
        self.state = False
        logger.info(f"[MOCK GPIO] Initialized pin {pin}")
    
    def on(self):
        self.state = True
        logger.info(f"[MOCK GPIO] Pin {self.pin} ON")
    
    def off(self):
        self.state = False
        logger.info(f"[MOCK GPIO] Pin {self.pin} OFF")
    
    def close(self):
        logger.info(f"[MOCK GPIO] Pin {self.pin} closed")

class MockLGPIOFactory:
    """Mock LGPIO factory"""
    pass

def get_mock_turnstile():
    """Get mock turnstile controller for testing"""
    from turnstile_control import TurnstileController
    
    # Patch gpiozero imports
    import sys
    sys.modules['gpiozero'] = type(sys)('gpiozero')
    sys.modules['gpiozero'].OutputDevice = MockOutputDevice
    sys.modules['gpiozero.pins'] = type(sys)('gpiozero.pins')
    sys.modules['gpiozero.pins.lgpio'] = type(sys)('gpiozero.pins.lgpio')
    sys.modules['gpiozero.pins.lgpio'].LGPIOFactory = MockLGPIOFactory
    
    return TurnstileController()
```

---

## 🎯 Test 1: Camera and Face Detection

Create `test_camera.py`:

```python
"""Test camera and face detection"""
import cv2
import sys

def test_camera():
    print("Testing camera...")
    print("Press 'q' to quit")
    
    # Try to open camera
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ ERROR: Cannot open camera")
        print("\nTroubleshooting:")
        print("1. Check if webcam is connected")
        print("2. Close other apps using camera (Skype, Teams, etc.)")
        print("3. Try camera index 1: cv2.VideoCapture(1)")
        return False
    
    print("✓ Camera opened successfully")
    
    # Import face recognizer
    try:
        from face_recognizer import FaceRecognizer
        face_rec = FaceRecognizer()
        print("✓ Face recognizer loaded")
    except Exception as e:
        print(f"❌ Failed to load face recognizer: {e}")
        return False
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("❌ Failed to read frame")
            break
        
        # Detect face
        face_box = face_rec.detect_face(frame)
        
        # Draw face box
        if face_box is not None:
            x, y, w, h = face_box
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, "Face Detected", (x, y - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        else:
            cv2.putText(frame, "No Face", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        cv2.imshow('Camera Test - Press Q to quit', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    face_rec.release()
    cv2.destroyAllWindows()
    
    print("\n✓ Camera test completed")
    return True

if __name__ == "__main__":
    test_camera()
```

**Run the test:**
```powershell
python test_camera.py
```

---

## 🎯 Test 2: Face Registration (Without QR)

Create `test_registration.py`:

```python
"""Test face registration without QR codes"""
import cv2
import numpy as np
from face_recognizer import FaceRecognizer
from database_manager import DatabaseManager

def register_test_student():
    print("="*70)
    print("TEST REGISTRATION - Face Only")
    print("="*70)
    
    student_id = input("Enter student ID (e.g., ST001): ")
    student_name = input("Enter student name: ")
    
    print(f"\nRegistering: {student_id} - {student_name}")
    print("Look at the camera. Capturing 10 images...")
    print("Press 'q' to cancel")
    
    # Initialize
    cap = cv2.VideoCapture(0)
    face_rec = FaceRecognizer()
    db = DatabaseManager()
    
    face_images = []
    capture_count = 0
    target_count = 10
    
    cv2.namedWindow('Registration', cv2.WINDOW_NORMAL)
    
    while capture_count < target_count:
        ret, frame = cap.read()
        if not ret:
            continue
        
        face_box = face_rec.detect_face(frame)
        display = frame.copy()
        
        if face_box is not None:
            x, y, w, h = face_box
            cv2.rectangle(display, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            face_images.append(frame.copy())
            capture_count += 1
            print(f"✓ Captured {capture_count}/{target_count}")
            
            cv2.putText(display, f"Captured: {capture_count}/{target_count}",
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            cv2.imshow('Registration', display)
            cv2.waitKey(300)  # Delay between captures
        else:
            cv2.putText(display, "No face detected", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            cv2.imshow('Registration', display)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("\n❌ Cancelled")
            cap.release()
            cv2.destroyAllWindows()
            return
    
    cv2.destroyAllWindows()
    
    # Generate embedding
    print("\nGenerating face embedding...")
    embeddings = []
    for img in face_images:
        emb = face_rec.extract_face_embedding(img)
        if emb is not None:
            embeddings.append(emb)
    
    if len(embeddings) == 0:
        print("❌ Failed to generate embeddings")
        return
    
    avg_embedding = np.mean(embeddings, axis=0)
    avg_embedding = avg_embedding / np.linalg.norm(avg_embedding)
    
    print(f"✓ Generated embedding from {len(embeddings)} images")
    
    # Store in database
    success = db.add_student(student_id, student_name, avg_embedding)
    
    if success:
        print(f"\n✓ Registration successful!")
        print(f"Student {student_id} added to database")
    else:
        print(f"\n❌ Registration failed")
    
    cap.release()
    face_rec.release()
    db.close()

if __name__ == "__main__":
    register_test_student()
```

**Run the test:**
```powershell
python test_registration.py
```

---

## 🎯 Test 3: Face Verification (Without QR)

Create `test_verification.py`:

```python
"""Test face verification without QR codes"""
import cv2
import time
from face_recognizer import FaceRecognizer
from database_manager import DatabaseManager

def verify_test_student():
    print("="*70)
    print("TEST VERIFICATION - Face Only")
    print("="*70)
    
    student_id = input("Enter student ID to verify: ")
    
    db = DatabaseManager()
    
    # Check if student exists
    if not db.student_exists(student_id):
        print(f"❌ Student {student_id} not found in database")
        db.close()
        return
    
    # Get stored embedding
    stored_embedding = db.get_student_embedding(student_id)
    if stored_embedding is None:
        print(f"❌ Failed to retrieve embedding for {student_id}")
        db.close()
        return
    
    print(f"✓ Student {student_id} found in database")
    print("\nStarting verification...")
    print("Look at the camera. Press 'q' to quit")
    
    # Initialize
    cap = cv2.VideoCapture(0)
    face_rec = FaceRecognizer()
    
    cv2.namedWindow('Verification Test', cv2.WINDOW_NORMAL)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        
        display = frame.copy()
        
        # Verify face
        start_time = time.time()
        match, confidence = face_rec.verify_face(frame, stored_embedding)
        verify_time = time.time() - start_time
        
        # Draw results
        if match:
            color = (0, 255, 0)  # Green
            text = f"MATCH: {confidence:.3f} (Time: {verify_time:.3f}s)"
            status = "ACCESS GRANTED"
        else:
            color = (0, 0, 255)  # Red
            text = f"NO MATCH: {confidence:.3f} (Time: {verify_time:.3f}s)"
            status = "ACCESS DENIED"
        
        cv2.putText(display, status, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2)
        cv2.putText(display, text, (10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        cv2.putText(display, f"Threshold: {face_rec.threshold}", (10, 100),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Draw face box if detected
        face_box = face_rec.detect_face(frame)
        if face_box is not None:
            x, y, w, h = face_box
            cv2.rectangle(display, (x, y), (x + w, y + h), color, 2)
        
        cv2.imshow('Verification Test', display)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    face_rec.release()
    db.close()
    cv2.destroyAllWindows()
    
    print("\n✓ Verification test completed")

if __name__ == "__main__":
    verify_test_student()
```

**Run the test:**
```powershell
python test_verification.py
```

---

## 🎯 Test 4: QR Code Detection (Optional)

If you want to test QR codes, you'll need `libzbar` on Windows:

### Installing ZBar on Windows:
1. Download ZBar DLL from: http://zbar.sourceforge.net/download.html
2. Or use conda: `conda install -c conda-forge zbar`
3. Or skip QR testing and use manual student ID input (Tests 2 & 3 above)

---

## 📊 Expected Results

### Test 1 (Camera):
- ✓ Camera opens
- ✓ Live video feed
- ✓ Green box around detected faces
- ✓ "Face Detected" label appears

### Test 2 (Registration):
- ✓ Captures 10 face images
- ✓ Generates embedding
- ✓ Stores in database
- ✓ Success message

### Test 3 (Verification):
- ✓ Real-time face verification
- ✓ Shows confidence score
- ✓ "ACCESS GRANTED" when you match
- ✓ "ACCESS DENIED" when someone else tries

---

## 🐛 Common Windows Issues

### Issue 1: Camera not found
```powershell
# Try different camera indices
python -c "import cv2; cap = cv2.VideoCapture(1); print('Camera 1:', cap.isOpened())"
```

### Issue 2: TensorFlow Lite not found
```powershell
# Use full TensorFlow instead
pip uninstall tflite-runtime
pip install tensorflow==2.14.0
```

### Issue 3: MediaPipe import error
```powershell
# Reinstall with dependencies
pip uninstall mediapipe
pip install mediapipe==0.10.8
```

### Issue 4: pyzbar not finding libzbar
- Skip QR testing for now
- Use the non-QR test scripts above
- QR codes will work on Raspberry Pi with proper libzbar installation

---

## 📝 Testing Checklist

- [ ] Virtual environment created
- [ ] Dependencies installed
- [ ] Camera test passes (Test 1)
- [ ] Can register yourself (Test 2)
- [ ] Can verify yourself (Test 3)
- [ ] Confidence score > 0.85 for yourself
- [ ] Confidence score < 0.85 for different person

---

## 🚀 Next Steps After Windows Testing

Once face recognition works on Windows:

1. **Transfer to Raspberry Pi:**
   - Copy all `.py` files
   - Run `setup.sh` on Pi
   - Download FaceNet model
   - Test with actual GPIO relay

2. **Production Deployment:**
   - Connect USB webcam to Pi
   - Connect relay to GPIO 17
   - Run full system with QR codes
   - Configure as systemd service

---

## 💡 Tips

- **Good Lighting:** Face recognition works best with even, bright lighting
- **Camera Position:** Position camera at eye level, ~2 feet away
- **Multiple Angles:** During registration, slowly turn head left/right
- **Threshold Tuning:** Adjust `FACE_MATCH_THRESHOLD` in config.py if too strict/loose
- **Database Location:** SQLite database will be in `data/access_control.db`

---

**Ready to test!** Start with Test 1 to verify your camera works, then proceed to registration and verification.
