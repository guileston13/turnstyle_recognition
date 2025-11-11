"""
QR Code Scanner Module for Student Access Control System
Handles QR code detection with rate limiting and validation
"""

import cv2
import time
import logging
import re
from typing import Optional, Dict
from pyzbar import pyzbar
import config

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class QRScanner:
    """Handles QR code scanning with USB webcam using OpenCV"""
    
    def __init__(self):
        """Initialize camera and QR scanner"""
        self.camera = None
        self.last_qr_scans: Dict[str, float] = {}  # Track QR scan times for rate limiting
        self.pattern = re.compile(config.QR_ID_PATTERN)
        self._initialize_camera()
    
    def _initialize_camera(self):
        """Initialize USB webcam with V4L2 backend"""
        try:
            logger.info(f"Initializing camera on device {config.CAMERA_DEVICE_ID}")
            
            # Open camera with V4L2 backend for USB webcams
            self.camera = cv2.VideoCapture(config.CAMERA_DEVICE_ID, cv2.CAP_V4L2)
            
            if not self.camera.isOpened():
                raise RuntimeError(f"Failed to open camera device {config.CAMERA_DEVICE_ID}")
            
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
            self.camera.set(cv2.CAP_PROP_FPS, config.CAMERA_FPS)
            
            # Set MJPEG codec for speed
            fourcc = cv2.VideoWriter_fourcc(*config.CAMERA_CODEC)
            self.camera.set(cv2.CAP_PROP_FOURCC, fourcc)
            
            # Discard initial frames for camera stabilization
            logger.info(f"Discarding {config.CAMERA_WARMUP_FRAMES} warmup frames")
            for _ in range(config.CAMERA_WARMUP_FRAMES):
                self.camera.read()
            
            logger.info("Camera initialized successfully")
            
        except Exception as e:
            logger.error(f"Camera initialization error: {e}")
            raise
    
    def _validate_qr_format(self, qr_data: str) -> bool:
        """
        Validate QR code format against expected pattern
        
        Args:
            qr_data: Decoded QR code data
        
        Returns:
            True if valid format, False otherwise
        """
        if not qr_data:
            return False
        
        # Check against configured pattern (alphanumeric by default)
        if not self.pattern.match(qr_data):
            logger.warning(f"Invalid QR format: {qr_data}")
            return False
        
        return True
    
    def _check_rate_limit(self, student_id: str) -> bool:
        """
        Check if QR code was scanned recently (rate limiting)
        
        Args:
            student_id: Student ID from QR code
        
        Returns:
            True if allowed (not rate limited), False if rate limited
        """
        current_time = time.time()
        
        if student_id in self.last_qr_scans:
            time_since_last = current_time - self.last_qr_scans[student_id]
            
            if time_since_last < config.QR_RATE_LIMIT_SECONDS:
                logger.warning(f"Rate limit: QR {student_id} scanned {time_since_last:.1f}s ago")
                return False
        
        # Update last scan time
        self.last_qr_scans[student_id] = current_time
        
        # Clean up old entries (older than rate limit window)
        self.last_qr_scans = {
            sid: t for sid, t in self.last_qr_scans.items()
            if current_time - t < config.QR_RATE_LIMIT_SECONDS * 2
        }
        
        return True
    
    def scan_qr_code(self) -> Optional[str]:
        """
        Scan for QR code in camera feed
        
        Returns:
            Student ID if valid QR detected, None otherwise
        """
        if not self.camera or not self.camera.isOpened():
            logger.error("Camera not available")
            return None
        
        start_time = time.time()
        
        try:
            # Read frame from camera
            ret, frame = self.camera.read()
            
            if not ret or frame is None:
                logger.warning("Failed to read frame from camera")
                return None
            
            # Resize frame for faster QR detection if needed
            if frame.shape[1] > config.QR_FRAME_RESIZE_WIDTH:
                scale = config.QR_FRAME_RESIZE_WIDTH / frame.shape[1]
                width = int(frame.shape[1] * scale)
                height = int(frame.shape[0] * scale)
                frame = cv2.resize(frame, (width, height))
            
            # Convert to grayscale for faster detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect QR codes using pyzbar
            qr_codes = pyzbar.decode(gray)
            
            if qr_codes:
                # Process first QR code found
                qr = qr_codes[0]
                qr_data = qr.data.decode('utf-8')
                
                # Validate format
                if not self._validate_qr_format(qr_data):
                    return None
                
                # Check rate limiting
                if not self._check_rate_limit(qr_data):
                    return None
                
                # Log detection time
                detection_time = time.time() - start_time
                logger.info(f"QR detected: {qr_data} (time: {detection_time:.3f}s)")
                
                if detection_time > config.QR_SCAN_TIMEOUT:
                    logger.warning(f"QR detection slow: {detection_time:.3f}s")
                
                return qr_data
            
            return None
            
        except Exception as e:
            logger.error(f"QR scan error: {e}")
            return None
    
    def get_frame(self):
        """
        Get current camera frame
        
        Returns:
            Frame as numpy array or None if error
        """
        if not self.camera or not self.camera.isOpened():
            logger.error("Camera not available")
            return None
        
        try:
            ret, frame = self.camera.read()
            if ret:
                return frame
            else:
                logger.warning("Failed to read frame")
                return None
        except Exception as e:
            logger.error(f"Error getting frame: {e}")
            return None
    
    def is_camera_open(self) -> bool:
        """Check if camera is open and functional"""
        return self.camera is not None and self.camera.isOpened()
    
    def retry_camera_connection(self) -> bool:
        """
        Attempt to reconnect camera
        
        Returns:
            True if successful, False otherwise
        """
        logger.info("Attempting camera reconnection")
        
        # Close existing connection
        if self.camera:
            self.camera.release()
            self.camera = None
        
        # Wait a moment
        time.sleep(1)
        
        # Retry initialization
        try:
            self._initialize_camera()
            return True
        except Exception as e:
            logger.error(f"Camera reconnection failed: {e}")
            return False
    
    def release(self):
        """Release camera resources"""
        if self.camera:
            self.camera.release()
            logger.info("Camera released")
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.release()


# Example usage and testing
if __name__ == "__main__":
    import sys
    
    print("QR Scanner Test - Press 'q' to quit")
    
    try:
        with QRScanner() as scanner:
            while True:
                # Scan for QR code
                student_id = scanner.scan_qr_code()
                
                if student_id:
                    print(f"✓ QR Code detected: {student_id}")
                
                # Get frame for display
                frame = scanner.get_frame()
                if frame is not None:
                    # Display frame
                    cv2.imshow('QR Scanner', frame)
                
                # Exit on 'q' key
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                
                # Small delay
                time.sleep(0.05)
    
    except KeyboardInterrupt:
        print("\nTest interrupted")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        cv2.destroyAllWindows()
        print("QR Scanner test completed")
