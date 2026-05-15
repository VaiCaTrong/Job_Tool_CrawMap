"""
Test toàn bộ flow: Tìm kiếm -> Lấy URLs -> Crawl -> Upload
"""

import asyncio
from playwright.async_api import async_playwright
import json
import os
from datetime import datetime
import re
from fast_batch_crawler import upload_to_sheets_async

async def search_and_get_urls(page, query, location, limit=3):
    """Tìm kiếm và lấy URLs đơn giản"""
    search_query = f"{query} {location}"
    
    print(f"🔍 Tìm kiếm: {search_query}")
    
    # Đi tới Google Maps
    await page.goto('https://www.google.com/maps?hl=vi', wait_until='domcontentloaded', timeout=30000)
    await asyncio.sleep(5)
    
    # Tìm ô tìm kiếm
    search_box = await page.query_selector('input[role="combobox"]')
    if not search_box:
        print("❌ Không tìm thấy ô tìm kiếm")
        return []
    
    # Nhập và tìm kiếm
    await search_box.click()
    await asyncio.sleep(1)
    await search_box.fill('')
    await asyncio.sleep(0.5)
    await search_box.type(search_query, delay=100)
    await asyncio.sleep(1)
    await search_box.press('Enter')
    
    print("⏳ Chờ kết quả...")
    await asyncio.sleep(8)
    
    # Lấy URLs
    urls = []
    links = await page.query_selector_all('a[href*="/maps/place/"]')
    
    for link in links[:limit]:
        try:
            href = await link.get_attribute('href')
            if href and '/maps/place/' in href:
                # Làm sạch URL - chỉ lấy phần cơ bản
                clean_url = href.split('?')[0]  # Bỏ query parameters
                if clean_url not in urls:
                    urls.append(clean_url)
        except:
            continue
    
    print(f"✅ Tìm thấy {len(urls)} URLs")
    return urls

async def simple_crawl_from_url(page, url):
    """Crawl đơn giản từ URL"""
    try:
        print(f"  🔍 Crawl: {url}")
        
        # Đi tới URL với timeout ngắn hơn
        await page.goto(url, wait_until='domcontentloaded', timeout=20000)
        await asyncio.sleep(3)
        
        place_data = {}
        
        # Lấy tên
        try:
            name_element = await page.query_selector('h1')
            if name_element:
                place_data['name'] = await name_element.inner_text()
            else:
                place_data['name'] = 'N/A'
        except:
            place_data['name'] = 'N/A'
        
        # Lấy toàn bộ text để tìm thông tin
        try:
            page_text = await page.inner_text('body')
            
            # Tìm rating và reviews
            rating_match = re.search(r'(\d+[.,]\d+)\s*\(([0-9,.]+)\)', page_text)
            if rating_match:
                place_data['rating'] = rating_match.group(1).replace(',', '.')
                place_data['reviews'] = rating_match.group(2).replace(',', '').replace('.', '')
            else:
                place_data['rating'] = 'N/A'
                place_data['reviews'] = 'N/A'
            
            # Tìm địa chỉ (pattern đơn giản)
            address_match = re.search(r'([^,\n]+,\s*[^,\n]+,\s*(?:Quận|Huyện|Thành phố|Tỉnh)[^,\n]*)', page_text)
            if address_match:
                place_data['address'] = address_match.group(1).strip()
            else:
                place_data['address'] = 'N/A'
            
            # Tìm số điện thoại
            phone_match = re.search(r'(\+?84|0)[\s\-]?[0-9\s\-]{8,12}', page_text)
            if phone_match:
                place_data['phone'] = phone_match.group(0).strip()
            else:
                place_data['phone'] = 'N/A'
            
        except Exception as e:
            print(f"    ⚠️ Lỗi lấy thông tin: {e}")
            place_data['rating'] = 'N/A'
            place_data['reviews'] = 'N/A'
            place_data['address'] = 'N/A'
            place_data['phone'] = 'N/A'
        
        # Thông tin bổ sung
        place_data['website'] = 'N/A'
        place_data['hours'] = 'N/A'
        place_data['category'] = 'Nhà hàng'
        place_data['location'] = 'Hồ Chí Minh'
        place_data['crawled_at'] = datetime.now().isoformat()
        
        print(f"    ✅ {place_data['name']} - ⭐{place_data['rating']}")
        return place_data
        
    except Exception as e:
        print(f"    ❌ Lỗi: {e}")
        return None

