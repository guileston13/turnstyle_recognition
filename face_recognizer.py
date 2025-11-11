"""
Face Recognition Module for Student Access Control System
Handles face detection and recognition using TensorFlow Lite with FaceNet
"""

import cv2
import numpy as np
import logging
import time
from typing import Optional, Tuple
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


class FaceRecognizer:
    """Handles face detection and recognition with MediaPipe/Haar + TensorFlow Lite"""
    
    def __init__(self):
        """Initialize face detection and recognition models"""
        self.face_detector = None
        self.face_recognition_model = None
        self.detection_method = config.FACE_DETECTION_METHOD
        self._load_models()
    
    def _load_models(self):
        """Load face detection and recognition models"""
        # Load face detection model
        if self.detection_method == 'mediapipe':
            self._load_mediapipe_detector()
        else:
            self._load_haar_detector()
        
        # Load TensorFlow Lite face recognition model
        self._load_facenet_model()
    
    def _load_mediapipe_detector(self):
        """Load MediaPipe face detection model"""
        try:
            import mediapipe as mp
            
            self.mp_face_detection = mp.solutions.face_detection
            self.face_detector = self.mp_face_detection.FaceDetection(
                model_selection=0,  # 0 for short-range (< 2 meters)
                min_detection_confidence=0.5
            )
            logger.info("MediaPipe face detector loaded")
        except Exception as e:
            logger.warning(f"MediaPipe not available: {e}, falling back to Haar Cascade")
            self.detection_method = 'haar'
            self._load_haar_detector()
    
    def _load_haar_detector(self):
        """Load Haar Cascade face detection model"""
        try:
            self.face_detector = cv2.CascadeClassifier(config.HAAR_CASCADE_PATH)
            
            if self.face_detector.empty():
                raise RuntimeError("Failed to load Haar Cascade classifier")
            
            logger.info("Haar Cascade face detector loaded")
        except Exception as e:
            logger.error(f"Failed to load Haar Cascade: {e}")
            raise
    
    def _load_facenet_model(self):
        """Load TensorFlow Lite FaceNet model for face recognition"""
        try:
            import tflite_runtime.interpreter as tflite
            
            self.face_recognition_model = tflite.Interpreter(
                model_path=config.FACENET_MODEL_PATH
            )
            self.face_recognition_model.allocate_tensors()
            
            # Get input and output details
            self.input_details = self.face_recognition_model.get_input_details()
            self.output_details = self.face_recognition_model.get_output_details()
            
            logger.info(f"FaceNet TFLite model loaded from {config.FACENET_MODEL_PATH}")
            logger.info(f"Input shape: {self.input_details[0]['shape']}")
            logger.info(f"Output shape: {self.output_details[0]['shape']}")
            
        except Exception as e:
            logger.error(f"Failed to load TensorFlow Lite model: {e}")
            raise
    
    def detect_face(self, frame: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        """
        Detect face in frame
        
        Args:
            frame: Input frame (BGR format)
        
        Returns:
            Tuple of (x, y, w, h) for face bounding box, or None if no face detected
        """
        if frame is None:
            return None
        
        start_time = time.time()
        
        try:
            if self.detection_method == 'mediapipe':
                result = self._detect_face_mediapipe(frame)
            else:
                result = self._detect_face_haar(frame)
            
            detection_time = time.time() - start_time
            if result:
                logger.debug(f"Face detected in {detection_time:.3f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"Face detection error: {e}")
            return None
    
    def _detect_face_mediapipe(self, frame: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        """Detect face using MediaPipe"""
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Detect faces
        results = self.face_detector.process(rgb_frame)
        
        if results.detections:
            # Get first detected face
            detection = results.detections[0]
            bbox = detection.location_data.relative_bounding_box
            
            # Convert relative coordinates to absolute
            h, w = frame.shape[:2]
            x = int(bbox.xmin * w)
            y = int(bbox.ymin * h)
            width = int(bbox.width * w)
            height = int(bbox.height * h)
            
            # Ensure coordinates are within frame bounds
            x = max(0, x)
            y = max(0, y)
            width = min(width, w - x)
            height = min(height, h - y)
            
            return (x, y, width, height)
        
        return None
    
    def _detect_face_haar(self, frame: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        """Detect face using Haar Cascade"""
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = self.face_detector.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        
        if len(faces) > 0:
            # Return first detected face
            x, y, w, h = faces[0]
            return (x, y, w, h)
        
        return None
    
    def extract_face_embedding(self, frame: np.ndarray, bbox: Tuple[int, int, int, int]) -> Optional[np.ndarray]:
        """
        Extract face embedding from detected face
        
        Args:
            frame: Input frame
            bbox: Face bounding box (x, y, w, h)
        
        Returns:
            128D face embedding or None if error
        """
        if frame is None or bbox is None:
            return None
        
        start_time = time.time()
        
        try:
            x, y, w, h = bbox
            
            # Crop face region
            face = frame[y:y+h, x:x+w]
            
            if face.size == 0:
                logger.warning("Empty face crop")
                return None
            
            # Preprocess face for FaceNet model
            face_input = self._preprocess_face(face)
            
            # Run inference
            self.face_recognition_model.set_tensor(
                self.input_details[0]['index'],
                face_input
            )
            self.face_recognition_model.invoke()
            
            # Get embedding output
            embedding = self.face_recognition_model.get_tensor(
                self.output_details[0]['index']
            )
            
            # Flatten to 1D array
            embedding = embedding.flatten().astype(np.float32)
            
            # Normalize embedding (L2 normalization)
            embedding = embedding / np.linalg.norm(embedding)
            
            inference_time = time.time() - start_time
            logger.debug(f"Embedding extracted in {inference_time:.3f}s")
            
            return embedding
            
        except Exception as e:
            logger.error(f"Embedding extraction error: {e}")
            return None
    
    def _preprocess_face(self, face: np.ndarray) -> np.ndarray:
        """
        Preprocess face for FaceNet model
        
        Args:
            face: Cropped face image
        
        Returns:
            Preprocessed face ready for model input
        """
        # Resize to model input size
        face_resized = cv2.resize(face, (config.FACE_INPUT_SIZE, config.FACE_INPUT_SIZE))
        
        # Convert BGR to RGB
        face_rgb = cv2.cvtColor(face_resized, cv2.COLOR_BGR2RGB)
        
        # Normalize pixel values to [0, 1]
        face_normalized = face_rgb.astype(np.float32) / 255.0
        
        # Expand dimensions to match model input shape [1, height, width, channels]
        face_input = np.expand_dims(face_normalized, axis=0)
        
        return face_input
    
    def compare_embeddings(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Compare two face embeddings using cosine similarity
        
        Args:
            embedding1: First embedding
            embedding2: Second embedding
        
        Returns:
            Cosine similarity score (0-1, higher is more similar)
        """
        if embedding1 is None or embedding2 is None:
            return 0.0
        
        # Ensure embeddings are normalized
        embedding1 = embedding1 / np.linalg.norm(embedding1)
        embedding2 = embedding2 / np.linalg.norm(embedding2)
        
        # Calculate cosine similarity
        similarity = np.dot(embedding1, embedding2)
        
        return float(similarity)
    
    def verify_face(self, frame: np.ndarray, stored_embedding: np.ndarray) -> Tuple[bool, float]:
        """
        Verify if face in frame matches stored embedding
        
        Args:
            frame: Input frame
            stored_embedding: Stored face embedding from database
        
        Returns:
            Tuple of (match: bool, confidence: float)
        """
        start_time = time.time()
        
        # Detect face
        bbox = self.detect_face(frame)
        if bbox is None:
            logger.warning("No face detected")
            return False, 0.0
        
        # Extract embedding
        current_embedding = self.extract_face_embedding(frame, bbox)
        if current_embedding is None:
            logger.warning("Failed to extract embedding")
            return False, 0.0
        
        # Compare embeddings
        similarity = self.compare_embeddings(current_embedding, stored_embedding)
        
        # Check if similarity exceeds threshold
        match = similarity >= config.FACE_MATCH_THRESHOLD
        
        verification_time = time.time() - start_time
        logger.info(f"Face verification: match={match}, similarity={similarity:.3f}, time={verification_time:.3f}s")
        
        if verification_time > config.FACE_VERIFICATION_TIMEOUT:
            logger.warning(f"Face verification slow: {verification_time:.3f}s")
        
        return match, similarity
    
    def release(self):
        """Release resources"""
        if self.detection_method == 'mediapipe' and self.face_detector:
            self.face_detector.close()
        logger.info("Face recognizer resources released")
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.release()


# Example usage and testing
if __name__ == "__main__":
    print("Face Recognition Test")
    
    try:
        # Initialize recognizer
        recognizer = FaceRecognizer()
        
        # Initialize camera for testing
        cap = cv2.VideoCapture(0)
        
        print("Press 'c' to capture and test face detection")
        print("Press 'q' to quit")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Detect face
            bbox = recognizer.detect_face(frame)
            
            # Draw bounding box if face detected
            if bbox:
                x, y, w, h = bbox
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(frame, "Face Detected", (x, y-10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            # Display frame
            cv2.imshow('Face Recognition Test', frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord('c') and bbox:
                # Extract embedding
                embedding = recognizer.extract_face_embedding(frame, bbox)
                if embedding is not None:
                    print(f"✓ Embedding extracted: shape={embedding.shape}, norm={np.linalg.norm(embedding):.3f}")
        
        cap.release()
        cv2.destroyAllWindows()
        recognizer.release()
        print("Face recognition test completed")
        
    except Exception as e:
        print(f"Error: {e}")
