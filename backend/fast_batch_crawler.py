"""
Fast Batch Crawler - Thu thap URLs truoc, crawl chi tiet sau
"""

import asyncio
from playwright.async_api import async_playwright
import json
import os
from datetime import datetime
import re
import math

def format_phone_number(phone_text):
    """Format phone number for different countries"""
    if not phone_text:
        return ''
    
    # Thu nhieu pattern cho cac quoc gia khac nhau
    phone_patterns = [
        # Vietnam
        r'(\+84|84|0)[0-9\s\-\.]{8,12}',
        # International format
        r'\+[1-9]\d{1,14}',
        # US/Canada
        r'(\+1|1)?[\s\-\.]?\(?[0-9]{3}\)?[\s\-\.]?[0-9]{3}[\s\-\.]?[0-9]{4}',
        # UK
        r'(\+44|44|0)[0-9\s\-\.]{9,11}',
        # Singapore
        r'(\+65|65)[0-9\s\-\.]{8,9}',
        # Malaysia
        r'(\+60|60)[0-9\s\-\.]{8,10}',
        # Thailand
        r'(\+66|66|0)[0-9\s\-\.]{8,9}',
        # Indonesia
        r'(\+62|62|0)[0-9\s\-\.]{8,12}',
        # Philippines
        r'(\+63|63|0)[0-9\s\-\.]{9,10}',
        # Cambodia
        r'(\+855|855|0)[0-9\s\-\.]{8,9}',
        # Laos
        r'(\+856|856|0)[0-9\s\-\.]{8,9}',
        # Myanmar
        r'(\+95|95|0)[0-9\s\-\.]{8,10}',
        # General pattern - any number with 7+ digits
        r'[\+]?[0-9\s\-\.()]{7,15}'
    ]
    
    for pattern in phone_patterns:
        phone_match = re.search(pattern, phone_text)
        if phone_match:
            phone_number = phone_match.group(0).strip()
            # Loai bo cac ky tu khong can thiet nhung giu lai dau +
            phone_number = re.sub(r'[^\+0-9]', '', phone_number)
            if len(phone_number) >= 7:  # So dien thoai phai co it nhat 7 chu so
                return phone_number
    
    return ''

def clean_text_for_sheets(text):
    """
    Loai bo icon va ky tu dac biet
    Ho tro: Tieng Viet, Tieng Anh, Tieng Khmer, Tieng Thai
    """
    if not text:
        return ''
    
    # Regex ho tro nhieu ngon ngu:
    # - \x00-\x7F: ASCII co ban (A-Z, 0-9, dau cau)
    # - \u00C0-\u024F: Latin mo rong (tieng Viet co dau)
    # - \u1E00-\u1EFF: Latin bo sung (tieng Viet)
    # - \u0E00-\u0E7F: Thai
    # - \u1780-\u17FF: Khmer (Khơ-me)
    # - \u3000-\u303F: Dau cau CJK
    # - \uFF00-\uFFEF: Halfwidth va Fullwidth
    cleaned = re.sub(r'[^\x00-\x7F\u00C0-\u024F\u1E00-\u1EFF\u0E00-\u0E7F\u1780-\u17FF\u3000-\u303F\uFF00-\uFFEF]+', '', text)
    
    # Loai bo khoang trang thua
    cleaned = ' '.join(cleaned.split())
    
    return cleaned.strip()

