#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Batch Chapter Extractor V2 - Lấy danh sách chương từ nhiều truyện
Đọc từ a_input.txt và lưu thành link_1.txt, link_2.txt, ... trong folder links/
Version 2: Thêm option chọn truyện cụ thể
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

def extract_story_name(url):
    """
    Trích xuất tên truyện từ URL
    
    Args:
        url: URL của truyện
        
    Returns:
        str: Tên truyện
    """
    try:
        story_part = url.split('/truyen/')[-1]
        # Bỏ phần mã cuối (thường là phần sau dấu gạch ngang cuối)
        parts = story_part.split('-')
        # Lấy tất cả phần trừ phần cuối (mã)
        story_name = ' '.join(parts[:-1]) if len(parts) > 1 else story_part
        return story_name.title()
    except:
        return url

def show_story_list(story_urls):
    """
    Hiển thị danh sách truyện
    
    Args:
        story_urls: Danh sách URL truyện
    """
    print("\n📚 DANH SÁCH TRUYỆN TRONG a_input.txt:")
    print("="*70)
    for i, url in enumerate(story_urls, 1):
        story_name = extract_story_name(url)
        print(f"{i}. {story_name}")
        print(f"   {url}")
    print("="*70)

def parse_selection(selection_str, max_num):
    """
    Parse chuỗi lựa chọn thành danh sách số
    Hỗ trợ: 1, 3, 5-7, 10
    
    Args:
        selection_str: Chuỗi lựa chọn từ người dùng
        max_num: Số lớn nhất hợp lệ
        
    Returns:
        list: Danh sách các số đã chọn
    """
    selected = set()
    
    parts = selection_str.replace(' ', '').split(',')
    
    for part in parts:
        if '-' in part:
            # Xử lý range: 5-7
            try:
                start, end = part.split('-')
                start, end = int(start), int(end)
                if 1 <= start <= max_num and 1 <= end <= max_num and start <= end:
                    selected.update(range(start, end + 1))
                else:
                    print(f"⚠️ Bỏ qua range không hợp lệ: {part}")
            except:
                print(f"⚠️ Bỏ qua range không đúng định dạng: {part}")
        else:
            # Xử lý số đơn: 1, 3
            try:
                num = int(part)
                if 1 <= num <= max_num:
                    selected.add(num)
                else:
                    print(f"⚠️ Bỏ qua số ngoài phạm vi: {num}")
            except:
                print(f"⚠️ Bỏ qua giá trị không hợp lệ: {part}")
    
    return sorted(list(selected))

def process_selected_stories(story_urls, selected_indices):
    """
    Xử lý các truyện đã chọn
    
    Args:
        story_urls: Danh sách tất cả URL truyện
        selected_indices: Danh sách số thứ tự đã chọn (1-indexed)
    """
    print("\n" + "="*70)
    print(f"🎯 XỬ LÝ {len(selected_indices)} TRUYỆN ĐÃ CHỌN")
    print("="*70)
    
    # Tạo folder links nếu chưa có
    links_folder = "links"
    os.makedirs(links_folder, exist_ok=True)
    print(f"📁 Folder output: {links_folder}/")
    
    # Thống kê
    success_count = 0
    failed_stories = []
    
    print(f"\n🚀 Bắt đầu xử lý...\n")
    
    # Xử lý từng truyện đã chọn
    for idx, story_num in enumerate(selected_indices, 1):
        story_url = story_urls[story_num - 1]  # Convert to 0-indexed
        story_name = extract_story_name(story_url)
        
        print(f"\n{'='*70}")
        print(f"📖 [{idx}/{len(selected_indices)}] TRUYỆN {story_num}: {story_name}")
        print(f"{'='*70}")
        print(f"🔗 URL: {story_url}")
        
        # Kiểm tra URL hợp lệ
        if not story_url.startswith("https://truyenwikidich.net/truyen/"):
            print(f"⚠️ URL không hợp lệ, bỏ qua...")
            failed_stories.append((story_num, story_url, "URL không hợp lệ"))
            continue
        
        # Lấy danh sách chương
        chapter_urls = get_chapters_from_truyenwikidich(story_url)
        
        if chapter_urls:
            # Lưu vào file link_X.txt
            output_file = os.path.join(links_folder, f"link_{story_num}.txt")
            
            if save_to_file(chapter_urls, output_file):
                success_count += 1
                print(f"✅ THÀNH CÔNG - Truyện {story_num}")
            else:
                failed_stories.append((story_num, story_url, "Lỗi lưu file"))
                print(f"❌ THẤT BẠI - Truyện {story_num}")
        else:
            failed_stories.append((story_num, story_url, "Không lấy được chương"))
            print(f"❌ THẤT BẠI - Truyện {story_num}")
        
        # Delay giữa các truyện để tránh bị chặn
        if idx < len(selected_indices):
            delay = 3
            print(f"\n⏳ Chờ {delay}s trước khi xử lý truyện tiếp theo...")
            time.sleep(delay)
    
    # Báo cáo kết quả
    print(f"\n{'='*70}")
    print(f"📊 KẾT QUẢ CUỐI CÙNG")
    print(f"{'='*70}")
    print(f"📚 Tổng số truyện đã chọn: {len(selected_indices)}")
    print(f"✅ Thành công: {success_count}")
    print(f"❌ Thất bại: {len(failed_stories)}")
    if len(selected_indices) > 0:
        print(f"📈 Tỷ lệ thành công: {success_count/len(selected_indices)*100:.1f}%")
    
    if failed_stories:
        print(f"\n❌ DANH SÁCH TRUYỆN THẤT BẠI:")
        for story_num, url, reason in failed_stories:
            print(f"   Truyện {story_num}: {reason}")
            print(f"   URL: {url}")
    
    print(f"\n💾 Các file link đã lưu trong folder: {links_folder}/")
    print(f"📝 Các file: link_{selected_indices[0]}.txt, link_{selected_indices[1] if len(selected_indices) > 1 else '...'}.txt, ...")
    
    print("\n✨ HOÀN TẤT!")
    print("💡 Tiếp theo: Dùng crawler chính để cào từng file link")