async def test_complete_flow():
    """Test toàn bộ flow"""
    
    print("🧪 TEST TOÀN BỘ FLOW")
    print("="*50)
    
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
    
    try:
        # Bước 1: Tìm kiếm và lấy URLs
        print("\n📍 BƯỚC 1: TÌM KIẾM")
        urls = await search_and_get_urls(page, "nhà hàng", "Hồ Chí Minh", limit=3)
        
        if not urls:
            print("❌ Không tìm thấy URLs nào")
            return
        
        print(f"📋 URLs tìm được:")
        for i, url in enumerate(urls, 1):
            print(f"  {i}. {url}")
        
        # Bước 2: Crawl từng địa điểm
        print(f"\n📍 BƯỚC 2: CRAWL CHI TIẾT")
        crawled_data = []
        
        for i, url in enumerate(urls, 1):
            print(f"\n🔍 [{i}/{len(urls)}] Crawl địa điểm {i}...")
            
            place_data = await simple_crawl_from_url(page, url)
            
            if place_data and place_data.get('name') != 'N/A':
                crawled_data.append(place_data)
            
            # Chờ giữa các lần crawl
            await asyncio.sleep(2)
        
        print(f"\n📊 KẾT QUẢ CRAWL:")
        print(f"✅ Crawl thành công: {len(crawled_data)} địa điểm")
        
        if len(crawled_data) > 0:
            # Hiển thị dữ liệu
            for i, place in enumerate(crawled_data, 1):
                print(f"  {i}. {place['name']}")
                print(f"     ⭐ {place['rating']} ({place['reviews']} reviews)")
                print(f"     📍 {place['address'][:50]}...")
                print(f"     📞 {place['phone']}")
            
            # Bước 3: Lưu vào file
            print(f"\n📍 BƯỚC 3: LƯU FILE")
            os.makedirs('data', exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data/complete_flow_{timestamp}.json"
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump({
                    'crawl_info': {
                        'total_crawled': len(crawled_data),
                        'created_at': datetime.now().isoformat(),
                        'complete_flow': True
                    },
                    'data': crawled_data
                }, f, ensure_ascii=False, indent=2)
            
            print(f"💾 Đã lưu vào file: {filename}")
            
            # Bước 4: Upload lên Google Sheets
            print(f"\n📍 BƯỚC 4: UPLOAD GOOGLE SHEETS")
            
            # Đọc config sheet
            sheet_config = {}
            try:
                with open('data/sheet_config.json', 'r', encoding='utf-8') as f:
                    sheet_config = json.load(f)
            except:
                pass
            
            sheet_url = sheet_config.get('sheet_url')
            worksheet_name = sheet_config.get('worksheet_name', 'crawldatamap_2')
            
            if sheet_url:
                success = await upload_to_sheets_async(
                    crawled_data,
                    sheet_name=f"complete_flow_{timestamp}",
                    query="complete_test",
                    location="Hồ Chí Minh",
                    category="Nhà hàng",
                    sheet_url=sheet_url,
                    worksheet_name=worksheet_name
                )
                
                if success:
                    print(f"✅ Upload thành công {len(crawled_data)} địa điểm lên Google Sheets!")
                    print(f"🔗 Kiểm tra tại: {sheet_url}")
                    
                    print(f"\n🎉 HOÀN THÀNH TOÀN BỘ FLOW!")
                    print(f"✅ Tìm kiếm: OK")
                    print(f"✅ Crawl: {len(crawled_data)} địa điểm")
                    print(f"✅ Lưu file: OK")
                    print(f"✅ Upload Sheets: OK")
                else:
                    print(f"❌ Upload thất bại!")
            else:
                print(f"⚠️ Không có Sheet URL để upload")
        else:
            print(f"⚠️ Không có dữ liệu để lưu")
            
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    
    finally:
        print(f"\n⏸️ Nhấn Enter để đóng browser...")
        input()
        
        await browser.close()
        await playwright.stop()

if __name__ == "__main__":
    asyncio.run(test_complete_flow())