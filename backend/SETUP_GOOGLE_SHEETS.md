# Hướng dẫn Setup Google Sheets API

## Bước 1: Tạo Google Cloud Project

1. Truy cập [Google Cloud Console](https://console.cloud.google.com/)
2. Đăng nhập bằng tài khoản Google
3. Tạo project mới:
   - Click "Select a project" > "New Project"
   - Đặt tên project (ví dụ: "Maps Crawler")
   - Click "Create"

## Bước 2: Enable APIs

1. Trong project vừa tạo, vào **APIs & Services** > **Library**
2. Tìm và enable các API sau:
   - **Google Sheets API**
   - **Google Drive API**

## Bước 3: Tạo Service Account

1. Vào **IAM & Admin** > **Service Accounts**
2. Click **Create Service Account**
3. Điền thông tin:
   - Service account name: `maps-crawler`
   - Description: `Service account for Maps Crawler`
4. Click **Create and Continue**
5. Skip phần Grant access (click **Continue**)
6. Skip phần Grant users access (click **Done**)

## Bước 4: Tạo Credentials Key

1. Trong danh sách Service Accounts, click vào service account vừa tạo
2. Vào tab **Keys**
3. Click **Add Key** > **Create new key**
4. Chọn **JSON** format
5. Click **Create**
6. File JSON sẽ được download tự động

## Bước 5: Setup Credentials

1. Đổi tên file JSON thành `credentials.json`
2. Copy file vào thư mục `backend/`
3. Đảm bảo file có cấu trúc như sau:

```json
{
  "type": "service_account",
  "project_id": "your-project-id",
  "private_key_id": "...",
  "private_key": "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n",
  "client_email": "maps-crawler@your-project.iam.gserviceaccount.com",
  "client_id": "...",
  "auth_uri": "https://accounts.google.com/o/oauth2/auth",
  "token_uri": "https://oauth2.googleapis.com/token",
  "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
  "client_x509_cert_url": "..."
}
```

## Bước 6: Cài đặt Dependencies

```bash
cd backend
pip install -r requirements.txt
```

## Bước 7: Test Setup

```bash
python google_sheets_writer.py
```

Nếu thành công, bạn sẽ thấy:
- ✅ Xác thực thành công
- ✅ Đã tạo sheet mới
- 🔗 URL của Google Sheet

## Bước 8: Chạy Crawler với Google Sheets

```bash
python crawl_to_sheets.py
```

## Cấu trúc dữ liệu trong Google Sheets

| ID | Tên địa điểm | Thể loại | Query tìm kiếm | Đánh giá | Số lượng đánh giá | Địa chỉ | Số điện thoại | Website | Giờ mở cửa | Thời gian crawl | Index |
|----|--------------|----------|----------------|----------|-------------------|---------|---------------|---------|------------|-----------------|-------|
| place_123 | Quán Nước ABC | Quán nước | quán nước Hồ Chí Minh | 4.5 | 100 | 123 Nguyễn Huệ | 0901234567 | abc.com | 7:00-22:00 | 2026-03-26T10:30:00 | 1 |

## Troubleshooting

### Lỗi "Permission denied"
- Đảm bảo đã enable Google Sheets API và Google Drive API
- Kiểm tra file credentials.json có đúng format không

### Lỗi "Quota exceeded"
- Google Sheets API có giới hạn 100 requests/100 seconds/user
- Script đã có delay để tránh vượt quota

### Lỗi "Sheet not found"
- Script sẽ tự động tạo sheet mới nếu không tìm thấy
- Hoặc cung cấp URL sheet có sẵn

## Lưu ý bảo mật

- **KHÔNG** commit file `credentials.json` lên Git
- File này chứa private key, cần bảo mật tuyệt đối
- Thêm `credentials.json` vào `.gitignore`

## Giới hạn

- Google Sheets API: 100 requests/100 seconds/user
- Mỗi sheet tối đa 10 triệu cells
- Mỗi request tối đa 1000 rows