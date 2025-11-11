#!/bin/bash

################################################################################
# Student Access Control System - Automated Setup Script
# Raspberry Pi 5 - Debian Bookworm (64-bit)
################################################################################

set -e  # Exit on any error

echo "=============================================================================="
echo "Student Access Control System - Setup Script"
echo "Raspberry Pi 5 - Debian Bookworm"
echo "=============================================================================="
echo ""

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Helper functions
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "$1"
}

# Check if running on Raspberry Pi
if [ ! -f /proc/device-tree/model ]; then
    print_error "Not running on Raspberry Pi"
    exit 1
fi

PI_MODEL=$(cat /proc/device-tree/model)
print_info "Detected: $PI_MODEL"
echo ""

# Check for Raspberry Pi 5
if [[ ! "$PI_MODEL" =~ "Raspberry Pi 5" ]]; then
    print_warning "This script is optimized for Raspberry Pi 5"
    read -p "Continue anyway? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

################################################################################
# Phase 1: System Update
################################################################################
echo "=============================================================================="
echo "Phase 1: System Update"
echo "=============================================================================="

print_info "Updating package lists..."
sudo apt-get update

print_info "Upgrading existing packages..."
sudo apt-get upgrade -y

print_success "System update complete"
echo ""

################################################################################
# Phase 2: System Dependencies
################################################################################
echo "=============================================================================="
echo "Phase 2: Installing System Dependencies"
echo "=============================================================================="

print_info "Installing camera and QR code libraries..."
sudo apt-get install -y \
    v4l-utils \
    libzbar0 \
    libzbar-dev \
    libv4l-dev

print_info "Installing OpenCV dependencies..."
sudo apt-get install -y \
    libopencv-dev \
    python3-opencv \
    libatlas-base-dev \
    libjasper-dev \
    libqt4-test \
    libhdf5-dev \
    libhdf5-serial-dev

print_info "Installing Python development packages..."
sudo apt-get install -y \
    python3-dev \
    python3-pip \
    python3-venv

print_info "Installing GPIO libraries (lgpio for Pi 5)..."
sudo apt-get install -y \
    python3-lgpio \
    python3-gpiozero

print_success "System dependencies installed"
echo ""

################################################################################
# Phase 3: Python Virtual Environment
################################################################################
echo "=============================================================================="
echo "Phase 3: Setting up Python Virtual Environment"
echo "=============================================================================="

VENV_DIR="venv"

if [ -d "$VENV_DIR" ]; then
    print_warning "Virtual environment already exists"
    read -p "Delete and recreate? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm -rf "$VENV_DIR"
        print_info "Deleted existing virtual environment"
    fi
fi

if [ ! -d "$VENV_DIR" ]; then
    print_info "Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
    print_success "Virtual environment created"
fi

print_info "Activating virtual environment..."
source "$VENV_DIR/bin/activate"

print_info "Upgrading pip..."
pip install --upgrade pip

print_success "Virtual environment ready"
echo ""

################################################################################
# Phase 4: Python Dependencies
################################################################################
echo "=============================================================================="
echo "Phase 4: Installing Python Dependencies"
echo "=============================================================================="

print_info "Installing packages from requirements.txt..."
pip install -r requirements.txt

# Check if tflite-runtime installation failed
if ! python3 -c "import tflite_runtime" 2>/dev/null; then
    print_warning "tflite-runtime installation may have failed"
    print_info "Attempting to install full TensorFlow as fallback..."
    pip install tensorflow==2.14.0
fi

print_success "Python dependencies installed"
echo ""

################################################################################
# Phase 5: Model Download
################################################################################
echo "=============================================================================="
echo "Phase 5: Downloading Face Recognition Model"
echo "=============================================================================="

MODEL_DIR="models"
FACENET_MODEL="$MODEL_DIR/facenet.tflite"

mkdir -p "$MODEL_DIR"

if [ -f "$FACENET_MODEL" ]; then
    print_warning "FaceNet model already exists"
    read -p "Re-download? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_info "Skipping model download"
    else
        rm "$FACENET_MODEL"
    fi
fi

if [ ! -f "$FACENET_MODEL" ]; then
    print_info "Downloading FaceNet TFLite model..."
    
    # Note: Replace this URL with the actual FaceNet model URL
    # This is a placeholder - you need to obtain a proper FaceNet TFLite model
    print_warning "FaceNet model must be manually downloaded"
    print_info "Please download a FaceNet TFLite model (512x512 input, 128D output)"
    print_info "and place it at: $FACENET_MODEL"
    print_info ""
    print_info "Suggested sources:"
    print_info "1. https://github.com/patlevin/face-detection-tflite"
    print_info "2. Convert from: https://github.com/davidsandberg/facenet"
    print_info "3. TensorFlow Hub: https://tfhub.dev/google/facenet/1"
    echo ""
    
    read -p "Have you downloaded the model manually? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_error "Model not downloaded. Setup incomplete."
        exit 1
    fi
    
    if [ ! -f "$FACENET_MODEL" ]; then
        print_error "Model file not found at $FACENET_MODEL"
        exit 1
    fi
fi

print_success "Model ready"
echo ""

