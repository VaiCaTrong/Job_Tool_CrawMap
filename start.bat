@echo off
chcp 65001 >nul
echo ========================================
echo   SGT CRAWLMAP - START APPLICATION
echo ========================================
echo.

REM Kiểm tra Python
echo 🔍 Kiểm tra Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python không tìm thấy!
    echo 🔄 Vui lòng chạy setup.bat trước
    echo.
    pause
    exit /b 1
)

REM Kiểm tra thư viện
echo 🔍 Kiểm tra thư viện...
python -c "import tkinter, playwright, flask, gspread" >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Thiếu thư viện!
    echo 🔄 Đang chạy setup tự động...
    echo.
    call setup.bat
    if %errorlevel% neq 0 (
        echo ❌ Setup thất bại!
        pause
        exit /b 1
    )
)

echo ✅ Hệ thống OK
echo.

REM Kiểm tra thư mục backend
if not exist "backend\crawler_ui.py" (
    echo ❌ Không tìm thấy file crawler_ui.py!
    echo 🔄 Vui lòng kiểm tra cấu trúc thư mục
    echo.
    pause
    exit /b 1
)

echo 🚀 Đang khởi động SGT CrawlMap...
echo.
echo 📋 Nếu giao diện không mở:
echo    1. Kiểm tra có lỗi gì trong cửa sổ này
echo    2. Chạy lại setup.bat
echo    3. Khởi động lại máy tính
echo.

REM Chuyển đến thư mục backend và chạy
cd backend
python crawler_ui.py

REM Nếu có lỗi
if %errorlevel% neq 0 (
    echo.
    echo ❌ CÓ LỖI XẢY RA!
    echo.
    echo 🔧 Các bước khắc phục:
    echo    1. Chạy lại setup.bat
    echo    2. Khởi động lại máy tính
    echo    3. Kiểm tra Python đã cài đúng chưa
    echo.
    cd ..
    pause
)