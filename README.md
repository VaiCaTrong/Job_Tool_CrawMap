# 🗺️ Google Maps Crawler Tool

Công cụ crawl dữ liệu từ Google Maps với giao diện đồ họa hiện đại, hỗ trợ crawl đầy đủ thông tin và upload lên Google Sheets.

## ✨ Tính năng

- 🔍 **Tìm kiếm thông minh**: Tự động tìm kiếm và thu thập URLs từ Google Maps
- 📊 **Crawl đầy đủ thông tin**: 
  - Thông tin cơ bản: tên, địa chỉ, điện thoại, website, rating, reviews
  - Thông tin dịch vụ: giá cả, dine-in, takeout, delivery, wifi, parking
  - 3 bình luận đầu tiên với tên và rating
- 🎯 **Lọc theo rating**: Chỉ lấy địa điểm có rating trong khoảng mong muốn
- ☁️ **Upload Google Sheets**: Tự động upload dữ liệu lên Google Sheets
- 🎨 **Giao diện hiện đại**: UI thân thiện, dễ sử dụng
- 🔄 **Đa luồng**: Crawl nhanh chóng với nhiều luồng
- 💾 **Lưu trữ linh hoạt**: Lưu file JSON và upload Sheets

## 🚀 Cài đặt

### 1. Clone repository

```bash
git clone https://github.com/VaiCaTrong/Job_Tool_CrawMap.git
cd Job_Tool_CrawMap
```

### 2. Cài đặt dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 3. Cài đặt Playwright browsers

```bash
playwright install
```

### 4. Setup Google Sheets API (Tùy chọn)

Nếu muốn upload dữ liệu lên Google Sheets:

