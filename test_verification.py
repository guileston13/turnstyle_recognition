"""Test face verification without QR codes (Windows compatible)"""
import cv2
import time
from face_recognizer import FaceRecognizer
from database_manager import DatabaseManager

def verify_test_student():
    print("="*70)
    print("TEST VERIFICATION - Face Recognition Test")
    print("="*70)
    print()
    
    # Initialize database
    db = DatabaseManager()
    
    # Show registered students
    students = db.get_all_students()
    
    if not students:
        print("❌ No students registered in database")
        print("\nPlease run test_registration.py first to register a student")
        db.close()
        return
    
    print("Registered students:")
    print("-" * 70)
    for i, (sid, name, created_at) in enumerate(students, 1):
        print(f"{i}. {sid} - {name} (registered: {created_at})")
    print("-" * 70)
    print()
    
    student_id = input("Enter student ID to verify: ").strip()
    
    # Check if student exists
    if not db.student_exists(student_id):
        print(f"❌ Student {student_id} not found in database")
        db.close()
        return
    
    # Get stored embedding
    print(f"\nLoading face data for {student_id}...")
    stored_embedding = db.get_student_embedding(student_id)
    
    if stored_embedding is None:
        print(f"❌ Failed to retrieve embedding for {student_id}")
        db.close()
        return
    
    print(f"✓ Student {student_id} found in database")
    print(f"  Embedding dimension: {len(stored_embedding)}")
    
    print("\n" + "="*70)
    print("VERIFICATION TEST")
    print("="*70)
    print("Instructions:")
    print("- Look at the camera")
    print("- System will continuously verify your face")
    print("- Green = MATCH (Access Granted)")
    print("- Red = NO MATCH (Access Denied)")
    print("- Press 'q' to quit")
    print("="*70 + "\n")
    
    input("Press ENTER to start...")
    
    # Initialize camera and face recognizer
    print("\nInitializing camera...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ Failed to open camera")
        db.close()
        return
    
    print("Loading face recognition...")
    face_rec = FaceRecognizer()
    
    print(f"✓ System ready!")
    print(f"  Match threshold: {face_rec.threshold}")
    print(f"  Scores >= {face_rec.threshold} = MATCH")
    print(f"  Scores < {face_rec.threshold} = NO MATCH\n")
    
    cv2.namedWindow('Verification Test - Press Q to quit', cv2.WINDOW_NORMAL)
    
    # Statistics
    total_attempts = 0
    successful_matches = 0
    verification_times = []
    
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Failed to read frame")
            continue
        
        display = frame.copy()
        
        # Verify face
        start_time = time.time()
        match, confidence = face_rec.verify_face(frame, stored_embedding)
        verify_time = time.time() - start_time
        
        total_attempts += 1
        verification_times.append(verify_time)
        
        if match:
            successful_matches += 1
        
        # Determine colors and status
        if match:
            color = (0, 255, 0)  # Green
            status = "ACCESS GRANTED"
            bg_color = (0, 100, 0)  # Dark green background
        else:
            color = (0, 0, 255)  # Red
            status = "ACCESS DENIED"
            bg_color = (0, 0, 100)  # Dark red background
        
        # Draw status banner
        cv2.rectangle(display, (0, 0), (display.shape[1], 120), bg_color, -1)
        
        # Draw status text
        cv2.putText(display, status, (10, 50),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.5, color, 3)
        
        # Draw confidence score
        conf_text = f"Confidence: {confidence:.4f}"
        cv2.putText(display, conf_text, (10, 90),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        
        # Draw threshold
        threshold_text = f"Threshold: {face_rec.threshold}"
        cv2.putText(display, threshold_text, (10, 115),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        
        # Draw timing info
        timing_text = f"Time: {verify_time*1000:.1f}ms"
        cv2.putText(display, timing_text, (display.shape[1] - 200, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        # Draw face box if detected
        face_box = face_rec.detect_face(frame)
        if face_box is not None:
            x, y, w, h = face_box
            cv2.rectangle(display, (x, y), (x + w, y + h), color, 2)
            cv2.putText(display, f"Face: {w}x{h}", (x, y - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        else:
            cv2.putText(display, "No face detected", (10, display.shape[0] - 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Draw statistics
        if total_attempts > 0:
            success_rate = (successful_matches / total_attempts * 100)
            avg_time = sum(verification_times) / len(verification_times) * 1000
            
            stats_text = f"Attempts: {total_attempts} | Matches: {successful_matches} ({success_rate:.1f}%) | Avg: {avg_time:.1f}ms"
            cv2.putText(display, stats_text, (10, display.shape[0] - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        cv2.imshow('Verification Test - Press Q to quit', display)
        
        # Print to console periodically
        if total_attempts % 30 == 0:
            if match:
                print(f"✓ MATCH - Confidence: {confidence:.4f} ({verify_time*1000:.1f}ms)")
            else:
                print(f"✗ NO MATCH - Confidence: {confidence:.4f} ({verify_time*1000:.1f}ms)")
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
    
    cap.release()
    face_rec.release()
    db.close()
    cv2.destroyAllWindows()
    
    # Print final statistics
    print("\n" + "="*70)
    print("VERIFICATION TEST RESULTS")
    print("="*70)
    print(f"Student ID: {student_id}")
    print(f"Total attempts: {total_attempts}")
    print(f"Successful matches: {successful_matches}")
    
    if total_attempts > 0:
        success_rate = (successful_matches / total_attempts * 100)
        print(f"Match rate: {success_rate:.1f}%")
        
        avg_time = sum(verification_times) / len(verification_times) * 1000
        min_time = min(verification_times) * 1000
        max_time = max(verification_times) * 1000
        
        print(f"\nVerification Speed:")
        print(f"  Average: {avg_time:.1f}ms")
        print(f"  Min: {min_time:.1f}ms")
        print(f"  Max: {max_time:.1f}ms")
    
    print("\n✓ Verification test completed")
    print("="*70 + "\n")

if __name__ == "__main__":
    try:
        verify_test_student()
    except KeyboardInterrupt:
        print("\n\n❌ Verification test interrupted by user")
        cv2.destroyAllWindows()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        cv2.destroyAllWindows()