def process_all_stories(story_urls):
    """
    Xử lý tất cả các truyện
    
    Args:
        story_urls: Danh sách tất cả URL truyện
    """
    all_indices = list(range(1, len(story_urls) + 1))
    process_selected_stories(story_urls, all_indices)

def main():
    """Main function với menu"""
    print("🕷️ BATCH CHAPTER EXTRACTOR V2")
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
    
    # Đọc danh sách truyện
    story_urls = read_story_urls("a_input.txt")
    
    if not story_urls:
        print("\n❌ Không có URL nào để xử lý!")
        return
    
    # Hiển thị danh sách truyện
    show_story_list(story_urls)
    
    # Menu lựa chọn
    print("\n📋 CHỌN CHỨC NĂNG:")
    print("1️⃣  Cào TẤT CẢ truyện")
    print("2️⃣  Cào truyện CỤ THỂ (chọn số)")
    print("0️⃣  Thoát")
    
    choice = input("\n👉 Nhập lựa chọn của bạn (1/2/0): ").strip()
    
    if choice == '1':
        # Xác nhận cào tất cả
        print(f"\n⚠️ Bạn sắp cào TẤT CẢ {len(story_urls)} truyện!")
        confirm = input("Nhập (y) để xác nhận, (n) để hủy: ").lower().strip()
        
        if confirm in ['y', 'yes', 'có', 'c']:
            process_all_stories(story_urls)
        else:
            print("⏹️ Đã hủy!")
    
    elif choice == '2':
        # Chọn truyện cụ thể
        print("\n💡 Hướng dẫn nhập:")
        print("   - Nhập số đơn: 1, 3, 5")
        print("   - Nhập range: 1-3, 5-7")
        print("   - Kết hợp: 1, 3, 5-7, 10")
        
        selection = input(f"\n👉 Nhập số truyện muốn cào (1-{len(story_urls)}): ").strip()
        
        if not selection:
            print("⏹️ Không có lựa chọn, đã hủy!")
            return
        
        # Parse lựa chọn
        selected_indices = parse_selection(selection, len(story_urls))
        
        if not selected_indices:
            print("❌ Không có truyện hợp lệ nào được chọn!")
            return
        
        # Hiển thị các truyện đã chọn
        print(f"\n✅ Đã chọn {len(selected_indices)} truyện:")
        for num in selected_indices:
            story_name = extract_story_name(story_urls[num - 1])
            print(f"   {num}. {story_name}")
        
        # Xác nhận
        confirm = input(f"\nNhập (y) để xác nhận cào {len(selected_indices)} truyện, (n) để hủy: ").lower().strip()
        
        if confirm in ['y', 'yes', 'có', 'c']:
            process_selected_stories(story_urls, selected_indices)
        else:
            print("⏹️ Đã hủy!")
    
    elif choice == '0':
        print("👋 Tạm biệt!")
    
    else:
        print("❌ Lựa chọn không hợp lệ!")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹️ Đã dừng bởi người dùng!")
    except Exception as e:
        print(f"\n❌ Lỗi không mong muốn: {e}")