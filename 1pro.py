#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Batch Chapter Extractor - Lấy danh sách chương từ nhiều truyện
Đọc từ a_input.txt và lưu thành link_1.txt, link_2.txt, ... trong folder links/
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import time
import os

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
        url: URL của trang truyện
    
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
                
                # In ra tên chương (chỉ in 5 chương đầu và cuối để không spam log)
                if len(chapter_urls) <= 5 or len(chapter_urls) == len(chapters):
                    chapter_name = link.get_text(strip=True)
                    print(f"  📖 {chapter_name}")
                elif len(chapter_urls) == 6:
                    print(f"  ... (và {len(chapters) - 10} chương khác)")
        
        print(f"🎉 Đã lấy được {len(chapter_urls)} link chương!")
        
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    
    finally:
        driver.quit()
    
    return chapter_urls

def save_to_file(urls, filename):
    """
    Lưu danh sách URL vào file
    
    Args:
        urls: Danh sách các URL
        filename: Đường dẫn file để lưu
    """
    if not urls:
        print("⚠️ Không có URL nào để lưu!")
        return False
    
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            for url in urls:
                f.write(url + '\n')
        
        print(f"💾 Đã lưu {len(urls)} link vào: {filename}")
        return True
    except Exception as e:
        print(f"❌ Lỗi khi lưu file {filename}: {e}")
        return False

def read_story_urls(input_file="a_input.txt"):
    """
    Đọc danh sách URL truyện từ file input
    
    Args:
        input_file: Tên file chứa danh sách URL truyện
        
    Returns:
        list: Danh sách các URL truyện
    """
    if not os.path.exists(input_file):
        print(f"❌ Không tìm thấy file: {input_file}")
        return []
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip() and line.strip().startswith('http')]
        
        print(f"📚 Đọc được {len(urls)} URL truyện từ {input_file}")
        return urls
    except Exception as e:
        print(f"❌ Lỗi khi đọc file {input_file}: {e}")
        return []

def process_all_stories():
    """
    Xử lý tất cả các truyện từ a_input.txt
    """
    print("="*70)
    print("🕷️ BATCH CHAPTER EXTRACTOR - TRUYENWIKIDICH.NET")
    print("="*70)
    
    # Đọc danh sách URL truyện
    story_urls = read_story_urls("a_input.txt")
    
    if not story_urls:
        print("\n❌ Không có URL nào để xử lý!")
        print("💡 Hãy tạo file a_input.txt với danh sách URL truyện (mỗi dòng 1 URL)")
        return
    
    # Tạo folder links nếu chưa có
    links_folder = "links"
    os.makedirs(links_folder, exist_ok=True)
    print(f"📁 Folder output: {links_folder}/")
    
    # Thống kê
    total_stories = len(story_urls)
    success_count = 0
    failed_stories = []
    
    print(f"\n🚀 Bắt đầu xử lý {total_stories} truyện...\n")
    
    # Xử lý từng truyện
    for i, story_url in enumerate(story_urls, 1):
        print(f"\n{'='*70}")
        print(f"📖 [{i}/{total_stories}] TRUYỆN {i}")
        print(f"{'='*70}")
        print(f"🔗 URL: {story_url}")
        
        # Kiểm tra URL hợp lệ
        if not story_url.startswith("https://truyenwikidich.net/truyen/"):
            print(f"⚠️ URL không hợp lệ, bỏ qua...")
            failed_stories.append((i, story_url, "URL không hợp lệ"))
            continue
        
        # Lấy danh sách chương
        chapter_urls = get_chapters_from_truyenwikidich(story_url)
        
        if chapter_urls:
            # Lưu vào file link_X.txt
            output_file = os.path.join(links_folder, f"link_{i}.txt")
            
            if save_to_file(chapter_urls, output_file):
                success_count += 1
                print(f"✅ THÀNH CÔNG - Truyện {i}")
            else:
                failed_stories.append((i, story_url, "Lỗi lưu file"))
                print(f"❌ THẤT BẠI - Truyện {i}")
        else:
            failed_stories.append((i, story_url, "Không lấy được chương"))
            print(f"❌ THẤT BẠI - Truyện {i}")
        
        # Delay giữa các truyện để tránh bị chặn
        if i < total_stories:
            delay = 3
            print(f"\n⏳ Chờ {delay}s trước khi xử lý truyện tiếp theo...")
            time.sleep(delay)
    
    # Báo cáo kết quả
    print(f"\n{'='*70}")
    print(f"📊 KẾT QUẢ CUỐI CÙNG")
    print(f"{'='*70}")
    print(f"📚 Tổng số truyện: {total_stories}")
    print(f"✅ Thành công: {success_count}")
    print(f"❌ Thất bại: {len(failed_stories)}")
    print(f"📈 Tỷ lệ thành công: {success_count/total_stories*100:.1f}%")
    
    if failed_stories:
        print(f"\n❌ DANH SÁCH TRUYỆN THẤT BẠI:")
        for story_num, url, reason in failed_stories:
            print(f"   Truyện {story_num}: {reason}")
            print(f"   URL: {url}")
    
    print(f"\n💾 Các file link đã lưu trong folder: {links_folder}/")
    print(f"📝 Các file: link_1.txt, link_2.txt, link_3.txt, ...")
    
    print("\n✨ HOÀN TẤT!")
    print("💡 Tiếp theo: Dùng crawler chính để cào từng file link")
    print("   Ví dụ: Copy link_1.txt thành link.txt rồi chạy crawler")

