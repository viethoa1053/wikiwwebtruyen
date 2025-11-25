#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Story Crawler - TruyenWikiDich.net
Chỉ hỗ trợ: truyenwikidich.net
Lưu dữ liệu tương thích với 2_ghep.py và 3_tool.py
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import time
import re
import os
import random

def setup_driver():
    """Setup Chrome ẩn danh"""
    options = Options()
    options.add_argument("--incognito")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1200,800")
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36 Edg/127.0.0.0")
    
    return webdriver.Chrome(options=options)

def extract_content(html):
    """Extract content từ truyenwikidich.net"""
    soup = BeautifulSoup(html, 'html.parser')
    
    print("🔍 Website: truyenwikidich.net")
    
    # Tìm div chứa nội dung chính
    div = soup.find('div', {'id': 'bookContentBody'})
    
    if not div:
        print("❌ Không tìm thấy div bookContentBody")
        return None
    
    # Xóa tất cả các quảng cáo theo id
    ads_ids = [
        'tpads_article_top_container', 
        'tpads_article_middle_container', 
        'tpads_article_bottom_container', 
        'pc_article_right'
    ]
    
    for ads_id in ads_ids:
        ads_element = soup.find('div', {'id': ads_id})
        if ads_element:
            ads_element.decompose()
    
    # Xóa các div quảng cáo theo class
    for ads in div.find_all('div', class_=['tpm-unit', 'content-body-wrapper']):
        ads.decompose()
    
    # Xóa tất cả div có id chứa "div-ub-", "ads", "tpads"
    for div_tag in div.find_all('div'):
        div_id = div_tag.get('id', '')
        if any(keyword in div_id for keyword in ['div-ub-', 'ads', 'tpads']):
            div_tag.decompose()
    
    # Xóa scripts, iframes, links, ads elements
    for unwanted in div.find_all(['script', 'style', 'iframe', 'ins', 'a']):
        unwanted.decompose()
    
    # Lấy text
    content = div.get_text(separator='\n', strip=True)
    return clean_text(content)

def clean_text(text):
    """Làm sạch text"""
    if not text:
        return ""
    
    # Xóa HTML tags còn sót lại
    text = re.sub(r'<[^>]+>', '', text)
    
    # Xóa links
    text = re.sub(r'http[s]?://\S+', '', text)
    
    # Xóa email
    text = re.sub(r'\S+@\S+', '', text)
    
    # Xóa các ký tự đặc biệt không cần thiết (giữ lại dấu câu tiếng Việt)
    text = re.sub(r'[^\w\s\u00C0-\u1EF9\u2000-\u206F\u2E00-\u2E7F\.,!?;:\-\(\)\[\]"""''…]', '', text)
    
    # Xóa các dòng chứa watermark/signature phổ biến
    lines = text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        line = line.strip()
        
        # Bỏ qua dòng trống
        if not line:
            cleaned_lines.append('')
            continue
            
        # Bỏ qua các dòng signature/watermark
        skip_patterns = [
            r'edit của .+',
            r'đọc xong nhớ .+',
            r'theo dõi .+ page',
            r'ngày nào cũng có truyện',
            r'hoài không chán',
            r'bản convert',
            r'dịch hay nhất',
            r'—{2,}',  # Nhiều dấu gạch ngang
            r'\.{3,}', # Nhiều dấu chấm
            r'bổn văn',
            r'pS:',
            r'vì quảng đại',
        ]
        
        skip_line = False
        for pattern in skip_patterns:
            if re.search(pattern, line, re.IGNORECASE):
                skip_line = True
                break
        
        if skip_line:
            continue
            
        # Bỏ qua dòng quá ngắn (có thể là ads hoặc menu) nhưng giữ lại dòng hội thoại
        if len(line) < 10 and not (line.startswith('"') or line.startswith('"')):
            continue
            
        cleaned_lines.append(line)
    
    # Normalize spaces và newlines
    text = '\n'.join(cleaned_lines)
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)  # Không quá 2 dòng trống liên tiếp
    
    return text.strip()

def simulate_human(driver):
    """Giả lập scroll như người thật"""
    try:
        driver.execute_script("window.scrollTo(0, 300);")
        time.sleep(random.uniform(0.5, 1.5))
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(random.uniform(1.0, 2.0))
    except:
        pass

def crawl_link(url, file_num):
    """Crawl 1 link"""
    print(f"\n📖 [{file_num}] Crawling: {url}")
    
    driver = setup_driver()
    
    try:
        # Load trang
        driver.get(url)
        print("🌐 Trang đã load, đợi 3 giây...")
        
        # Đếm ngược 3 giây
        for i in range(3, 0, -1):
            print(f"⏳ {i}s (Ctrl+C để can thiệp)", end='\r')
            time.sleep(1)
        
        print("\n🤖 Bắt đầu crawl...")
        
        # Giả lập hành vi người dùng
        simulate_human(driver)
        
        # Extract content
        html = driver.page_source
        content = extract_content(html)
        
        if content and len(content) > 100:
            # Lưu file
            os.makedirs("chapters", exist_ok=True)
            with open(f"chapters/{file_num}.txt", 'w', encoding='utf-8') as f:
                f.write(content)
            
            print(f"✅ Saved: {file_num}.txt ({len(content)} chars)")
            return True
        else:
            print("❌ No content found")
            return False
            
    except KeyboardInterrupt:
        print(f"\n⏸️ Dừng để can thiệp...")
        print("🔧 Bạn có thể giải captcha, đăng nhập...")
        
        choice = input("Xong rồi? (c)ontinue / (s)kip: ").lower()
        
        if choice == 'c':
            html = driver.page_source
            content = extract_content(html)
            
            if content and len(content) > 100:
                os.makedirs("chapters", exist_ok=True)
                with open(f"chapters/{file_num}.txt", 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"✅ Saved: {file_num}.txt ({len(content)} chars)")
                return True
        
        print("⏭️ Skipped")
        return False
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    finally:
        driver.quit()

