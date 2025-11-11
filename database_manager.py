"""
Database Manager for Student Access Control System
Handles all database operations with SQLite
"""

import sqlite3
import json
import logging
from datetime import datetime
from typing import Optional, List, Dict, Tuple
import numpy as np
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


class DatabaseManager:
    """Manages database operations for student records and access logs"""
    
    def __init__(self, db_path: str = config.DB_PATH):
        """Initialize database connection and create tables if needed"""
        self.db_path = db_path
        self.connection = None
        self.cursor = None
        self._connect()
        self._initialize_database()
    
    def _connect(self):
        """Establish database connection with WAL mode"""
        try:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.cursor = self.connection.cursor()
            
            # Enable WAL mode to prevent locking on concurrent access
            if config.DB_WAL_MODE:
                self.cursor.execute("PRAGMA journal_mode=WAL")
                logger.info("Database WAL mode enabled")
            
            logger.info(f"Connected to database: {self.db_path}")
        except sqlite3.Error as e:
            logger.error(f"Database connection error: {e}")
            raise
    
    def _initialize_database(self):
        """Create tables and indexes if they don't exist"""
        try:
            # Create students table
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT UNIQUE NOT NULL,
                    face_embedding_json TEXT NOT NULL,
                    enrollment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create access_logs table
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS access_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    result TEXT NOT NULL,
                    confidence_score REAL,
                    details TEXT
                )
            """)
            
            # Create indexes for fast lookups
            self.cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_student_id 
                ON students(student_id)
            """)
            
            self.cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_access_timestamp 
                ON access_logs(timestamp)
            """)
            
            self.cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_access_student 
                ON access_logs(student_id)
            """)
            
            self.connection.commit()
            logger.info("Database tables and indexes initialized")
        except sqlite3.Error as e:
            logger.error(f"Database initialization error: {e}")
            raise
    
    def add_student(self, student_id: str, face_embedding: np.ndarray) -> bool:
        """
        Add a new student with face embedding
        
        Args:
            student_id: Unique student identifier
            face_embedding: 128D numpy array from FaceNet
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Convert numpy array to JSON for storage
            embedding_json = json.dumps(face_embedding.tolist())
            
            self.cursor.execute("""
                INSERT INTO students (student_id, face_embedding_json)
                VALUES (?, ?)
            """, (student_id, embedding_json))
            
            self.connection.commit()
            logger.info(f"Student {student_id} added successfully")
            return True
        except sqlite3.IntegrityError:
            logger.warning(f"Student {student_id} already exists")
            return False
        except sqlite3.Error as e:
            logger.error(f"Error adding student {student_id}: {e}")
            return False
    
    def get_student_embedding(self, student_id: str) -> Optional[np.ndarray]:
        """
        Retrieve face embedding for a student
        
        Args:
            student_id: Student identifier
        
        Returns:
            128D numpy array or None if not found
        """
        try:
            self.cursor.execute("""
                SELECT face_embedding_json FROM students
                WHERE student_id = ?
            """, (student_id,))
            
            result = self.cursor.fetchone()
            if result:
                embedding_list = json.loads(result[0])
                return np.array(embedding_list, dtype=np.float32)
            else:
                logger.debug(f"Student {student_id} not found")
                return None
        except sqlite3.Error as e:
            logger.error(f"Error retrieving embedding for {student_id}: {e}")
            return None
    
    def student_exists(self, student_id: str) -> bool:
        """
        Check if student exists in database
        
        Args:
            student_id: Student identifier
        
        Returns:
            True if exists, False otherwise
        """
        try:
            self.cursor.execute("""
                SELECT 1 FROM students WHERE student_id = ? LIMIT 1
            """, (student_id,))
            return self.cursor.fetchone() is not None
        except sqlite3.Error as e:
            logger.error(f"Error checking student existence: {e}")
            return False
    
    def log_access_attempt(self, student_id: str, result: str, 
                          confidence_score: Optional[float] = None,
                          details: Optional[str] = None) -> bool:
        """
        Log an access attempt (success or failure)
        
        Args:
            student_id: Student identifier
            result: 'SUCCESS' or 'FAILURE'
            confidence_score: Face recognition confidence (0-1)
            details: Additional information about the attempt
        
        Returns:
            True if logged successfully, False otherwise
        """
        try:
            self.cursor.execute("""
                INSERT INTO access_logs 
                (student_id, result, confidence_score, details)
                VALUES (?, ?, ?, ?)
            """, (student_id, result, confidence_score, details))
            
            self.connection.commit()
            logger.info(f"Access log: {student_id} - {result} - {confidence_score}")
            return True
        except sqlite3.Error as e:
            logger.error(f"Error logging access attempt: {e}")
            return False
    
    def get_all_students(self) -> List[Tuple[str, np.ndarray]]:
        """
        Retrieve all students and their embeddings
        
        Returns:
            List of tuples (student_id, embedding)
        """
        try:
            self.cursor.execute("""
                SELECT student_id, face_embedding_json FROM students
            """)
            
            results = []
            for row in self.cursor.fetchall():
                student_id = row[0]
                embedding = np.array(json.loads(row[1]), dtype=np.float32)
                results.append((student_id, embedding))
            
            return results
        except sqlite3.Error as e:
            logger.error(f"Error retrieving all students: {e}")
            return []
    
    def get_recent_logs(self, limit: int = 100) -> List[Dict]:
        """
        Retrieve recent access logs
        
        Args:
            limit: Number of recent logs to retrieve
        
        Returns:
            List of log dictionaries
        """
        try:
            self.cursor.execute("""
                SELECT student_id, timestamp, result, confidence_score, details
                FROM access_logs
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
            
            logs = []
            for row in self.cursor.fetchall():
                logs.append({
                    'student_id': row[0],
                    'timestamp': row[1],
                    'result': row[2],
                    'confidence_score': row[3],
                    'details': row[4]
                })
            
            return logs
        except sqlite3.Error as e:
            logger.error(f"Error retrieving logs: {e}")
            return []
    
    def update_student_embedding(self, student_id: str, face_embedding: np.ndarray) -> bool:
        """
        Update face embedding for existing student
        
        Args:
            student_id: Student identifier
            face_embedding: New 128D numpy array
        
        Returns:
            True if successful, False otherwise
        """
        try:
            embedding_json = json.dumps(face_embedding.tolist())
            
            self.cursor.execute("""
                UPDATE students 
                SET face_embedding_json = ?
                WHERE student_id = ?
            """, (embedding_json, student_id))
            
            self.connection.commit()
            
            if self.cursor.rowcount > 0:
                logger.info(f"Student {student_id} embedding updated")
                return True
            else:
                logger.warning(f"Student {student_id} not found for update")
                return False
        except sqlite3.Error as e:
            logger.error(f"Error updating student {student_id}: {e}")
            return False
    
    def delete_student(self, student_id: str) -> bool:
        """
        Delete a student from the database
        
        Args:
            student_id: Student identifier
        
        Returns:
            True if successful, False otherwise
        """
        try:
            self.cursor.execute("""
                DELETE FROM students WHERE student_id = ?
            """, (student_id,))
            
            self.connection.commit()
            
            if self.cursor.rowcount > 0:
                logger.info(f"Student {student_id} deleted")
                return True
            else:
                logger.warning(f"Student {student_id} not found for deletion")
                return False
        except sqlite3.Error as e:
            logger.error(f"Error deleting student {student_id}: {e}")
            return False
    
    def get_student_count(self) -> int:
        """Get total number of enrolled students"""
        try:
            self.cursor.execute("SELECT COUNT(*) FROM students")
            return self.cursor.fetchone()[0]
        except sqlite3.Error as e:
            logger.error(f"Error counting students: {e}")
            return 0
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            logger.info("Database connection closed")
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()


# Example usage and testing
if __name__ == "__main__":
    # Test database operations
    with DatabaseManager() as db:
        # Test adding a student
        test_embedding = np.random.rand(128).astype(np.float32)
        db.add_student("TEST001", test_embedding)
        
        # Test retrieving embedding
        retrieved = db.get_student_embedding("TEST001")
        print(f"Retrieved embedding shape: {retrieved.shape if retrieved is not None else None}")
        
        # Test logging access
        db.log_access_attempt("TEST001", "SUCCESS", confidence_score=0.92)
        
        # Test student count
        print(f"Total students: {db.get_student_count()}")
        
        # Clean up test data
        db.delete_student("TEST001")
        print("Database test completed")
