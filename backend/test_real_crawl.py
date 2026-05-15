"""
Test crawl thực tế từ Google Maps URLs
"""

import asyncio
from playwright.async_api import async_playwright
import json
import os
from datetime import datetime
import re

async def simple_crawl_place(page, url):
    """Crawl đơn giản một địa điểm"""
    try:
        print(f"  🔍 Đang crawl: {url[:60]}...")
        
        # Đi tới URL
        await page.goto(url, wait_until='domcontentloaded', timeout=30000)
        await asyncio.sleep(5)  # Chờ trang load
        
        place_data = {}
        
        # Lấy tên - thử nhiều selector
        try:
            name_selectors = ['h1', '[data-attrid="title"]', '.x3AX1-LfntMc-header-title-title', '.qrShPb']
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
            
            place_data['name'] = name.strip() if name else 'N/A'
            print(f"    📍 Tên: {place_data['name']}")
            
        except Exception as e:
            place_data['name'] = 'N/A'
            print(f"    ⚠️ Lỗi lấy tên: {e}")
        
        # Lấy rating và reviews từ text của trang
        try:
            page_text = await page.inner_text('body')
            
            # Tìm pattern "4.5 (123)" hoặc "4,5 (123)"
            rating_match = re.search(r'(\d+[.,]\d+)\s*\(([0-9,.]+)\)', page_text)
            if rating_match:
                place_data['rating'] = rating_match.group(1).replace(',', '.')
                place_data['reviews'] = rating_match.group(2).replace(',', '').replace('.', '')
            else:
                # Tìm riêng lẻ
                rating_match = re.search(r'(\d+[.,]\d+)\s*(?:sao|star)', page_text, re.IGNORECASE)
                place_data['rating'] = rating_match.group(1).replace(',', '.') if rating_match else 'N/A'
                
                review_match = re.search(r'([0-9,.]+)\s*(?:đánh giá|review)', page_text, re.IGNORECASE)
                place_data['reviews'] = review_match.group(1).replace(',', '').replace('.', '') if review_match else 'N/A'
            
            print(f"    ⭐ Rating: {place_data['rating']} ({place_data['reviews']} reviews)")
            
        except Exception as e:
            place_data['rating'] = 'N/A'
            place_data['reviews'] = 'N/A'
            print(f"    ⚠️ Lỗi lấy rating: {e}")
        
        # Lấy địa chỉ
        try:
            # Tìm button có chứa địa chỉ
            address_buttons = await page.query_selector_all('button[data-item-id="address"], button[aria-label*="Address"], button[aria-label*="Địa chỉ"]')
            address = ''
            
            for button in address_buttons:
                try:
                    text = await button.inner_text()
                    if text and len(text) > 10:  # Địa chỉ thường dài
                        address = text
                        break
                except:
                    continue
            
            # Nếu không tìm thấy, tìm trong text
            if not address:
                # Tìm pattern địa chỉ Việt Nam
                address_match = re.search(r'([^,]+,\s*[^,]+,\s*(?:Quận|Huyện|Thành phố|Tỉnh)[^,]+)', page_text)
                if address_match:
                    address = address_match.group(1)
            
            place_data['address'] = address.strip() if address else 'N/A'
            print(f"    🏠 Địa chỉ: {place_data['address'][:50]}...")
            
        except Exception as e:
            place_data['address'] = 'N/A'
            print(f"    ⚠️ Lỗi lấy địa chỉ: {e}")
        
        # Lấy số điện thoại
        try:
            # Tìm button có chứa số điện thoại
            phone_buttons = await page.query_selector_all('button[data-item-id*="phone"], button[aria-label*="Phone"], button[aria-label*="Điện thoại"]')
            phone = ''
            
            for button in phone_buttons:
                try:
                    text = await button.inner_text()
                    # Kiểm tra có phải số điện thoại không
                    if re.search(r'[\d\s\-\+\(\)]{8,}', text):
                        phone = text
                        break
                except:
                    continue
            
            # Nếu không tìm thấy, tìm trong text
            if not phone:
                phone_match = re.search(r'(\+?[\d\s\-\(\)]{8,15})', page_text)
                if phone_match:
                    phone = phone_match.group(1)
            
            place_data['phone'] = phone.strip() if phone else 'N/A'
            print(f"    📞 Điện thoại: {place_data['phone']}")
            
        except Exception as e:
            place_data['phone'] = 'N/A'
            print(f"    ⚠️ Lỗi lấy điện thoại: {e}")
        
        # Lấy website
        try:
            website_buttons = await page.query_selector_all('a[data-item-id*="authority"], a[href^="http"]')
            website = ''
            
            for button in website_buttons:
                try:
                    href = await button.get_attribute('href')
                    if href and ('http' in href) and ('google.com' not in href):
                        website = href
                        break
                except:
                    continue
            
            place_data['website'] = website if website else 'N/A'
            print(f"    🌐 Website: {place_data['website']}")
            
        except Exception as e:
            place_data['website'] = 'N/A'
            print(f"    ⚠️ Lỗi lấy website: {e}")
        
        # Thêm thông tin bổ sung
        place_data['hours'] = 'N/A'  # Có thể thêm logic lấy giờ mở cửa
        place_data['category'] = 'Nhà hàng'
        place_data['location'] = 'Hồ Chí Minh'
        place_data['crawled_at'] = datetime.now().isoformat()
        
        return place_data
        
    except Exception as e:
        print(f"    ❌ Lỗi crawl: {e}")
        return None

