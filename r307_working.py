"""
Working R307 Sensor Integration for Web Interface
Based on the scanbmp.py that successfully works with your sensor
"""

import os
import time
import ctypes
from ctypes import byref, c_int, c_uint, c_ubyte, c_char_p, c_void_p
import logging

# ===== R307 Configuration =====
DLL_NAME = "SynoAPIEx.dll"
DEFAULT_ADDR = 0xFFFFFFFF
TIMEOUT_SECONDS = 30

# ===== Types & constants =====
HANDLE = c_void_p
DEVICE_USB, DEVICE_COM, DEVICE_UDISK = 0, 1, 2
PS_OK, PS_COMM_ERR, PS_NO_FINGER = 0x00, 0x01, 0x02
IMAGE_X, IMAGE_Y = 256, 288
IMAGE_BYTES = IMAGE_X * IMAGE_Y

class R307WorkingSensor:
    def __init__(self):
        self.dll = None
        self.handle = None
        self.logger = logging.getLogger(__name__)
        self._load_dll()
        self._setup_functions()
    
    def _load_dll(self):
        """Load the R307 DLL"""
        try:
            # Look for DLL in parent directory
            here = os.path.dirname(os.path.abspath(__file__))
            parent_dir = os.path.dirname(here)
            dll_path = os.path.join(parent_dir, DLL_NAME)
            
            if os.path.isfile(dll_path):
                self.dll = ctypes.WinDLL(dll_path)
                self.logger.info(f"Loaded DLL from: {dll_path}")
            else:
                # Try current directory
                self.dll = ctypes.WinDLL(DLL_NAME)
                self.logger.info(f"Loaded DLL from current directory")
                
        except OSError as e:
            raise SystemExit(f"Failed to load {DLL_NAME}: {e}")
    
    def _setup_functions(self):
        """Setup DLL function signatures"""
        # Function signatures
        self.dll.PSOpenDeviceEx.argtypes = [ctypes.POINTER(HANDLE), c_int, c_int, c_int, c_int, c_int]
        self.dll.PSOpenDeviceEx.restype = c_int
        
        self.dll.PSAutoOpen.argtypes = [ctypes.POINTER(HANDLE), ctypes.POINTER(c_int), c_int, c_uint, c_int]
        self.dll.PSAutoOpen.restype = c_int
        
        self.dll.PSGetUSBDevNum.argtypes = [ctypes.POINTER(c_int)]
        self.dll.PSGetUSBDevNum.restype = c_int
        
        self.dll.PSGetUDiskNum.argtypes = [ctypes.POINTER(c_int)]
        self.dll.PSGetUDiskNum.restype = c_int
        
        self.dll.PSCloseDeviceEx.argtypes = [HANDLE]
        self.dll.PSCloseDeviceEx.restype = c_int
        
        self.dll.PSGetImage.argtypes = [HANDLE, c_int]
        self.dll.PSGetImage.restype = c_int
        
        self.dll.PSUpImage.argtypes = [HANDLE, c_int, ctypes.POINTER(c_ubyte), ctypes.POINTER(c_int)]
        self.dll.PSUpImage.restype = c_int
        
        self.dll.PSImgData2BMP.argtypes = [ctypes.POINTER(c_ubyte), c_char_p]
        self.dll.PSImgData2BMP.restype = c_int
        
        self.dll.PSErr2Str.argtypes = [c_int]
        self.dll.PSErr2Str.restype = ctypes.c_char_p
    
    def err_text(self, code: int) -> str:
        """Convert error code to text"""
        s = self.dll.PSErr2Str(code)
        return s.decode(errors="ignore") if s else f"Error 0x{code:02X}"
    
    def connect(self) -> bool:
        """Connect to R307 sensor"""
        try:
            # Try PSAutoOpen first
            h = HANDLE()
            dtype = c_int(-1)
            rc = self.dll.PSAutoOpen(byref(h), byref(dtype), DEFAULT_ADDR, 0, 1)
            
            if rc == PS_OK and h:
                self.handle = h
                mode = "USB" if dtype.value == DEVICE_USB else ("COM" if dtype.value == DEVICE_COM else f"type={dtype.value}")
                self.logger.info(f"R307 sensor connected successfully in {mode} mode")
                return True
            else:
                self.logger.error(f"PSAutoOpen failed: {self.err_text(rc)}")
                return False
                
        except Exception as e:
            self.logger.error(f"Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from sensor"""
        if self.handle:
            self.dll.PSCloseDeviceEx(self.handle)
            self.handle = None
            self.logger.info("R307 sensor disconnected")
    
    def capture_fingerprint(self, max_attempts: int = 3) -> tuple[bool, str, bytes]:
        """
        Capture fingerprint image
        
        Returns:
            Tuple of (success, message, image_data)
        """
        if not self.handle:
            return False, "Sensor not connected", b""
        
        try:
            # Wait for finger and capture
            t0 = time.time()
            while True:
                rc = self.dll.PSGetImage(self.handle, DEFAULT_ADDR)
                if rc == PS_OK:
                    break
                if rc == PS_NO_FINGER:
                    if time.time() - t0 > TIMEOUT_SECONDS:
                        return False, "No finger detected within timeout", b""
                    time.sleep(0.15)
                    continue
                return False, f"PSGetImage failed: {self.err_text(rc)}", b""
            
            # Get image data
            img_buf = (c_ubyte * IMAGE_BYTES)()
            img_len = c_int(IMAGE_BYTES)
            rc = self.dll.PSUpImage(self.handle, DEFAULT_ADDR, img_buf, byref(img_len))
            
            if rc != PS_OK:
                return False, f"PSUpImage failed: {self.err_text(rc)}", b""
            
            image_data = bytes(bytearray(img_buf)[:img_len.value])
            return True, "Fingerprint captured successfully", image_data
            
        except Exception as e:
            return False, f"Capture failed: {e}", b""
    
    def save_fingerprint_image(self, image_data: bytes, filename: str) -> bool:
        """Save fingerprint image as BMP"""
        try:
            buf = (c_ubyte * len(image_data)).from_buffer_copy(image_data)
            rc = self.dll.PSImgData2BMP(buf, filename.encode("utf-8"))
            return rc == PS_OK
        except Exception as e:
            self.logger.error(f"Save image failed: {e}")
            return False
    
    def get_sensor_status(self) -> dict:
        """Get sensor status information"""
        if not self.handle:
            return {"connected": False, "message": "Sensor not connected"}
        
        try:
            # Get USB device count
            usb_n = c_int(0)
            usb_count = 0
            if self.dll.PSGetUSBDevNum(byref(usb_n)) == PS_OK:
                usb_count = usb_n.value
            
            # Get UDisk count
            udisk_n = c_int(0)
            udisk_count = 0
            if self.dll.PSGetUDiskNum(byref(udisk_n)) == PS_OK:
                udisk_count = udisk_n.value
            
            return {
                "connected": True,
                "usb_devices": usb_count,
                "udisk_devices": udisk_count,
                "message": "Sensor connected and ready"
            }
        except Exception as e:
            return {"connected": False, "message": f"Status check failed: {e}"}
