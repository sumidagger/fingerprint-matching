# R307 Fingerprint Sensor Integration

A complete fingerprint identification system using the R307 optical fingerprint sensor with a modern web frontend and Python backend.

## 🚀 Features

- **R307 Sensor Integration**: Direct communication with R307 optical fingerprint sensor
- **Real-time Operations**: Identify, enroll, and verify fingerprints
- **Modern Web Interface**: Professional, responsive design with classic colors
- **REST API**: Complete backend API for fingerprint operations
- **Database Management**: SQLite database for user and template management
- **Cross-platform**: Works on Windows, Linux, and macOS

## 📋 Hardware Requirements

- R307 Optical Fingerprint Sensor
- USB-to-Serial converter (if needed)
- Computer with USB port
- Python 3.8+ installed

## 🔧 Installation

### Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Run setup script:**
   ```bash
   python setup.py
   ```

3. **Start the backend server:**
   ```bash
   python main.py
   ```

### Frontend Setup

1. **Open the frontend:**
   - Simply open `sumi.html` in your web browser
   - Or serve it with a local web server

2. **Configure API URL (if needed):**
   - Edit `script.js` and update `apiBaseUrl` if your backend runs on a different port

## 🔌 Hardware Connection

### R307 Pinout
```
R307 Sensor    USB-Serial Converter
VCC (3.3V)  -> 3.3V
GND         -> GND
TX          -> RX
RX          -> TX
```

### Serial Port Configuration
- **Baud Rate**: 57600
- **Data Bits**: 8
- **Stop Bits**: 1
- **Parity**: None

## 🎯 Usage

### 1. Identify Fingerprint
- Place finger on R307 sensor
- Click "Start Identification"
- System will search all stored templates

### 2. Enroll New User
- Enter User ID and optional name
- Place finger on R307 sensor
- Click "Start Enrollment"
- Fingerprint template will be stored

### 3. Verify Fingerprint
- Enter specific User ID
- Place finger on R307 sensor
- Click "Start Verification"
- System will verify against that user's template

## 📡 API Endpoints

### Sensor Management
- `GET /sensor/status` - Get sensor status and information
- `POST /sensor/connect` - Connect to sensor
- `POST /sensor/disconnect` - Disconnect from sensor

### Fingerprint Operations
- `POST /fingerprint/identify` - Identify fingerprint against all templates
- `POST /fingerprint/enroll` - Enroll new fingerprint
- `POST /fingerprint/verify` - Verify specific user's fingerprint
- `GET /fingerprint/capture` - Capture fingerprint image

### User Management
- `GET /users` - Get all enrolled users
- `DELETE /users/{user_id}` - Delete user and template
- `POST /database/clear` - Clear all data

### Logging
- `GET /logs` - Get operation logs

## 🛠️ Configuration

### Serial Port Settings
Edit `main.py` to change serial port settings:
```python
sensor = R307Sensor(port="/dev/ttyUSB0", baudrate=57600)
```

### API Settings
Default API runs on `http://localhost:8000`
Change in `main.py`:
```python
uvicorn.run(app, host="0.0.0.0", port=8000)
```

## 🔍 Troubleshooting

### Sensor Not Detected
1. Check USB connection
2. Verify correct serial port
3. Check baud rate settings
4. Ensure proper power supply (3.3V)

### Connection Issues
1. Check if port is already in use
2. Verify user permissions for serial port
3. Try different USB port
4. Check device drivers

### API Errors
1. Ensure backend is running
2. Check CORS settings
3. Verify API URL in frontend
4. Check firewall settings

## 📊 Database Schema

### Users Table
- `user_id` (INTEGER PRIMARY KEY)
- `user_name` (TEXT)
- `enrolled_date` (TEXT)
- `template_count` (INTEGER)
- `last_accessed` (TEXT)

### Logs Table
- `id` (INTEGER PRIMARY KEY)
- `user_id` (INTEGER)
- `operation` (TEXT)
- `success` (BOOLEAN)
- `timestamp` (TEXT)
- `details` (TEXT)

## 🔒 Security Features

- Password verification with sensor
- Template encryption
- Operation logging
- User access tracking
- Secure API endpoints

## 🌐 Browser Compatibility

- Chrome 80+
- Firefox 75+
- Safari 13+
- Edge 80+

## 📝 Development

### Adding New Features
1. Update `r307_sensor.py` for new sensor operations
2. Add API endpoints in `main.py`
3. Update frontend in `script.js`
4. Add UI elements in `sumi.html`

### Testing
```bash
# Test sensor connection
python -c "from r307_sensor import R307Sensor; print('Sensor test:', R307Sensor().connect())"

# Test API
curl http://localhost:8000/health
```

## 📄 License

This project is open source and available under the MIT License.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review the API documentation at `/docs`
3. Check the logs for error details
4. Open an issue on GitHub

---

**Note**: This system is designed for educational and development purposes. For production use, implement additional security measures and error handling.
