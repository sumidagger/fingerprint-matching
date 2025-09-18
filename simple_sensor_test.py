#!/usr/bin/env python3
"""
Simple R307 Sensor Test using our custom implementation
This will work without the official DLL
"""

import serial
import time
import sys

def find_com_ports():
    """Find available COM ports on Windows"""
    import serial.tools.list_ports
    ports = []
    for port in serial.tools.list_ports.comports():
        ports.append(port.device)
    return ports

def test_sensor_on_port(port):
    """Test if R307 sensor is connected to this port"""
    try:
        # Try to connect to the sensor
        ser = serial.Serial(port, 57600, timeout=1)
        time.sleep(0.5)  # Wait for sensor to initialize
        
        # Try to send a simple command (get system parameters)
        # This is a basic test to see if the sensor responds
        command = bytes([0xEF, 0x01, 0xFF, 0xFF, 0xFF, 0xFF, 0x01, 0x00, 0x03, 0x0F, 0x00, 0x11])
        ser.write(command)
        
        # Try to read response
        response = ser.read(12)  # Expected response length
        ser.close()
        
        if len(response) >= 9 and response[0] == 0xEF and response[1] == 0x01:
            return True, "Sensor responded successfully"
        else:
            return False, "No valid response from sensor"
            
    except Exception as e:
        return False, f"Connection failed: {str(e)}"

def main():
    print("=== R307 Sensor Test (Custom Implementation) ===")
    print()
    
    # Find available COM ports
    print("1. Scanning for COM ports...")
    ports = find_com_ports()
    
    if not ports:
        print("❌ No COM ports found")
        print("   Make sure your R307 sensor is connected and drivers are installed")
        return
    
    print(f"   Found {len(ports)} COM port(s): {', '.join(ports)}")
    print()
    
    # Test each port
    print("2. Testing each COM port...")
    working_ports = []
    
    for port in ports:
        print(f"   Testing {port}...", end=" ")
        success, message = test_sensor_on_port(port)
        
        if success:
            print(f"✅ {message}")
            working_ports.append(port)
        else:
            print(f"❌ {message}")
    
    print()
    
    # Results
    if working_ports:
        print("=== SUCCESS ===")
        print(f"✅ R307 sensor found on: {', '.join(working_ports)}")
        print("   Your sensor is working! You can now use the web interface.")
    else:
        print("=== NO SENSOR FOUND ===")
        print("❌ R307 sensor not found on any COM port")
        print()
        print("Troubleshooting:")
        print("1. Make sure the sensor is connected via USB")
        print("2. Install USB-to-Serial drivers if needed")
        print("3. Check Device Manager for COM ports")
        print("4. Try different USB ports")

if __name__ == "__main__":
    main()