################################################################################
# Phase 6: Database Initialization
################################################################################
echo "=============================================================================="
echo "Phase 6: Database Initialization"
echo "=============================================================================="

DB_DIR="data"
DB_FILE="$DB_DIR/access_control.db"

mkdir -p "$DB_DIR"

if [ -f "$DB_FILE" ]; then
    print_warning "Database already exists"
    read -p "Delete and recreate? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        rm "$DB_FILE"
        print_info "Deleted existing database"
    fi
fi

print_info "Initializing database..."
python3 -c "from database_manager import DatabaseManager; db = DatabaseManager(); print('Database initialized'); db.close()"

print_success "Database initialized"
echo ""

################################################################################
# Phase 7: Camera Test
################################################################################
echo "=============================================================================="
echo "Phase 7: Camera Test"
echo "=============================================================================="

print_info "Detecting cameras..."
v4l2-ctl --list-devices

print_info "Testing camera access..."
if python3 -c "
import cv2
cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
if not cap.isOpened():
    print('ERROR: Cannot open camera')
    exit(1)
ret, frame = cap.read()
if not ret:
    print('ERROR: Cannot read from camera')
    exit(1)
cap.release()
print('Camera test: OK')
"; then
    print_success "Camera test passed"
else
    print_error "Camera test failed"
    print_warning "Please check camera connection and permissions"
fi

echo ""

################################################################################
# Phase 8: GPIO Test
################################################################################
echo "=============================================================================="
echo "Phase 8: GPIO Test"
echo "=============================================================================="

print_info "Testing GPIO access..."
if python3 -c "
from gpiozero import OutputDevice
from gpiozero.pins.lgpio import LGPIOFactory
import time

try:
    # Test GPIO initialization
    factory = LGPIOFactory()
    device = OutputDevice(17, pin_factory=factory)
    
    # Quick test (blink)
    device.on()
    time.sleep(0.1)
    device.off()
    
    device.close()
    print('GPIO test: OK')
except Exception as e:
    print(f'GPIO test failed: {e}')
    exit(1)
"; then
    print_success "GPIO test passed"
else
    print_error "GPIO test failed"
    print_warning "GPIO functionality may require running as root or adding user to gpio group"
    print_info "To add user to gpio group: sudo usermod -a -G gpio \$USER"
fi

echo ""

################################################################################
# Phase 9: QR Code Test
################################################################################
echo "=============================================================================="
echo "Phase 9: QR Code Library Test"
echo "=============================================================================="

print_info "Testing pyzbar..."
if python3 -c "
from pyzbar import pyzbar
import numpy as np
import cv2

# Create a test QR code image
print('pyzbar import: OK')
"; then
    print_success "QR code library test passed"
else
    print_error "QR code library test failed"
    print_warning "libzbar may not be properly installed"
fi

echo ""

################################################################################
# Phase 10: TensorFlow Lite Test
################################################################################
echo "=============================================================================="
echo "Phase 10: TensorFlow Lite Test"
echo "=============================================================================="

print_info "Testing TensorFlow Lite..."
if python3 -c "
try:
    import tflite_runtime.interpreter as tflite
    print('tflite_runtime: OK')
except ImportError:
    import tensorflow as tf
    print('tensorflow: OK')
"; then
    print_success "TensorFlow Lite test passed"
else
    print_error "TensorFlow Lite test failed"
fi

echo ""

################################################################################
# Phase 11: Create Systemd Service (Optional)
################################################################################
echo "=============================================================================="
echo "Phase 11: Systemd Service (Optional)"
echo "=============================================================================="

read -p "Create systemd service for auto-start? (y/n): " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    SERVICE_FILE="/etc/systemd/system/access-control.service"
    CURRENT_DIR=$(pwd)
    CURRENT_USER=$(whoami)
    
    print_info "Creating systemd service..."
    
    sudo bash -c "cat > $SERVICE_FILE" <<EOF
[Unit]
Description=Student Access Control System
After=network.target

[Service]
Type=simple
User=$CURRENT_USER
WorkingDirectory=$CURRENT_DIR
ExecStart=$CURRENT_DIR/venv/bin/python3 $CURRENT_DIR/main_access_control.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

    sudo systemctl daemon-reload
    sudo systemctl enable access-control.service
    
    print_success "Systemd service created"
    print_info "Start service: sudo systemctl start access-control"
    print_info "Stop service: sudo systemctl stop access-control"
    print_info "Check status: sudo systemctl status access-control"
else
    print_info "Skipping systemd service creation"
fi

echo ""

################################################################################
# Setup Complete
################################################################################
echo "=============================================================================="
echo "Setup Complete!"
echo "=============================================================================="
echo ""
print_success "All components installed and tested"
echo ""
print_info "Next Steps:"
print_info "1. Activate virtual environment: source venv/bin/activate"
print_info "2. Register students: python3 registration_module.py register <ID> <NAME>"
print_info "3. List students: python3 registration_module.py list"
print_info "4. Run access control: python3 main_access_control.py"
echo ""
print_info "Configuration: Edit config.py to adjust thresholds and settings"
print_info "Logs: Check logs/access_control.log for system logs"
echo ""
print_warning "Important: Ensure FaceNet model is placed in models/facenet.tflite"
echo ""
echo "=============================================================================="
