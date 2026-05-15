"""
Crawl đầy đủ thông tin như chương trình cũ
"""

import asyncio
from playwright.async_api import async_playwright
import json
import os
from datetime import datetime
import re
from fast_batch_crawler import upload_to_sheets_async, format_phone_number, clean_text_for_sheets

async def crawl_full_place_info(page, url, index):
    """Crawl đầy đủ thông tin một địa điểm như chương trình cũ"""
    try:
        print(f"  🔍 [{index}] Crawl đầy đủ: {url}")
        
        # Đi tới URL
        await page.goto(url, wait_until='networkidle', timeout=60000)
        await asyncio.sleep(5)
        
        # Scroll để trigger lazy loading
        await page.evaluate('window.scrollTo(0, document.body.scrollHeight/2)')
        await asyncio.sleep(2)
        await page.evaluate('window.scrollTo(0, 0)')
        await asyncio.sleep(1)
        
        place_data = {}
        
        # === TÊN ===
        try:
            name_selectors = ['h1', '[data-attrid="title"]', '.x3AX1-LfntMc-header-title-title']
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
            
            place_data['name'] = clean_text_for_sheets(name.strip()) if name else f'Địa điểm {index}'
            
        except:
            place_data['name'] = f'Địa điểm {index}'
        
        # === RATING VÀ REVIEWS ===
        try:
            page_text = await page.inner_text('body')
            
            # Pattern "4.3 (123)" hoặc "4,3 (123)"
            match = re.search(r'(\d+[.,]\d+)\s*\(([0-9,.]+)\)', page_text)
            if match:
                place_data['rating'] = match.group(1).replace(',', '.')
                place_data['reviews'] = match.group(2).replace(',', '').replace('.', '')
            else:
                # Tìm riêng lẻ
                rating_match = re.search(r'(\d+[.,]\d+)\s*(?:sao|stars?|★)', page_text, re.IGNORECASE)
                place_data['rating'] = rating_match.group(1).replace(',', '.') if rating_match else ''
                
                reviews_match = re.search(r'([0-9,.]+)\s*(?:đánh giá|bài đánh giá|reviews?)', page_text, re.IGNORECASE)
                place_data['reviews'] = reviews_match.group(1).replace(',', '').replace('.', '') if reviews_match else ''
        except:
            place_data['rating'] = ''
            place_data['reviews'] = ''
        
        # === ĐỊA CHỈ ===
        try:
            place_data['address'] = ''
            
            # Thử nhiều selector
            address_selectors = [
                'button[data-item-id="address"]',
                '[data-item-id="address"]',
                'button[aria-label*="Address"]',
                'button[aria-label*="Địa chỉ"]'
            ]
            
            for selector in address_selectors:
                try:
                    elements = await page.query_selector_all(selector)
                    for element in elements:
                        try:
                            text = await element.inner_text()
                            if text and len(text.strip()) > 10:
                                place_data['address'] = clean_text_for_sheets(text.strip())
                                break
                        except:
                            continue
                    if place_data['address']:
                        break
                except:
                    continue
            
            # Nếu chưa có, tìm trong page text
            if not place_data['address']:
                address_patterns = [
                    r'([^,\n]+,\s*[^,\n]+,\s*[^,\n]*(?:Việt Nam|Vietnam))',
                    r'([^,\n]+,\s*[^,\n]+,\s*[^,\n]*(?:TP\.HCM|Hà Nội|Đà Nẵng))',
                    r'([^,\n]+,\s*[^,\n]+,\s*[^,\n]*(?:Quận|Huyện|Thành phố))'
                ]
                
                for pattern in address_patterns:
                    match = re.search(pattern, page_text, re.IGNORECASE)
                    if match:
                        place_data['address'] = clean_text_for_sheets(match.group(1).strip())
                        break
            
        except:
            place_data['address'] = ''
        
        # === SỐ ĐIỆN THOẠI ===
        try:
            place_data['phone'] = ''
            
            # Thử nhiều selector
            phone_selectors = [
                '[data-item-id*="phone"]',
                'button[data-item-id*="phone"]',
                '[aria-label*="Phone"]',
                '[aria-label*="Điện thoại"]',
                'a[href^="tel:"]'
            ]
            
            for selector in phone_selectors:
                try:
                    elements = await page.query_selector_all(selector)
                    for element in elements:
                        try:
                            # Xử lý tel: links
                            if element.tag_name == 'a':
                                href = await element.get_attribute('href')
                                if href and href.startswith('tel:'):
                                    tel_number = href.replace('tel:', '').strip()
                                    formatted_phone = format_phone_number(tel_number)
                                    if formatted_phone:
                                        place_data['phone'] = formatted_phone
                                        break
                            
                            # Lấy text
                            text = await element.inner_text()
                            if text:
                                formatted_phone = format_phone_number(text)
                                if formatted_phone:
                                    place_data['phone'] = formatted_phone
                                    break
                        except:
                            continue
                    if place_data['phone']:
                        break
                except:
                    continue
            
            # Nếu chưa có, tìm trong page text
            if not place_data['phone']:
                formatted_phone = format_phone_number(page_text)
                if formatted_phone:
                    place_data['phone'] = formatted_phone
                    
        except:
            place_data['phone'] = ''
        
        # === WEBSITE ===
        try:
            place_data['website'] = ''
            
            website_selectors = [
                'a[data-item-id="authority"]',
                'button[data-item-id="authority"]',
                'a[aria-label*="Website"]',
                'a[aria-label*="Trang web"]',
                'a[href*="http"]:not([href*="google.com"]):not([href*="gstatic"])'
            ]
            
            for selector in website_selectors:
                try:
                    elements = await page.query_selector_all(selector)
                    for element in elements:
                        try:
                            href = await element.get_attribute('href')
                            if href and 'google.com/maps' not in href and 'gstatic' not in href:
                                place_data['website'] = href
                                break
                        except:
                            continue
                    if place_data['website']:
                        break
                except:
                    continue
            
            # Tìm trong page text
            if not place_data['website']:
                url_matches = re.findall(r'(https?://[^\s]+(?:\.com|\.vn|\.net|\.org)[^\s]*)', page_text)
                for url in url_matches:
                    if 'google.com' not in url and 'gstatic' not in url and 'facebook.com' not in url:
                        place_data['website'] = url
                        break
                        
        except:
            place_data['website'] = ''
        
        # === GIỜ ĐÓNG CỬA ===
        try:
            place_data['hours'] = ''
            hours_buttons = await page.query_selector_all('button[aria-label*="hour"]')
            
            for button in hours_buttons:
                aria_label = await button.get_attribute('aria-label')
                if aria_label:
                    closes_match = re.search(r'Closes?\s+(\d+(?::\d+)?\s*(?:AM|PM|am|pm)?)', aria_label, re.IGNORECASE)
                    if closes_match:
                        place_data['hours'] = f"Closes {closes_match.group(1)}"
                        break
            
            if not place_data['hours']:
                closes_match = re.search(r'Closes?\s+(\d+(?::\d+)?\s*(?:AM|PM|am|pm)?)', page_text, re.IGNORECASE)
                if closes_match:
                    place_data['hours'] = f"Closes {closes_match.group(1)}"
        except:
            place_data['hours'] = ''
        
        # === THÔNG TIN TỪ TAB "GIỚI THIỆU" ===
        try:
            # Click vào tab "Giới thiệu"
            about_tab_selectors = [
                'button[aria-label*="Giới thiệu"]',
                'button[aria-label*="About"]',
                'button:has-text("Giới thiệu")',
                'button:has-text("About")'
            ]
            
            for selector in about_tab_selectors:
                try:
                    about_tab = await page.query_selector(selector)
                    if about_tab:
                        await about_tab.click()
                        await asyncio.sleep(3)
                        break
                except:
                    continue
            
            # Lấy text từ tab About
            about_text = await page.inner_text('body')
            
            # Price level
            place_data['price_level'] = ''
            if '₫' in about_text:
                price_match = re.search(r'(₫+)', about_text)
                if price_match:
                    place_data['price_level'] = price_match.group(1)
            
            # Service options
            place_data['dine_in'] = 'Ăn tại chỗ' in about_text or 'Dine-in' in about_text
            place_data['takeout'] = 'Đồ ăn mang đi' in about_text or 'Takeout' in about_text or 'Mang đi' in about_text
            place_data['delivery'] = 'Giao hàng' in about_text or 'Delivery' in about_text
            place_data['outdoor_seating'] = 'Chỗ ngồi ngoài trời' in about_text or 'Outdoor seating' in about_text
            
            # Accessibility
            place_data['wheelchair_accessible'] = 'xe lăn' in about_text.lower() or 'wheelchair' in about_text.lower()
            
            # Amenities
            place_data['wifi'] = 'Wi-Fi' in about_text or 'WiFi' in about_text or 'Wifi' in about_text
            place_data['parking'] = 'Bãi đỗ xe' in about_text or 'Parking' in about_text or 'Đỗ xe' in about_text
            
            # Payment
            place_data['credit_cards'] = 'Thẻ tín dụng' in about_text or 'Credit card' in about_text
            place_data['cash_only'] = 'Chỉ nhận tiền mặt' in about_text or 'Cash only' in about_text
            
            # Plus Code
            place_data['plus_code'] = ''
            plus_code_match = re.search(r'([A-Z0-9]{4}\+[A-Z0-9]{2,3})', about_text)
            if plus_code_match:
                place_data['plus_code'] = plus_code_match.group(1)
            
        except:
            # Nếu không lấy được thông tin từ tab About, set default
            place_data['price_level'] = ''
            place_data['dine_in'] = False
            place_data['takeout'] = False
            place_data['delivery'] = False
            place_data['outdoor_seating'] = False
            place_data['wheelchair_accessible'] = False
            place_data['wifi'] = False
            place_data['parking'] = False
            place_data['credit_cards'] = False
            place_data['cash_only'] = False
            place_data['plus_code'] = ''
        
        # === LẤY 3 BÌNH LUẬN ĐẦU TIÊN ===
        try:
            # Click vào tab "Bài đánh giá"
            reviews_tab_clicked = False
            
            # Tìm tab Reviews
            buttons = await page.query_selector_all('button[role="tab"]')
            for button in buttons:
                try:
                    text = await button.inner_text()
                    if text and (text.strip() == 'Bài đánh giá' or text.strip() == 'Reviews'):
                        await button.click()
                        await asyncio.sleep(3)
                        reviews_tab_clicked = True
                        break
                except:
                    continue
            
            if not reviews_tab_clicked:
                # Thử tìm theo aria-label
                reviews_tab = await page.query_selector('button[aria-label*="Reviews"], button[aria-label*="Bài đánh giá"]')
                if reviews_tab:
                    await reviews_tab.click()
                    await asyncio.sleep(3)
                    reviews_tab_clicked = True
            
            # Scroll để load reviews
            if reviews_tab_clicked:
                try:
                    reviews_container = await page.query_selector('[role="main"]')
                    if reviews_container:
                        await reviews_container.evaluate('el => el.scrollTop = 300')
                        await asyncio.sleep(2)
                        await reviews_container.evaluate('el => el.scrollTop = 0')
                        await asyncio.sleep(1)
                except:
                    pass
            
            # Lấy reviews
            reviews_data = []
            review_elements = await page.query_selector_all('[data-review-id]')
            
            if not review_elements:
                review_elements = await page.query_selector_all('.jftimc')
            
            for review_elem in review_elements[:3]:  # Chỉ lấy 3 review đầu
                try:
                    review_info = {}
                    
                    # Tên người đánh giá
                    try:
                        name_elem = await review_elem.query_selector('.d4r55.fontTitleMedium, div.d4r55')
                        if name_elem:
                            reviewer_name = await name_elem.inner_text()
                            review_info['reviewer_name'] = clean_text_for_sheets(reviewer_name.strip())
                        else:
                            review_info['reviewer_name'] = ''
                    except:
                        review_info['reviewer_name'] = ''
                    
                    # Số sao
                    try:
                        rating_elem = await review_elem.query_selector('.kvMYJc, div.kvMYJc')
                        if rating_elem:
                            rating_text = await rating_elem.get_attribute('aria-label')
                            if rating_text and ('star' in rating_text.lower() or 'sao' in rating_text.lower()):
                                rating_match = re.search(r'(\d+)\s*(?:star|sao)', rating_text, re.IGNORECASE)
                                if rating_match:
                                    review_info['reviewer_rating'] = rating_match.group(1)
                                else:
                                    review_info['reviewer_rating'] = ''
                            else:
                                review_info['reviewer_rating'] = ''
                        else:
                            review_info['reviewer_rating'] = ''
                    except:
                        review_info['reviewer_rating'] = ''
                    
                    # Nội dung đánh giá
                    try:
                        # Tìm text của review
                        review_text_elem = await review_elem.query_selector('.wiI7pd, .MyEned')
                        if review_text_elem:
                            review_text = await review_text_elem.inner_text()
                            review_info['review_text'] = clean_text_for_sheets(review_text.strip())
                        else:
                            review_info['review_text'] = ''
                    except:
                        review_info['review_text'] = ''
                    
                    # Chỉ thêm review nếu có ít nhất tên hoặc text
                    if review_info['reviewer_name'] or review_info['review_text']:
                        reviews_data.append(review_info)
                        
                except:
                    continue
            
            # Lưu reviews vào place_data
            for i, review in enumerate(reviews_data):
                place_data[f'review_{i+1}_name'] = review.get('reviewer_name', '')
                place_data[f'review_{i+1}_rating'] = review.get('reviewer_rating', '')
                place_data[f'review_{i+1}_text'] = review.get('review_text', '')
            
            # Đảm bảo có đủ 3 reviews (điền trống nếu thiếu)
            for i in range(1, 4):
                if f'review_{i}_name' not in place_data:
                    place_data[f'review_{i}_name'] = ''
                    place_data[f'review_{i}_rating'] = ''
                    place_data[f'review_{i}_text'] = ''
                    
        except:
            # Nếu không lấy được reviews, set trống
            for i in range(1, 4):
                place_data[f'review_{i}_name'] = ''
                place_data[f'review_{i}_rating'] = ''
                place_data[f'review_{i}_text'] = ''
        
        # Thông tin bổ sung
        place_data['category'] = 'Quán nước'
        place_data['location'] = 'Hồ Chí Minh'
        place_data['crawled_at'] = datetime.now().isoformat()
        
        print(f"    ✅ {place_data['name']}")
        print(f"       ⭐ {place_data['rating']} ({place_data['reviews']} reviews)")
        print(f"       📍 {place_data['address'][:50]}...")
        print(f"       📞 {place_data['phone']}")
        print(f"       🌐 {place_data['website'][:30]}...")
        print(f"       💰 {place_data['price_level']}")
        print(f"       🍽️ Dine-in: {place_data['dine_in']}, Takeout: {place_data['takeout']}")
        
        return place_data
        
    except Exception as e:
        print(f"    ❌ Lỗi crawl: {e}")
        # Trả về dữ liệu mặc định
        return {
            'name': f'Địa điểm {index}',
            'rating': '', 'reviews': '', 'address': '', 'phone': '', 'website': '', 'hours': '',
            'price_level': '', 'dine_in': False, 'takeout': False, 'delivery': False,
            'outdoor_seating': False, 'wheelchair_accessible': False, 'wifi': False,
            'parking': False, 'credit_cards': False, 'cash_only': False, 'plus_code': '',
            'review_1_name': '', 'review_1_rating': '', 'review_1_text': '',
            'review_2_name': '', 'review_2_rating': '', 'review_2_text': '',
            'review_3_name': '', 'review_3_rating': '', 'review_3_text': '',
            'category': 'Quán nước', 'location': 'Hồ Chí Minh',
            'crawled_at': datetime.now().isoformat()
        }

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
                    # Làm sạch URL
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