def show_story_list():
    """
    Hiển thị danh sách truyện từ a_input.txt
    """
    story_urls = read_story_urls("a_input.txt")
    
    if not story_urls:
        print("❌ Không có truyện nào trong a_input.txt")
        return
    
    print("\n📚 DANH SÁCH TRUYỆN TRONG a_input.txt:")
    print("="*70)
    for i, url in enumerate(story_urls, 1):
        # Extract tên truyện từ URL
        story_name = url.split('/truyen/')[-1].split('-')
        story_name = ' '.join(story_name[:-1])  # Bỏ phần mã cuối
        print(f"{i}. {story_name}")
        print(f"   {url}")
    print("="*70)

def main():
    """Main function với menu"""
    print("🕷️ BATCH CHAPTER EXTRACTOR")
    print("="*70)
    print("📝 File input: a_input.txt (mỗi dòng 1 URL truyện)")
    print("📁 Output: links/link_1.txt, links/link_2.txt, ...")
    print("="*70)
    
    # Kiểm tra file a_input.txt
    if not os.path.exists("a_input.txt"):
        print("\n❌ Không tìm thấy file a_input.txt!")
        print("💡 Hãy tạo file a_input.txt với nội dung:")
        print("""
a_input.txt:
─────────────────────────────────────────────
https://truyenwikidich.net/truyen/xuyen-nhanh-dien-phe-ky-chu-nang-y-chi-s-ZMpl21S4CHTW4qeo
https://truyenwikidich.net/truyen/thoi-khong-beo-thuong-nhan-WLvarXCVfE~lSmB
https://truyenwikidich.net/truyen/nang-la-boss-sinh-ton-xuyen-nhanh-Xv50PlS4CAi~tgIt
─────────────────────────────────────────────
        """)
        return
    
    # Hiển thị danh sách truyện
    show_story_list()
    
    # Xác nhận
    print("\n🤔 Bạn có muốn lấy danh sách chương cho tất cả truyện trên?")
    response = input("Nhập (y) để tiếp tục, (n) để hủy: ").lower().strip()
    
    if response not in ['y', 'yes', 'có', 'c']:
        print("⏹️ Đã hủy!")
        return
    
    # Xử lý
    process_all_stories()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹️ Đã dừng bởi người dùng!")
    except Exception as e:
        print(f"\n❌ Lỗi không mong muốn: {e}")