async def collect_all_urls_with_scroll(page, query, location, limit=None, should_stop_callback=None):
    """Scroll va thu thap URLs - co the gioi han so luong"""
    search_query = f"{query} {location}"
    
    print(f"🔍 Đang tìm kiếm: {search_query}")
    
    # Thử nhiều cách để mở Google Maps
    urls_to_try = [
        'https://www.google.com/maps?hl=vi',
        'https://maps.google.com/?hl=vi',
        'https://www.google.com/maps'
    ]
    
    page_loaded = False
    for url in urls_to_try:
        try:
            print(f"🌐 Thử mở: {url}")
            await page.goto(url, wait_until='domcontentloaded', timeout=30000)
            page_loaded = True
            break
        except Exception as e:
            print(f"⚠️ Lỗi mở {url}: {e}")
            continue
    
    if not page_loaded:
        print(f"❌ Không thể mở Google Maps!")
        return []
    
    print(f"⏳ Đang chờ trang Google Maps load...")
    await asyncio.sleep(8)  # Tăng thời gian chờ
    
    # Thử nhiều phương pháp tìm kiếm
    search_success = False
    
    # PHƯƠNG PHÁP 1: Tìm và click vào search box
    print(f"🔍 Phương pháp 1: Tìm ô tìm kiếm...")
    selectors_to_try = [
        'input[role="combobox"]',  # Thêm selector này lên đầu
        'input[placeholder*="Tìm kiếm trên Google Maps"]',  # Selector tiếng Việt
        'input[placeholder*="Search Google Maps"]',  # Selector tiếng Anh
        'input[id="searchboxinput"]',
        'input[name="q"]',
        'input[aria-label*="Search"]',
        'input[placeholder*="Search"]',
        'input[data-value="Search"]',
        '#searchboxinput',
        'input[jsaction*="search"]',
        'input[autocomplete="off"]',
        '.tactile-searchbox-input',
        '[data-value="Search Google Maps"]'
    ]
    
    search_box = None
    for selector in selectors_to_try:
        try:
            elements = await page.query_selector_all(selector)
            if elements:
                for element in elements:
                    # Kiểm tra element có visible không
                    is_visible = await element.is_visible()
                    if is_visible:
                        search_box = element
                        print(f"✅ Tìm thấy ô tìm kiếm với selector: {selector}")
                        break
                if search_box:
                    break
        except:
            continue
    
    if search_box:
        try:
            print(f"🖱️ Click vào ô tìm kiếm...")
            # Click nhiều lần để đảm bảo focus
            await search_box.click()
            await asyncio.sleep(1)
            await search_box.click()
            await asyncio.sleep(1)
            
            # Thử nhiều cách để xóa và nhập
            print(f"🧹 Xóa nội dung cũ...")
            
            # Cách 1: Select all và delete
            await search_box.press('Control+a')
            await asyncio.sleep(0.5)
            await search_box.press('Delete')
            await asyncio.sleep(0.5)
            
            # Cách 2: Clear bằng fill
            await search_box.fill('')
            await asyncio.sleep(0.5)
            
            print(f"⌨️ Nhập từ khóa: {search_query}")
            
            # Thử nhiều cách nhập
            # Cách 1: Type từng ký tự
            await search_box.type(search_query, delay=200)  # Type chậm hơn nữa
            await asyncio.sleep(2)
            
            # Kiểm tra xem đã nhập được chưa
            current_value = await search_box.input_value()
            print(f"📝 Giá trị hiện tại trong ô: '{current_value}'")
            
            if not current_value or current_value != search_query:
                print(f"⚠️ Nhập bằng type không thành công, thử fill...")
                await search_box.fill(search_query)
                await asyncio.sleep(1)
                
                # Kiểm tra lại
                current_value = await search_box.input_value()
                print(f"📝 Giá trị sau fill: '{current_value}'")
            
            if current_value and (search_query.lower() in current_value.lower() or current_value.lower() in search_query.lower()):
                print(f"✅ Nhập thành công!")
                
                # Thử nhiều cách để submit
                print(f"🚀 Submit tìm kiếm...")
                await search_box.press('Enter')
                await asyncio.sleep(1)
                
                # Thử thêm một lần nữa nếu cần
                await search_box.press('Enter')
                await asyncio.sleep(2)
                
                search_success = True
                print(f"✅ Đã nhập và submit thành công!")
            else:
                print(f"❌ Không thể nhập được text vào ô tìm kiếm")
            
        except Exception as e:
            print(f"⚠️ Lỗi khi nhập: {e}")
    
    # PHƯƠNG PHÁP 2: Sử dụng URL trực tiếp
    if not search_success:
        print(f"🔍 Phương pháp 2: Sử dụng URL trực tiếp...")
        try:
            # Encode search query cho URL
            import urllib.parse
            encoded_query = urllib.parse.quote(search_query)
            search_url = f"https://www.google.com/maps/search/{encoded_query}?hl=vi"
            
            print(f"🌐 Đi tới: {search_url}")
            await page.goto(search_url, wait_until='domcontentloaded', timeout=30000)
            search_success = True
            print(f"✅ Sử dụng URL trực tiếp thành công!")
            
        except Exception as e:
            print(f"⚠️ Lỗi URL trực tiếp: {e}")
    
    # PHƯƠNG PHÁP 3: Sử dụng JavaScript
    if not search_success:
        print(f"🔍 Phương pháp 3: Sử dụng JavaScript...")
        try:
            # Thử inject JavaScript để tìm kiếm
            js_code = f"""
            // Tìm search box với nhiều selector
            const searchSelectors = [
                'input[role="combobox"]',
                'input[placeholder*="Tìm kiếm trên Google Maps"]',
                'input[placeholder*="Search Google Maps"]',
                'input[id="searchboxinput"]',
                'input[name="q"]',
                'input[aria-label*="Search"]',
                'input[placeholder*="Search"]'
            ];
            
            let searchBox = null;
            for (const selector of searchSelectors) {{
                const elements = document.querySelectorAll(selector);
                for (const el of elements) {{
                    if (el.offsetParent !== null && el.offsetWidth > 0 && el.offsetHeight > 0) {{ // visible check
                        searchBox = el;
                        console.log('Found search box with selector:', selector);
                        break;
                    }}
                }}
                if (searchBox) break;
            }}
            
            if (searchBox) {{
                console.log('Focusing search box...');
                searchBox.focus();
                searchBox.click();
                
                // Clear existing content
                searchBox.select();
                searchBox.value = '';
                
                // Set new value
                searchBox.value = '{search_query}';
                
                // Trigger events
                searchBox.dispatchEvent(new Event('input', {{ bubbles: true }}));
                searchBox.dispatchEvent(new Event('change', {{ bubbles: true }}));
                searchBox.dispatchEvent(new Event('keyup', {{ bubbles: true }}));
                
                console.log('Search box value set to:', searchBox.value);
                
                // Submit - try multiple ways
                setTimeout(() => {{
                    // Method 1: Enter key
                    searchBox.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'Enter', keyCode: 13, bubbles: true }}));
                    
                    // Method 2: Form submit
                    const form = searchBox.closest('form');
                    if (form) {{
                        form.submit();
                    }}
                    
                    // Method 3: Click search button
                    const searchBtn = document.querySelector('button[aria-label*="Search"], button[data-value="Search"], .searchbox-searchbutton');
                    if (searchBtn) {{
                        searchBtn.click();
                    }}
                }}, 500);
                
                return 'SUCCESS: ' + searchBox.value;
            }}
            return 'NO_SEARCH_BOX';
            """
            
            result = await page.evaluate(js_code)
            print(f"📝 JavaScript result: {result}")
            
            if result.startswith('SUCCESS'):
                search_success = True
                print(f"✅ JavaScript search thành công!")
            else:
                print(f"⚠️ JavaScript không tìm thấy search box")
                
        except Exception as e:
            print(f"⚠️ Lỗi JavaScript: {e}")
    
    if not search_success:
        print(f"❌ Tất cả phương pháp tìm kiếm đều thất bại!")
        
        # PHƯƠNG PHÁP 4: Thử keyboard shortcut
        print(f"🔍 Phương pháp 4: Keyboard shortcut...")
        try:
            # Thử Ctrl+K hoặc / để mở search
            await page.keyboard.press('Control+k')
            await asyncio.sleep(2)
            
            # Nhập từ khóa
            await page.keyboard.type(search_query, delay=150)
            await asyncio.sleep(2)
            await page.keyboard.press('Enter')
            
            search_success = True
            print(f"✅ Keyboard shortcut thành công!")
            
        except Exception as e:
            print(f"⚠️ Lỗi keyboard shortcut: {e}")
    
    if not search_success:
        print(f"❌ Tất cả phương pháp đều thất bại! Có thể cần:")
        print(f"   1. Đăng nhập Google Maps thủ công")
        print(f"   2. Kiểm tra kết nối internet")
        print(f"   3. Chờ Google Maps load hoàn toàn")
        return []
    
    print(f"⏳ Đang chờ kết quả tìm kiếm...")
    await asyncio.sleep(12)  # Tăng thời gian chờ kết quả
    
    # Kiểm tra xem có kết quả tìm kiếm không
    has_results = False
    result_selectors = [
        'a[href*="/maps/place/"]',
        '[data-result-index]',
        '[role="article"]',
        '.section-result',
        '[jsaction*="pane"]'
    ]
    
    print(f"🔍 Đang kiểm tra kết quả tìm kiếm...")
    for selector in result_selectors:
        try:
            elements = await page.query_selector_all(selector)
            if elements and len(elements) > 0:
                print(f"✅ Tìm thấy {len(elements)} kết quả với selector: {selector}")
                has_results = True
                break
        except:
            continue
    
    if not has_results:
        print(f"❌ Không tìm thấy kết quả tìm kiếm nào!")
        print(f"🔍 Đang kiểm tra nội dung trang...")
        
        # Debug: Lấy title và URL hiện tại
        current_url = page.url
        page_title = await page.title()
        print(f"📍 URL hiện tại: {current_url}")
        print(f"📄 Tiêu đề trang: {page_title}")
        
        # Kiểm tra xem có thông báo lỗi không
        error_messages = await page.query_selector_all('text="No results found"')
        if error_messages:
            print(f"⚠️ Tìm thấy thông báo 'No results found'")
        
        return []
    
    urls = []
    seen_urls = set()
    no_new_count = 0
    max_no_new = 5  # Tăng số lần thử
    
    print(f"📜 Bắt đầu scroll và thu thập URLs...")
    if limit:
        print(f"🎯 Mục tiêu: {limit} URLs")
    
    while no_new_count < max_no_new:
        # Kiem tra neu can dung (tu UI)
        if should_stop_callback and should_stop_callback():
            print(f"⏹ Dừng thu thập URLs theo yêu cầu")
            break
        
        # Kiem tra da du so luong chua
        if limit and len(urls) >= limit:
            print(f"✅ Đã đủ {limit} URLs")
            break
        
        # Chờ một chút trước khi tìm links
        await asyncio.sleep(2)
        
        links = await page.query_selector_all('a[href*="/maps/place/"]')
        
        old_count = len(urls)
        
        for link in links:
            if limit and len(urls) >= limit:
                break
            try:
                href = await link.get_attribute('href')
                if href and href not in seen_urls and '/maps/place/' in href:
                    urls.append(href)
                    seen_urls.add(href)
            except:
                continue
        
        new_count = len(urls)
        
        if new_count > old_count:
            print(f"📍 Tìm thấy: {new_count} URLs (+{new_count - old_count})")
            no_new_count = 0
        else:
            no_new_count += 1
            print(f"⏳ Không có URL mới, thử lại... ({no_new_count}/{max_no_new})")
        
        # Scroll với nhiều cách khác nhau
        try:
            # Cách 1: Scroll trong results panel
            results_div = await page.query_selector('[role="feed"]')
            if results_div:
                await results_div.evaluate('el => el.scrollTop = el.scrollHeight')
                await asyncio.sleep(3)  # Tăng thời gian chờ sau scroll
                
                # Scroll thêm một chút nữa
                await results_div.evaluate('el => el.scrollTop += 500')
                await asyncio.sleep(2)
            else:
                # Cách 2: Scroll toàn trang
                await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                await asyncio.sleep(3)
                
                # Cách 3: Scroll bằng Page Down
                await page.keyboard.press('PageDown')
                await asyncio.sleep(2)
        except Exception as e:
            print(f"⚠️ Lỗi scroll: {e}")
            break
    
    print(f"Hoan thanh! Tong cong: {len(urls)} URLs")
    return urls

