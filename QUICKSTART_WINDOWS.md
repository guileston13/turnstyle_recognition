# 🚀 Quick Start Guide - Testing on Windows

Follow these steps to test face recognition on your Windows computer.

---

## Step 1: Setup Virtual Environment

Open PowerShell in your project folder:

```powershell
cd C:\Users\Jhunes\OneDrive\Documents\DEVELOPMENT\programming\recognition_turnstyle

# Create virtual environment
python -m venv venv

# Activate it
.\venv\Scripts\Activate.ps1
```

**If you get execution policy error:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## Step 2: Install Dependencies

```powershell
# Upgrade pip
pip install --upgrade pip

# Install core packages
pip install opencv-python==4.8.1.78
pip install numpy==1.24.3
pip install mediapipe==0.10.8

# Try TensorFlow Lite first
pip install tflite-runtime

# If tflite-runtime fails, use full TensorFlow:
# pip install tensorflow==2.14.0
```

**Optional (for QR codes - can skip for now):**
```powershell
pip install pyzbar==0.1.9
```

---

## Step 3: Test Camera

```powershell
python test_camera.py
```

**What you should see:**
- Camera window opens
- Your face gets a green box around it
- "Face Detected" label appears
- Press 'q' to quit

**If camera doesn't work:**
- Close other apps using camera (Teams, Zoom, etc.)
- Try different camera: Edit `test_camera.py` and change `cv2.VideoCapture(0)` to `cv2.VideoCapture(1)`

---

## Step 4: Register Yourself

```powershell
python test_registration.py
```

**Follow the prompts:**
1. Enter Student ID (e.g., `ST001`)
2. Enter your name
3. Press ENTER
4. Look at camera
5. System captures 10 images automatically
6. Wait for "REGISTRATION SUCCESSFUL"

**Tips:**
- Use good lighting
- Face the camera directly
- Slowly move head left/right between captures
- Keep neutral expression

---

## Step 5: Test Face Verification

```powershell
python test_verification.py
```

**What happens:**
1. Shows list of registered students
2. Enter your student ID (e.g., `ST001`)
3. Look at camera
4. Real-time verification begins

**Expected Results:**
- **Green "ACCESS GRANTED"** when you look at camera
- Confidence score **> 0.85** for your face
- Verification time: **~100-500ms**

**Try this:**
- Ask someone else to look at camera → Should show RED "ACCESS DENIED"
- Show a photo of yourself → Should be DENIED (no liveness detection yet)

---

## Step 6: Understanding Results

### Confidence Scores
- **0.90-1.00**: Excellent match
- **0.85-0.90**: Good match (default threshold)
- **0.70-0.85**: Possible match (adjust threshold if needed)
- **< 0.70**: Poor match

### Adjust Threshold
Edit `config.py`:
```python
FACE_MATCH_THRESHOLD = 0.85  # Lower = stricter, Higher = more lenient
```

### Check Database
```powershell
# List all registered students
python -c "from database_manager import DatabaseManager; db = DatabaseManager(); students = db.get_all_students(); print(students); db.close()"
```

---

## 🐛 Troubleshooting

### Camera Issues
```powershell
# Test if camera is available
python -c "import cv2; cap = cv2.VideoCapture(0); print('Camera:', cap.isOpened()); cap.release()"
```

### MediaPipe Issues
```powershell
# Reinstall
pip uninstall mediapipe
pip install mediapipe==0.10.8
```

### TensorFlow Lite Issues
```powershell
# Use full TensorFlow instead
pip uninstall tflite-runtime
pip install tensorflow==2.14.0
```

### "No module named..." Error
```powershell
# Make sure virtual environment is activated
.\venv\Scripts\Activate.ps1

# Verify packages installed
pip list
```

---

## 📊 Testing Checklist

- [ ] Virtual environment created and activated
- [ ] Dependencies installed (opencv, numpy, mediapipe)
- [ ] Camera test passed (green box on face)
- [ ] Registered yourself successfully
- [ ] Verification shows GREEN for you
- [ ] Verification shows RED for other people
- [ ] Confidence score > 0.85 for yourself

---

## 🎯 What to Test

1. **Your own face**: Should get consistent MATCH (green) with score > 0.85
2. **Different person**: Should get NO MATCH (red) with score < 0.85
3. **Photo of yourself**: Should ideally get NO MATCH (but may match - no liveness detection)
4. **Different lighting**: Test in bright light, dim light, backlit
5. **Different angles**: Face camera straight, turn head slightly
6. **Glasses on/off**: If you wear glasses, test both ways
7. **Speed**: Check verification time (should be < 500ms)

---

## 📁 Files Created

After testing, you should have:
```
data/
  └── access_control.db   (SQLite database with your registration)

logs/
  └── access_control.log  (System logs)
```

---

## 🚀 Next Steps

Once everything works on Windows:

1. **Transfer to Raspberry Pi 5**
2. **Run setup.sh** on Pi
3. **Add QR code scanning**
4. **Connect GPIO relay**
5. **Deploy full system**

---

## 💡 Performance Tips

- **Faster detection**: Use MediaPipe (default, ~5-15ms)
- **Slower fallback**: Haar Cascade (~30-80ms)
- **Adjust in config.py**: `USE_MEDIAPIPE = True`

---

## 🎓 Understanding the System

### What's happening:
1. **Camera** captures live video
2. **Face Detection** (MediaPipe) finds face in frame
3. **Face Embedding** (FaceNet) converts face to 128 numbers
4. **Cosine Similarity** compares with stored embedding
5. **Threshold Check** determines MATCH or NO MATCH

### Stored Data:
- **Not stored**: Raw face images
- **Stored**: 128-dimensional embedding vector
- **Database**: SQLite at `data/access_control.db`

---

**Ready to test!** Start with Step 1 and work through each step. Good luck! 🎉
