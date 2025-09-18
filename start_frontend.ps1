# PowerShell script to start the frontend server
Write-Host "🚀 Starting Fingerprint App Frontend Server..." -ForegroundColor Green
Write-Host ""

try {
    python start_frontend.py
}
catch {
    Write-Host "❌ Error: Python not found or script failed" -ForegroundColor Red
    Write-Host "💡 Make sure Python is installed and in your PATH" -ForegroundColor Yellow
    Write-Host "💡 Or try running: python3 start_frontend.py" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Press any key to continue..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
