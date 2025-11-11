"""
Configuration file for Student Access Control System
All tunable parameters for the system
"""

import os

# Project paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, 'models')
DB_PATH = os.path.join(BASE_DIR, 'access_control.db')
LOG_FILE = os.path.join(BASE_DIR, 'access_control.log')

# Model paths
FACENET_MODEL_PATH = os.path.join(MODEL_DIR, 'face_landmarker.tflite')
HAAR_CASCADE_PATH = os.path.join(MODEL_DIR, 'haarcascade_frontalface_default.xml')

# Camera settings
CAMERA_DEVICE_ID = 0  # /dev/video0 (change to 1, 2, etc. if needed)
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30
CAMERA_CODEC = 'MJPG'  # MJPEG codec for speed
CAMERA_WARMUP_FRAMES = 10  # Discard first N frames for stabilization

# QR Code settings
QR_FRAME_RESIZE_WIDTH = 640  # Resize for QR detection speed
QR_SCAN_TIMEOUT = 0.3  # Maximum time for QR detection (seconds)
QR_RATE_LIMIT_SECONDS = 5  # Cooldown period for same QR code
QR_ID_PATTERN = r'^[A-Za-z0-9-]+$'  # Student ID validation pattern

# Face recognition settings
FACE_DETECTION_METHOD = 'mediapipe'  # 'mediapipe' or 'haar'
FACE_INPUT_SIZE = 160  # Model input size (160x160 for FaceNet)
FACE_EMBEDDING_DIM = 128  # FaceNet produces 128D embeddings
FACE_MATCH_THRESHOLD = 0.85  # Cosine similarity threshold (0.8-0.9 recommended)
FACE_VERIFICATION_TIMEOUT = 1.5  # Maximum time for face verification (seconds)

# GPIO settings
GPIO_RELAY_PIN = 17  # GPIO pin for turnstile relay
GPIO_RELAY_ACTIVE_HIGH = True  # Set to False if relay is ACTIVE LOW
GPIO_UNLOCK_DURATION = 3  # Seconds to keep turnstile unlocked
GPIO_SAFETY_TIMEOUT = 5  # Maximum unlock time (safety feature)
GPIO_MANUAL_OVERRIDE_FILE = os.path.join(BASE_DIR, 'manual_override.flag')

# Database settings
DB_WAL_MODE = True  # Enable Write-Ahead Logging to prevent locking
DB_BACKUP_ENABLED = True
DB_BACKUP_INTERVAL = 3600  # Backup every hour (seconds)

# Registration settings
REGISTRATION_IMAGE_COUNT = 8  # Capture 5-10 images per student
REGISTRATION_MIN_SIMILARITY = 0.7  # Minimum similarity for validation

# Performance monitoring
PERFORMANCE_LOGGING = True  # Log processing time for each step
PERFORMANCE_LOG_INTERVAL = 100  # Log every N access attempts

# System settings
LOG_LEVEL = 'INFO'  # DEBUG, INFO, WARNING, ERROR, CRITICAL
TOTAL_PROCESSING_TARGET = 2.0  # Target: <2 seconds total
MAX_RETRIES_CAMERA = 3  # Camera connection retry attempts
MAX_RETRIES_DATABASE = 3  # Database operation retry attempts

# Security settings
ENABLE_LIVENESS_DETECTION = False  # Set to True to enable (requires additional implementation)
LOG_FAILED_ATTEMPTS = True  # Log all failed access attempts
ALERT_ON_REPEATED_FAILURES = True  # Alert after N failed attempts
ALERT_FAILURE_THRESHOLD = 5  # Number of failures before alert
