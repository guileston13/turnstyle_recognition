@echo off
echo ================================================================================
echo Student Access Control System - Windows Quick Install
echo ================================================================================
echo.

echo Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found!
    echo Please install Python from: https://www.python.org/downloads/
    pause
    exit /b 1
)
echo ✓ Python found
echo.

echo Creating virtual environment...
if exist venv (
    echo ⚠ Virtual environment already exists
    set /p choice="Delete and recreate? (y/n): "
    if /i "!choice!"=="y" (
        rmdir /s /q venv
        echo Deleted existing venv
    )
)

if not exist venv (
    python -m venv venv
    echo ✓ Virtual environment created
) else (
    echo ✓ Using existing virtual environment
)
echo.

echo Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ❌ Failed to activate virtual environment
    pause
    exit /b 1
)
echo ✓ Virtual environment activated
echo.

echo Upgrading pip...
python -m pip install --upgrade pip --quiet
echo ✓ pip upgraded
echo.

echo Installing core dependencies...
echo   - Installing opencv-python...
pip install opencv-python==4.8.1.78 --quiet
if errorlevel 1 (
    echo ❌ Failed to install opencv-python
    pause
    exit /b 1
)
echo   ✓ opencv-python installed

echo   - Installing numpy...
pip install numpy==1.24.3 --quiet
if errorlevel 1 (
    echo ❌ Failed to install numpy
    pause
    exit /b 1
)
echo   ✓ numpy installed

echo   - Installing mediapipe...
pip install mediapipe==0.10.8 --quiet
if errorlevel 1 (
    echo ❌ Failed to install mediapipe
    echo ⚠ MediaPipe installation failed, will use Haar Cascade fallback
) else (
    echo   ✓ mediapipe installed
)

echo   - Installing TensorFlow Lite...
pip install tflite-runtime --quiet 2>nul
if errorlevel 1 (
    echo   ⚠ tflite-runtime failed, trying full TensorFlow...
    pip install tensorflow==2.14.0 --quiet
    if errorlevel 1 (
        echo ❌ Failed to install TensorFlow
        echo ⚠ Face recognition will not work without TensorFlow
    ) else (
        echo   ✓ tensorflow installed
    )
) else (
    echo   ✓ tflite-runtime installed
)
echo.

echo Creating directories...
if not exist models mkdir models
if not exist data mkdir data
if not exist logs mkdir logs
echo ✓ Directories created
echo.

echo Downloading Haar Cascade classifier...
powershell -Command "& {try { Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/haarcascade_frontalface_default.xml' -OutFile 'models\haarcascade_frontalface_default.xml' -ErrorAction Stop; Write-Host '✓ Haar Cascade downloaded' } catch { Write-Host '⚠ Failed to download Haar Cascade, will use basic face detection' }}"
echo.

echo Initializing database...
python -c "from database_manager import DatabaseManager; db = DatabaseManager(); print('Database initialized'); db.close()" 2>nul
if errorlevel 1 (
    echo ❌ Failed to initialize database
) else (
    echo ✓ Database initialized
)
echo.

echo ================================================================================
echo Installation Complete!
echo ================================================================================
echo.
echo Installed packages:
echo   ✓ opencv-python (computer vision)
echo   ✓ numpy (numerical operations)
if exist venv\Lib\site-packages\mediapipe (
    echo   ✓ mediapipe (face detection)
) else (
    echo   ⚠ mediapipe (not installed - will use fallback)
)
if exist venv\Lib\site-packages\tflite_runtime (
    echo   ✓ tflite-runtime (face recognition)
) else if exist venv\Lib\site-packages\tensorflow (
    echo   ✓ tensorflow (face recognition)
) else (
    echo   ⚠ TensorFlow (not installed - face recognition disabled)
)
echo.
echo Next steps:
echo   1. Keep this Command Prompt open (venv is active)
echo   2. Test camera:        python test_camera.py
echo   3. Register yourself:  python test_registration.py
echo   4. Test verification:  python test_verification.py
echo.
echo Virtual environment is active. You can now run test scripts!
echo.
pause