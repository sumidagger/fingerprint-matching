# Frontend Setup Guide

## 🚀 Quick Start (No Live Server Required)

### Option 1: Start Frontend Only
```bash
# Using Python script
python start_frontend.py

# Or using batch file (Windows)
start_frontend.bat

# Or using PowerShell (Windows)
.\start_frontend.ps1
```

### Option 2: Start Both Backend and Frontend
```bash
python start_app.py
```

## 🌐 Access URLs

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Main App**: http://localhost:3000/index.html
- **Alternative UI**: http://localhost:3000/sumi.html

## 📁 File Structure

```
fingerprint-app/
├── start_frontend.py      # Frontend server script
├── start_frontend.bat     # Windows batch file
├── start_frontend.ps1     # PowerShell script
├── start_app.py          # Combined server script
├── index.html            # Main frontend
├── sumi.html             # Alternative frontend
├── style.css             # Styles
├── script.js             # JavaScript
└── backend/
    └── main.py           # Backend API server
```

## 🔧 Configuration

### Ports
- **Frontend**: Port 3000 (configurable in `start_frontend.py`)
- **Backend**: Port 8000 (configurable in `backend/main.py`)

### CORS
The frontend server includes CORS headers to allow communication with the backend API.

## 🛠️ Troubleshooting

### Port Already in Use
If port 3000 is busy, edit `start_frontend.py` and change:
```python
PORT = 3000  # Change to 3001, 3002, etc.
```

### Python Not Found
Make sure Python is installed and in your PATH:
```bash
python --version
# or
python3 --version
```

### Backend Connection Issues
Ensure the backend is running on port 8000:
```bash
cd backend
python main.py
```

## 📋 Features

✅ **No Live Server Required** - Uses Python's built-in HTTP server
✅ **CORS Enabled** - Allows frontend-backend communication
✅ **Multiple Start Options** - Python, Batch, PowerShell scripts
✅ **Auto File Listing** - Shows available HTML files
✅ **Error Handling** - Clear error messages and troubleshooting

## 🎯 Usage

1. **Start Backend**: `cd backend && python main.py`
2. **Start Frontend**: `python start_frontend.py`
3. **Open Browser**: Navigate to http://localhost:3000/index.html
4. **Use App**: The frontend will communicate with the backend API automatically

## 🔄 Development

To modify the frontend:
1. Edit HTML/CSS/JS files
2. Refresh browser (no restart needed)
3. Backend changes require server restart
