# enhanced_main.py
"""
Enhanced FastAPI Backend with 10-Finger Support
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List, Dict
import asyncio
import json
from datetime import datetime
import logging

from enhanced_multi_finger import SecureMultiFingerSystem

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Enhanced R307 Multi-Finger API",
    description="10-Finger enrollment system with security features",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global system instance
finger_system: Optional[SecureMultiFingerSystem] = None

# Pydantic models
class UserEnrollment(BaseModel):
    username: str
    full_name: Optional[str] = ""
    email: Optional[str] = ""

class SingleFingerEnroll(BaseModel):
    user_id: int
    finger_position: int  # 1-10
    max_attempts: Optional[int] = 3

class UserVerification(BaseModel):
    username: str
    max_attempts: Optional[int] = 3

class UserIdentification(BaseModel):
    max_attempts: Optional[int] = 3

class UserInfo(BaseModel):
    username: str

class EnrollmentProgress(BaseModel):
    user_id: int
    current_finger: int
    status: str
    message: str

# Global enrollment state
enrollment_states = {}

@app.on_event("startup")
async def startup_event():
    """Initialize system on startup"""
    global finger_system
    
    try:
        finger_system = SecureMultiFingerSystem()
        connected, message = finger_system.connect_sensor()
        
        if connected:
            logger.info(f"✅ {message}")
        else:
            logger.warning(f"⚠️ {message} - Running in simulation mode")
            
    except Exception as e:
        logger.error(f"❌ Failed to initialize system: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global finger_system
    if finger_system and finger_system.sensor:
        finger_system.sensor.disconnect()

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Enhanced R307 Multi-Finger API",
        "version": "2.0.0",
        "features": [
            "10-finger enrollment",
            "Encrypted storage",
            "Multi-finger identification",
            "Security logging"
        ]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    global finger_system
    
    sensor_connected = False
    if finger_system:
        try:
            sensor_connected = finger_system.sensor.handle is not None
        except:
            sensor_connected = False
    
    return {
        "status": "healthy",
        "sensor_connected": sensor_connected,
        "timestamp": datetime.now().isoformat(),
        "system_ready": finger_system is not None
    }

@app.get("/sensor/status")
async def get_sensor_status():
    """Get sensor status"""
    global finger_system
    
    if not finger_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        sensor_status = finger_system.sensor.get_sensor_status()
        return {
            "connected": sensor_status.get("connected", False),
            "message": sensor_status.get("message", "Unknown status"),
            "usb_devices": sensor_status.get("usb_devices", 0),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "connected": False,
            "message": f"Status check failed: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }

@app.post("/users/enroll-complete")
async def enroll_user_complete(enrollment: UserEnrollment, background_tasks: BackgroundTasks):
    """Start complete 10-finger enrollment for a user"""
    global finger_system
    
    if not finger_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    # Start enrollment process in background
    enrollment_id = f"{enrollment.username}_{datetime.now().timestamp()}"
    enrollment_states[enrollment_id] = {
        "status": "starting",
        "current_finger": 0,
        "completed_fingers": [],
        "failed_fingers": [],
        "message": "Initializing enrollment..."
    }
    
    background_tasks.add_task(
        run_complete_enrollment, 
        enrollment_id, 
        enrollment.username,
        enrollment.full_name,
        enrollment.email
    )
    
    return {
        "enrollment_id": enrollment_id,
        "status": "started",
        "message": f"10-finger enrollment started for {enrollment.username}",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/users/enrollment-status/{enrollment_id}")
async def get_enrollment_status(enrollment_id: str):
    """Get enrollment progress status"""
    if enrollment_id not in enrollment_states:
        raise HTTPException(status_code=404, detail="Enrollment ID not found")
    
    return enrollment_states[enrollment_id]

@app.post("/users/enroll-single")
async def enroll_single_finger(enrollment: SingleFingerEnroll):
    """Enroll a single finger"""
    global finger_system
    
    if not finger_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        result = finger_system.enroll_single_finger(
            enrollment.user_id,
            enrollment.finger_position,
            enrollment.max_attempts
        )
        
        return {
            "success": result["success"],
            "message": result["message"],
            "finger_position": enrollment.finger_position,
            "finger_name": finger_system.finger_names.get(enrollment.finger_position),
            "quality_score": result.get("quality_score", 0),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Single finger enrollment error: {e}")
        raise HTTPException(status_code=500, detail=f"Enrollment failed: {str(e)}")

@app.post("/fingerprint/identify")
async def identify_fingerprint(identification: UserIdentification):
    """Identify user by any enrolled finger"""
    global finger_system
    
    if not finger_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        result = finger_system.identify_user(identification.max_attempts)
        
        if result["success"]:
            return {
                "success": True,
                "message": result["message"],
                "user_info": result["user_info"],
                "timestamp": result["timestamp"]
            }
        else:
            return {
                "success": False,
                "message": result["message"],
                "timestamp": datetime.now().isoformat()
            }
            
    except Exception as e:
        logger.error(f"Identification error: {e}")
        raise HTTPException(status_code=500, detail=f"Identification failed: {str(e)}")

@app.post("/fingerprint/verify")
async def verify_fingerprint(verification: UserVerification):
    """Verify user by any of their enrolled fingers"""
    global finger_system
    
    if not finger_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        result = finger_system.verify_user_any_finger(
            verification.username,
            verification.max_attempts
        )
        
        return {
            "success": result["success"],
            "message": result["message"],
            "username": verification.username,
            "finger_used": result.get("finger_used"),
            "confidence": result.get("confidence", 0),
            "timestamp": result.get("timestamp", datetime.now().isoformat())
        }
        
    except Exception as e:
        logger.error(f"Verification error: {e}")
        raise HTTPException(status_code=500, detail=f"Verification failed: {str(e)}")

@app.get("/users")
async def get_all_users():
    """Get all users with summary information"""
    global finger_system
    
    if not finger_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        users = finger_system.list_all_users()
        return {
            "users": users,
            "total_count": len(users),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch users: {str(e)}")

@app.get("/users/{username}")
async def get_user_info(username: str):
    """Get detailed user information"""
    global finger_system
    
    if not finger_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        result = finger_system.get_user_info(username)
        
        if result["success"]:
            return result["user_info"]
        else:
            raise HTTPException(status_code=404, detail=result["message"])
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching user info: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch user info: {str(e)}")

@app.delete("/users/{username}")
async def delete_user(username: str):
    """Delete user and all associated data"""
    global finger_system
    
    if not finger_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        result = finger_system.delete_user(username)
        
        if result["success"]:
            return {
                "success": True,
                "message": result["message"],
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=404, detail=result["message"])
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting user: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete user: {str(e)}")

@app.get("/finger-names")
async def get_finger_names():
    """Get finger position mappings"""
    return {
        "finger_names": {
            1: "Right Thumb", 2: "Right Index", 3: "Right Middle", 4: "Right Ring", 5: "Right Pinky",
            6: "Left Pinky", 7: "Left Ring", 8: "Left Middle", 9: "Left Index", 10: "Left Thumb"
        },
        "positions": list(range(1, 11))
    }

@app.get("/statistics")
async def get_system_statistics():
    """Get system usage statistics"""
    global finger_system
    
    if not finger_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        import sqlite3
        conn = sqlite3.connect(finger_system.db_path)
        cursor = conn.cursor()
        
        # Total users
        cursor.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
        total_users = cursor.fetchone()[0]
        
        # Total fingerprints
        cursor.execute("SELECT COUNT(*) FROM fingerprints")
        total_fingerprints = cursor.fetchone()[0]
        
        # Recent activity (last 7 days)
        cursor.execute("""
            SELECT COUNT(*) FROM access_logs 
            WHERE datetime(timestamp) > datetime('now', '-7 days')
        """)
        recent_activity = cursor.fetchone()[0]
        
        # Success rate
        cursor.execute("""
            SELECT 
                COUNT(CASE WHEN success = 1 THEN 1 END) * 100.0 / COUNT(*) as success_rate
            FROM access_logs
        """)
        success_rate = cursor.fetchone()[0] or 0
        
        conn.close()
        
        return {
            "total_users": total_users,
            "total_fingerprints": total_fingerprints,
            "average_fingers_per_user": round(total_fingerprints / max(total_users, 1), 1),
            "recent_activity_7_days": recent_activity,
            "success_rate_percentage": round(success_rate, 1),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error fetching statistics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch statistics: {str(e)}")

async def run_complete_enrollment(enrollment_id: str, username: str, full_name: str, email: str):
    """Background task for complete enrollment"""
    global finger_system, enrollment_states
    
    try:
        enrollment_states[enrollment_id]["status"] = "enrolling"
        enrollment_states[enrollment_id]["message"] = "Starting enrollment process..."
        
        # Simulate the enrollment process
        # In a real implementation, this would interact with the sensor
        result = finger_system.enroll_user_complete(username, full_name, email)
        
        if result["success"]:
            enrollment_states[enrollment_id] = {
                "status": "completed",
                "user_id": result["user_id"],
                "completed_fingers": result["enrolled_fingers"],
                "failed_fingers": result["failed_fingers"],
                "total_enrolled": result["total_enrolled"],
                "message": f"Enrollment completed: {result['total_enrolled']}/10 fingers",
                "timestamp": datetime.now().isoformat()
            }
        else:
            enrollment_states[enrollment_id] = {
                "status": "failed",
                "message": result["message"],
                "timestamp": datetime.now().isoformat()
            }
            
    except Exception as e:
        enrollment_states[enrollment_id] = {
            "status": "error",
            "message": f"Enrollment error: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