async def crawl_place_by_url(page, url):
    """Crawl chi tiet tu URL - Lay day du thong tin"""
    import time
    start_time = time.time()
    
    try:
        # Them tham so hl=vi de force tieng Viet
        if '?' in url:
            url = url + '&hl=vi'
        else:
            url = url + '?hl=vi'
        
        print(f"  🔍 Đang crawl: {url}")
        
        # Tăng timeout và chờ network idle để đảm bảo trang load đầy đủ
        await page.goto(url, wait_until='networkidle', timeout=60000)
        
        # Chờ thêm để đảm bảo JavaScript load xong
        print(f"  ⏳ Đang chờ trang load đầy đủ...")
        await asyncio.sleep(5)
        
        # Chờ element chính xuất hiện
        try:
            await page.wait_for_selector('h1', timeout=10000)
            print(f"  ✅ Trang đã load xong")
        except:
            print(f"  ⚠️ Trang load chậm, tiếp tục crawl...")
        
        # Scroll để trigger lazy loading
        await page.evaluate('window.scrollTo(0, document.body.scrollHeight/2)')
        await asyncio.sleep(2)
        await page.evaluate('window.scrollTo(0, 0)')
        await asyncio.sleep(1)
        
        place_data = {}
        
        # Ten
        try:
            # Thử nhiều selector cho tên
            name_selectors = ['h1', '[data-attrid="title"]', '.x3AX1-LfntMc-header-title-title']
            name_element = None
            
            for selector in name_selectors:
                try:
                    name_element = await page.query_selector(selector)
                    if name_element:
                        break
                except:
                    continue
            
            if name_element:
                place_data['name'] = await name_element.inner_text()
                print(f"  📍 Tên: {place_data['name']}")
            else:
                place_data['name'] = ''
                print(f"  ⚠️ Không tìm thấy tên địa điểm")
        except:
            place_data['name'] = ''
        
        # Rating va reviews - Chờ và thử nhiều cách
        place_data['rating'] = ''
        place_data['reviews'] = ''
        
        try:
            print(f"  ⭐ Đang tìm rating và reviews...")
            
            # Chờ rating element xuất hiện
            rating_selectors = [
                '[data-value]',
                '.F7nice',
                '[aria-label*="sao"]',
                '[aria-label*="star"]'
            ]
            
            # Thử chờ rating element
            rating_found = False
            for selector in rating_selectors:
                try:
                    await page.wait_for_selector(selector, timeout=5000)
                    rating_found = True
                    break
                except:
                    continue
            
            if rating_found:
                print(f"  ✅ Tìm thấy rating element")
            else:
                print(f"  ⚠️ Không tìm thấy rating element, thử text search")
            
            # Chờ thêm để đảm bảo content load
            await asyncio.sleep(3)
            
            # Lay toan bo text cua trang
            page_text = await page.inner_text('body')
            
            # Pattern 1: "4.3 (123)" hoac "4.3(123)" - format pho bien nhat
            match = re.search(r'(\d+[.,]\d+)\s*\(([0-9,.]+)\)', page_text)
            if match:
                place_data['rating'] = match.group(1).replace(',', '.')
                place_data['reviews'] = match.group(2).replace(',', '').replace('.', '')
            else:
                # Pattern 2: "4.3" va "123" rieng biet
                # Tim rating truoc
                rating_match = re.search(r'(\d+[.,]\d+)\s*(?:sao|stars?|★)', page_text, re.IGNORECASE)
                if rating_match:
                    place_data['rating'] = rating_match.group(1).replace(',', '.')
                
                # Tim reviews
                # Pattern: "123 đánh giá" hoac "123 reviews" hoac "123 bài đánh giá"
                reviews_match = re.search(r'([0-9,.]+)\s*(?:đánh giá|bài đánh giá|reviews?)', page_text, re.IGNORECASE)
                if reviews_match:
                    place_data['reviews'] = reviews_match.group(1).replace(',', '').replace('.', '')
                
                # Neu van chua co, thu tim trong aria-label
                if not place_data['rating'] or not place_data['reviews']:
                    rating_elements = await page.query_selector_all('[aria-label*="sao"], [aria-label*="star"], [aria-label*="đánh giá"], [aria-label*="review"]')
                    for elem in rating_elements:
                        aria_label = await elem.get_attribute('aria-label')
                        if aria_label:
                            # Tim rating: "4,5 sao"
                            if not place_data['rating']:
                                rating_match = re.search(r'(\d+[.,]\d+)\s*(?:sao|star)', aria_label, re.IGNORECASE)
                                if rating_match:
                                    place_data['rating'] = rating_match.group(1).replace(',', '.')
                            
                            # Tim reviews: "123 đánh giá"
                            if not place_data['reviews']:
                                review_match = re.search(r'([0-9,.]+)\s*(?:đánh giá|reviews?)', aria_label, re.IGNORECASE)
                                if review_match:
                                    place_data['reviews'] = review_match.group(1).replace(',', '').replace('.', '')
        except Exception as e:
            print(f"  ⚠️ Lỗi lấy rating/reviews: {e}")
        
        # Dia chi - Thu nhieu selector khac nhau
        try:
            print(f"  🏠 Đang tìm địa chỉ...")
            place_data['address'] = ''
            
            # Chờ address elements load
            address_selectors = [
                'button[data-item-id="address"]',
                '[data-item-id="address"]',
                'button[aria-label*="Address"]',
                'button[aria-label*="Địa chỉ"]',
                '[aria-label*="Address"]',
                '[aria-label*="Địa chỉ"]',
                'div[data-value*="Việt Nam"]',
                'div[data-value*="Vietnam"]'
            ]
            
            # Thử chờ address element xuất hiện
            address_found = False
            for selector in address_selectors[:3]:  # Chỉ thử 3 selector chính
                try:
                    await page.wait_for_selector(selector, timeout=3000)
                    address_found = True
                    print(f"  ✅ Tìm thấy address element")
                    break
                except:
                    continue
            
            if not address_found:
                print(f"  ⚠️ Không tìm thấy address element, thử text search")
            
            # Chờ thêm để đảm bảo content load
            await asyncio.sleep(2)
            
            # Thu tung selector
            for selector in address_selectors:
                try:
                    address_elements = await page.query_selector_all(selector)
                    for address_element in address_elements:
                        try:
                            # Thu lay text
                            address_text = await address_element.inner_text()
                            if address_text and len(address_text.strip()) > 10:  # Dia chi phai co it nhat 10 ky tu
                                place_data['address'] = address_text.strip()
                                print(f"  🏠 Tìm thấy địa chỉ từ text: {place_data['address'][:50]}...")
                                break
                            
                            # Thu lay tu aria-label
                            aria_label = await address_element.get_attribute('aria-label')
                            if aria_label and len(aria_label.strip()) > 10:
                                place_data['address'] = aria_label.strip()
                                break
                            
                            # Thu lay tu data-value
                            data_value = await address_element.get_attribute('data-value')
                            if data_value and len(data_value.strip()) > 10:
                                place_data['address'] = data_value.strip()
                                break
                        except:
                            continue
                    
                    if place_data['address']:
                        break
                except:
                    continue
            
            # Neu van chua tim thay, tim trong noi dung trang
            if not place_data['address']:
                try:
                    page_text = await page.inner_text('body')
                    # Tim dia chi co chua "Việt Nam" hoac "Vietnam"
                    address_patterns = [
                        r'([^,\n]+,\s*[^,\n]+,\s*[^,\n]*(?:Việt Nam|Vietnam))',
                        r'([^,\n]+,\s*[^,\n]+,\s*[^,\n]*(?:TP\.HCM|Hà Nội|Đà Nẵng))',
                        r'([^,\n]+,\s*[^,\n]+,\s*[^,\n]*(?:Quận|Huyện|Thành phố))'
                    ]
                    
                    for pattern in address_patterns:
                        address_match = re.search(pattern, page_text, re.IGNORECASE)
                        if address_match:
                            place_data['address'] = address_match.group(1).strip()
                            print(f"  🏠 Tìm thấy địa chỉ từ page text: {place_data['address'][:50]}...")
                            break
                except:
                    pass
            
            # Neu van khong co thi de trong
            if not place_data['address']:
                place_data['address'] = ''
                
        except Exception as e:
            print(f"  ⚠️ Lỗi lấy địa chỉ: {e}")
            place_data['address'] = ''
        
        # Phone - Thu nhieu selector khac nhau
        try:
            print(f"  📞 Đang tìm số điện thoại...")
            place_data['phone'] = ''
            
            # Chờ phone elements load
            priority_phone_selectors = [
                '[data-item-id*="phone"]',
                'button[data-item-id*="phone"]',
                '[aria-label*="Phone"]',
                'a[href^="tel:"]'
            ]
            
            # Thử chờ phone element xuất hiện
            phone_found = False
            for selector in priority_phone_selectors:
                try:
                    await page.wait_for_selector(selector, timeout=3000)
                    phone_found = True
                    print(f"  ✅ Tìm thấy phone element")
                    break
                except:
                    continue
            
            if not phone_found:
                print(f"  ⚠️ Không tìm thấy phone element, thử text search")
            
            # Chờ thêm để đảm bảo content load
            await asyncio.sleep(2)
            
            # Danh sach cac selector co the chua so dien thoai
            phone_selectors = [
                '[data-item-id*="phone"]',
                'button[data-item-id*="phone"]',
                '[aria-label*="Phone"]',
                '[aria-label*="Điện thoại"]',
                '[aria-label*="Call"]',
                '[aria-label*="Tel"]',
                '[aria-label*="Telephone"]',
                'button[aria-label*="Phone"]',
                'button[aria-label*="Điện thoại"]',
                'button[aria-label*="Call"]',
                'button[aria-label*="Tel"]',
                'div[data-value*="+"]',
                'div[data-value*="0"]',
                'span[data-value*="+"]',
                'span[data-value*="0"]',
                'a[href^="tel:"]',
                'button[data-value*="phone"]',
                'div[class*="phone"]',
                'span[class*="phone"]'
            ]
            
            # Thu tung selector
            for selector in phone_selectors:
                try:
                    phone_elements = await page.query_selector_all(selector)
                    for phone_element in phone_elements:
                        try:
                            # Xu ly dac biet cho tel: links
                            if phone_element.tag_name == 'a':
                                href = await phone_element.get_attribute('href')
                                if href and href.startswith('tel:'):
                                    tel_number = href.replace('tel:', '').strip()
                                    formatted_phone = format_phone_number(tel_number)
                                    if formatted_phone:
                                        place_data['phone'] = formatted_phone
                                        print(f"  📞 Tìm thấy SĐT từ tel link: {place_data['phone']}")
                                        break
                            
                            # Thu lay text
                            phone_text = await phone_element.inner_text()
                            if phone_text:
                                formatted_phone = format_phone_number(phone_text)
                                if formatted_phone:
                                    place_data['phone'] = formatted_phone
                                    print(f"  📞 Tìm thấy SĐT từ text: {place_data['phone']}")
                                    break
                            
                            # Thu lay tu aria-label
                            aria_label = await phone_element.get_attribute('aria-label')
                            if aria_label:
                                formatted_phone = format_phone_number(aria_label)
                                if formatted_phone:
                                    place_data['phone'] = formatted_phone
                                    print(f"  📞 Tìm thấy SĐT từ aria-label: {place_data['phone']}")
                                    break
                            
                            # Thu lay tu data-value
                            data_value = await phone_element.get_attribute('data-value')
                            if data_value:
                                formatted_phone = format_phone_number(data_value)
                                if formatted_phone:
                                    place_data['phone'] = formatted_phone
                                    print(f"  📞 Tìm thấy SĐT từ data-value: {place_data['phone']}")
                                    break
                        except:
                            continue
                    
                    if place_data['phone']:
                        break
                except:
                    continue
            
            # Neu van chua tim thay, tim trong toan bo noi dung trang
            if not place_data['phone']:
                try:
                    page_text = await page.inner_text('body')
                    formatted_phone = format_phone_number(page_text)
                    if formatted_phone:
                        place_data['phone'] = formatted_phone
                        print(f"  📞 Tìm thấy SĐT từ page text: {place_data['phone']}")
                except:
                    pass
            
            # Neu van khong co thi de trong
            if not place_data['phone']:
                place_data['phone'] = ''
                
        except Exception as e:
            print(f"  ⚠️ Lỗi lấy số điện thoại: {e}")
            place_data['phone'] = ''
        
        # Website - Thu nhieu selector khac nhau
        try:
            place_data['website'] = ''
            
            # Danh sach cac selector co the chua website
            website_selectors = [
                'a[data-item-id="authority"]',
                'button[data-item-id="authority"]',
                '[data-item-id="authority"]',
                'a[aria-label*="Website"]',
                'a[aria-label*="Trang web"]',
                'button[aria-label*="Website"]',
                'button[aria-label*="Trang web"]',
                'a[href*="http"]:not([href*="google.com"]):not([href*="gstatic"])',
                'div[data-value*="http"]',
                'span[data-value*="http"]'
            ]
            
            # Thu tung selector
            for selector in website_selectors:
                try:
                    website_elements = await page.query_selector_all(selector)
                    for website_element in website_elements:
                        try:
                            # Thu lay href
                            href = await website_element.get_attribute('href')
                            if href and 'google.com/maps' not in href and 'gstatic' not in href and 'javascript:' not in href:
                                place_data['website'] = href
                                print(f"  🌐 Tìm thấy website từ href: {place_data['website']}")
                                break
                            
                            # Thu lay tu aria-label
                            aria_label = await website_element.get_attribute('aria-label')
                            if aria_label and ('http' in aria_label or 'www.' in aria_label):
                                # Tim URL trong aria-label
                                url_match = re.search(r'(https?://[^\s]+|www\.[^\s]+)', aria_label)
                                if url_match:
                                    place_data['website'] = url_match.group(1)
                                    break
                            
                            # Thu lay tu data-value
                            data_value = await website_element.get_attribute('data-value')
                            if data_value and ('http' in data_value or 'www.' in data_value):
                                url_match = re.search(r'(https?://[^\s]+|www\.[^\s]+)', data_value)
                                if url_match:
                                    place_data['website'] = url_match.group(1)
                                    break
                            
                            # Thu lay text
                            text_content = await website_element.inner_text()
                            if text_content and ('http' in text_content or 'www.' in text_content):
                                url_match = re.search(r'(https?://[^\s]+|www\.[^\s]+)', text_content)
                                if url_match:
                                    place_data['website'] = url_match.group(1)
                                    break
                            
                            # Thu click de lay URL (chi neu chua co website)
                            if not href and not place_data['website']:
                                try:
                                    async with page.context.expect_page(timeout=3000) as new_page_info:
                                        await website_element.click()
                                        await asyncio.sleep(1)
                                    
                                    new_page = await new_page_info.value
                                    await asyncio.sleep(1)
                                    website_url = new_page.url
                                    await new_page.close()
                                    
                                    if website_url and 'google.com/maps' not in website_url and 'gstatic' not in website_url:
                                        place_data['website'] = website_url
                                        break
                                except:
                                    continue
                        except:
                            continue
                    
                    if place_data['website']:
                        break
                except:
                    continue
            
            # Neu van chua tim thay, tim trong noi dung trang
            if not place_data['website']:
                try:
                    page_text = await page.inner_text('body')
                    # Tim URL trong trang
                    url_matches = re.findall(r'(https?://[^\s]+(?:\.com|\.vn|\.net|\.org)[^\s]*)', page_text)
                    for url in url_matches:
                        if 'google.com' not in url and 'gstatic' not in url and 'facebook.com' not in url:
                            place_data['website'] = url
                            break
                except:
                    pass
            
            # Neu van khong co thi de trong
            if not place_data['website']:
                place_data['website'] = ''
                
        except Exception as e:
            print(f"  ⚠️ Lỗi lấy website: {e}")
            place_data['website'] = ''
        
        # Gio dong cua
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
                page_text = await page.inner_text('body')
                closes_match = re.search(r'Closes?\s+(\d+(?::\d+)?\s*(?:AM|PM|am|pm)?)', page_text, re.IGNORECASE)
                if closes_match:
                    place_data['hours'] = f"Closes {closes_match.group(1)}"
        except:
            place_data['hours'] = ''
        
        # === LAY THONG TIN TU TAB "GIOI THIEU" ===
        try:
            # Click vao tab "Gioi thieu"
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
                        await asyncio.sleep(2)
                        break
                except:
                    continue
            
            # Lay tat ca text trong tab About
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
            place_data['credit_cards'] = 'Thẻ tín dụng' in about_text or 'Credit card' in about_text or 'Thẻ ghi nợ' in about_text
            place_data['cash_only'] = 'Chỉ nhận tiền mặt' in about_text or 'Cash only' in about_text
            
            # Highlights
            highlights = []
            highlight_patterns = [
                r'Cà phê ngon', r'Trà ngon', r'Đồ ăn ngon', r'Phục vụ nhanh',
                r'Không gian yên tĩnh', r'Phù hợp làm việc', r'Phù hợp nhóm',
                r'Thân thiện gia đình', r'LGBTQ\+ friendly', r'Romantic',
                r'Cozy', r'Trendy', r'Casual', r'Upscale'
            ]
            
            for pattern in highlight_patterns:
                if re.search(pattern, about_text, re.IGNORECASE):
                    highlights.append(pattern.replace(r'\+', '+').replace(r'\\', ''))
            
            place_data['highlights'] = ', '.join(highlights) if highlights else ''
            
            # Description
            place_data['description'] = ''
            try:
                desc_elements = await page.query_selector_all('[class*="description"], [class*="about"]')
                for elem in desc_elements:
                    text = await elem.inner_text()
                    if len(text) > 50 and len(text) < 500:
                        place_data['description'] = text.strip()
                        break
            except:
                pass
            
            # Plus Code
            place_data['plus_code'] = ''
            plus_code_match = re.search(r'([A-Z0-9]{4}\+[A-Z0-9]{2,3})', about_text)
            if plus_code_match:
                place_data['plus_code'] = plus_code_match.group(1)
            
        except Exception as e:
            pass
        
        # === LAY 3 BINH LUAN DAU TIEN ===
        try:
            print(f"  🔍 Đang tìm tab Bài đánh giá...")
            
            # Scroll xuong de load reviews
            await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(1)
            
            # Click vao tab "Bài đánh giá" / "Reviews"
            reviews_tab_clicked = False
            
            # Cach 1: Tim button co text chinh xac "Bài đánh giá" hoac "Reviews"
            try:
                buttons = await page.query_selector_all('button[role="tab"]')
                for button in buttons:
                    try:
                        text = await button.inner_text()
                        if text and (text.strip() == 'Bài đánh giá' or text.strip() == 'Reviews'):
                            await button.click()
                            await asyncio.sleep(3)
                            reviews_tab_clicked = True
                            print(f"  ✓ Đã click vào tab Bài đánh giá")
                            break
                    except:
                        continue
            except:
                pass
            
            # Cach 2: Tim theo aria-label
            if not reviews_tab_clicked:
                try:
                    reviews_tab = await page.query_selector('button[aria-label*="Reviews"], button[aria-label*="Bài đánh giá"]')
                    if reviews_tab:
                        await reviews_tab.click()
                        await asyncio.sleep(3)
                        reviews_tab_clicked = True
                        print(f"  ✓ Đã click vào tab Bài đánh giá (aria-label)")
                except:
                    pass
            
            # Cach 3: Tim tat ca cac tab va chon tab co chua "review" hoac "đánh giá"
            if not reviews_tab_clicked:
                try:
                    all_buttons = await page.query_selector_all('button')
                    for button in all_buttons:
                        try:
                            text = await button.inner_text()
                            if text and ('Bài đánh giá' in text or 'Reviews' in text or 'đánh giá' in text.lower()):
                                await button.click()
                                await asyncio.sleep(3)
                                reviews_tab_clicked = True
                                print(f"  ✓ Đã click vào tab Bài đánh giá (text search)")
                                break
                        except:
                            continue
                except:
                    pass
            
            if not reviews_tab_clicked:
                print(f"  ⚠ Không tìm thấy tab Bài đánh giá")
            
            # Doi them de reviews load
            await asyncio.sleep(2)
            
            # Scroll trong phan reviews de load reviews
            print(f"  ℹ Đang scroll để load reviews...")
            try:
                # Tim phan chua reviews va scroll xuong
                reviews_container = await page.query_selector('[role="main"]')
                if reviews_container:
                    # Scroll xuong 300px
                    await reviews_container.evaluate('el => el.scrollTop = 300')
                    await asyncio.sleep(1.5)
                    # Scroll them 300px nua
                    await reviews_container.evaluate('el => el.scrollTop = 600')
                    await asyncio.sleep(1.5)
                    # Scroll ve dau de lay 3 review dau tien
                    await reviews_container.evaluate('el => el.scrollTop = 0')
                    await asyncio.sleep(1)
                    print(f"  ✓ Đã scroll xong")
            except Exception as e:
                print(f"  ⚠ Không scroll được: {e}")
            
            # Lay 3 binh luan dau tien
            reviews_data = []
            
            # Tim cac review elements - thu nhieu selector
            review_elements = []
            
            # Selector 1: Tim theo data-review-id
            review_elements = await page.query_selector_all('[data-review-id]')
            print(f"  ℹ Tìm thấy {len(review_elements)} reviews (data-review-id)")
            
            # Selector 2: Neu khong co, tim theo class jftimc (review container)
            if not review_elements:
                review_elements = await page.query_selector_all('.jftimc')
                print(f"  ℹ Tìm thấy {len(review_elements)} reviews (jftimc)")
            
            # Selector 3: Tim theo div co class review
            if not review_elements:
                review_elements = await page.query_selector_all('div[jslog*="review"]')
                print(f"  ℹ Tìm thấy {len(review_elements)} reviews (jslog)")
            
            # Lay 3 review dau tien (co de-duplicate)
            seen_reviews = set()  # De tranh trung lap
            seen_review_ids = set()  # De tranh trung lap theo review ID
            
            for review_elem in review_elements:
                if len(reviews_data) >= 3:
                    break
                    
                try:
                    # KIEM TRA TRUNG LAP NGAY TU DAU bang review ID
                    current_review_id = await review_elem.get_attribute('data-review-id')
                    if current_review_id and current_review_id in seen_review_ids:
                        # Bo qua review trung lap
                        continue
                    
                    # Danh dau review ID da thay
                    if current_review_id:
                        seen_review_ids.add(current_review_id)
                    
                    review_info = {}
                    
                    # Lay toan bo text cua review de debug
                    full_text = await review_elem.inner_text()
                    
                    # BO QUA cac element khong phai review that (text qua ngan)
                    if len(full_text.strip()) < 100:
                        continue
                    
                    # Ten nguoi binh luan
                    try:
                        # Cach 1: Tim theo class d4r55 fontTitleMedium
                        name_elem = await review_elem.query_selector('.d4r55.fontTitleMedium, div.d4r55')
                        if name_elem:
                            reviewer_name = await name_elem.inner_text()
                            review_info['reviewer_name'] = reviewer_name.strip()
                        
                        # Cach 2: Tim button co aria-label (avatar)
                        if not review_info.get('reviewer_name'):
                            name_elem = await review_elem.query_selector('button[aria-label]')
                            if name_elem:
                                aria_label = await name_elem.get_attribute('aria-label')
                                if aria_label:
                                    # Lay ten tu aria-label
                                    name_match = re.search(r'(?:Photo of|Ảnh của)\s+(.+)', aria_label)
                                    if name_match:
                                        review_info['reviewer_name'] = name_match.group(1).strip()
                                    else:
                                        review_info['reviewer_name'] = aria_label.strip()
                        
                        # Cach 3: Neu chua co, lay dong dau tien cua text
                        if not review_info.get('reviewer_name'):
                            lines = full_text.split('\n')
                            if lines:
                                # Dong dau tien thuong la ten
                                review_info['reviewer_name'] = lines[0].strip()
                    except Exception as e:
                        review_info['reviewer_name'] = ''
                    
                    # So sao danh gia
                    try:
                        reviewer_rating = ''
                        
                        # Cach 1: Tim theo class kvMYJc (chua so sao)
                        rating_elem = await review_elem.query_selector('.kvMYJc, div.kvMYJc')
                        if rating_elem:
                            rating_text = await rating_elem.get_attribute('aria-label')
                            if rating_text and ('star' in rating_text.lower() or 'sao' in rating_text.lower()):
                                rating_match = re.search(r'(\d+)\s*(?:star|sao)', rating_text, re.IGNORECASE)
                                if rating_match:
                                    reviewer_rating = rating_match.group(1)
                        
                        # Cach 2: Tim element co aria-label chua "star" hoac "sao"
                        if not reviewer_rating:
                            rating_elems = await review_elem.query_selector_all('[aria-label]')
                            for elem in rating_elems:
                                aria_label = await elem.get_attribute('aria-label')
                                if aria_label and ('star' in aria_label.lower() or 'sao' in aria_label.lower()):
                                    # Lay so sao
                                    rating_match = re.search(r'(\d+)\s*(?:star|sao)', aria_label, re.IGNORECASE)
                                    if rating_match:
                                        reviewer_rating = rating_match.group(1)
                                        break
                        
                        # Cach 3: Tim theo role="img" va aria-label
                        if not reviewer_rating:
                            img_ratings = await review_elem.query_selector_all('[role="img"]')
                            for img in img_ratings:
                                aria_label = await img.get_attribute('aria-label')
                                if aria_label and ('star' in aria_label.lower() or 'sao' in aria_label.lower()):
                                    rating_match = re.search(r'(\d+)', aria_label)
                                    if rating_match:
                                        reviewer_rating = rating_match.group(1)
                                        break
                        
                        # Cach 4: Tim trong span co class chua "star"
                        if not reviewer_rating:
                            star_spans = await review_elem.query_selector_all('span[class*="star"], span[aria-label*="star"], span[aria-label*="sao"]')
                            for span in star_spans:
                                aria_label = await span.get_attribute('aria-label')
                                if aria_label:
                                    rating_match = re.search(r'(\d+)', aria_label)
                                    if rating_match:
                                        reviewer_rating = rating_match.group(1)
                                        break
                        
                        # Cach 5: Tim trong full_text (dong co "star" hoac "★")
                        if not reviewer_rating:
                            lines = full_text.split('\n')
                            for line in lines:
                                if '★' in line or 'star' in line.lower():
                                    rating_match = re.search(r'(\d+)\s*(?:star|★)', line, re.IGNORECASE)
                                    if rating_match:
                                        reviewer_rating = rating_match.group(1)
                                        break
                        
                        review_info['reviewer_rating'] = reviewer_rating if reviewer_rating else ''
                    except:
                        review_info['reviewer_rating'] = ''
                    
                    # Noi dung binh luan
                    try:
                        # Thu click "Xem bản gốc" neu co ban dich
                        try:
                            original_buttons = await review_elem.query_selector_all('button')
                            for btn in original_buttons:
                                btn_text = await btn.inner_text()
                                if btn_text and ('Xem bản gốc' in btn_text or 'See original' in btn_text or 'original' in btn_text.lower()):
                                    await btn.click()
                                    await asyncio.sleep(0.8)
                                    full_text = await review_elem.inner_text()
                                    break
                        except:
                            pass
                        
                        # Thu click "Xem thêm" neu co
                        try:
                            more_buttons = await review_elem.query_selector_all('button')
                            for btn in more_buttons:
                                btn_text = await btn.inner_text()
                                if btn_text and ('Thêm' in btn_text or 'More' in btn_text or 'more' in btn_text):
                                    await btn.click()
                                    await asyncio.sleep(0.5)
                                    full_text = await review_elem.inner_text()
                                    break
                        except:
                            pass
                        
                        # Lay noi dung review tu full_text
                        lines = full_text.split('\n')
                        review_text_lines = []
                        
                        # Loc bo cac dong khong can thiet
                        for line in lines:
                            line = line.strip()
                            
                            # Bo qua cac dong nay:
                            # - Ten nguoi review (dong dau)
                            # - "Local Guide", "reviews", "photos"
                            # - Thoi gian: "tháng trước", "năm trước", etc
                            # - So luong review: "X bài đánh giá"
                            # - Dong ngan (< 10 ky tu)
                            # - "Translated by Google"
                            if (
                                not line or
                                len(line) < 10 or
                                'Local Guide' in line or
                                'reviews' in line.lower() or
                                'photos' in line.lower() or
                                'bài đánh giá' in line.lower() or
                                'tháng trước' in line.lower() or
                                'năm trước' in line.lower() or
                                'ngày trước' in line.lower() or
                                'tuần trước' in line.lower() or
                                'months ago' in line.lower() or
                                'years ago' in line.lower() or
                                'days ago' in line.lower() or
                                'weeks ago' in line.lower() or
                                'Translated by Google' in line or
                                'See original' in line or
                                'Xem bản gốc' in line or
                                re.match(r'^\d+\s*(reviews?|photos?|bài đánh giá)', line, re.IGNORECASE)
                            ):
                                continue
                            
                            # Lay noi dung review
                            review_text_lines.append(line)
                        
                        review_text = ' '.join(review_text_lines).strip()
                        review_info['review_text'] = review_text
                    except:
                        review_info['review_text'] = ''
                    
                    # Anh dinh kem trong review (khong phai avatar)
                    try:
                        review_images = []
                        
                        # Cach 1: Tim button co data-photo-index TRONG review element (khong lay tu parent)
                        # Chi lay cac button truc tiep trong review nay, khong lay cua review khac
                        photo_buttons = await review_elem.query_selector_all('button[data-photo-index][data-review-id]')
                        
                        # Neu khong co data-review-id, thu cach khac
                        if not photo_buttons:
                            photo_buttons = await review_elem.query_selector_all('button[data-photo-index]')
                        
                        # Su dung current_review_id da lay tu dau (khong can lay lai)
                        for photo_btn in photo_buttons:
                            try:
                                # Kiem tra xem button co thuoc review nay khong
                                btn_review_id = await photo_btn.get_attribute('data-review-id')
                                
                                # Neu button co review-id va khac voi review hien tai, bo qua
                                if btn_review_id and current_review_id and btn_review_id != current_review_id:
                                    continue
                                
                                # Lay style attribute
                                style = await photo_btn.get_attribute('style')
                                if style and 'background-image' in style:
                                    # Trich xuat URL tu background-image: url("...")
                                    match = re.search(r'url\(["\']?(https://[^"\']+)["\']?\)', style)
                                    if match:
                                        img_url = match.group(1)
                                        # Tranh trung lap
                                        if img_url not in review_images:
                                            review_images.append(img_url)
                            except:
                                continue
                        
                        # Cach 2: Neu khong co, thu tim img tag (fallback)
                        if not review_images:
                            all_imgs = await review_elem.query_selector_all('img[src*="googleusercontent"]')
                            # Bo qua anh dau tien (avatar)
                            for idx, img in enumerate(all_imgs):
                                if idx == 0:
                                    continue
                                img_src = await img.get_attribute('src')
                                if img_src and img_src not in review_images:
                                    review_images.append(img_src)
                        
                        # Noi tat ca cac anh bang dau phay
                        review_info['review_image'] = ', '.join(review_images) if review_images else ''
                    except:
                        review_info['review_image'] = ''
                    
                    # Tao signature de kiem tra trung lap (backup check)
                    review_signature = f"{review_info.get('reviewer_name', '')}|{review_info.get('review_text', '')[:50]}"
                    
                    # Chi them neu chua co (tranh trung lap)
                    if review_signature not in seen_reviews:
                        seen_reviews.add(review_signature)
                        reviews_data.append(review_info)
                        print(f"  ✓ Review {len(reviews_data)}: {review_info.get('reviewer_name', 'Unknown')[:30]} - {review_info.get('reviewer_rating', 'N/A')} sao")
                    
                except Exception as e:
                    print(f"  ✗ Lỗi khi lấy review: {e}")
                    continue
            
            # Luu vao place_data
            for i, review in enumerate(reviews_data, 1):
                place_data[f'review{i}_name'] = review.get('reviewer_name', '')
                place_data[f'review{i}_rating'] = review.get('reviewer_rating', '')
                place_data[f'review{i}_text'] = review.get('review_text', '')
                place_data[f'review{i}_image'] = review.get('review_image', '')
            
            # Neu khong du 3 review, them cac truong trong
            for i in range(len(reviews_data) + 1, 4):
                place_data[f'review{i}_name'] = ''
                place_data[f'review{i}_rating'] = ''
                place_data[f'review{i}_text'] = ''
                place_data[f'review{i}_image'] = ''
            
            print(f"  ℹ Tổng số reviews đã lấy: {len(reviews_data)}/3")
                
        except Exception as e:
            # Neu loi, them cac truong trong
            for i in range(1, 4):
                place_data[f'review{i}_name'] = ''
                place_data[f'review{i}_rating'] = ''
                place_data[f'review{i}_text'] = ''
                place_data[f'review{i}_image'] = ''
        
        place_data['url'] = url
        
        # Debug summary với thời gian
        import time
        end_time = time.time()
        crawl_time = end_time - start_time if 'start_time' in locals() else 0
        
        print(f"  ✅ Crawl hoàn thành (⏱️ {crawl_time:.1f}s):")
        print(f"     📍 Tên: {place_data.get('name', 'N/A')}")
        print(f"     ⭐ Rating: {place_data.get('rating', 'N/A')} ({place_data.get('reviews', 'N/A')} reviews)")
        print(f"     🏠 Địa chỉ: {'Có' if place_data.get('address') else 'Không có'}")
        print(f"     📞 SĐT: {'Có' if place_data.get('phone') else 'Không có'}")
        print(f"     🌐 Website: {'Có' if place_data.get('website') else 'Không có'}")
        print(f"     🕒 Giờ mở: {'Có' if place_data.get('hours') else 'Không có'}")
        
        return place_data
        
    except Exception as e:
        return None

