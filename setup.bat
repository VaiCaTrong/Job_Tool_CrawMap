@echo off
chcp 65001 >nul
echo ========================================
echo   SGT CRAWLMAP - SETUP ENVIRONMENT
echo ========================================
echo.

REM Kiểm tra Python
echo 🔍 Kiểm tra Python...
python --version
if %errorlevel% neq 0 (
    echo.
    echo ❌ PYTHON CHƯA ĐƯỢC CÀI ĐẶT!
    echo.
    echo 📥 Vui lòng:
    echo    1. Tải Python từ: https://python.org
    echo    2. Khi cài đặt, NHỚ TICK "Add Python to PATH"
    echo    3. Khởi động lại máy tính
    echo    4. Chạy lại file này
    echo.
    pause
    exit /b 1
)

echo ✅ Python OK
echo.

REM Upgrade pip
echo 🔄 Nâng cấp pip...
python -m pip install --upgrade pip --no-cache-dir

REM Cài đặt thư viện
echo.
echo 📦 Đang cài đặt thư viện...
echo    (Quá trình này có thể mất 10-15 phút)
echo.

python -m pip install --no-cache-dir flask==3.0.0
python -m pip install --no-cache-dir flask-cors==4.0.0
python -m pip install --no-cache-dir requests==2.31.0
python -m pip install --no-cache-dir playwright==1.40.0
python -m pip install --no-cache-dir gspread==5.12.0
python -m pip install --no-cache-dir google-auth==2.23.4
python -m pip install --no-cache-dir google-auth-oauthlib==1.1.0
python -m pip install --no-cache-dir google-auth-httplib2==0.1.1

REM Cài đặt Playwright browsers
echo.
echo 🌐 Đang cài đặt Playwright browsers...
echo    (Quá trình này có thể mất 5-10 phút)
echo.
python -m playwright install chromium

echo.
echo ✅ CÀI ĐẶT HOÀN THÀNH!
echo.
echo 📋 Bước tiếp theo:
echo    1. Chạy file "start.bat" để khởi động ứng dụng
echo    2. Hoặc nhấp đúp vào "start.bat"
echo.
pause