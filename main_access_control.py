"""
Main Access Control Loop for Student Access Control System
Sequential workflow: QR scan → DB check → Face recognition → Turnstile control
"""

import time
import signal
import sys
import logging
from typing import Optional
import cv2
import config
from qr_scanner import QRScanner
from face_recognizer import FaceRecognizer
from turnstile_control import TurnstileController
from database_manager import DatabaseManager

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


class AccessControlSystem:
    """Main access control system coordinator"""
    
    def __init__(self):
        """Initialize all subsystems"""
        logger.info("=" * 70)
        logger.info("Student Access Control System Starting")
        logger.info("=" * 70)
        
        self.qr_scanner = None
        self.face_recognizer = None
        self.turnstile = None
        self.database = None
        self.running = False
        self.access_count = 0
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self._initialize_subsystems()
    
    def _initialize_subsystems(self):
        """Initialize all subsystems"""
        try:
            logger.info("Initializing subsystems...")
            
            # Initialize database
            logger.info("Loading database...")
            self.database = DatabaseManager()
            student_count = self.database.get_student_count()
            logger.info(f"Database loaded: {student_count} students enrolled")
            
            # Initialize QR scanner
            logger.info("Initializing camera and QR scanner...")
            self.qr_scanner = QRScanner()
            logger.info("QR scanner ready")
            
            # Initialize face recognizer
            logger.info("Loading face recognition models...")
            self.face_recognizer = FaceRecognizer()
            logger.info("Face recognizer ready")
            
            # Initialize turnstile controller
            logger.info("Initializing turnstile controller...")
            self.turnstile = TurnstileController()
            logger.info("Turnstile controller ready")
            
            logger.info("=" * 70)
            logger.info("All subsystems initialized successfully")
            logger.info("System ready for access control")
            logger.info("=" * 70)
            
        except Exception as e:
            logger.critical(f"Failed to initialize subsystems: {e}")
            self._cleanup()
            raise
    
    def _signal_handler(self, sig, frame):
        """Handle shutdown signals"""
        logger.info(f"\nReceived signal {sig}, shutting down gracefully...")
        self.running = False
    
    def process_access_attempt(self, student_id: str) -> bool:
        """
        Process a single access attempt
        
        Args:
            student_id: Student ID from QR code
        
        Returns:
            True if access granted, False if denied
        """
        start_time = time.time()
        
        try:
            # Step 1: Check if student exists in database
            logger.info(f"[Step 1/3] Checking student ID: {student_id}")
            db_start = time.time()
            
            if not self.database.student_exists(student_id):
                logger.warning(f"Student {student_id} not found in database")
                self.database.log_access_attempt(
                    student_id, 
                    "FAILURE", 
                    details="Student not enrolled"
                )
                return False
            
            db_time = time.time() - db_start
            logger.info(f"Database check: {db_time:.3f}s")
            
            # Step 2: Get stored face embedding
            stored_embedding = self.database.get_student_embedding(student_id)
            if stored_embedding is None:
                logger.error(f"Failed to retrieve embedding for {student_id}")
                self.database.log_access_attempt(
                    student_id,
                    "FAILURE",
                    details="Failed to retrieve face data"
                )
                return False
            
            # Step 3: Capture frame and verify face
            logger.info(f"[Step 2/3] Verifying face for student: {student_id}")
            face_start = time.time()
            
            frame = self.qr_scanner.get_frame()
            if frame is None:
                logger.error("Failed to capture frame")
                self.database.log_access_attempt(
                    student_id,
                    "FAILURE",
                    details="Camera error"
                )
                return False
            
            # Verify face
            match, confidence = self.face_recognizer.verify_face(frame, stored_embedding)
            face_time = time.time() - face_start
            logger.info(f"Face verification: match={match}, confidence={confidence:.3f}, time={face_time:.3f}s")
            
            # Step 4: Grant or deny access based on face match
            if match:
                logger.info(f"[Step 3/3] Access GRANTED for {student_id} (confidence: {confidence:.3f})")
                
                # Unlock turnstile
                if self.turnstile.unlock_with_auto_lock():
                    logger.info(f"✓ Turnstile unlocked for {student_id}")
                else:
                    logger.error("Failed to unlock turnstile")
                
                # Log successful access
                self.database.log_access_attempt(
                    student_id,
                    "SUCCESS",
                    confidence_score=confidence,
                    details=f"Face verified (threshold: {config.FACE_MATCH_THRESHOLD})"
                )
                
                total_time = time.time() - start_time
                logger.info(f"Total processing time: {total_time:.3f}s")
                
                if config.PERFORMANCE_LOGGING:
                    logger.info(f"Performance breakdown: QR+DB={db_time:.3f}s, Face={face_time:.3f}s, Total={total_time:.3f}s")
                
                return True
            else:
                logger.warning(f"[Step 3/3] Access DENIED for {student_id} (confidence: {confidence:.3f} < threshold: {config.FACE_MATCH_THRESHOLD})")
                
                # Log failed access
                self.database.log_access_attempt(
                    student_id,
                    "FAILURE",
                    confidence_score=confidence,
                    details=f"Face mismatch (threshold: {config.FACE_MATCH_THRESHOLD})"
                )
                
                return False
        
        except Exception as e:
            logger.error(f"Error processing access attempt for {student_id}: {e}")
            self.database.log_access_attempt(
                student_id,
                "FAILURE",
                details=f"System error: {str(e)}"
            )
            return False
    
    def run(self):
        """Main access control loop"""
        self.running = True
        logger.info("Starting main access control loop...")
        logger.info("Waiting for QR codes...")
        
        try:
            while self.running:
                # Check camera health
                if not self.qr_scanner.is_camera_open():
                    logger.error("Camera not open, attempting reconnection...")
                    if not self.qr_scanner.retry_camera_connection():
                        logger.critical("Failed to reconnect camera, waiting 5s...")
                        time.sleep(5)
                        continue
                
                # Check safety timeout on turnstile
                self.turnstile.check_safety_timeout()
                
                # Scan for QR code
                student_id = self.qr_scanner.scan_qr_code()
                
                if student_id:
                    logger.info(f"\n{'='*70}")
                    logger.info(f"QR Code Detected: {student_id}")
                    logger.info(f"{'='*70}")
                    
                    # Process access attempt
                    granted = self.process_access_attempt(student_id)
                    
                    self.access_count += 1
                    
                    # Display result
                    if granted:
                        print(f"\n✓ ACCESS GRANTED: {student_id}")
                    else:
                        print(f"\n✗ ACCESS DENIED: {student_id}")
                    
                    logger.info(f"{'='*70}\n")
                    
                    # Performance logging
                    if config.PERFORMANCE_LOGGING and self.access_count % config.PERFORMANCE_LOG_INTERVAL == 0:
                        logger.info(f"Performance milestone: {self.access_count} access attempts processed")
                
                # Small delay to prevent CPU overload
                time.sleep(0.01)
        
        except KeyboardInterrupt:
            logger.info("\nAccess control interrupted by user")
        except Exception as e:
            logger.critical(f"Fatal error in main loop: {e}")
        finally:
            self._cleanup()
    
    def _cleanup(self):
        """Clean up all resources"""
        logger.info("\nCleaning up resources...")
        
        try:
            if self.turnstile:
                self.turnstile.release()
            
            if self.face_recognizer:
                self.face_recognizer.release()
            
            if self.qr_scanner:
                self.qr_scanner.release()
            
            if self.database:
                self.database.close()
            
            cv2.destroyAllWindows()
            
            logger.info(f"System shutdown complete. Total accesses processed: {self.access_count}")
            logger.info("=" * 70)
        
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def get_status(self) -> dict:
        """Get system status"""
        return {
            'running': self.running,
            'access_count': self.access_count,
            'camera_open': self.qr_scanner.is_camera_open() if self.qr_scanner else False,
            'turnstile': self.turnstile.get_status() if self.turnstile else None,
            'student_count': self.database.get_student_count() if self.database else 0
        }


def main():
    """Main entry point"""
    print("=" * 70)
    print("Student Access Control System")
    print("=" * 70)
    print(f"Configuration:")
    print(f"  Camera Device: {config.CAMERA_DEVICE_ID}")
    print(f"  GPIO Relay Pin: {config.GPIO_RELAY_PIN}")
    print(f"  Face Match Threshold: {config.FACE_MATCH_THRESHOLD}")
    print(f"  Database: {config.DB_PATH}")
    print("=" * 70)
    print("\nPress Ctrl+C to stop\n")
    
    try:
        # Initialize and run system
        system = AccessControlSystem()
        system.run()
    
    except Exception as e:
        logger.critical(f"Failed to start system: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