async def upload_to_sheets_async(data, sheet_name, query, location, category, sheet_url=None, worksheet_name=None):
    """Upload to Google Sheets"""
    try:
        from google_sheets_writer import GoogleSheetsWriter
        import os
        
        def sync_upload():
            try:
                # Tim file credentials.json
                if os.path.exists("credentials.json"):
                    cred_file = "credentials.json"
                else:
                    print("Khong tim thay credentials.json - Bo qua upload Sheets")
                    return False
                
                sheets_writer = GoogleSheetsWriter(credentials_file=cred_file)
                
                if not sheets_writer.authenticate():
                    return False
                
                # Neu co sheet_url truyen vao thi dung, khong thi dung mac dinh
                if not sheet_url:
                    # Link sheet mac dinh
                    default_sheet_url = "https://docs.google.com/spreadsheets/d/18vn8Fz7HOHiPfd79Fq5mddXbyjyJtlHra-2TFVPVn0I/edit?pli=1&gid=1568469009#gid=1568469009"
                    use_sheet_url = default_sheet_url
                else:
                    use_sheet_url = sheet_url
                
                # Neu co worksheet_name truyen vao thi dung, khong thi dung mac dinh
                if not worksheet_name:
                    use_worksheet_name = "crawldatamap_2"
                else:
                    use_worksheet_name = worksheet_name
                
                if not sheets_writer.create_or_open_sheet(sheet_url=use_sheet_url, worksheet_name=use_worksheet_name):
                    return False
                
                query_info = {
                    'query': query,
                    'location': location,
                    'category': category,
                    'sheet_name': sheet_name
                }
                
                return sheets_writer.write_crawl_data(data, query_info)
                
            except Exception as e:
                print(f"Loi sync upload: {e}")
                return False
        
        loop = asyncio.get_event_loop()
        success = await loop.run_in_executor(None, sync_upload)
        
        return success
        
    except Exception as e:
        print(f"Loi async upload: {e}")
        return False

