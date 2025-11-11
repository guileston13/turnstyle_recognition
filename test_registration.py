"""Test face registration without QR codes (Windows compatible)"""
import cv2
import numpy as np
import time
from face_recognizer import FaceRecognizer
from database_manager import DatabaseManager

def register_test_student():
    print("="*70)
    print("TEST REGISTRATION - Face Only (No QR Required)")
    print("="*70)
    print()
    
    student_id = input("Enter student ID (e.g., ST001): ").strip()
    if not student_id:
        print("❌ Student ID cannot be empty")
        return
    
    student_name = input("Enter student name: ").strip()
    if not student_name:
        print("❌ Student name cannot be empty")
        return
    
    num_images = input("Number of images to capture (default 10): ").strip()
    target_count = int(num_images) if num_images else 10
    
    print(f"\nRegistering: {student_id} - {student_name}")
    print(f"Will capture {target_count} face images")
    print("\n" + "="*70)
    print("INSTRUCTIONS:")
    print("- Look at the camera")
    print("- Move your head slightly between captures (left/right)")
    print("- Ensure good lighting")
    print("- Press 'q' to cancel at any time")
    print("="*70 + "\n")
    
    input("Press ENTER to start...")
    
    # Initialize
    print("\nInitializing camera...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Failed to open camera")
        return
    
    print("Loading face recognition...")
    face_rec = FaceRecognizer()
    
    print("Connecting to database...")
    db = DatabaseManager()
    
    # Check if student already exists
    if db.student_exists(student_id):
        print(f"\n⚠ WARNING: Student {student_id} already exists in database")
        overwrite = input("Overwrite existing registration? (yes/no): ").strip().lower()
        if overwrite != 'yes':
            print("❌ Registration cancelled")
            cap.release()
            face_rec.release()
            db.close()
            return
        print("Deleting existing registration...")
        db.delete_student(student_id)
    
    face_images = []
    capture_count = 0
    
    print("\n✓ Ready to capture faces!")
    print("="*70 + "\n")
    
    cv2.namedWindow('Registration - Look at camera', cv2.WINDOW_NORMAL)
    
    last_capture_time = 0
    capture_delay = 0.5  # seconds between captures
    
    while capture_count < target_count:
        ret, frame = cap.read()
        if not ret:
            print("❌ Failed to read frame")
            continue
        
        face_box = face_rec.detect_face(frame)
        display = frame.copy()
        
        current_time = time.time()
        
        if face_box is not None:
            x, y, w, h = face_box
            
            # Check if enough time has passed since last capture
            if current_time - last_capture_time >= capture_delay:
                # Capture this face
                cv2.rectangle(display, (x, y), (x + w, y + h), (0, 255, 0), 3)
                
                face_images.append(frame.copy())
                capture_count += 1
                last_capture_time = current_time
                
                print(f"✓ Captured image {capture_count}/{target_count}")
                
                # Flash effect
                cv2.putText(display, "CAPTURED!", (x, y - 40),
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
            else:
                # Waiting for next capture
                cv2.rectangle(display, (x, y), (x + w, y + h), (255, 255, 0), 2)
                wait_time = capture_delay - (current_time - last_capture_time)
                cv2.putText(display, f"Wait {wait_time:.1f}s", (x, y - 40),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            cv2.putText(display, f"Progress: {capture_count}/{target_count}",
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
        else:
            # No face detected
            cv2.putText(display, "NO FACE DETECTED", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            cv2.putText(display, "Please look at the camera", (10, 70),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            cv2.putText(display, f"Progress: {capture_count}/{target_count}",
                       (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        cv2.imshow('Registration - Look at camera', display)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print("\n❌ Registration cancelled by user")
            cap.release()
            face_rec.release()
            db.close()
            cv2.destroyAllWindows()
            return
    
    cv2.destroyAllWindows()
    
    print("\n" + "="*70)
    print("Processing face images...")
    print("="*70)
    
    # Generate embeddings
    print(f"\nExtracting embeddings from {len(face_images)} images...")
    embeddings = []
    
    for i, img in enumerate(face_images, 1):
        print(f"  Processing image {i}/{len(face_images)}...", end=' ')
        emb = face_rec.extract_face_embedding(img)
        if emb is not None:
            embeddings.append(emb)
            print("✓")
        else:
            print("✗ (failed)")
    
    if len(embeddings) == 0:
        print("\n❌ Failed to generate any embeddings")
        print("Please try again with better lighting or camera position")
        cap.release()
        face_rec.release()
        db.close()
        return
    
    print(f"\n✓ Successfully generated {len(embeddings)}/{len(face_images)} embeddings")
    
    # Calculate average embedding
    print("Calculating average embedding...")
    avg_embedding = np.mean(embeddings, axis=0)
    avg_embedding = avg_embedding / np.linalg.norm(avg_embedding)
    print("✓ Average embedding calculated and normalized")
    
    # Store in database
    print(f"\nStoring student {student_id} in database...")
    success = db.add_student(student_id, student_name, avg_embedding)
    
    print("\n" + "="*70)
    if success:
        print("✓✓✓ REGISTRATION SUCCESSFUL! ✓✓✓")
        print("="*70)
        print(f"Student ID: {student_id}")
        print(f"Name: {student_name}")
        print(f"Embeddings: {len(embeddings)} images")
        print(f"Embedding dimension: {len(avg_embedding)}")
        print("\nYou can now test verification with test_verification.py")
    else:
        print("❌❌❌ REGISTRATION FAILED ❌❌❌")
        print("="*70)
        print("Failed to store student in database")
    print("="*70 + "\n")
    
    cap.release()
    face_rec.release()
    db.close()

if __name__ == "__main__":
    try:
        register_test_student()
    except KeyboardInterrupt:
        print("\n\n❌ Registration interrupted by user")
        cv2.destroyAllWindows()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        cv2.destroyAllWindows()
