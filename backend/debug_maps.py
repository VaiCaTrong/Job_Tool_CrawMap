"""
Debug Google Maps - Kiểm tra selector và tìm kiếm
"""

import asyncio
from playwright.async_api import async_playwright
import os

async def debug_google_maps():
    """Debug Google Maps để tìm selector đúng"""
    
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
        print("📍 Đi tới Google Maps...")
        await page.goto('https://www.google.com/maps?hl=vi', wait_until='networkidle', timeout=60000)
        
        print("⏳ Chờ trang load...")
        await asyncio.sleep(5)
        
        # Tìm tất cả input elements
        print("\n🔍 Tìm tất cả input elements:")
        inputs = await page.query_selector_all('input')
        
        for i, input_elem in enumerate(inputs):
            try:
                name = await input_elem.get_attribute('name')
                id_attr = await input_elem.get_attribute('id')
                placeholder = await input_elem.get_attribute('placeholder')
                aria_label = await input_elem.get_attribute('aria-label')
                class_attr = await input_elem.get_attribute('class')
                
                print(f"Input {i+1}:")
                print(f"  name: {name}")
                print(f"  id: {id_attr}")
                print(f"  placeholder: {placeholder}")
                print(f"  aria-label: {aria_label}")
                print(f"  class: {class_attr}")
                print()
            except:
                continue
        
        # Test các selector
        selectors_to_test = [
            'input[name="q"]',
            'input[id="searchboxinput"]',
            'input[aria-label*="Search"]',
            'input[placeholder*="Search"]',
            'input[data-value="Search"]',
            '#searchboxinput',
            'input[jsaction*="search"]',
            'input[role="combobox"]',
            'input[autocomplete="off"]'
        ]
        
        print("🧪 Test các selector:")
        working_selector = None
        
        for selector in selectors_to_test:
            try:
                element = await page.query_selector(selector)
                if element:
                    print(f"✅ {selector} - TÌM THẤY")
                    if not working_selector:
                        working_selector = selector
                else:
                    print(f"❌ {selector} - KHÔNG TÌM THẤY")
            except Exception as e:
                print(f"❌ {selector} - LỖI: {e}")
        
        if working_selector:
            print(f"\n🎯 Selector hoạt động: {working_selector}")
            
            # Test nhập từ khóa
            print("⌨️ Test nhập từ khóa...")
            search_box = await page.query_selector(working_selector)
            
            await search_box.click()
            await asyncio.sleep(1)
            
            test_query = "nhà hàng Hồ Chí Minh"
            await search_box.fill('')
            await asyncio.sleep(0.5)
            await search_box.type(test_query, delay=100)
            await asyncio.sleep(1)
            await search_box.press('Enter')
            
            print(f"✅ Đã nhập: {test_query}")
            print("⏳ Chờ kết quả...")
            await asyncio.sleep(10)
            
            # Kiểm tra kết quả
            result_selectors = [
                'a[href*="/maps/place/"]',
                '[data-result-index]',
                '[role="article"]',
                '.section-result'
            ]
            
            for selector in result_selectors:
                try:
                    results = await page.query_selector_all(selector)
                    if results:
                        print(f"✅ Tìm thấy {len(results)} kết quả với: {selector}")
                    else:
                        print(f"❌ Không có kết quả với: {selector}")
                except:
                    print(f"❌ Lỗi với selector: {selector}")
        
        print("\n⏸️ Tạm dừng để kiểm tra thủ công...")
        print("Nhấn Enter để tiếp tục...")
        input()
        
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    
    finally:
        await browser.close()
        await playwright.stop()

if __name__ == "__main__":
    asyncio.run(debug_google_maps())