def show_suggestions():
    """Hien thi goi y tinh thanh va the loai"""
    print("\n" + "="*60)
    print("GOI Y TINH THANH VA THE LOAI")
    print("="*60)
    
    print("\nTINH THANH PHO:")
    cities = get_all_cities()
    for i, city in enumerate(cities, 1):
        print(f"  {i}. {city}")
    
    print("\nTHE LOAI DIA DIEM:")
    categories = get_all_categories()
    for i, cat in enumerate(categories, 1):
        if i % 3 == 1:
            print(f"  {cat}", end="")
        elif i % 3 == 2:
            print(f" | {cat}", end="")
        else:
            print(f" | {cat}")
    
    print("\n" + "="*60)
    input("\nNhan Enter de quay lai menu...")

def get_all_categories():
    """Lay danh sach tat ca the loai"""
    return [
        # Ăn uống
        "Quán cafe", "Nhà hàng", "Quán nhậu", "Quán nước",
        "Quán cơm", "Quán phở", "Quán bún", "Quán bánh mì",
        "Quán trà sữa", "Quán mì cay", "Quán chè", "Quán nướng", "Quán lẩu", "Quán buffet",
        
        # Lưu trú
        "Khách sạn", "Resort", "Homestay", "Nhà nghỉ",
        
        # Sức khỏe - Làm đẹp
        "Spa", "Massage", "Gym", "Yoga",
        
        # Mua sắm
        "Siêu thị", "Chợ", "Cửa hàng tiện lợi", "Tiệm tạp hóa",
        "Nhà sách", "Hiệu sách",
        "Cửa hàng điện máy", "Điện máy",
        "Cửa hàng điện thoại", "Bán điện thoại",
        "Sửa điện thoại", "Sửa chữa điện thoại",
        "Cửa hàng thời trang", "Shop quần áo",
        "Cửa hàng giày dép",
        "Cửa hàng mỹ phẩm",
        "Cửa hàng nội thất",
        
        # Y tế
        "Bệnh viện", "Phòng khám", "Nhà thuốc",
        
        # Giáo dục
        "Trường học", "Trung tâm Anh ngữ", "Trung tâm tin học",
        
        # Giải trí
        "Rạp chiếu phim", "Karaoke", "Bar", "Pub",
        "Công viên", "Bảo tàng", "Di tích lịch sử"
    ]

