@echo off
chcp 65001 >nul
echo ========================================
echo   TẠO FILE ZIP TỐI ƯU CHO ZALO
echo ========================================
echo.

REM Xóa file zip cũ nếu có
if exist "..\SGT.zip" del "..\SGT.zip"

echo 🗂️  Đang tạo file zip tối ưu...
echo    (Chỉ bao gồm các file cần thiết)
echo.

REM Tạo thư mục tạm để copy file
if exist "temp_zip" rmdir /s /q "temp_zip"
mkdir "temp_zip"

REM Copy các file cần thiết
echo 📋 Copy file setup.bat...
copy "setup.bat" "temp_zip\"

echo 📋 Copy file start.bat...
copy "start.bat" "temp_zip\"

echo 📋 Copy file README.md...
copy "README.md" "temp_zip\"

echo 📋 Copy thư mục backend...
mkdir "temp_zip\backend"
copy "backend\*.py" "temp_zip\backend\"
copy "backend\*.json" "temp_zip\backend\"
copy "backend\*.md" "temp_zip\backend\"

REM Copy thư mục data (chỉ file config)
mkdir "temp_zip\backend\data"
copy "backend\data\*.json" "temp_zip\backend\data\"

REM Tạo zip từ thư mục tạm
echo 📦 Đang nén file...
powershell Compress-Archive -Path "temp_zip\*" -DestinationPath "..\SGT.zip" -Force

REM Xóa thư mục tạm
rmdir /s /q "temp_zip"

REM Kiểm tra kích thước file
echo.
echo ✅ Đã tạo file SGT.zip
echo 📁 File nằm ở thư mục cha
echo.
echo 📊 Kích thước file:
powershell "Get-Item '..\SGT.zip' | Select-Object Name, @{Name='Size(MB)';Expression={[math]::Round($_.Length/1MB,2)}}"
echo.
echo 💡 Lưu ý:
echo    - File đã được tối ưu để gửi qua Zalo
echo    - Nếu vẫn lỗi, thử gửi qua Google Drive hoặc email
echo.
pause