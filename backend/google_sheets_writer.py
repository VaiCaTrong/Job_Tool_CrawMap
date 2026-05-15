"""
Google Sheets Writer
Ghi dữ liệu crawl vào Google Sheets
"""

import gspread
from google.oauth2.service_account import Credentials
import json
from datetime import datetime
import os
import re

class GoogleSheetsWriter:
    def __init__(self, credentials_file=None, sheet_name="Maps Crawl Data"):
        """
        Khởi tạo Google Sheets Writer
        
        Args:
            credentials_file: Đường dẫn đến file credentials JSON
            sheet_name: Tên sheet để ghi dữ liệu
        """
        self.credentials_file = credentials_file
        self.sheet_name = sheet_name
        self.client = None
        self.sheet = None
        
        # Scope cần thiết cho Google Sheets API
        self.scopes = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]
    
    def authenticate(self):
        """Xác thực với Google Sheets API"""
        try:
            if self.credentials_file and os.path.exists(self.credentials_file):
                # Sử dụng service account credentials
                creds = Credentials.from_service_account_file(
                    self.credentials_file, 
                    scopes=self.scopes
                )
                self.client = gspread.authorize(creds)
                print("✅ Xác thực thành công với service account")
                return True
            else:
                print("❌ Không tìm thấy file credentials")
                print("📋 Hướng dẫn setup:")
                print("1. Truy cập https://console.cloud.google.com/")
                print("2. Tạo project mới hoặc chọn project có sẵn")
                print("3. Enable Google Sheets API và Google Drive API")
                print("4. Tạo Service Account và download credentials JSON")
                print("5. Đặt file credentials vào backend/credentials.json")
                return False
                
        except Exception as e:
            print(f"❌ Lỗi xác thực: {e}")
            return False
    
    def create_or_open_sheet(self, sheet_url=None, worksheet_name=None):
        """Tạo hoặc mở Google Sheet"""
        try:
            if sheet_url:
                # Mở spreadsheet từ URL
                spreadsheet = self.client.open_by_url(sheet_url)
                
                # Neu co worksheet_name, mo worksheet do
                if worksheet_name:
                    try:
                        self.sheet = spreadsheet.worksheet(worksheet_name)
                        print(f"✅ Đã mở worksheet: {worksheet_name}")
                    except:
                        # Neu chua co, tao moi
                        self.sheet = spreadsheet.add_worksheet(title=worksheet_name, rows=1000, cols=20)
                        print(f"✅ Đã tạo worksheet mới: {worksheet_name}")
                else:
                    self.sheet = spreadsheet.sheet1
                    print(f"✅ Đã mở sheet từ URL")
                
                # Setup headers
                self.setup_headers()
                return True
            else:
                # Tạo sheet mới
                try:
                    spreadsheet = self.client.create(self.sheet_name)
                    self.sheet = spreadsheet.sheet1
                    
                    # Chia sẻ sheet (optional)
                    spreadsheet.share('', perm_type='anyone', role='writer')
                    
                    print(f"✅ Đã tạo sheet mới: {self.sheet_name}")
                    print(f"🔗 URL: {spreadsheet.url}")
                    
                    # Setup headers
                    self.setup_headers()
                    return True
                    
                except Exception as e:
                    print(f"⚠️ Không thể tạo sheet mới: {e}")
                    # Thử mở sheet có sẵn
                    self.sheet = self.client.open(self.sheet_name).sheet1
                    print(f"✅ Đã mở sheet có sẵn: {self.sheet_name}")
                    
                    # Setup headers
                    self.setup_headers()
                    return True
            
        except Exception as e:
            print(f"❌ Lỗi khi tạo/mở sheet: {e}")
            return False
    
    def setup_headers(self):
        """Thiết lập tiêu đề cột"""
        headers = [
            'ID (URL)',
            'Tên địa điểm',
            'Rating',
            'Reviews',
            'Địa chỉ',
            'Quận/Huyện',
            'Mã bưu chính',
            'Phone',
            'Website',
            'Giờ mở cửa',
            'Mức giá',
            'Ăn tại chỗ',
            'Mang đi',
            'Giao hàng',
            'Chỗ ngồi ngoài trời',
            'Xe lăn',
            'WiFi',
            'Bãi đỗ xe',
            'Thẻ tín dụng',
            'Chỉ tiền mặt',
            'Điểm nổi bật',
            'Mô tả',
            'Plus Code',
            'Comment_1_Tên',
            'Comment_1_Số sao',
            'Comment_1_Nội dung',
            'Comment_1_Hình ảnh',
            'Comment_2_Tên',
            'Comment_2_Số sao',
            'Comment_2_Nội dung',
            'Comment_2_Hình ảnh',
            'Comment_3_Tên',
            'Comment_3_Số sao',
            'Comment_3_Nội dung',
            'Comment_3_Hình ảnh',
            'Điểm chất lượng',
            'Mức tin cậy',
            'Điểm đầy đủ',
            'Điểm tổng',
            'Thể loại',
            'Thời gian crawl'
        ]
        
        try:
            # Kiểm tra xem đã có header chưa
            existing_headers = self.sheet.row_values(1)
            
            if not existing_headers or existing_headers != headers:
                # Ghi header
                self.sheet.update('A1', [headers])
                
                # Format header (mo rong den cot AO)
                self.sheet.format('A1:AO1', {
                    'backgroundColor': {'red': 0.2, 'green': 0.6, 'blue': 1.0},
                    'textFormat': {'bold': True, 'foregroundColor': {'red': 1, 'green': 1, 'blue': 1}}
                })
                
                print("✅ Đã thiết lập tiêu đề cột")
            else:
                print("✅ Tiêu đề cột đã tồn tại")
                
            return True
            
        except Exception as e:
            print(f"❌ Lỗi khi thiết lập header: {e}")
            return False
    
    def clean_text_for_sheets(self, text):
        """
        Làm sạch text để lưu vào Google Sheets - loại bỏ icons và ký tự đặc biệt
        Hỗ trợ: Tiếng Việt, Tiếng Anh, Tiếng Khmer, Tiếng Thái
        """
        if not text or text == '':
            return ''
        
        try:
            import re
            
            # Regex hỗ trợ nhiều ngôn ngữ:
            # - \x00-\x7F: ASCII cơ bản (A-Z, 0-9, dấu câu)
            # - \u00C0-\u024F: Latin mở rộng (tiếng Việt có dấu)
            # - \u1E00-\u1EFF: Latin bổ sung (tiếng Việt)
            # - \u0E00-\u0E7F: Thai
            # - \u1780-\u17FF: Khmer (Khơ-me)
            # - \u3000-\u303F: Dấu câu CJK
            # - \uFF00-\uFFEF: Halfwidth và Fullwidth
            cleaned = re.sub(r'[^\x00-\x7F\u00C0-\u024F\u1E00-\u1EFF\u0E00-\u0E7F\u1780-\u17FF\u3000-\u303F\uFF00-\uFFEF]+', '', text)
            
            # Loại bỏ khoảng trắng thừa
            cleaned = ' '.join(cleaned.split())
            
            return cleaned.strip()
            
        except Exception as e:
            # Nếu có lỗi, trả về text gốc
            return str(text).strip()
    
    def write_crawl_data(self, crawl_results, query_info):
        """
        Ghi dữ liệu crawl vào sheet với text đã được làm sạch
        
        Args:
            crawl_results: List các địa điểm đã crawl
            query_info: Thông tin query (query, location, category)
        """
        try:
            if not crawl_results:
                print("⚠️ Không có dữ liệu để ghi")
                return False
            
            import math
            
            # Chuẩn bị dữ liệu với text đã được làm sạch
            rows_to_add = []
            
            for place in crawl_results:
                # Tach Ma buu chinh va clean dia chi
                postal_code = ''
                address = place.get('address', '')
                clean_address = address
                
                if address:
                    # Tach ma buu chinh (5-6 chu so)
                    postal_match = re.search(r'\b(\d{5,6})\b', address)
                    if postal_match:
                        postal_code = postal_match.group(1)
                    
                    # Xoa TAT CA cac so 5-6 chu so khoi dia chi
                    clean_address = re.sub(r',?\s*\b\d{5,6}\b,?', '', clean_address)
                    
                    # Xoa "Vietnam" khoi dia chi
                    clean_address = re.sub(r',?\s*Vietnam\s*,?', '', clean_address, flags=re.IGNORECASE)
                    
                    # Lam sach dau phay thua
                    clean_address = re.sub(r',\s*,', ',', clean_address)
                    clean_address = re.sub(r',\s*$', '', clean_address)
                    clean_address = re.sub(r'^\s*,', '', clean_address)
                    clean_address = clean_address.strip()
                
                # Tach Quan/Huyen tu dia chi
                district = ''
                if clean_address:
                    parts = [p.strip() for p in clean_address.split(',')]
                    
                    for part in parts:
                        if re.search(r'Quận\s+\d+|Q\.\s*\d+|Q\d+', part, re.IGNORECASE):
                            district = part
                            break
                        elif re.search(r'Quận\s+[A-Za-zÀ-ỹ]|Huyện\s+[A-Za-zÀ-ỹ]|Thành phố\s+[A-Za-zÀ-ỹ]|TP\.\s*[A-Za-zÀ-ỹ]|Thị xã\s+[A-Za-zÀ-ỹ]', part, re.IGNORECASE):
                            district = part
                            break
                    
                    if not district and len(parts) >= 2:
                        for i in range(len(parts)-1, -1, -1):
                            part = parts[i]
                            if 'Hồ Chí Minh' in part or 'TP.HCM' in part or 'Thành phố' in part or 'Tỉnh' in part or 'Sài Gòn' in part:
                                continue
                            if re.search(r'^\d+', part):
                                continue
                            district = part
                            break
                
                # Tinh diem chat luong
                quality_score = 0
                trust_level = 'Không có dữ liệu'
                
                try:
                    rating_str = str(place.get('rating', '')).strip()
                    reviews_str = str(place.get('reviews', '')).strip()
                    
                    # Loai bo dau phay trong reviews (VD: "1,234" -> "1234")
                    reviews_str = reviews_str.replace(',', '').replace('.', '')
                    
                    if rating_str and reviews_str:
                        rating = float(rating_str)
                        reviews = int(reviews_str)
                        
                        if rating > 0 and reviews > 0:
                            # Cong thuc: rating * (1 + log10(reviews + 1) / 3)
                            quality_score = rating * (1 + math.log10(reviews + 1) / 3)
                            quality_score = round(quality_score, 2)
                            
                            # Xac dinh muc tin cay dua tren so luong reviews
                            if reviews >= 100:
                                trust_level = 'Rất cao'
                            elif reviews >= 50:
                                trust_level = 'Cao'
                            elif reviews >= 20:
                                trust_level = 'Trung bình'
                            else:
                                trust_level = 'Thấp'
                except Exception as e:
                    print(f"  ⚠️ Lỗi tính điểm tin cậy: {e}")
                    quality_score = 0
                    trust_level = 'Không có dữ liệu'
                
                # Tinh diem day du
                score = 0
                max_score = 0
                
                # Thong tin co ban (100 diem)
                if place.get('name'): score += 20
                max_score += 20
                if place.get('rating'): score += 20
                max_score += 20
                if place.get('reviews'): score += 20
                max_score += 20
                if place.get('address'): score += 20
                max_score += 20
                if place.get('phone'): score += 20
                max_score += 20
                
                # Thong tin lien he (20 diem)
                if place.get('website'): score += 10
                max_score += 10
                if place.get('hours'): score += 10
                max_score += 10
                
                # Thong tin gia ca (10 diem)
                if place.get('price_level'): score += 10
                max_score += 10
                
                # Dich vu (40 diem)
                if place.get('dine_in'): score += 5
                max_score += 5
                if place.get('takeout'): score += 5
                max_score += 5
                if place.get('delivery'): score += 5
                max_score += 5
                if place.get('outdoor_seating'): score += 5
                max_score += 5
                if place.get('wheelchair_accessible'): score += 5
                max_score += 5
                if place.get('wifi'): score += 5
                max_score += 5
                if place.get('parking'): score += 5
                max_score += 5
                if place.get('credit_cards'): score += 5
                max_score += 5
                
                # Thong tin khac (30 diem)
                if place.get('cash_only'): score += 5
                max_score += 5
                if place.get('highlights'): score += 10
                max_score += 10
                if place.get('description'): score += 10
                max_score += 10
                if place.get('plus_code'): score += 5
                max_score += 5
                
                # 3 bai review (60 diem - 20 diem/review)
                for i in range(1, 4):
                    # Moi review co 3 thanh phan: name (5), rating (5), text (10)
                    if place.get(f'review{i}_name'): score += 5
                    max_score += 5
                    if place.get(f'review{i}_rating'): score += 5
                    max_score += 5
                    if place.get(f'review{i}_text'): score += 10
                    max_score += 10
                
                completeness_percent = int(score/max_score*100) if max_score > 0 else 0
                completeness_score = f"{score}/{max_score} ({completeness_percent}%)"
                
                # Tinh diem tong
                total_score = 0
                if quality_score > 0:
                    total_score = (quality_score * 0.6) + (completeness_percent / 10 * 0.4)
                    total_score = round(total_score, 2)
                
                row = [
                    place.get('url', ''),
                    self.clean_text_for_sheets(place.get('name', '')),
                    place.get('rating', ''),
                    place.get('reviews', ''),
                    self.clean_text_for_sheets(clean_address),
                    self.clean_text_for_sheets(district),
                    postal_code,
                    self.clean_text_for_sheets(place.get('phone', '')),
                    self.clean_text_for_sheets(place.get('website', '')),
                    self.clean_text_for_sheets(place.get('hours', '')),
                    place.get('price_level', ''),
                    'Có' if place.get('dine_in') else 'Không',
                    'Có' if place.get('takeout') else 'Không',
                    'Có' if place.get('delivery') else 'Không',
                    'Có' if place.get('outdoor_seating') else 'Không',
                    'Có' if place.get('wheelchair_accessible') else 'Không',
                    'Có' if place.get('wifi') else 'Không',
                    'Có' if place.get('parking') else 'Không',
                    'Có' if place.get('credit_cards') else 'Không',
                    'Có' if place.get('cash_only') else 'Không',
                    self.clean_text_for_sheets(place.get('highlights', '')),
                    self.clean_text_for_sheets(place.get('description', '')),
                    place.get('plus_code', ''),
                    # Comment 1
                    self.clean_text_for_sheets(place.get('review1_name', '')),
                    place.get('review1_rating', ''),
                    self.clean_text_for_sheets(place.get('review1_text', '')),
                    place.get('review1_image', ''),
                    # Comment 2
                    self.clean_text_for_sheets(place.get('review2_name', '')),
                    place.get('review2_rating', ''),
                    self.clean_text_for_sheets(place.get('review2_text', '')),
                    place.get('review2_image', ''),
                    # Comment 3
                    self.clean_text_for_sheets(place.get('review3_name', '')),
                    place.get('review3_rating', ''),
                    self.clean_text_for_sheets(place.get('review3_text', '')),
                    place.get('review3_image', ''),
                    # Diem chat luong
                    quality_score,
                    trust_level,
                    completeness_score,
                    total_score,
                    self.clean_text_for_sheets(query_info.get('category', query_info.get('query', ''))),
                    place.get('crawled_at', datetime.now().isoformat())
                ]
                rows_to_add.append(row)
            
            # Tìm dòng trống đầu tiên
            all_values = self.sheet.get_all_values()
            next_row = len(all_values) + 1
            
            # Ghi dữ liệu (mo rong den cot AO)
            if rows_to_add:
                range_name = f'A{next_row}:AO{next_row + len(rows_to_add) - 1}'
                self.sheet.update(range_name, rows_to_add)
                
                print(f"✅ Đã ghi {len(rows_to_add)} địa điểm vào sheet")
                print(f"📊 Dòng {next_row} đến {next_row + len(rows_to_add) - 1}")
                
                return True
            
        except Exception as e:
            print(f"❌ Lỗi khi ghi dữ liệu: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_sheet_url(self):
        """Lấy URL của sheet"""
        try:
            if self.sheet:
                return self.sheet.spreadsheet.url
        except:
            return None

# Hàm tiện ích để ghi dữ liệu từ file JSON
def write_json_to_sheets(json_file, credentials_file=None, sheet_url=None):
    """
    Ghi dữ liệu từ file JSON vào Google Sheets
    
    Args:
        json_file: Đường dẫn file JSON chứa kết quả crawl
        credentials_file: File credentials Google API
        sheet_url: URL của sheet (nếu có)
    """
    print(f"📊 Bắt đầu ghi dữ liệu từ {json_file} vào Google Sheets...")
    
    # Đọc dữ liệu JSON
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Lỗi đọc file JSON: {e}")
        return False
    
    # Khởi tạo writer
    writer = GoogleSheetsWriter(credentials_file)
    
    # Xác thực
    if not writer.authenticate():
        return False
    
    # Tạo/mở sheet
    if not writer.create_or_open_sheet(sheet_url):
        return False
    
    # Thiết lập header
    if not writer.setup_headers():
        return False
    
    # Ghi từng query
    total_written = 0
    for query_key, query_data in data.items():
        if 'results' in query_data and query_data['results']:
            print(f"\n📝 Ghi dữ liệu cho query: {query_key}")
            
            # Tách query và location
            parts = query_key.split(' ')
            query_info = {
                'query': parts[0] if parts else query_key,
                'location': ' '.join(parts[1:]) if len(parts) > 1 else '',
                'category': parts[0] if parts else query_key
            }
            
            success = writer.write_crawl_data(query_data['results'], query_info)
            if success:
                total_written += len(query_data['results'])
    
    print(f"\n🎉 HOÀN THÀNH!")
    print(f"📊 Tổng số địa điểm đã ghi: {total_written}")
    
    sheet_url = writer.get_sheet_url()
    if sheet_url:
        print(f"🔗 URL Google Sheet: {sheet_url}")
    
    return True

# Test function
def test_sheets_integration():
    """Test tích hợp Google Sheets"""
    
    # Tạo dữ liệu test
    test_data = {
        "quán nước Hồ Chí Minh": {
            "total_found": 2,
            "results": [
                {
                    "id": "test_1",
                    "name": "Quán Nước Ngon",
                    "rating": "4.5",
                    "reviews": "100",
                    "address": "123 Nguyễn Huệ, Q1, TP.HCM",
                    "phone": "0901234567",
                    "website": "N/A",
                    "hours": "7:00-22:00",
                    "category": "Quán nước",
                    "crawled_at": datetime.now().isoformat(),
                    "index": 1
                },
                {
                    "id": "test_2", 
                    "name": "Cafe Sài Gòn",
                    "rating": "4.2",
                    "reviews": "85",
                    "address": "456 Lê Lợi, Q1, TP.HCM",
                    "phone": "N/A",
                    "website": "cafesaigon.com",
                    "hours": "6:00-23:00",
                    "category": "Quán nước",
                    "crawled_at": datetime.now().isoformat(),
                    "index": 2
                }
            ],
            "timestamp": datetime.now().isoformat()
        }
    }
    
    # Lưu test data
    with open('test_data.json', 'w', encoding='utf-8') as f:
        json.dump(test_data, f, ensure_ascii=False, indent=2)
    
    # Test ghi vào sheets
    return write_json_to_sheets('test_data.json', 'credentials.json')

if __name__ == "__main__":
    print("🔗 GOOGLE SHEETS INTEGRATION TEST")
    print("="*50)
    
    # Kiểm tra file credentials
    if os.path.exists('credentials.json'):
        print("✅ Tìm thấy file credentials.json")
        test_sheets_integration()
    else:
        print("❌ Không tìm thấy file credentials.json")
        print("\n📋 HƯỚNG DẪN SETUP GOOGLE SHEETS API:")
        print("1. Truy cập: https://console.cloud.google.com/")
        print("2. Tạo project mới hoặc chọn project có sẵn")
        print("3. Enable Google Sheets API và Google Drive API")
        print("4. Tạo Service Account:")
        print("   - IAM & Admin > Service Accounts > Create Service Account")
        print("   - Tạo key JSON và download")
        print("5. Đổi tên file thành 'credentials.json' và đặt vào thư mục backend/")
        print("6. Chạy lại script này")