def show_menu():
    """Hiển thị menu lựa chọn"""
    print("\n" + "="*50)
    print("🕷️ STORY CRAWLER - MENU")
    print("="*50)
    print("1️⃣  Cào tất cả theo link.txt")
    print("2️⃣  Chọn cào các chương cụ thể")
    print("0️⃣  Thoát chương trình")
    print("="*50)

def get_selected_chapters(total_links):
    """Nhận danh sách số chương từ người dùng"""
    print(f"\n📚 Tổng số chương có sẵn: {total_links}")
    print("📝 Nhập các số chương cần cào (cách nhau bằng dấu phẩy)")
    print("💡 Ví dụ: 14, 38, 39, 61, 64, 143, 85, 99")
    
    while True:
        try:
            user_input = input("\n🔢 Nhập số chương: ").strip()
            
            if not user_input:
                print("❌ Vui lòng nhập ít nhất một số chương!")
                continue
            
            # Parse các số được nhập vào
            chapter_numbers = []
            for num_str in user_input.split(','):
                num_str = num_str.strip()
                if num_str:
                    num = int(num_str)
                    if 1 <= num <= total_links:
                        chapter_numbers.append(num)
                    else:
                        print(f"⚠️  Chương {num} không hợp lệ (phải từ 1-{total_links})")
            
            if not chapter_numbers:
                print("❌ Không có chương hợp lệ nào được chọn!")
                continue
            
            # Loại bỏ trùng lặp và sắp xếp
            chapter_numbers = sorted(list(set(chapter_numbers)))
            
            print(f"\n✅ Đã chọn {len(chapter_numbers)} chương: {chapter_numbers}")
            
            confirm = input("Xác nhận? (y/n): ").lower()
            if confirm in ['y', 'yes', '']:
                return chapter_numbers
            
        except ValueError:
            print("❌ Vui lòng chỉ nhập số!")
        except KeyboardInterrupt:
            print("\n⏹️ Hủy bỏ...")
            return None

def crawl_all_links(links):
    """Cào tất cả links"""
    print(f"\n🚀 Crawling {len(links)} links...")
    
    success = 0
    for i, link in enumerate(links, 1):
        if crawl_link(link, i):
            success += 1
        
        # Delay between links
        if i < len(links):
            delay = random.uniform(2, 5)
            print(f"⏳ Wait {delay:.1f}s...")
            time.sleep(delay)
    
    print(f"\n🎉 Done! {success}/{len(links)} success")
    print(f"📁 Files saved in: chapters/")

def crawl_selected_chapters(links, chapter_numbers):
    """Cào các chương được chọn"""
    print(f"\n🚀 Crawling {len(chapter_numbers)} selected chapters...")
    
    success = 0
    for i, chapter_num in enumerate(chapter_numbers, 1):
        link = links[chapter_num - 1]  # Convert to 0-based index
        if crawl_link(link, chapter_num):
            success += 1
        
        # Delay between links
        if i < len(chapter_numbers):
            delay = random.uniform(2, 5)
            print(f"⏳ Wait {delay:.1f}s...")
            time.sleep(delay)
    
    print(f"\n🎉 Done! {success}/{len(chapter_numbers)} success")
    print(f"📁 Files saved in: chapters/")

def main():
    """Main function với menu"""
    print("🕷️ STORY CRAWLER - TRUYENWIKIDICH.NET")
    print("=" * 50)
    print("🌐 Support: truyenwikidich.net")
    print("🤖 Edge browser simulation")
    print("⏰ 3s delay per page")
    print("=" * 50)
    
    # Kiểm tra file link.txt
    if not os.path.exists("link.txt"):
        print("❌ Không tìm thấy link.txt")
        return
    
    # Load links
    with open("link.txt", 'r', encoding='utf-8') as f:
        links = [line.strip() for line in f if line.strip()]
    
    if not links:
        print("❌ link.txt empty")
        return
    
    # Kiểm tra xem links có phải từ truyenwikidich.net không
    for link in links:
        if 'truyenwikidich.net' not in link:
            print(f"⚠️ Cảnh báo: Link {link} không phải từ truyenwikidich.net")
    
    # Loop menu chính
    while True:
        show_menu()
        
        try:
            choice = input("\n🎯 Lựa chọn của bạn: ").strip()
            
            if choice == "0":
                print("\n👋 Tạm biệt!")
                break
                
            elif choice == "1":
                print(f"\n📖 Sẽ cào tất cả {len(links)} chương từ link.txt")
                confirm = input("Xác nhận? (y/n): ").lower()
                if confirm in ['y', 'yes', '']:
                    crawl_all_links(links)
                else:
                    print("⏹️ Hủy bỏ...")
                    
            elif choice == "2":
                chapter_numbers = get_selected_chapters(len(links))
                if chapter_numbers:
                    crawl_selected_chapters(links, chapter_numbers)
                    
            else:
                print("❌ Lựa chọn không hợp lệ! Vui lòng chọn 0, 1 hoặc 2")
                
        except KeyboardInterrupt:
            print("\n\n⏹️ Đang thoát chương trình...")
            break
        except Exception as e:
            print(f"❌ Lỗi: {e}")

if __name__ == "__main__":
    main()