def get_all_cities(country="Vietnam"):
    """
    Lay danh sach tat ca tinh thanh theo quoc gia
    
    Args:
        country: Ten quoc gia (Vietnam, Cambodia, etc.)
    
    Returns:
        List cac tinh thanh
    """
    try:
        import json
        import os
        
        # Doc file locations.json
        locations_file = os.path.join(os.path.dirname(__file__), 'data', 'locations.json')
        
        if os.path.exists(locations_file):
            with open(locations_file, 'r', encoding='utf-8') as f:
                locations_data = json.load(f)
                return locations_data.get(country, [])
        else:
            # Fallback: Tra ve danh sach Viet Nam mac dinh
            return [
                "Hà Nội", "Hồ Chí Minh", "Đà Nẵng", "Hải Phòng", "Cần Thơ",
                "Hải Dương", "Bắc Ninh", "Bắc Giang", "Hưng Yên", "Thái Bình",
                "Nam Định", "Ninh Bình", "Hạ Long", "Quảng Ninh", "Thái Nguyên",
                "Vĩnh Phúc", "Phú Thọ", "Hòa Bình", "Hà Nam", "Thanh Hóa",
                "Nghệ An", "Hà Tĩnh", "Vinh", "Quảng Bình", "Quảng Trị", "Huế",
                "Quảng Nam", "Hội An", "Tam Kỳ", "Quảng Ngãi", "Bình Định",
                "Quy Nhơn", "Phú Yên", "Tuy Hòa", "Khánh Hòa", "Nha Trang",
                "Cam Ranh", "Ninh Thuận", "Phan Rang", "Bình Thuận", "Phan Thiết",
                "Kon Tum", "Gia Lai", "Pleiku", "Đắk Lắk", "Buôn Ma Thuột",
                "Đắk Nông", "Lâm Đồng", "Đà Lạt", "Bình Phước", "Bình Dương",
                "Thủ Dầu Một", "Đồng Nai", "Biên Hòa", "Bà Rịa Vũng Tàu",
                "Vũng Tàu", "Long An", "Tân An", "Tiền Giang", "Mỹ Tho",
                "Bến Tre", "Trà Vinh", "Vĩnh Long", "Đồng Tháp", "Cao Lãnh",
                "An Giang", "Long Xuyên", "Châu Đốc", "Kiên Giang", "Rạch Giá",
                "Phú Quốc", "Cà Mau", "Bạc Liêu", "Sóc Trăng", "Hậu Giang", "Vị Thanh"
            ]
    except Exception as e:
        print(f"Loi doc locations.json: {e}")
        # Fallback
        return ["Hà Nội", "Hồ Chí Minh", "Đà Nẵng"]


