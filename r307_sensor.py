"""
R307 Fingerprint Sensor Driver
Handles communication with R307 optical fingerprint sensor via UART/Serial
"""

import serial
import time
import struct
from typing import Optional, Tuple, List
import logging

# R307 Command Constants
R307_CMD_GET_IMAGE = 0x01
R307_CMD_GENERATE_TEMPLATE = 0x02
R307_CMD_MATCH_TEMPLATES = 0x03
R307_CMD_SEARCH_TEMPLATE = 0x04
R307_CMD_STORE_TEMPLATE = 0x06
R307_CMD_LOAD_TEMPLATE = 0x07
R307_CMD_DELETE_TEMPLATE = 0x0C
R307_CMD_EMPTY_DATABASE = 0x0D
R307_CMD_GET_TEMPLATE_COUNT = 0x1D
R307_CMD_GET_SYSTEM_PARAMS = 0x0F
R307_CMD_SET_PASSWORD = 0x12
R307_CMD_VERIFY_PASSWORD = 0x13
R307_CMD_SET_ADDRESS = 0x15
R307_CMD_SET_BAUD_RATE = 0x24

# Response Codes
R307_OK = 0x00
R307_RECEIVE_ERROR = 0x01
R307_NO_FINGER = 0x02
R307_IMAGE_FAIL = 0x03
R307_IMAGE_MESS = 0x06
R307_FEATURE_FAIL = 0x07
R307_NOMATCH = 0x08
R307_NOTFOUND = 0x09
R307_FEATURE_MESS = 0x0A
R307_TEMPLATE_INVALID = 0x0B
R307_TEMPLATE_UPLOAD_FAIL = 0x0C
R307_TEMPLATE_DOWNLOAD_FAIL = 0x0D
R307_TEMPLATE_DELETE_FAIL = 0x0E
R307_TEMPLATE_CLEAR_FAIL = 0x0F
R307_PASS_FAIL = 0x13
R307_INVALID_IMAGE = 0x15

