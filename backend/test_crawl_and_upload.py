"""
Test crawl dữ liệu và upload lên Google Sheets
"""

import asyncio
from playwright.async_api import async_playwright
import json
import os
from datetime import datetime
from fast_batch_crawler import crawl_place_by_url, clean_text_for_sheets, upload_to_sheets_async

async def test_crawl_and_upload():
    """Test crawl một vài địa điểm và upload lên Sheets"""
    
    print("🧪 TEST CRAWL VÀ UPLOAD")
    print("="*50)
    
    # Dữ liệu test (URLs thật từ Google Maps)
    test_urls = [
        "https://www.google.com/maps/place/Nh%C3%A0+h%C3%A0ng+Ngon/data=!4m7!3m6!1s0x31752f1c06f4e1dd:0x43900f1d4539a3d0!8m2!3d10.7692062!4d106.6929309!16s%2Fg%2F1tl0h8qx!19sChIJzeFG8BwvdTERoKM5RR0fkEM?authuser=0&hl=vi&rclk=1",
        "https://www.google.com/maps/place/Secret+Garden+Restaurant/data=!4m7!3m6!1s0x31752f40a3b49e59:0x6c1e8b7c4e8b9a2d!8m2!3d10.7770516!4d106.7009429!16s%2Fg%2F1q67qxr8z!19sChIJWZ60o0AvdTERLZqL5HyL4Ww?authuser=0&hl=vi&rclk=1"
    ]
    
    playwright = await async_playwright().start()
    
    # Tạo profile riêng
    crawler_profile = os.path.join(os.getcwd(), 'edge_crawler_profile')
    os.makedirs(crawler_profile, exist_ok=True)
    
    print("🌐 Mở Edge...")
    
    browser = await playwright.chromium.launch_persistent_context(
        crawler_profile,
        headless=False,
        channel="msedge",
        args=[
            '--disable-blink-features=AutomationControlled',
            '--disable-dev-shm-usage',
            '--no-sandbox'
        ],
        ignore_default_args=['--enable-automation'],
        viewport={'width': 1920, 'height': 1080}
    )
    
    page = browser.pages[0] if browser.pages else await browser.new_page()
    
    crawled_data = []
    
    try:
        print(f"📍 Bắt đầu crawl {len(test_urls)} địa điểm...")
        
        for i, url in enumerate(test_urls, 1):
            print(f"\n🔍 [{i}/{len(test_urls)}] Crawl: {url[:60]}...")
            
            try:
                place_data = await crawl_place_by_url(page, url)
                
                if place_data and place_data.get('name'):
                    # Clean data
                    for key in ['name', 'address', 'phone', 'website', 'hours']:
                        if key in place_data:
                            place_data[key] = clean_text_for_sheets(place_data[key])
                    
                    # Thêm thông tin bổ sung
                    place_data['category'] = 'Nhà hàng'
                    place_data['location'] = 'Hồ Chí Minh'
                    place_data['crawled_at'] = datetime.now().isoformat()
                    
                    crawled_data.append(place_data)
                    
                    print(f"✅ {place_data['name']}")
                    print(f"   📍 {place_data.get('address', 'N/A')}")
                    print(f"   ⭐ {place_data.get('rating', 'N/A')}")
                    print(f"   📞 {place_data.get('phone', 'N/A')}")
                else:
                    print(f"❌ Không lấy được dữ liệu")
                    
            except Exception as e:
                print(f"❌ Lỗi crawl: {e}")
            
            # Chờ giữa các lần crawl
            await asyncio.sleep(3)
        
        print(f"\n📊 KẾT QUẢ CRAWL:")
        print(f"✅ Crawl thành công: {len(crawled_data)} địa điểm")
        
        if len(crawled_data) > 0:
            # Lưu vào file JSON
            os.makedirs('data', exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data/test_crawl_{timestamp}.json"
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump({
                    'crawl_info': {
                        'total_crawled': len(crawled_data),
                        'created_at': datetime.now().isoformat(),
                        'test_mode': True
                    },
                    'data': crawled_data
                }, f, ensure_ascii=False, indent=2)
            
            print(f"💾 Đã lưu vào file: {filename}")
            
            # Upload lên Google Sheets
            print(f"\n☁️ Upload lên Google Sheets...")
            
            # Đọc config sheet
            sheet_config = {}
            try:
                with open('data/sheet_config.json', 'r', encoding='utf-8') as f:
                    sheet_config = json.load(f)
            except:
                pass
            
            sheet_url = sheet_config.get('sheet_url')
            worksheet_name = sheet_config.get('worksheet_name', 'crawldatamap_2')
            
            if not sheet_url:
                print("⚠️ Không tìm thấy Sheet URL trong config")
                print("📝 Vui lòng cập nhật file data/sheet_config.json")
                return
            
            success = await upload_to_sheets_async(
                crawled_data,
                sheet_name=f"test_{timestamp}",
                query="test",
                location="Hồ Chí Minh",
                category="Nhà hàng",
                sheet_url=sheet_url,
                worksheet_name=worksheet_name
            )
            
            if success:
                print(f"✅ Upload thành công {len(crawled_data)} địa điểm lên Google Sheets!")
                print(f"📊 Sheet URL: {sheet_url}")
                print(f"📝 Worksheet: {worksheet_name}")
            else:
                print(f"❌ Upload thất bại!")
        else:
            print(f"⚠️ Không có dữ liệu để upload")
            
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    
    finally:
        print(f"\n⏸️ Nhấn Enter để đóng browser...")
        input()
        
        await browser.close()
        await playwright.stop()

if __name__ == "__main__":
    asyncio.run(test_crawl_and_upload())