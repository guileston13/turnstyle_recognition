"""
Student Registration Module
Captures face images, generates embeddings, and stores in database
"""

import os
import time
import json
import logging
import argparse
from typing import List, Optional
import cv2
import numpy as np
import config
from face_recognizer import FaceRecognizer
from database_manager import DatabaseManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class StudentRegistration:
    """Handles student registration with face capture and embedding generation"""
    
    def __init__(self):
        """Initialize registration module"""
        logger.info("Initializing Student Registration Module")
        
        # Initialize face recognizer
        logger.info("Loading face recognition models...")
        self.face_recognizer = FaceRecognizer()
        
        # Initialize database
        logger.info("Connecting to database...")
        self.database = DatabaseManager()
        
        # Camera for registration
        self.camera = None
        self._init_camera()
        
        logger.info("Registration module ready")
    
    def _init_camera(self):
        """Initialize camera for registration"""
        try:
            logger.info(f"Opening camera device {config.CAMERA_DEVICE_ID}...")
            self.camera = cv2.VideoCapture(config.CAMERA_DEVICE_ID, cv2.CAP_V4L2)
            
            if not self.camera.isOpened():
                raise RuntimeError("Failed to open camera")
            
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)
            self.camera.set(cv2.CAP_PROP_FPS, config.CAMERA_FPS)
            self.camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
            
            # Warm up camera
            for _ in range(5):
                self.camera.read()
            
            logger.info("Camera initialized successfully")
        
        except Exception as e:
            logger.error(f"Failed to initialize camera: {e}")
            raise
    
    def capture_face_images(self, student_id: str, num_images: int = 10) -> List[np.ndarray]:
        """
        Capture multiple face images for a student
        
        Args:
            student_id: Student ID
            num_images: Number of images to capture (default: 10)
        
        Returns:
            List of face image arrays
        """
        logger.info(f"Starting face capture for student {student_id}")
        logger.info(f"Capturing {num_images} images...")
        
        face_images = []
        capture_count = 0
        failed_attempts = 0
        max_failed_attempts = 30
        
        print("\n" + "=" * 70)
        print(f"Face Capture Session for Student: {student_id}")
        print("=" * 70)
        print(f"Please look at the camera")
        print(f"Target: {num_images} face images")
        print(f"Press 'q' to cancel")
        print("=" * 70 + "\n")
        
        cv2.namedWindow('Registration - Face Capture', cv2.WINDOW_NORMAL)
        
        while capture_count < num_images:
            ret, frame = self.camera.read()
            
            if not ret:
                logger.error("Failed to read frame from camera")
                failed_attempts += 1
                if failed_attempts >= max_failed_attempts:
                    logger.error("Too many failed camera reads, aborting")
                    break
                continue
            
            # Detect face in frame
            face_box = self.face_recognizer.detect_face(frame)
            
            # Draw visualization
            display_frame = frame.copy()
            
            if face_box is not None:
                x, y, w, h = face_box
                cv2.rectangle(display_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                
                # Show capture progress
                progress_text = f"Captured: {capture_count}/{num_images}"
                cv2.putText(display_frame, progress_text, (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Capture face image
                face_images.append(frame.copy())
                capture_count += 1
                
                logger.info(f"✓ Face captured ({capture_count}/{num_images})")
                print(f"✓ Captured face {capture_count}/{num_images}")
                
                # Small delay between captures
                time.sleep(0.3)
            else:
                # No face detected
                cv2.putText(display_frame, "No face detected", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                cv2.putText(display_frame, f"Captured: {capture_count}/{num_images}", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Display frame
            cv2.imshow('Registration - Face Capture', display_frame)
            
            # Check for quit
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                logger.warning("Face capture cancelled by user")
                cv2.destroyAllWindows()
                return []
        
        cv2.destroyAllWindows()
        
        if capture_count == num_images:
            logger.info(f"Successfully captured {num_images} face images")
            print(f"\n✓ Successfully captured {num_images} face images\n")
        else:
            logger.warning(f"Only captured {capture_count}/{num_images} images")
        
        return face_images
    
    def generate_average_embedding(self, face_images: List[np.ndarray]) -> Optional[np.ndarray]:
        """
        Generate average face embedding from multiple images
        
        Args:
            face_images: List of face image arrays
        
        Returns:
            Average embedding as numpy array, or None if failed
        """
        if not face_images:
            logger.error("No face images provided")
            return None
        
        logger.info(f"Generating embeddings from {len(face_images)} images...")
        
        embeddings = []
        
        for i, face_image in enumerate(face_images):
            try:
                embedding = self.face_recognizer.extract_face_embedding(face_image)
                if embedding is not None:
                    embeddings.append(embedding)
                    logger.debug(f"Generated embedding {i + 1}/{len(face_images)}")
                else:
                    logger.warning(f"Failed to generate embedding {i + 1}/{len(face_images)}")
            except Exception as e:
                logger.error(f"Error generating embedding {i + 1}: {e}")
        
        if not embeddings:
            logger.error("Failed to generate any embeddings")
            return None
        
        logger.info(f"Successfully generated {len(embeddings)}/{len(face_images)} embeddings")
        
        # Calculate average embedding
        embeddings_array = np.array(embeddings)
        average_embedding = np.mean(embeddings_array, axis=0)
        
        # Normalize
        average_embedding = average_embedding / np.linalg.norm(average_embedding)
        
        logger.info("Average embedding calculated and normalized")
        
        return average_embedding
    
    def register_student(self, student_id: str, student_name: str, 
                        num_images: int = 10, verify: bool = True) -> bool:
        """
        Register a new student
        
        Args:
            student_id: Unique student ID
            student_name: Student's full name
            num_images: Number of face images to capture
            verify: Whether to verify the embedding with a test capture
        
        Returns:
            True if registration successful, False otherwise
        """
        print("\n" + "=" * 70)
        print("STUDENT REGISTRATION")
        print("=" * 70)
        print(f"Student ID: {student_id}")
        print(f"Student Name: {student_name}")
        print(f"Images to capture: {num_images}")
        print("=" * 70 + "\n")
        
        # Check if student already exists
        if self.database.student_exists(student_id):
            logger.error(f"Student {student_id} already exists in database")
            print(f"✗ ERROR: Student {student_id} already exists")
            
            response = input("Do you want to re-register (overwrite)? (yes/no): ")
            if response.lower() != 'yes':
                logger.info("Registration cancelled by user")
                return False
            
            logger.info(f"Deleting existing student {student_id}")
            self.database.delete_student(student_id)
        
        # Capture face images
        print("Phase 1: Face Image Capture")
        print("-" * 70)
        face_images = self.capture_face_images(student_id, num_images)
        
        if not face_images:
            logger.error("Failed to capture face images")
            print("\n✗ Registration failed: No face images captured")
            return False
        
        # Generate average embedding
        print("\nPhase 2: Generating Face Embedding")
        print("-" * 70)
        average_embedding = self.generate_average_embedding(face_images)
        
        if average_embedding is None:
            logger.error("Failed to generate face embedding")
            print("\n✗ Registration failed: Could not generate face embedding")
            return False
        
        print(f"✓ Face embedding generated (dimension: {len(average_embedding)})")
        
        # Optional verification
        if verify:
            print("\nPhase 3: Verification (Optional)")
            print("-" * 70)
            print("Please look at the camera for verification...")
            
            time.sleep(1)
            
            ret, test_frame = self.camera.read()
            if ret:
                match, confidence = self.face_recognizer.verify_face(test_frame, average_embedding)
                
                if match:
                    print(f"✓ Verification passed (confidence: {confidence:.3f})")
                    logger.info(f"Verification successful: confidence={confidence:.3f}")
                else:
                    print(f"⚠ Verification failed (confidence: {confidence:.3f})")
                    logger.warning(f"Verification failed: confidence={confidence:.3f}")
                    
                    response = input("Continue with registration anyway? (yes/no): ")
                    if response.lower() != 'yes':
                        logger.info("Registration cancelled due to verification failure")
                        return False
            else:
                logger.warning("Could not capture frame for verification")
        
        # Store in database
        print("\nPhase 4: Storing in Database")
        print("-" * 70)
        
        success = self.database.add_student(student_id, student_name, average_embedding)
        
        if success:
            logger.info(f"Student {student_id} registered successfully")
            print(f"✓ Student {student_id} registered successfully")
            print("=" * 70 + "\n")
            return True
        else:
            logger.error(f"Failed to store student {student_id} in database")
            print(f"✗ Failed to store student in database")
            print("=" * 70 + "\n")
            return False
    
    def list_students(self):
        """List all registered students"""
        students = self.database.get_all_students()
        
        print("\n" + "=" * 70)
        print("REGISTERED STUDENTS")
        print("=" * 70)
        
        if not students:
            print("No students registered")
        else:
            print(f"Total: {len(students)} students\n")
            for i, student in enumerate(students, 1):
                student_id, name, created_at = student
                print(f"{i}. ID: {student_id} | Name: {name} | Registered: {created_at}")
        
        print("=" * 70 + "\n")
    
    def delete_student(self, student_id: str) -> bool:
        """
        Delete a student from the database
        
        Args:
            student_id: Student ID to delete
        
        Returns:
            True if deletion successful, False otherwise
        """
        if not self.database.student_exists(student_id):
            logger.error(f"Student {student_id} does not exist")
            print(f"✗ Student {student_id} not found")
            return False
        
        print(f"\nDeleting student {student_id}...")
        success = self.database.delete_student(student_id)
        
        if success:
            logger.info(f"Student {student_id} deleted successfully")
            print(f"✓ Student {student_id} deleted\n")
            return True
        else:
            logger.error(f"Failed to delete student {student_id}")
            print(f"✗ Failed to delete student {student_id}\n")
            return False
    
    def release(self):
        """Release all resources"""
        logger.info("Releasing resources...")
        
        if self.camera:
            self.camera.release()
        
        if self.face_recognizer:
            self.face_recognizer.release()
        
        if self.database:
            self.database.close()
        
        cv2.destroyAllWindows()
        
        logger.info("Resources released")


def main():
    """CLI interface for student registration"""
    parser = argparse.ArgumentParser(description='Student Registration Module')
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Register command
    register_parser = subparsers.add_parser('register', help='Register a new student')
    register_parser.add_argument('student_id', type=str, help='Student ID')
    register_parser.add_argument('student_name', type=str, help='Student name')
    register_parser.add_argument('--images', type=int, default=10, help='Number of images to capture (default: 10)')
    register_parser.add_argument('--no-verify', action='store_true', help='Skip verification step')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List all registered students')
    
    # Delete command
    delete_parser = subparsers.add_parser('delete', help='Delete a student')
    delete_parser.add_argument('student_id', type=str, help='Student ID to delete')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Initialize registration module
    try:
        registration = StudentRegistration()
    except Exception as e:
        print(f"\n✗ Failed to initialize registration module: {e}\n")
        return
    
    try:
        if args.command == 'register':
            registration.register_student(
                args.student_id,
                args.student_name,
                num_images=args.images,
                verify=not args.no_verify
            )
        
        elif args.command == 'list':
            registration.list_students()
        
        elif args.command == 'delete':
            registration.delete_student(args.student_id)
    
    finally:
        registration.release()


if __name__ == "__main__":
    main()