1. **Tạo Google Cloud Project**:
   - Truy cập [Google Cloud Console](https://console.cloud.google.com/)
   - Tạo project mới hoặc chọn project có sẵn

2. **Enable APIs**:
   - Enable Google Sheets API
   - Enable Google Drive API

3. **Tạo Service Account**:
   - IAM & Admin > Service Accounts > Create Service Account
   - Tạo key JSON và download

4. **Setup credentials**:
   ```bash
   cp credentials.json.template credentials.json
   # Chỉnh sửa credentials.json với thông tin từ file JSON đã download
   ```

5. **Setup sheet config**:
   ```bash
   cp data/sheet_config.json.template data/sheet_config.json
   # Chỉnh sửa với URL Google Sheet của bạn
   ```

6. **Chia sẻ Google Sheet**:
   - Mở Google Sheet
   - Click "Share"
   - Thêm email service account (từ credentials.json)
   - Chọn quyền "Editor"

Chi tiết xem: [SETUP_GOOGLE_SHEETS.md](backend/SETUP_GOOGLE_SHEETS.md)

## 🎮 Sử dụng

### Chạy chương trình chính

```bash
cd backend
python crawler_ui.py
```

### Các tính năng chính:

1. **Nhập thông tin tìm kiếm**:
   - Địa điểm: Hồ Chí Minh, Hà Nội, Đà Nẵng...
   - Thể loại: nhà hàng, quán cà phê, khách sạn...
   - Rating: lọc theo khoảng rating
   - Số lượng: giới hạn số địa điểm crawl

2. **Chọn từ danh sách có sẵn**:
   - Click nút 📋 để chọn từ danh sách 73 tỉnh thành
   - Click nút 📋 để chọn từ danh sách 48+ thể loại

3. **Test chức năng**:
   - 🔍 Kiểm tra kết nối Google Sheets
   - 🧪 Test tìm kiếm Google Maps

4. **Bắt đầu crawl**:
   - Click "▶ BẮT ĐẦU" để bắt đầu
   - Theo dõi tiến trình trong log
   - Click "⏹ DỪNG" để dừng và lưu dữ liệu

### Scripts test riêng lẻ:

```bash
# Test tìm kiếm cơ bản
python test_search.py

# Test crawl với URLs cụ thể  
python test_real_crawl.py

# Test toàn bộ flow
python test_complete_flow.py

# Test upload dữ liệu mẫu
python simple_test.py

# Crawl đầy đủ thông tin
python crawl_full_info.py

# Crawl quán nước HCM (ví dụ)
python crawl_quan_nuoc.py
```

## 📁 Cấu trúc dữ liệu

Mỗi địa điểm được crawl sẽ có các thông tin sau:

### Thông tin cơ bản:
- `name`: Tên địa điểm
- `address`: Địa chỉ đầy đủ
- `phone`: Số điện thoại
- `website`: Website (nếu có)
- `rating`: Điểm đánh giá (1-5)
- `reviews`: Số lượng đánh giá
- `hours`: Giờ mở/đóng cửa

### Thông tin dịch vụ:
- `price_level`: Mức giá (₫, ₫₫, ₫₫₫)
- `dine_in`: Ăn tại chỗ (true/false)
- `takeout`: Mang đi (true/false)
- `delivery`: Giao hàng (true/false)
- `outdoor_seating`: Chỗ ngồi ngoài trời
- `wheelchair_accessible`: Tiếp cận xe lăn
- `wifi`: Có WiFi
- `parking`: Có bãi đỗ xe
- `credit_cards`: Nhận thẻ tín dụng
- `cash_only`: Chỉ nhận tiền mặt
- `plus_code`: Mã Plus Code

### Thông tin reviews (3 bình luận đầu):
- `review_1_name`: Tên người đánh giá 1
- `review_1_rating`: Số sao đánh giá 1
- `review_1_text`: Nội dung đánh giá 1
- `review_2_*`, `review_3_*`: Tương tự cho review 2, 3

## 🛠️ Cấu hình

### File cấu hình:

- `credentials.json`: Google API credentials
- `data/sheet_config.json`: Cấu hình Google Sheet
- `data/categories.json`: Danh sách thể loại
- `data/locations.json`: Danh sách địa điểm
- `data/keyword_translations.json`: Từ khóa đa ngôn ngữ

### Tùy chỉnh:

- Thêm thể loại mới vào `data/categories.json`
- Thêm địa điểm mới vào `data/locations.json`
- Điều chỉnh timeout và delay trong code

## 🐛 Xử lý lỗi

### Lỗi thường gặp:

1. **"Không tìm thấy ô tìm kiếm"**:
   - Google Maps có thể thay đổi giao diện
   - Thử chạy lại sau vài phút
   - Kiểm tra kết nối internet

2. **"Timeout khi crawl"**:
   - URLs quá dài hoặc trang load chậm
   - Tăng timeout trong code
   - Thử với số lượng ít hơn

3. **"Lỗi Google Sheets"**:
   - Kiểm tra file `credentials.json`
   - Đảm bảo đã chia sẻ Sheet với service account
   - Kiểm tra quyền truy cập

4. **"Không crawl được dữ liệu"**:
   - Có thể cần đăng nhập Google Maps thủ công
   - Thử chạy test trước: `python test_search.py`

## 📝 Changelog

### v2.0 (Latest)
- ✅ Sửa lỗi tìm kiếm Google Maps
- ✅ Crawl đầy đủ thông tin như chương trình cũ
- ✅ Thêm 3 bình luận đầu tiên
- ✅ Thêm thông tin dịch vụ chi tiết
- ✅ Cải thiện UI và UX
- ✅ Thêm nhiều script test

### v1.0
- Phiên bản đầu tiên với tính năng cơ bản

## 🤝 Đóng góp

1. Fork repository
2. Tạo branch mới: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Tạo Pull Request

## 📄 License

Dự án này được phân phối dưới MIT License. Xem file `LICENSE` để biết thêm chi tiết.

## 📞 Liên hệ

- GitHub: [@VaiCaTrong](https://github.com/VaiCaTrong)
- Repository: [Job_Tool_CrawMap](https://github.com/VaiCaTrong/Job_Tool_CrawMap)

## ⭐ Support

Nếu dự án này hữu ích, hãy cho một ⭐ để ủng hộ!