class R307Sensor:
    def __init__(self, port: str = '/dev/ttyUSB0', baudrate: int = 57600, timeout: float = 1.0):
        """
        Initialize R307 fingerprint sensor
        
        Args:
            port: Serial port (e.g., '/dev/ttyUSB0' on Linux, 'COM3' on Windows)
            baudrate: Serial baud rate (default: 57600)
            timeout: Serial timeout in seconds
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial_conn: Optional[serial.Serial] = None
        self.password = 0x00000000
        self.address = 0xFFFFFFFF
        self.logger = logging.getLogger(__name__)
        
    def connect(self) -> bool:
        """Establish connection with R307 sensor"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                bytesize=serial.EIGHTBITS
            )
            
            # Wait for sensor to initialize
            time.sleep(0.5)
            
            # Verify password
            if self.verify_password():
                self.logger.info(f"R307 sensor connected successfully on {self.port}")
                return True
            else:
                self.logger.error("Failed to verify password with R307 sensor")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to connect to R307 sensor: {e}")
            return False
    
    def disconnect(self):
        """Close connection with R307 sensor"""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            self.logger.info("R307 sensor disconnected")
    
    def send_command(self, command: int, params: List[int] = None) -> Tuple[bool, int, List[int]]:
        """
        Send command to R307 sensor and receive response
        
        Args:
            command: Command code
            params: Optional parameters
            
        Returns:
            Tuple of (success, response_code, data)
        """
        if not self.serial_conn or not self.serial_conn.is_open:
            return False, R307_RECEIVE_ERROR, []
        
        if params is None:
            params = []
        
        # Build packet
        packet = self._build_packet(command, params)
        
        try:
            # Send packet
            self.serial_conn.write(packet)
            
            # Read response
            response = self._read_response()
            if response:
                success, response_code, data = self._parse_response(response)
                return success, response_code, data
            else:
                return False, R307_RECEIVE_ERROR, []
                
        except Exception as e:
            self.logger.error(f"Error sending command {command:02X}: {e}")
            return False, R307_RECEIVE_ERROR, []
    
    def _build_packet(self, command: int, params: List[int]) -> bytes:
        """Build command packet"""
        length = 2 + len(params)  # Command + checksum + parameters
        
        packet = bytearray()
        packet.append(0xEF)  # Header 1
        packet.append(0x01)  # Header 2
        packet.append((self.address >> 24) & 0xFF)  # Address
        packet.append((self.address >> 16) & 0xFF)
        packet.append((self.address >> 8) & 0xFF)
        packet.append(self.address & 0xFF)
        packet.append(0x01)  # Package type (command)
        packet.append((length >> 8) & 0xFF)  # Length
        packet.append(length & 0xFF)
        packet.append(command)  # Command
        
        # Add parameters
        for param in params:
            packet.append(param)
        
        # Calculate checksum
        checksum = sum(packet[6:])  # Sum from package type to end
        packet.append((checksum >> 8) & 0xFF)
        packet.append(checksum & 0xFF)
        
        return bytes(packet)
    
    def _read_response(self) -> Optional[bytes]:
        """Read response from sensor"""
        try:
            # Read header
            header = self.serial_conn.read(9)
            if len(header) < 9:
                return None
            
            # Check header
            if header[0] != 0xEF or header[1] != 0x01:
                return None
            
            # Get length
            length = (header[7] << 8) | header[8]
            
            # Read remaining data
            data = self.serial_conn.read(length)
            if len(data) < length:
                return None
            
            return header + data
            
        except Exception as e:
            self.logger.error(f"Error reading response: {e}")
            return None
    
    def _parse_response(self, response: bytes) -> Tuple[bool, int, List[int]]:
        """Parse response packet"""
        if len(response) < 12:
            return False, R307_RECEIVE_ERROR, []
        
        # Extract response code and data
        response_code = response[9]
        data = list(response[10:-2])  # Exclude checksum
        
        # Verify checksum
        calculated_checksum = sum(response[6:-2])
        received_checksum = (response[-2] << 8) | response[-1]
        
        if calculated_checksum != received_checksum:
            return False, R307_RECEIVE_ERROR, []
        
        success = response_code == R307_OK
        return success, response_code, data
    
    def verify_password(self) -> bool:
        """Verify password with sensor"""
        success, response_code, _ = self.send_command(R307_CMD_VERIFY_PASSWORD, [
            (self.password >> 24) & 0xFF,
            (self.password >> 16) & 0xFF,
            (self.password >> 8) & 0xFF,
            self.password & 0xFF
        ])
        return success
    
    def get_image(self) -> bool:
        """Capture fingerprint image"""
        success, response_code, _ = self.send_command(R307_CMD_GET_IMAGE)
        return success and response_code == R307_OK
    
    def generate_template(self, buffer_id: int = 1) -> bool:
        """Generate template from captured image"""
        success, response_code, _ = self.send_command(R307_CMD_GENERATE_TEMPLATE, [buffer_id])
        return success and response_code == R307_OK
    
    def search_template(self, buffer_id: int = 1, start_page: int = 0, page_count: int = 1000) -> Tuple[bool, int, int]:
        """
        Search for matching template in database
        
        Returns:
            Tuple of (found, page_id, match_score)
        """
        success, response_code, data = self.send_command(R307_CMD_SEARCH_TEMPLATE, [
            buffer_id, (start_page >> 8) & 0xFF, start_page & 0xFF, page_count
        ])
        
        if success and response_code == R307_OK and len(data) >= 2:
            page_id = (data[0] << 8) | data[1]
            match_score = data[2] if len(data) > 2 else 0
            return True, page_id, match_score
        else:
            return False, 0, 0
    
    def store_template(self, buffer_id: int, page_id: int) -> bool:
        """Store template in database"""
        success, response_code, _ = self.send_command(R307_CMD_STORE_TEMPLATE, [
            buffer_id, (page_id >> 8) & 0xFF, page_id & 0xFF
        ])
        return success and response_code == R307_OK
    
    def load_template(self, page_id: int, buffer_id: int = 1) -> bool:
        """Load template from database to buffer"""
        success, response_code, _ = self.send_command(R307_CMD_LOAD_TEMPLATE, [
            (page_id >> 8) & 0xFF, page_id & 0xFF, buffer_id
        ])
        return success and response_code == R307_OK
    
    def delete_template(self, page_id: int) -> bool:
        """Delete template from database"""
        success, response_code, _ = self.send_command(R307_CMD_DELETE_TEMPLATE, [
            (page_id >> 8) & 0xFF, page_id & 0xFF, 1
        ])
        return success and response_code == R307_OK
    
    def get_template_count(self) -> int:
        """Get number of stored templates"""
        success, response_code, data = self.send_command(R307_CMD_GET_TEMPLATE_COUNT)
        if success and response_code == R307_OK and len(data) >= 2:
            return (data[0] << 8) | data[1]
        return 0
    
    def empty_database(self) -> bool:
        """Clear all templates from database"""
        success, response_code, _ = self.send_command(R307_CMD_EMPTY_DATABASE)
        return success and response_code == R307_OK
    
    def get_system_params(self) -> Optional[dict]:
        """Get system parameters"""
        success, response_code, data = self.send_command(R307_CMD_GET_SYSTEM_PARAMS)
        if success and response_code == R307_OK and len(data) >= 16:
            return {
                'status_register': (data[0] << 8) | data[1],
                'system_id': (data[2] << 8) | data[3],
                'library_size': (data[4] << 8) | data[5],
                'packet_length': (data[6] << 8) | data[7],
                'baud_rate': (data[8] << 8) | data[9],
                'security_level': (data[10] << 8) | data[11],
                'device_address': (data[12] << 24) | (data[13] << 16) | (data[14] << 8) | data[15],
                'packet_size': (data[16] << 8) | data[17] if len(data) > 17 else 0
            }
        return None
    
    def capture_fingerprint(self, max_attempts: int = 3) -> bool:
        """
        Capture fingerprint with retry logic
        
        Args:
            max_attempts: Maximum number of capture attempts
            
        Returns:
            True if successful, False otherwise
        """
        for attempt in range(max_attempts):
            self.logger.info(f"Fingerprint capture attempt {attempt + 1}/{max_attempts}")
            
            # Wait for finger
            if not self.get_image():
                if attempt < max_attempts - 1:
                    time.sleep(1)
                    continue
                else:
                    self.logger.error("Failed to capture fingerprint image")
                    return False
            
            # Generate template
            if self.generate_template():
                self.logger.info("Fingerprint captured and template generated successfully")
                return True
            else:
                self.logger.warning("Failed to generate template, retrying...")
                time.sleep(1)
        
        return False
    
    def enroll_fingerprint(self, user_id: int, max_attempts: int = 3) -> Tuple[bool, str]:
        """
        Enroll new fingerprint
        
        Args:
            user_id: Unique user identifier
            max_attempts: Maximum capture attempts
            
        Returns:
            Tuple of (success, message)
        """
        if not self.capture_fingerprint(max_attempts):
            return False, "Failed to capture fingerprint"
        
        # Check if user already exists
        found, page_id, _ = self.search_template()
        if found:
            return False, f"Fingerprint already exists for user {user_id}"
        
        # Store template
        if self.store_template(1, user_id):
            return True, f"Fingerprint enrolled successfully for user {user_id}"
        else:
            return False, "Failed to store fingerprint template"
    
    def verify_fingerprint(self, user_id: int, max_attempts: int = 3) -> Tuple[bool, str, int]:
        """
        Verify fingerprint against stored template
        
        Args:
            user_id: User ID to verify against
            max_attempts: Maximum capture attempts
            
        Returns:
            Tuple of (success, message, match_score)
        """
        if not self.capture_fingerprint(max_attempts):
            return False, "Failed to capture fingerprint", 0
        
        # Load stored template
        if not self.load_template(user_id, 2):
            return False, f"Template not found for user {user_id}", 0
        
        # Match templates
        success, response_code, data = self.send_command(R307_CMD_MATCH_TEMPLATES)
        if success and response_code == R307_OK:
            match_score = data[0] if data else 0
            return True, "Fingerprint verified successfully", match_score
        else:
            return False, "Fingerprint verification failed", 0
    
    def identify_fingerprint(self, max_attempts: int = 3) -> Tuple[bool, str, int, int]:
        """
        Identify fingerprint against all stored templates
        
        Args:
            max_attempts: Maximum capture attempts
            
        Returns:
            Tuple of (success, message, user_id, match_score)
        """
        if not self.capture_fingerprint(max_attempts):
            return False, "Failed to capture fingerprint", 0, 0
        
        # Search database
        found, page_id, match_score = self.search_template()
        if found:
            return True, f"Fingerprint identified as user {page_id}", page_id, match_score
        else:
            return False, "No matching fingerprint found", 0, 0