def get_all_countries():
    """
    Lay danh sach tat ca quoc gia
    
    Returns:
        List cac quoc gia
    """
    try:
        import json
        import os
        
        locations_file = os.path.join(os.path.dirname(__file__), 'data', 'locations.json')
        
        if os.path.exists(locations_file):
            with open(locations_file, 'r', encoding='utf-8') as f:
                locations_data = json.load(f)
                return list(locations_data.keys())
        else:
            return ["Vietnam"]
    except Exception as e:
        print(f"Loi doc locations.json: {e}")
        return ["Vietnam"]


def translate_keyword(keyword, country="Vietnam"):
    """
    Dich tu khoa sang ngon ngu phu hop voi quoc gia
    
    Args:
        keyword: Tu khoa tieng Viet
        country: Quoc gia (Vietnam, Cambodia, Thailand)
    
    Returns:
        Tu khoa da dich (neu co), hoac tu khoa goc
    """
    try:
        import json
        import os
        
        translations_file = os.path.join(os.path.dirname(__file__), 'data', 'keyword_translations.json')
        
        if os.path.exists(translations_file):
            with open(translations_file, 'r', encoding='utf-8') as f:
                translations = json.load(f)
                
                # Neu co ban dich cho quoc gia nay
                if country in translations:
                    country_translations = translations[country]
                    
                    # Tim tu khoa trong danh sach
                    if keyword in country_translations:
                        translated = country_translations[keyword]
                        print(f"  🌐 Dich '{keyword}' -> '{translated}' ({country})")
                        return translated
        
        # Neu khong co ban dich, tra ve tu khoa goc
        return keyword
        
    except Exception as e:
        print(f"  ⚠️ Loi dich tu khoa: {e}")
        return keyword


