"""Test camera and face detection on Windows"""
import cv2
import sys

def test_camera():
    print("="*70)
    print("CAMERA AND FACE DETECTION TEST")
    print("="*70)
    print("\nPress 'q' to quit\n")
    
    # Try to open camera
    print("Opening camera...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("❌ ERROR: Cannot open camera")
        print("\nTroubleshooting:")
        print("1. Check if webcam is connected")
        print("2. Close other apps using camera (Skype, Teams, Zoom, etc.)")
        print("3. Try camera index 1 instead of 0")
        print("   Edit this file and change: cv2.VideoCapture(1)")
        return False
    
    print("✓ Camera opened successfully")
    
    # Import face recognizer
    try:
        from face_recognizer import FaceRecognizer
        print("Loading face detection model...")
        face_rec = FaceRecognizer()
        print("✓ Face recognizer loaded")
        print(f"  Using MediaPipe: {face_rec.use_mediapipe}")
        print(f"  Match threshold: {face_rec.threshold}")
    except Exception as e:
        print(f"❌ Failed to load face recognizer: {e}")
        print("\nMake sure you've installed:")
        print("  pip install mediapipe opencv-python numpy")
        cap.release()
        return False
    
    print("\n" + "="*70)
    print("Camera feed starting... Look at the camera!")
    print("="*70 + "\n")
    
    frame_count = 0
    face_detected_count = 0
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("❌ Failed to read frame")
            break
        
        frame_count += 1
        
        # Detect face
        face_box = face_rec.detect_face(frame)
        
        # Draw face box
        if face_box is not None:
            face_detected_count += 1
            x, y, w, h = face_box
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, "Face Detected", (x, y - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Show face dimensions
            cv2.putText(frame, f"Size: {w}x{h}", (x, y + h + 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        else:
            cv2.putText(frame, "No Face Detected", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Show stats
        detection_rate = (face_detected_count / frame_count * 100) if frame_count > 0 else 0
        cv2.putText(frame, f"Detection Rate: {detection_rate:.1f}%", (10, frame.shape[0] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        cv2.imshow('Camera Test - Press Q to quit', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    face_rec.release()
    cv2.destroyAllWindows()
    
    print("\n" + "="*70)
    print("CAMERA TEST RESULTS")
    print("="*70)
    print(f"Total frames: {frame_count}")
    print(f"Faces detected: {face_detected_count}")
    print(f"Detection rate: {detection_rate:.1f}%")
    print("\n✓ Camera test completed successfully")
    print("="*70 + "\n")
    
    return True

if __name__ == "__main__":
    try:
        test_camera()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        cv2.destroyAllWindows()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