async def crawl_full_info_main():
    """Main function để crawl đầy đủ thông tin"""
    
    print("🧪 CRAWL ĐẦY ĐỦ THÔNG TIN QUÁN NƯỚC HỒ CHÍ MINH")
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
        # Bước 1: Tìm kiếm
        print("\n📍 BƯỚC 1: TÌM KIẾM")
        urls = await search_and_get_urls(page, "quán nước", "Hồ Chí Minh", limit=2)  # Giảm xuống 2 để test
        
        if not urls:
            print("❌ Không tìm thấy URLs nào")
            return
        
        # Bước 2: Crawl đầy đủ thông tin
        print(f"\n📍 BƯỚC 2: CRAWL ĐẦY ĐỦ THÔNG TIN")
        crawled_data = []
        
        for i, url in enumerate(urls, 1):
            print(f"\n🔍 Crawl địa điểm {i}/{len(urls)}...")
            
            place_data = await crawl_full_place_info(page, url, i)
            crawled_data.append(place_data)
            
            # Chờ giữa các lần crawl
            await asyncio.sleep(5)
        
        print(f"\n📊 KẾT QUẢ:")
        print(f"✅ Đã crawl: {len(crawled_data)} địa điểm với đầy đủ thông tin")
        
        # Lưu file
        os.makedirs('data', exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/full_info_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump({
                'crawl_info': {
                    'query': 'quán nước',
                    'location': 'Hồ Chí Minh',
                    'total_crawled': len(crawled_data),
                    'created_at': datetime.now().isoformat(),
                    'full_info': True
                },
                'data': crawled_data
            }, f, ensure_ascii=False, indent=2)
        
        print(f"💾 Đã lưu vào file: {filename}")
        
        # Upload lên Google Sheets
        print(f"\n📍 BƯỚC 3: UPLOAD GOOGLE SHEETS")
        
        sheet_config = {}
        try:
            with open('data/sheet_config.json', 'r', encoding='utf-8') as f:
                sheet_config = json.load(f)
        except:
            pass
        
        sheet_url = sheet_config.get('sheet_url')
        worksheet_name = sheet_config.get('worksheet_name', 'crawldatamap_3')
        
        if sheet_url:
            success = await upload_to_sheets_async(
                crawled_data,
                sheet_name=f"full_info_{timestamp}",
                query="quán nước full info",
                location="Hồ Chí Minh",
                category="Quán nước",
                sheet_url=sheet_url,
                worksheet_name=worksheet_name
            )
            
            if success:
                print(f"✅ Upload thành công {len(crawled_data)} địa điểm với đầy đủ thông tin!")
                print(f"🔗 Kiểm tra tại: {sheet_url}")
            else:
                print(f"❌ Upload thất bại!")
        else:
            print(f"⚠️ Không có Sheet URL")
            
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    
    finally:
        print(f"\n⏸️ Nhấn Enter để đóng browser...")
        input()
        
        await browser.close()
        await playwright.stop()

if __name__ == "__main__":
    asyncio.run(crawl_full_info_main())