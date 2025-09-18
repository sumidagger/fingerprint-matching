# enhanced_multi_finger.py
"""
Enhanced R307 System for 10-Finger Enrollment with Security
Supports multiple fingerprints per user with encrypted storage
"""

import sqlite3
import hashlib
import base64
import json
import time
from datetime import datetime
from typing import List, Dict, Tuple, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import numpy as np
from backend.r307_working import R307WorkingSensor

class SecureMultiFingerSystem:
    def __init__(self, db_path="secure_fingerprint_db.db", master_key=None):
        self.db_path = db_path
        self.sensor = R307WorkingSensor()
        self.encryption_key = self._derive_key(master_key or "default_secure_key")
        self.cipher_suite = Fernet(self.encryption_key)
        self.init_database()
        
        # Finger mapping for 10-finger system
        self.finger_names = {
            1: "Right Thumb", 2: "Right Index", 3: "Right Middle", 4: "Right Ring", 5: "Right Pinky",
            6: "Left Pinky", 7: "Left Ring", 8: "Left Middle", 9: "Left Index", 10: "Left Thumb"
        }
    
    def _derive_key(self, password: str) -> bytes:
        """Derive encryption key from password"""
        salt = b'fingerprint_salt_2024'  # In production, use random salt per user
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(password.encode()))
    
    def init_database(self):
        """Initialize secure database with proper schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT,
                email TEXT,
                created_date TEXT,
                last_access TEXT,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        # Fingerprints table - stores encrypted templates
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fingerprints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                finger_position INTEGER,  -- 1-10 for finger positions
                finger_name TEXT,
                encrypted_template BLOB,
                template_hash TEXT,  -- For quick matching without decryption
                quality_score INTEGER,
                enrollment_date TEXT,
                last_verified TEXT,
                verification_count INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                UNIQUE(user_id, finger_position)
            )
        ''')
        
        # Access logs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS access_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                finger_position INTEGER,
                access_type TEXT,  -- enroll, verify, identify
                success BOOLEAN,
                confidence_score INTEGER,
                timestamp TEXT,
                ip_address TEXT,
                details TEXT,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def connect_sensor(self) -> Tuple[bool, str]:
        """Connect to R307 sensor"""
        try:
            if self.sensor.connect():
                return True, "R307 sensor connected successfully"
            else:
                return False, "Failed to connect to R307 sensor"
        except Exception as e:
            return False, f"Sensor connection error: {str(e)}"
    
    def enroll_user_complete(self, username: str, full_name: str = "", email: str = "") -> Dict:
        """Enroll all 10 fingerprints for a user"""
        if not self.sensor.handle:
            return {"success": False, "message": "Sensor not connected"}
        
        # Create user record
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO users (username, full_name, email, created_date)
                VALUES (?, ?, ?, ?)
            ''', (username, full_name, email, datetime.now().isoformat()))
            
            user_id = cursor.lastrowid
            conn.commit()
            
        except sqlite3.IntegrityError:
            conn.close()
            return {"success": False, "message": "Username already exists"}
        except Exception as e:
            conn.close()
            return {"success": False, "message": f"Database error: {str(e)}"}
        
        conn.close()
        
        # Enroll fingerprints
        enrolled_fingers = []
        failed_fingers = []
        
        for finger_pos in range(1, 11):
            finger_name = self.finger_names[finger_pos]
            print(f"\n--- Enrolling {finger_name} (Position {finger_pos}) ---")
            
            result = self.enroll_single_finger(user_id, finger_pos)
            
            if result["success"]:
                enrolled_fingers.append(finger_name)
                print(f"✅ {finger_name} enrolled successfully")
            else:
                failed_fingers.append({"finger": finger_name, "error": result["message"]})
                print(f"❌ {finger_name} failed: {result['message']}")
                
                # Ask user if they want to retry or skip
                retry = input(f"Retry {finger_name}? (y/n/q to quit): ").lower()
                if retry == 'q':
                    break
                elif retry == 'y':
                    retry_result = self.enroll_single_finger(user_id, finger_pos)
                    if retry_result["success"]:
                        enrolled_fingers.append(finger_name)
                        failed_fingers.pop()  # Remove from failed list
        
        return {
            "success": len(enrolled_fingers) > 0,
            "user_id": user_id,
            "enrolled_fingers": enrolled_fingers,
            "failed_fingers": failed_fingers,
            "total_enrolled": len(enrolled_fingers),
            "message": f"Enrolled {len(enrolled_fingers)}/10 fingerprints"
        }
    
    def enroll_single_finger(self, user_id: int, finger_position: int, max_attempts: int = 3) -> Dict:
        """Enroll a single fingerprint with encryption"""
        finger_name = self.finger_names[finger_position]
        
        for attempt in range(max_attempts):
            print(f"Attempt {attempt + 1}/{max_attempts} - Place {finger_name} on sensor...")
            
            # Capture fingerprint
            success, message, image_data = self.sensor.capture_fingerprint()
            
            if not success:
                if attempt < max_attempts - 1:
                    print(f"Capture failed: {message}. Retrying...")
                    time.sleep(1)
                    continue
                else:
                    return {"success": False, "message": f"Failed to capture after {max_attempts} attempts"}
            
            # Simulate template extraction (in real implementation, extract from image_data)
            template_data = self._generate_template_from_image(image_data)
            
            # Encrypt template
            encrypted_template = self.cipher_suite.encrypt(template_data)
            
            # Create hash for quick matching
            template_hash = hashlib.sha256(template_data).hexdigest()
            
            # Calculate quality score (simulated)
            quality_score = self._calculate_quality_score(image_data)
            
            # Store in database
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO fingerprints 
                    (user_id, finger_position, finger_name, encrypted_template, 
                     template_hash, quality_score, enrollment_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (user_id, finger_position, finger_name, encrypted_template,
                      template_hash, quality_score, datetime.now().isoformat()))
                
                conn.commit()
                conn.close()
                
                # Log enrollment
                self._log_access(user_id, finger_position, "enroll", True, quality_score)
                
                return {
                    "success": True,
                    "message": f"{finger_name} enrolled successfully",
                    "quality_score": quality_score
                }
                
            except Exception as e:
                return {"success": False, "message": f"Database error: {str(e)}"}
        
        return {"success": False, "message": "Failed to enroll after maximum attempts"}
    
    def identify_user(self, max_attempts: int = 3) -> Dict:
        """Identify user by scanning any enrolled finger"""
        if not self.sensor.handle:
            return {"success": False, "message": "Sensor not connected"}
        
        print("Place any enrolled finger on the sensor...")
        
        # Capture fingerprint
        success, message, image_data = self.sensor.capture_fingerprint(max_attempts)
        
        if not success:
            return {"success": False, "message": message}
        
        # Extract template from captured image
        scanned_template = self._generate_template_from_image(image_data)
        scanned_hash = hashlib.sha256(scanned_template).hexdigest()
        
        # Search in database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT f.user_id, f.finger_position, f.finger_name, f.encrypted_template,
                   f.template_hash, u.username, u.full_name
            FROM fingerprints f
            JOIN users u ON f.user_id = u.user_id
            WHERE u.is_active = 1
        ''')
        
        best_match = None
        best_score = 0
        
        for row in cursor.fetchall():
            user_id, finger_pos, finger_name, encrypted_template, stored_hash, username, full_name = row
            
            try:
                # Decrypt stored template
                stored_template = self.cipher_suite.decrypt(encrypted_template)
                
                # Calculate similarity score
                similarity_score = self._calculate_similarity(scanned_template, stored_template)
                
                if similarity_score > best_score and similarity_score > 80:  # 80% threshold
                    best_score = similarity_score
                    best_match = {
                        "user_id": user_id,
                        "username": username,
                        "full_name": full_name,
                        "finger_position": finger_pos,
                        "finger_name": finger_name,
                        "confidence": similarity_score
                    }
                    
            except Exception as e:
                print(f"Error processing template for user {user_id}: {e}")
                continue
        
        conn.close()
        
        if best_match:
            # Update last access
            self._update_last_access(best_match["user_id"])
            self._log_access(best_match["user_id"], best_match["finger_position"], 
                           "identify", True, best_match["confidence"])
            
            return {
                "success": True,
                "message": "User identified successfully",
                "user_info": best_match,
                "timestamp": datetime.now().isoformat()
            }
        else:
            self._log_access(0, 0, "identify", False, 0, "No match found")
            return {"success": False, "message": "No matching fingerprint found"}
    
    def verify_user_any_finger(self, username: str, max_attempts: int = 3) -> Dict:
        """Verify user by scanning any of their enrolled fingers"""
        if not self.sensor.handle:
            return {"success": False, "message": "Sensor not connected"}
        
        # Get user info
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT user_id FROM users WHERE username = ? AND is_active = 1', (username,))
        user_record = cursor.fetchone()
        
        if not user_record:
            conn.close()
            return {"success": False, "message": "User not found"}
        
        user_id = user_record[0]
        
        # Get all fingerprints for this user
        cursor.execute('''
            SELECT finger_position, finger_name, encrypted_template
            FROM fingerprints WHERE user_id = ?
        ''', (user_id,))
        
        user_fingerprints = cursor.fetchall()
        conn.close()
        
        if not user_fingerprints:
            return {"success": False, "message": "No fingerprints enrolled for this user"}
        
        print(f"Place any enrolled finger for user '{username}' on the sensor...")
        
        # Capture fingerprint
        success, message, image_data = self.sensor.capture_fingerprint(max_attempts)
        
        if not success:
            return {"success": False, "message": message}
        
        # Extract template from captured image
        scanned_template = self._generate_template_from_image(image_data)
        
        # Compare with user's fingerprints
        best_match = None
        best_score = 0
        
        for finger_pos, finger_name, encrypted_template in user_fingerprints:
            try:
                stored_template = self.cipher_suite.decrypt(encrypted_template)
                similarity_score = self._calculate_similarity(scanned_template, stored_template)
                
                if similarity_score > best_score:
                    best_score = similarity_score
                    best_match = {
                        "finger_position": finger_pos,
                        "finger_name": finger_name,
                        "confidence": similarity_score
                    }
                    
            except Exception as e:
                print(f"Error processing finger {finger_pos}: {e}")
                continue
        
        if best_match and best_match["confidence"] > 80:  # 80% threshold
            self._update_last_access(user_id)
            self._log_access(user_id, best_match["finger_position"], 
                           "verify", True, best_match["confidence"])
            
            return {
                "success": True,
                "message": f"User verified successfully using {best_match['finger_name']}",
                "username": username,
                "finger_used": best_match["finger_name"],
                "confidence": best_match["confidence"],
                "timestamp": datetime.now().isoformat()
            }
        else:
            self._log_access(user_id, 0, "verify", False, best_score, "Verification failed")
            return {"success": False, "message": "Fingerprint verification failed"}
    
    def _generate_template_from_image(self, image_data: bytes) -> bytes:
        """Generate fingerprint template from image data"""
        # This is a simplified simulation. In a real system, you would:
        # 1. Process the image to extract minutiae points
        # 2. Create a mathematical template
        # 3. Apply additional security measures
        
        # For demo purposes, create a deterministic template based on image
        template_data = hashlib.sha256(image_data).digest()
        
        # Add some noise/distortion for security
        noise = np.random.bytes(32)  # Random noise
        combined = template_data + noise
        
        return combined[:64]  # Return 64-byte template
    
    def _calculate_similarity(self, template1: bytes, template2: bytes) -> int:
        """Calculate similarity between two templates"""
        # Simplified similarity calculation
        # In real implementation, use proper fingerprint matching algorithms
        
        if len(template1) != len(template2):
            return 0
        
        # Calculate byte-wise similarity
        matches = sum(1 for a, b in zip(template1[:32], template2[:32]) if abs(a - b) < 10)
        similarity = int((matches / 32) * 100)
        
        # Add some randomness to simulate real-world variations
        noise = np.random.randint(-5, 6)
        return max(0, min(100, similarity + noise))
    
    def _calculate_quality_score(self, image_data: bytes) -> int:
        """Calculate fingerprint image quality score"""
        # Simplified quality assessment
        # In real implementation, analyze image clarity, ridge definition, etc.
        
        # For demo, return a score based on image size and content
        base_score = min(100, len(image_data) // 1000)
        noise = np.random.randint(-10, 11)
        return max(20, min(100, base_score + 70 + noise))
    
    def _log_access(self, user_id: int, finger_position: int, access_type: str, 
                   success: bool, confidence_score: int, details: str = ""):
        """Log access attempts"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO access_logs 
            (user_id, finger_position, access_type, success, confidence_score, timestamp, details)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, finger_position, access_type, success, confidence_score,
              datetime.now().isoformat(), details))
        
        conn.commit()
        conn.close()
    
    def _update_last_access(self, user_id: int):
        """Update user's last access time"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('UPDATE users SET last_access = ? WHERE user_id = ?',
                      (datetime.now().isoformat(), user_id))
        
        conn.commit()
        conn.close()
    
    def get_user_info(self, username: str) -> Dict:
        """Get complete user information including fingerprint status"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get user details
        cursor.execute('''
            SELECT user_id, username, full_name, email, created_date, last_access, is_active
            FROM users WHERE username = ?
        ''', (username,))
        
        user_record = cursor.fetchone()
        if not user_record:
            conn.close()
            return {"success": False, "message": "User not found"}
        
        user_id, username, full_name, email, created_date, last_access, is_active = user_record
        
        # Get fingerprint info
        cursor.execute('''
            SELECT finger_position, finger_name, quality_score, enrollment_date, 
                   last_verified, verification_count
            FROM fingerprints WHERE user_id = ?
            ORDER BY finger_position
        ''', (user_id,))
        
        fingerprints = []
        for row in cursor.fetchall():
            fingerprints.append({
                "position": row[0],
                "name": row[1],
                "quality_score": row[2],
                "enrollment_date": row[3],
                "last_verified": row[4],
                "verification_count": row[5]
            })
        
        # Get recent access logs
        cursor.execute('''
            SELECT access_type, success, confidence_score, timestamp, details
            FROM access_logs WHERE user_id = ?
            ORDER BY timestamp DESC LIMIT 10
        ''', (user_id,))
        
        recent_access = []
        for row in cursor.fetchall():
            recent_access.append({
                "type": row[0],
                "success": row[1],
                "confidence": row[2],
                "timestamp": row[3],
                "details": row[4]
            })
        
        conn.close()
        
        return {
            "success": True,
            "user_info": {
                "user_id": user_id,
                "username": username,
                "full_name": full_name,
                "email": email,
                "created_date": created_date,
                "last_access": last_access,
                "is_active": bool(is_active),
                "fingerprints": fingerprints,
                "total_fingerprints": len(fingerprints),
                "recent_access": recent_access
            }
        }
    
    def list_all_users(self) -> List[Dict]:
        """List all users with summary information"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT u.user_id, u.username, u.full_name, u.created_date, u.last_access,
                   COUNT(f.finger_position) as fingerprint_count
            FROM users u
            LEFT JOIN fingerprints f ON u.user_id = f.user_id
            WHERE u.is_active = 1
            GROUP BY u.user_id
            ORDER BY u.username
        ''')
        
        users = []
        for row in cursor.fetchall():
            users.append({
                "user_id": row[0],
                "username": row[1],
                "full_name": row[2],
                "created_date": row[3],
                "last_access": row[4],
                "fingerprint_count": row[5]
            })
        
        conn.close()
        return users
    
    def delete_user(self, username: str) -> Dict:
        """Delete user and all associated data"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Get user ID
            cursor.execute('SELECT user_id FROM users WHERE username = ?', (username,))
            user_record = cursor.fetchone()
            
            if not user_record:
                conn.close()
                return {"success": False, "message": "User not found"}
            
            user_id = user_record[0]
            
            # Delete fingerprints
            cursor.execute('DELETE FROM fingerprints WHERE user_id = ?', (user_id,))
            
            # Delete access logs
            cursor.execute('DELETE FROM access_logs WHERE user_id = ?', (user_id,))
            
            # Delete user
            cursor.execute('DELETE FROM users WHERE user_id = ?', (user_id,))
            
            conn.commit()
            conn.close()
            
            return {"success": True, "message": f"User '{username}' deleted successfully"}
            
        except Exception as e:
            conn.close()
            return {"success": False, "message": f"Error deleting user: {str(e)}"}


