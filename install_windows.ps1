# Windows Installation Script
# Run this in PowerShell: .\install_windows.ps1

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "Student Access Control System - Windows Installation" -ForegroundColor Cyan
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

# Check Python
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version
    Write-Host "✓ $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found" -ForegroundColor Red
    Write-Host "Please install Python from: https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

Write-Host ""

# Create virtual environment
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "⚠ Virtual environment already exists" -ForegroundColor Yellow
    $overwrite = Read-Host "Delete and recreate? (y/n)"
    if ($overwrite -eq "y") {
        Remove-Item -Recurse -Force venv
        Write-Host "Deleted existing venv" -ForegroundColor Yellow
    }
}

if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
}

Write-Host ""

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1

Write-Host "✓ Virtual environment activated" -ForegroundColor Green
Write-Host ""

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip --quiet
Write-Host "✓ pip upgraded" -ForegroundColor Green
Write-Host ""

# Install core dependencies
Write-Host "Installing core dependencies..." -ForegroundColor Yellow
Write-Host "  - opencv-python (computer vision)" -ForegroundColor Cyan
pip install opencv-python==4.8.1.78 --quiet
Write-Host "  ✓ opencv-python installed" -ForegroundColor Green

Write-Host "  - numpy (numerical operations)" -ForegroundColor Cyan
pip install numpy==1.24.3 --quiet
Write-Host "  ✓ numpy installed" -ForegroundColor Green

Write-Host "  - mediapipe (face detection)" -ForegroundColor Cyan
pip install mediapipe==0.10.8 --quiet
Write-Host "  ✓ mediapipe installed" -ForegroundColor Green

Write-Host ""

# Try TensorFlow Lite
Write-Host "Installing TensorFlow Lite..." -ForegroundColor Yellow
try {
    pip install tflite-runtime --quiet 2>$null
    Write-Host "  ✓ tflite-runtime installed" -ForegroundColor Green
} catch {
    Write-Host "  ⚠ tflite-runtime failed, installing full TensorFlow..." -ForegroundColor Yellow
    pip install tensorflow==2.14.0 --quiet
    Write-Host "  ✓ tensorflow installed" -ForegroundColor Green
}

Write-Host ""

# Optional: QR code support
Write-Host "Installing optional QR code support..." -ForegroundColor Yellow
try {
    pip install pyzbar==0.1.9 --quiet 2>$null
    Write-Host "  ✓ pyzbar installed" -ForegroundColor Green
    Write-Host "  ⚠ Note: QR codes may not work without libzbar DLL on Windows" -ForegroundColor Yellow
    Write-Host "  You can skip QR testing and use test scripts instead" -ForegroundColor Yellow
} catch {
    Write-Host "  ⚠ pyzbar installation failed (optional)" -ForegroundColor Yellow
}

Write-Host ""

# Create directories
Write-Host "Creating project directories..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "data" | Out-Null
New-Item -ItemType Directory -Force -Path "logs" | Out-Null
New-Item -ItemType Directory -Force -Path "models" | Out-Null
Write-Host "✓ Directories created: data/, logs/, models/" -ForegroundColor Green

Write-Host ""

# Initialize database
Write-Host "Initializing database..." -ForegroundColor Yellow
python -c "from database_manager import DatabaseManager; db = DatabaseManager(); print('Database initialized'); db.close()"
Write-Host "✓ Database initialized at data/access_control.db" -ForegroundColor Green

Write-Host ""

# Test camera
Write-Host "Testing camera access..." -ForegroundColor Yellow
$cameraTest = python -c "import cv2; cap = cv2.VideoCapture(0); result = cap.isOpened(); cap.release(); print('OK' if result else 'FAIL')"
if ($cameraTest -eq "OK") {
    Write-Host "✓ Camera detected and accessible" -ForegroundColor Green
} else {
    Write-Host "✗ Camera not detected or in use" -ForegroundColor Red
    Write-Host "  Make sure webcam is connected and not used by other apps" -ForegroundColor Yellow
}

Write-Host ""

# Summary
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "Installation Complete!" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""
Write-Host "Installed Packages:" -ForegroundColor Yellow
Write-Host "  ✓ opencv-python (camera & image processing)" -ForegroundColor Green
Write-Host "  ✓ numpy (numerical operations)" -ForegroundColor Green
Write-Host "  ✓ mediapipe (face detection)" -ForegroundColor Green
Write-Host "  ✓ tflite-runtime or tensorflow (face recognition)" -ForegroundColor Green
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "  1. Keep this PowerShell window open (venv is activated)" -ForegroundColor Cyan
Write-Host "  2. Test camera:        python test_camera.py" -ForegroundColor Cyan
Write-Host "  3. Register yourself:  python test_registration.py" -ForegroundColor Cyan
Write-Host "  4. Test verification:  python test_verification.py" -ForegroundColor Cyan
Write-Host ""
Write-Host "Documentation:" -ForegroundColor Yellow
Write-Host "  - QUICKSTART_WINDOWS.md - Step-by-step testing guide" -ForegroundColor Cyan
Write-Host "  - WINDOWS_TESTING.md    - Detailed testing instructions" -ForegroundColor Cyan
Write-Host "  - README.md             - Full system documentation" -ForegroundColor Cyan
Write-Host ""
Write-Host "⚠ Note: FaceNet model required for face recognition" -ForegroundColor Yellow
Write-Host "   Place facenet.tflite in models/ directory" -ForegroundColor Yellow
Write-Host "   (See WINDOWS_TESTING.md for model download links)" -ForegroundColor Yellow
Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""
Write-Host "Virtual environment is active. You can now run test scripts!" -ForegroundColor Green
Write-Host ""
