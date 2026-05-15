"""
Test đơn giản chức năng tìm kiếm Google Maps với debug chi tiết
"""

import asyncio
from fast_batch_crawler import collect_all_urls_with_scroll
from playwright.async_api import async_playwright
import os

async def test_simple_search():
    """Test tìm kiếm đơn giản với debug"""
    
    print("🧪 BẮT ĐẦU TEST TÌM KIẾM")
    print("="*50)
    
    playwright = await async_playwright().start()
    
    # Tạo profile riêng
    crawler_profile = os.path.join(os.getcwd(), 'edge_crawler_profile')
    os.makedirs(crawler_profile, exist_ok=True)
    
    print("🌐 Mở Edge...")
    
    browser = await playwright.chromium.launch_persistent_context(
        crawler_profile,
        headless=False,  # Để thấy được gì đang xảy ra
        channel="msedge",
        args=[
            '--disable-blink-features=AutomationControlled',
            '--disable-dev-shm-usage',
            '--no-sandbox',
            '--disable-web-security',
            '--disable-features=VizDisplayCompositor'
        ],
        ignore_default_args=['--enable-automation'],
        viewport={'width': 1920, 'height': 1080}
    )
    
    page = browser.pages[0] if browser.pages else await browser.new_page()
    
    try:
        print("🔍 Test tìm kiếm: 'nhà hàng Hồ Chí Minh'")
        print("⏳ Lưu ý: Nếu lần đầu chạy, có thể cần đăng nhập Google Maps thủ công")
        print("📝 Hướng dẫn:")
        print("   1. Chờ browser mở")
        print("   2. Nếu cần đăng nhập Google, hãy đăng nhập")
        print("   3. Chờ chương trình tự động tìm kiếm")
        print("   4. Quan sát console để xem quá trình")
        
        # Test với limit nhỏ để nhanh
        urls = await collect_all_urls_with_scroll(
            page, 
            "nhà hàng", 
            "Hồ Chí Minh", 
            limit=3
        )
        
        print(f"\n📊 KẾT QUẢ:")
        print(f"✅ Tìm thấy: {len(urls)} URLs")
        
        if len(urls) > 0:
            print(f"\n🔗 URLs tìm được:")
            for i, url in enumerate(urls, 1):
                print(f"  {i}. {url[:80]}...")
            
            print(f"\n✅ TEST THÀNH CÔNG!")
            print(f"Chức năng tìm kiếm hoạt động bình thường.")
        else:
            print(f"\n❌ TEST THẤT BẠI!")
            print(f"Không tìm thấy kết quả nào.")
            print(f"\n🔧 CÁCH KHẮC PHỤC:")
            print(f"  1. Đảm bảo đã đăng nhập Google Maps")
            print(f"  2. Thử tìm kiếm thủ công trước")
            print(f"  3. Kiểm tra kết nối internet")
            print(f"  4. Chờ trang load hoàn toàn")
        
    except Exception as e:
        print(f"\n❌ LỖI: {e}")
        print(f"\n🔧 CÁCH KHẮC PHỤC:")
        print(f"  1. Kiểm tra kết nối internet")
        print(f"  2. Thử chạy lại sau vài phút")
        print(f"  3. Đảm bảo Edge browser được cài đặt")
    
    finally:
        print(f"\n⏸️ Nhấn Enter để đóng browser...")
        input()
        
        await browser.close()
        await playwright.stop()

if __name__ == "__main__":
    asyncio.run(test_simple_search())