def main():
    """Main function to test the system"""
    system = SecureMultiFingerSystem()
    
    # Connect to sensor
    connected, message = system.connect_sensor()
    if not connected:
        print(f"❌ {message}")
        return
    
    print(f"✅ {message}")
    
    while True:
        print("\n" + "="*50)
        print("SECURE 10-FINGER ENROLLMENT SYSTEM")
        print("="*50)
        print("1. Enroll new user (10 fingers)")
        print("2. Identify user (any finger)")
        print("3. Verify specific user")
        print("4. View user information")
        print("5. List all users")
        print("6. Delete user")
        print("7. Exit")
        
        choice = input("\nEnter your choice (1-7): ").strip()
        
        if choice == "1":
            username = input("Enter username: ").strip()
            full_name = input("Enter full name (optional): ").strip()
            email = input("Enter email (optional): ").strip()
            
            print(f"\n🚀 Starting 10-finger enrollment for '{username}'")
            print("Please follow the prompts for each finger...")
            
            result = system.enroll_user_complete(username, full_name, email)
            
            if result["success"]:
                print(f"\n✅ Enrollment completed!")
                print(f"User ID: {result['user_id']}")
                print(f"Enrolled fingers: {result['total_enrolled']}/10")
                print(f"Successfully enrolled: {', '.join(result['enrolled_fingers'])}")
                
                if result["failed_fingers"]:
                    print(f"Failed fingers: {[f['finger'] for f in result['failed_fingers']]}")
            else:
                print(f"\n❌ {result['message']}")
        
        elif choice == "2":
            print("\n🔍 Starting user identification...")
            result = system.identify_user()
            
            if result["success"]:
                user = result["user_info"]
                print(f"\n✅ User identified!")
                print(f"Username: {user['username']}")
                print(f"Full name: {user['full_name']}")
                print(f"Finger used: {user['finger_name']}")
                print(f"Confidence: {user['confidence']}%")
            else:
                print(f"\n❌ {result['message']}")
        
        elif choice == "3":
            username = input("Enter username to verify: ").strip()
            print(f"\n🔐 Starting verification for '{username}'...")
            
            result = system.verify_user_any_finger(username)
            
            if result["success"]:
                print(f"\n✅ User verified!")
                print(f"Finger used: {result['finger_used']}")
                print(f"Confidence: {result['confidence']}%")
            else:
                print(f"\n❌ {result['message']}")
        
        elif choice == "4":
            username = input("Enter username: ").strip()
            result = system.get_user_info(username)
            
            if result["success"]:
                user = result["user_info"]
                print(f"\n📋 User Information:")
                print(f"Username: {user['username']}")
                print(f"Full name: {user['full_name']}")
                print(f"Email: {user['email']}")
                print(f"Created: {user['created_date']}")
                print(f"Last access: {user['last_access']}")
                print(f"Fingerprints enrolled: {user['total_fingerprints']}/10")
                
                if user['fingerprints']:
                    print("\nEnrolled fingerprints:")
                    for fp in user['fingerprints']:
                        print(f"  - {fp['name']}: Quality {fp['quality_score']}%")
            else:
                print(f"\n❌ {result['message']}")
        
        elif choice == "5":
            users = system.list_all_users()
            
            if users:
                print(f"\n📊 All Users ({len(users)} total):")
                for user in users:
                    print(f"  • {user['username']} - {user['fingerprint_count']}/10 fingers - Last: {user['last_access'] or 'Never'}")
            else:
                print("\n📭 No users found")
        
        elif choice == "6":
            username = input("Enter username to delete: ").strip()
            confirm = input(f"Are you sure you want to delete '{username}'? (yes/no): ").strip().lower()
            
            if confirm == "yes":
                result = system.delete_user(username)
                print(f"\n{'✅' if result['success'] else '❌'} {result['message']}")
            else:
                print("\n🚫 Deletion cancelled")
        
        elif choice == "7":
            print("\n👋 Goodbye!")
            break
        
        else:
            print("\n❌ Invalid choice. Please try again.")


if __name__ == "__main__":
    main()
