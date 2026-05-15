"""
Test đơn giản - Tạo dữ liệu mẫu và upload lên Google Sheets
"""

import asyncio
import json
import os
from datetime import datetime
from fast_batch_crawler import upload_to_sheets_async

async def test_upload_sample_data():
    """Test upload dữ liệu mẫu lên Google Sheets"""
    
    print("🧪 TEST UPLOAD DỮ LIỆU MẪU")
    print("="*50)
    
    # Tạo dữ liệu mẫu
    sample_data = [
        {
            'name': 'Nhà hàng Ngon',
            'address': '160 Pasteur, Phường 6, Quận 3, Thành phố Hồ Chí Minh',
            'phone': '028 3829 9449',
            'rating': '4.2',
            'reviews': '1250',
            'website': 'https://nhahangnhon.com.vn',
            'hours': 'Mở cửa 24/7',
            'category': 'Nhà hàng',
            'location': 'Hồ Chí Minh',
            'crawled_at': datetime.now().isoformat()
        },
        {
            'name': 'Secret Garden Restaurant',
            'address': '158/1 Pasteur, Phường 6, Quận 3, Thành phố Hồ Chí Minh',
            'phone': '028 3823 4744',
            'rating': '4.5',
            'reviews': '890',
            'website': 'https://secretgardenrestaurant.vn',
            'hours': '11:00 - 22:00',
            'category': 'Nhà hàng',
            'location': 'Hồ Chí Minh',
            'crawled_at': datetime.now().isoformat()
        },
        {
            'name': 'Quán Ăn Ngon 37',
            'address': '37 Nam Kỳ Khởi Nghĩa, Phường Nguyễn Thái Bình, Quận 1, Thành phố Hồ Chí Minh',
            'phone': '028 3825 7179',
            'rating': '4.1',
            'reviews': '567',
            'website': '',
            'hours': '10:00 - 22:00',
            'category': 'Nhà hàng',
            'location': 'Hồ Chí Minh',
            'crawled_at': datetime.now().isoformat()
        }
    ]
    
    print(f"📊 Dữ liệu mẫu: {len(sample_data)} địa điểm")
    for i, place in enumerate(sample_data, 1):
        print(f"  {i}. {place['name']} - ⭐{place['rating']} ({place['reviews']} reviews)")
    
    # Lưu vào file JSON
    os.makedirs('data', exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"data/sample_data_{timestamp}.json"
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump({
            'crawl_info': {
                'total_crawled': len(sample_data),
                'created_at': datetime.now().isoformat(),
                'test_mode': True,
                'sample_data': True
            },
            'data': sample_data
        }, f, ensure_ascii=False, indent=2)
    
    print(f"💾 Đã lưu vào file: {filename}")
    
    # Đọc config sheet
    sheet_config = {}
    try:
        with open('data/sheet_config.json', 'r', encoding='utf-8') as f:
            sheet_config = json.load(f)
        print(f"📋 Đã đọc config sheet")
    except Exception as e:
        print(f"⚠️ Không đọc được config sheet: {e}")
        print(f"📝 Vui lòng tạo file data/sheet_config.json với nội dung:")
        print(f'{{')
        print(f'  "sheet_url": "https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/edit",')
        print(f'  "worksheet_name": "crawldatamap_2"')
        print(f'}}')
        return
    
    sheet_url = sheet_config.get('sheet_url')
    worksheet_name = sheet_config.get('worksheet_name', 'crawldatamap_2')
    
    if not sheet_url:
        print("❌ Không tìm thấy Sheet URL trong config")
        return
    
    print(f"📊 Sheet URL: {sheet_url}")
    print(f"📝 Worksheet: {worksheet_name}")
    
    # Upload lên Google Sheets
    print(f"\n☁️ Bắt đầu upload lên Google Sheets...")
    
    try:
        success = await upload_to_sheets_async(
            sample_data,
            sheet_name=f"sample_{timestamp}",
            query="sample_test",
            location="Hồ Chí Minh",
            category="Nhà hàng",
            sheet_url=sheet_url,
            worksheet_name=worksheet_name
        )
        
        if success:
            print(f"✅ UPLOAD THÀNH CÔNG!")
            print(f"📊 Đã upload {len(sample_data)} địa điểm lên Google Sheets")
            print(f"🔗 Kiểm tra tại: {sheet_url}")
        else:
            print(f"❌ UPLOAD THẤT BẠI!")
            print(f"🔧 Kiểm tra:")
            print(f"   1. Sheet URL có đúng không")
            print(f"   2. Có quyền truy cập Sheet không")
            print(f"   3. File credentials.json có đúng không")
            
    except Exception as e:
        print(f"❌ Lỗi upload: {e}")
        print(f"🔧 Kiểm tra:")
        print(f"   1. Kết nối internet")
        print(f"   2. File credentials.json")
        print(f"   3. Quyền truy cập Google Sheets")

if __name__ == "__main__":
    asyncio.run(test_upload_sample_data())