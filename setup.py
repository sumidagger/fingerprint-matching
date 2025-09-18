#!/usr/bin/env python3
"""
Setup script for R307 Fingerprint Sensor Backend
"""

import subprocess
import sys
import os
import serial.tools.list_ports

def install_requirements():
    """Install required Python packages"""
    print("Installing Python requirements...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Requirements installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install requirements: {e}")
        return False

def detect_serial_ports():
    """Detect available serial ports"""
    print("\nDetecting available serial ports...")
    ports = serial.tools.list_ports.comports()
    
    if not ports:
        print("❌ No serial ports found")
        return []
    
    print("Available serial ports:")
    for i, port in enumerate(ports):
        print(f"  {i+1}. {port.device} - {port.description}")
    
    return [port.device for port in ports]

def create_config():
    """Create configuration file"""
    print("\nCreating configuration...")
    
    ports = detect_serial_ports()
    default_port = ports[0] if ports else "/dev/ttyUSB0"
    
    config = f"""# R307 Fingerprint Sensor Configuration
SERIAL_PORT = "{default_port}"
BAUD_RATE = 57600
API_HOST = "0.0.0.0"
API_PORT = 8000
DATABASE_PATH = "fingerprint_database.db"
LOG_LEVEL = "INFO"
"""
    
    with open("config.py", "w") as f:
        f.write(config)
    
    print(f"✅ Configuration created with default port: {default_port}")
    return default_port

def test_sensor_connection(port):
    """Test R307 sensor connection"""
    print(f"\nTesting sensor connection on {port}...")
    
    try:
        from r307_sensor import R307Sensor
        sensor = R307Sensor(port=port)
        
        if sensor.connect():
            print("✅ Sensor connected successfully")
            template_count = sensor.get_template_count()
            print(f"   Templates in database: {template_count}")
            sensor.disconnect()
            return True
        else:
            print("❌ Failed to connect to sensor")
            return False
            
    except Exception as e:
        print(f"❌ Error testing sensor: {e}")
        return False

def main():
    """Main setup function"""
    print("🔧 R307 Fingerprint Sensor Backend Setup")
    print("=" * 50)
    
    # Install requirements
    if not install_requirements():
        return False
    
    # Create configuration
    port = create_config()
    
    # Test sensor connection
    if port:
        test_sensor_connection(port)
    
    print("\n" + "=" * 50)
    print("✅ Setup completed!")
    print("\nTo start the backend server:")
    print("  python main.py")
    print("\nTo start with specific port:")
    print(f"  python main.py --port {port}")
    print("\nAPI will be available at: http://localhost:8000")
    print("API documentation: http://localhost:8000/docs")
    
    return True

if __name__ == "__main__":
    main()
