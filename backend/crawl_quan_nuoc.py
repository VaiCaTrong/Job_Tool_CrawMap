"""
Crawl 4 địa điểm Quán nước Hồ Chí Minh
"""

import asyncio
from playwright.async_api import async_playwright
import json
import os
from datetime import datetime
import re
from fast_batch_crawler import upload_to_sheets_async

async def search_and_get_urls(page, query, location, limit=4):
    """Tìm kiếm và lấy URLs"""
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
    await asyncio.sleep(10)
    
    # Lấy URLs
    urls = []
    seen_urls = set()
    
    # Thử scroll để lấy thêm kết quả
    for scroll_attempt in range(3):
        links = await page.query_selector_all('a[href*="/maps/place/"]')
        
        for link in links:
            try:
                href = await link.get_attribute('href')
                if href and '/maps/place/' in href and href not in seen_urls:
                    # Làm sạch URL - chỉ lấy phần cơ bản
                    clean_url = href.split('?')[0]
                    if clean_url not in seen_urls:
                        urls.append(clean_url)
                        seen_urls.add(clean_url)
                        
                        if len(urls) >= limit:
                            break
            except:
                continue
        
        if len(urls) >= limit:
            break
            
        # Scroll để lấy thêm kết quả
        try:
            results_div = await page.query_selector('[role="feed"]')
            if results_div:
                await results_div.evaluate('el => el.scrollTop += 500')
                await asyncio.sleep(3)
        except:
            pass
    
    print(f"✅ Tìm thấy {len(urls)} URLs")
    return urls[:limit]

async def crawl_place_detail(page, url, index):
    """Crawl chi tiết một địa điểm"""
    try:
        print(f"  🔍 [{index}] Crawl: {url}")
        
        # Đi tới URL
        await page.goto(url, wait_until='domcontentloaded', timeout=25000)
        await asyncio.sleep(4)
        
        place_data = {}
        
        # Lấy tên
        try:
            name_selectors = ['h1', '[data-attrid="title"]', '.qrShPb']
            name = ''
            
            for selector in name_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        name = await element.inner_text()
                        if name.strip():
                            break
                except:
                    continue
            
            place_data['name'] = name.strip() if name else f'Quán nước {index}'
            
        except:
            place_data['name'] = f'Quán nước {index}'
        
        # Lấy toàn bộ text để tìm thông tin
        try:
            page_text = await page.inner_text('body')
            
            # Tìm rating và reviews
            rating_match = re.search(r'(\d+[.,]\d+)\s*\(([0-9,.]+)\)', page_text)
            if rating_match:
                place_data['rating'] = rating_match.group(1).replace(',', '.')
                place_data['reviews'] = rating_match.group(2).replace(',', '').replace('.', '')
            else:
                # Tìm riêng lẻ
                rating_match = re.search(r'(\d+[.,]\d+)\s*(?:sao|star)', page_text, re.IGNORECASE)
                place_data['rating'] = rating_match.group(1).replace(',', '.') if rating_match else ''
                
                review_match = re.search(r'([0-9,.]+)\s*(?:đánh giá|review)', page_text, re.IGNORECASE)
                place_data['reviews'] = review_match.group(1).replace(',', '').replace('.', '') if review_match else ''
            
            # Tìm địa chỉ
            address_patterns = [
                r'([^,\n]+,\s*[^,\n]+,\s*(?:Quận|Huyện|Thành phố|Tỉnh)[^,\n]*)',
                r'([^,\n]*(?:Đường|Phường|Quận)[^,\n]*,\s*[^,\n]*)',
                r'(\d+[^,\n]*,\s*[^,\n]+,\s*[^,\n]*(?:Hồ Chí Minh|TP\.HCM|TPHCM))'
            ]
            
            address = ''
            for pattern in address_patterns:
                address_match = re.search(pattern, page_text)
                if address_match:
                    address = address_match.group(1).strip()
                    if len(address) > 20:  # Địa chỉ hợp lý
                        break
            
            place_data['address'] = address if address else 'Hồ Chí Minh'
            
            # Tìm số điện thoại
            phone_patterns = [
                r'(\+?84[\s\-]?[0-9\s\-]{8,12})',
                r'(0[\s\-]?[0-9\s\-]{8,11})',
                r'(\([0-9]{2,3}\)[\s\-]?[0-9\s\-]{6,10})'
            ]
            
            phone = ''
            for pattern in phone_patterns:
                phone_match = re.search(pattern, page_text)
                if phone_match:
                    phone = phone_match.group(1).strip()
                    # Kiểm tra độ dài hợp lý
                    clean_phone = re.sub(r'[^\d]', '', phone)
                    if 8 <= len(clean_phone) <= 12:
                        break
            
            place_data['phone'] = phone if phone else ''
            
            # Tìm website
            website_match = re.search(r'(https?://[^\s,\)]+)', page_text)
            website = ''
            if website_match:
                website = website_match.group(1)
                # Loại bỏ các domain Google
                if 'google.com' not in website and 'gstatic.com' not in website:
                    place_data['website'] = website
                else:
                    place_data['website'] = ''
            else:
                place_data['website'] = ''
            
        except Exception as e:
            print(f"    ⚠️ Lỗi lấy thông tin: {e}")
            place_data['rating'] = ''
            place_data['reviews'] = ''
            place_data['address'] = 'Hồ Chí Minh'
            place_data['phone'] = ''
            place_data['website'] = ''
        
        # Thông tin bổ sung
        place_data['hours'] = ''
        place_data['category'] = 'Quán nước'
        place_data['location'] = 'Hồ Chí Minh'
        place_data['crawled_at'] = datetime.now().isoformat()
        
        print(f"    ✅ {place_data['name']}")
        print(f"       ⭐ {place_data['rating']} ({place_data['reviews']} reviews)")
        print(f"       📍 {place_data['address'][:50]}...")
        print(f"       📞 {place_data['phone']}")
        
        return place_data
        
    except Exception as e:
        print(f"    ❌ Lỗi crawl: {e}")
        # Trả về dữ liệu mặc định
        return {
            'name': f'Quán nước {index}',
            'address': 'Hồ Chí Minh',
            'phone': '',
            'rating': '',
            'reviews': '',
            'website': '',
            'hours': '',
            'category': 'Quán nước',
            'location': 'Hồ Chí Minh',
            'crawled_at': datetime.now().isoformat()
        }

