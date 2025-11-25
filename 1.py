#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lấy danh sách chương từ truyenwikidich.net
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import time

def setup_driver():
    """Setup Chrome ẩn danh"""
    options = Options()
    options.add_argument("--incognito")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1200,800")
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36 Edg/127.0.0.0")
    
    return webdriver.Chrome(options=options)

def get_chapters_from_truyenwikidich(url):
    """
    Lấy danh sách các chương từ trang truyenwikidich.net
    
    Args:
        url: URL của trang truyện (ví dụ: https://truyenwikidich.net/truyen/...)
    
    Returns:
        list: Danh sách các URL chương đầy đủ
    """
    print(f"🔍 Đang lấy danh sách chương từ: {url}")
    
    driver = setup_driver()
    chapter_urls = []
    
    try:
        # Load trang
        driver.get(url)
        print("⏳ Đợi trang load...")
        time.sleep(3)
        
        # Scroll xuống để load hết các chương (nếu có lazy loading)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        
        # Lấy HTML
        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')
        
        # Tìm tất cả các chương
        # Dựa vào cấu trúc: <li class="chapter-name"><a href="...">Chương ...</a></li>
        chapters = soup.find_all('li', class_='chapter-name')
        
        if not chapters:
            print("❌ Không tìm thấy chương nào!")
            return []
        
        print(f"✅ Tìm thấy {len(chapters)} chương")
        
        # Lấy URL của mỗi chương
        base_url = "https://truyenwikidich.net"
        for chapter in chapters:
            link = chapter.find('a')
            if link and link.get('href'):
                href = link.get('href')
                # Nếu href là relative URL, thêm base_url
                if href.startswith('/'):
                    full_url = base_url + href
                else:
                    full_url = href
                
                chapter_urls.append(full_url)
                
                # In ra tên chương
                chapter_name = link.get_text(strip=True)
                print(f"  📖 {chapter_name}")
        
        print(f"\n🎉 Đã lấy được {len(chapter_urls)} link chương!")
        
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    
    finally:
        driver.quit()
    
    return chapter_urls

def save_to_file(urls, filename="link.txt"):
    """
    Lưu danh sách URL vào file
    
    Args:
        urls: Danh sách các URL
        filename: Tên file để lưu (mặc định: link.txt)
    """
    if not urls:
        print("⚠️ Không có URL nào để lưu!")
        return
    
    with open(filename, 'w', encoding='utf-8') as f:
        for url in urls:
            f.write(url + '\n')
    
    print(f"\n💾 Đã lưu {len(urls)} link vào file: {filename}")

def main():
    """Main function"""
    print("="*60)
    print("🕷️ TRÍCH XUẤT DANH SÁCH CHƯƠNG - TRUYENWIKIDICH.NET")
    print("="*60)
    
    # Nhập URL từ người dùng
    story_url = input("\n📝 Nhập URL trang truyện: ").strip()
    
    if not story_url:
        print("❌ URL không được để trống!")
        return
    
    # Kiểm tra URL có đúng định dạng không
    if not story_url.startswith("https://truyenwikidich.net/truyen/"):
        print("⚠️ Cảnh báo: URL có vẻ không đúng định dạng truyenwikidich.net")
        confirm = input("Bạn có muốn tiếp tục? (y/n): ").lower()
        if confirm != 'y':
            print("❌ Đã hủy!")
            return
    
    # Lấy danh sách chương
    chapter_urls = get_chapters_from_truyenwikidich(story_url)
    
    if chapter_urls:
        # Lưu vào file
        save_to_file(chapter_urls, "link.txt")
        
        print("\n✨ Hoàn tất! Bạn có thể sử dụng file link.txt với script crawler chính.")
        print("💡 Chạy script crawler với: python story_crawler.py")
    else:
        print("\n❌ Không lấy được chương nào!")

if __name__ == "__main__":
    main()