def get_search_suggestions(keyword, country="Vietnam"):
    """
    Goi y cac tu khoa tim kiem khac cho quoc gia
    
    Args:
        keyword: Tu khoa goc
        country: Quoc gia
    
    Returns:
        List cac goi y tim kiem
    """
    suggestions = []
    
    # Dich tu khoa
    translated = translate_keyword(keyword, country)
    
    if country == "Vietnam":
        suggestions = [
            keyword,
            f"{keyword} Vietnam",
        ]
    elif country == "Cambodia":
        suggestions = [
            translated,
            f"{translated} Cambodia",
            f"{keyword} Cambodia",  # Giu tu khoa goc
        ]
    elif country == "Thailand":
        suggestions = [
            translated,
            f"{translated} Thailand",
            f"{keyword} Thailand",  # Giu tu khoa goc
        ]
    
    return suggestions

async def crawl_single_location(playwright, browser, page, location, category, limit):
    """Crawl 1 dia diem"""
    all_results = []
    
    try:
        print(f"\n{'='*60}")
        print(f"DIA DIEM: {location}")
        print(f"THE LOAI: {category}")
        print(f"{'='*60}")
        
        print(f"\nBuoc 1: Thu thap URLs...")
        urls = await collect_all_urls_with_scroll(page, category, location, limit=limit)
        print(f"Tim thay {len(urls)} URLs")
        
        if len(urls) == 0:
            print(f"Khong tim thay URL nao cho {location}")
            return all_results
        
        print(f"\nBuoc 2: Crawl chi tiet...")
        
        for i, url in enumerate(urls, 1):
            place_data = await crawl_place_by_url(page, url)
            if place_data and place_data.get('name'):
                # Clean data
                for key in ['name', 'address', 'phone', 'website', 'hours']:
                    if key in place_data:
                        place_data[key] = clean_text_for_sheets(place_data[key])
                
                # Bo cot index
                place_data['category'] = category
                place_data['location'] = location
                place_data['crawled_at'] = datetime.now().isoformat()
                all_results.append(place_data)
                print(f"{i}/{len(urls)} - {place_data['name']}")
        
        # Save to file
        os.makedirs('data', exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/fast_batch_{category.replace(' ', '_')}_{location.replace(' ', '_')}_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump({
                'crawl_info': {
                    'query': category,
                    'location': location,
                    'category': category,
                    'total_crawled': len(all_results),
                    'created_at': datetime.now().isoformat()
                },
                'data': all_results
            }, f, ensure_ascii=False, indent=2)
        
        print(f"\nLuu file: {filename}")
        
        # Upload to Google Sheets
        if len(all_results) > 0:
            print(f"\nUpload to Google Sheets...")
            sheet_name = f"{category}_{location}_{timestamp}"
            
            success = await upload_to_sheets_async(
                all_results,
                sheet_name=sheet_name,
                query=category,
                location=location,
                category=category
            )
            
            if success:
                print(f"Da luu {len(all_results)} dia diem vao Google Sheets")
                
                # Tu dong xoa file tam sau khi upload thanh cong
                try:
                    os.remove(filename)
                    print(f"Da xoa file tam: {filename}")
                except Exception as e:
                    print(f"Khong the xoa file tam: {e}")
            else:
                print(f"Khong the luu vao Google Sheets")
                print(f"File tam van duoc giu lai: {filename}")
        
        return all_results
        
    except Exception as e:
        print(f"Loi khi crawl {location}: {e}")
        return all_results

async def fast_batch_crawl():
    """Main crawler"""
    
    start_time = datetime.now()
    print("FAST BATCH CRAWLER")
    print("="*50)
    
    location = input("Nhap dia diem (Enter = crawl tat ca tinh thanh): ").strip()
    
    category = input("Nhap the loai (Enter = crawl tat ca the loai): ").strip()
    
    limit_input = input("Nhap so luong muon crawl moi dia diem (Enter = crawl het): ").strip()
    if limit_input:
        try:
            limit = int(limit_input)
        except:
            print("So luong khong hop le, se crawl het")
            limit = None
    else:
        limit = None
    
    # Neu khong nhap dia diem, crawl tat ca tinh thanh
    if not location:
        locations = get_all_cities()
        print(f"\nSe crawl {len(locations)} tinh thanh")
    else:
        locations = [location]
    
    # Neu khong nhap the loai, crawl tat ca the loai
    if not category:
        categories = get_all_categories()
        print(f"Se crawl {len(categories)} the loai")
    else:
        categories = [category]
    
    print(f"\nBat dau crawl...")
    print(f"Dia diem: {len(locations)} tinh thanh")
    print(f"The loai: {len(categories)} the loai")
    if limit:
        print(f"So luong moi dia diem: {limit}")
    else:
        print(f"So luong: Crawl het")
    print("="*50)
    
    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(
        headless=False,
        args=['--lang=vi-VN']
    )
    
    # Tao context voi ngon ngu tieng Viet
    context = await browser.new_context(
        locale='vi-VN',
        timezone_id='Asia/Ho_Chi_Minh'
    )
    page = await context.new_page()
    
    total_results = []
    
    try:
        for category in categories:
            print(f"\n{'='*60}")
            print(f"THE LOAI: {category.upper()}")
            print(f"{'='*60}")
            
            for location in locations:
                results = await crawl_single_location(playwright, browser, page, location, category, limit)
                total_results.extend(results)
        
        end_time = datetime.now()
        duration = end_time - start_time
        
        print(f"\n{'='*60}")
        print(f"TONG KET TOAN BO:")
        print(f"{'='*60}")
        print(f"The loai da crawl: {len(categories)}")
        print(f"Tinh thanh da crawl: {len(locations)}")
        print(f"Tong so dia diem: {len(total_results)}")
        print(f"Thoi gian: {duration}")
        if duration.total_seconds() > 0 and len(total_results) > 0:
            print(f"Toc do: {len(total_results)/duration.total_seconds():.2f} places/second")
        
    except KeyboardInterrupt:
        print(f"\nNguoi dung dung crawler")
        print(f"Da crawl duoc: {len(total_results)} dia diem")
        
    except Exception as e:
        print(f"Loi: {e}")
    
    finally:
        try:
            await browser.close()
        except:
            pass
        try:
            await playwright.stop()
        except:
            pass

if __name__ == "__main__":
    while True:
        print("\n" + "="*60)
        print("GOOGLE MAPS CRAWLER")
        print("="*60)
        print("\nCHON CHUC NANG:")
        print("  1. Xem goi y tinh thanh va the loai")
        print("  2. Bat dau crawl")
        print("  0. Thoat")
        print("="*60)
        
        choice = input("\nNhap lua chon (1/2/0): ").strip()
        
        if choice == "1":
            show_suggestions()
        elif choice == "2":
            asyncio.run(fast_batch_crawl())
            input("\nNhan Enter de tiep tuc...")
        elif choice == "0":
            print("\nTam biet!")
            break
        else:
            print("\nLua chon khong hop le!")