async def test_real_crawl():
    """Test crawl thực tế"""
    
    print("🧪 TEST CRAWL THỰC TẾ")
    print("="*50)
    
    # URLs thật từ Google Maps
    test_urls = [
        "https://www.google.com/maps/place/Nh%C3%A0+h%C3%A0ng+Ngon/@10.7692062,106.6929309,17z/data=!3m1!4b1!4m6!3m5!1s0x31752f1c06f4e1dd:0x43900f1d4539a3d0!8m2!3d10.7692062!4d106.6929309!16s%2Fg%2F1tl0h8qx?entry=ttu&g_ep=EgoyMDI0MTIxMS4wIKXMDSoASAFQAw%3D%3D",
        "https://www.google.com/maps/place/Secret+Garden+Restaurant/@10.7770516,106.7009429,17z/data=!3m1!4b1!4m6!3m5!1s0x31752f40a3b49e59:0x6c1e8b7c4e8b9a2d!8m2!3d10.7770516!4d106.7009429!16s%2Fg%2F1q67qxr8z?entry=ttu&g_ep=EgoyMDI0MTIxMS4wIKXMDSoASAFQAw%3D%3D"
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
            print(f"\n🔍 [{i}/{len(test_urls)}] Crawl địa điểm {i}...")
            
            place_data = await simple_crawl_place(page, url)
            
            if place_data and place_data.get('name') != 'N/A':
                crawled_data.append(place_data)
                print(f"    ✅ Thành công!")
            else:
                print(f"    ❌ Thất bại!")
            
            # Chờ giữa các lần crawl
            await asyncio.sleep(3)
        
        print(f"\n📊 KẾT QUẢ CRAWL:")
        print(f"✅ Crawl thành công: {len(crawled_data)} địa điểm")
        
        if len(crawled_data) > 0:
            # Lưu vào file JSON
            os.makedirs('data', exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data/real_crawl_{timestamp}.json"
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump({
                    'crawl_info': {
                        'total_crawled': len(crawled_data),
                        'created_at': datetime.now().isoformat(),
                        'real_crawl': True
                    },
                    'data': crawled_data
                }, f, ensure_ascii=False, indent=2)
            
            print(f"💾 Đã lưu vào file: {filename}")
            
            # Upload lên Google Sheets
            print(f"\n☁️ Upload lên Google Sheets...")
            
            from fast_batch_crawler import upload_to_sheets_async
            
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
                    sheet_name=f"real_crawl_{timestamp}",
                    query="real_test",
                    location="Hồ Chí Minh",
                    category="Nhà hàng",
                    sheet_url=sheet_url,
                    worksheet_name=worksheet_name
                )
                
                if success:
                    print(f"✅ Upload thành công {len(crawled_data)} địa điểm lên Google Sheets!")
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
    asyncio.run(test_real_crawl())