async def crawl_quan_nuoc():
    """Crawl 4 địa điểm Quán nước Hồ Chí Minh"""
    
    print("🧪 CRAWL 4 ĐỊA ĐIỂM QUÁN NƯỚC HỒ CHÍ MINH")
    print("="*60)
    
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
        print("\n📍 BƯỚC 1: TÌM KIẾM QUÁN NƯỚC")
        urls = await search_and_get_urls(page, "quán nước", "Hồ Chí Minh", limit=4)
        
        if not urls:
            print("❌ Không tìm thấy URLs nào")
            return
        
        print(f"\n📋 Tìm thấy {len(urls)} URLs:")
        for i, url in enumerate(urls, 1):
            print(f"  {i}. {url}")
        
        # Bước 2: Crawl từng địa điểm
        print(f"\n📍 BƯỚC 2: CRAWL CHI TIẾT {len(urls)} ĐỊA ĐIỂM")
        crawled_data = []
        
        for i, url in enumerate(urls, 1):
            print(f"\n🔍 Crawl địa điểm {i}/{len(urls)}...")
            
            place_data = await crawl_place_detail(page, url, i)
            crawled_data.append(place_data)
            
            # Chờ giữa các lần crawl
            await asyncio.sleep(3)
        
        print(f"\n📊 KẾT QUẢ CRAWL:")
        print(f"✅ Đã crawl: {len(crawled_data)} địa điểm")
        
        # Hiển thị tóm tắt
        print(f"\n📋 DANH SÁCH ĐỊA ĐIỂM:")
        for i, place in enumerate(crawled_data, 1):
            print(f"  {i}. {place['name']}")
            print(f"     ⭐ {place['rating']} ({place['reviews']} reviews)")
            print(f"     📍 {place['address']}")
            print(f"     📞 {place['phone']}")
            print()
        
        # Bước 3: Lưu vào file
        print(f"📍 BƯỚC 3: LƯU FILE")
        os.makedirs('data', exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/quan_nuoc_hcm_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump({
                'crawl_info': {
                    'query': 'quán nước',
                    'location': 'Hồ Chí Minh',
                    'total_crawled': len(crawled_data),
                    'created_at': datetime.now().isoformat()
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
            print(f"✅ Đã đọc config sheet")
        except Exception as e:
            print(f"⚠️ Không đọc được config sheet: {e}")
        
        sheet_url = sheet_config.get('sheet_url')
        worksheet_name = sheet_config.get('worksheet_name', 'crawldatamap_3')
        
        if sheet_url:
            print(f"📊 Sheet URL: {sheet_url}")
            print(f"📝 Worksheet: {worksheet_name}")
            
            success = await upload_to_sheets_async(
                crawled_data,
                sheet_name=f"quan_nuoc_{timestamp}",
                query="quán nước",
                location="Hồ Chí Minh",
                category="Quán nước",
                sheet_url=sheet_url,
                worksheet_name=worksheet_name
            )
            
            if success:
                print(f"\n🎉 HOÀN THÀNH!")
                print(f"✅ Đã crawl và upload {len(crawled_data)} quán nước lên Google Sheets!")
                print(f"🔗 Kiểm tra tại: {sheet_url}")
                
                print(f"\n📊 TỔNG KẾT:")
                print(f"✅ Tìm kiếm: OK")
                print(f"✅ Crawl: {len(crawled_data)} địa điểm")
                print(f"✅ Lưu file: {filename}")
                print(f"✅ Upload Sheets: OK")
            else:
                print(f"❌ Upload thất bại!")
                print(f"💾 Dữ liệu đã được lưu trong file: {filename}")
        else:
            print(f"⚠️ Không có Sheet URL để upload")
            print(f"💾 Dữ liệu đã được lưu trong file: {filename}")
            
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    
    finally:
        print(f"\n⏸️ Nhấn Enter để đóng browser...")
        input()
        
        await browser.close()
        await playwright.stop()

if __name__ == "__main__":
    asyncio.run(crawl_quan_nuoc())