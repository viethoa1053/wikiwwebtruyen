#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Batch Story Crawler - TruyenWikiDich.net
Cào nhiều truyện từ folder links/ và lưu vào chapters/chapters1/, chapters/chapters2/, ...
Có tính năng Resume để cào tiếp từ chỗ bị ngắt
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import time
import re
import os
import random
import glob

def setup_driver():
    """Setup Chrome ẩn danh"""
    options = Options()
    options.add_argument("--incognito")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1200,800")
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36 Edg/127.0.0.0")
    # ✨ THÊM DÒNG NÀY để ẩn browser
    options.add_argument("--headless=new")  # Chạy ngầm, không hiện cửa sổ
    return webdriver.Chrome(options=options)

def extract_content(html):
    """Extract content từ truyenwikidich.net"""
    soup = BeautifulSoup(html, 'html.parser')
    
    # Tìm div chứa nội dung chính
    div = soup.find('div', {'id': 'bookContentBody'})
    
    if not div:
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

def crawl_link(url, file_num, output_folder):
    """Crawl 1 link"""
    print(f"📖 [{file_num}] Crawling: {url}")
    
    driver = setup_driver()
    
    try:
        # Load trang
        driver.get(url)
        
        # Đếm ngược 3 giây
        for i in range(3, 0, -1):
            print(f"⏳ {i}s", end='\r')
            time.sleep(1)
        
        print("🤖 Crawling...    ")
        
        # Giả lập hành vi người dùng
        simulate_human(driver)
        
        # Extract content
        html = driver.page_source
        content = extract_content(html)
        
        if content and len(content) > 100:
            # Lưu file
            os.makedirs(output_folder, exist_ok=True)
            file_path = os.path.join(output_folder, f"{file_num}.txt")
            with open(file_path, 'w', encoding='utf-8') as f:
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
                os.makedirs(output_folder, exist_ok=True)
                file_path = os.path.join(output_folder, f"{file_num}.txt")
                with open(file_path, 'w', encoding='utf-8') as f:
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

def get_link_files():
    """Lấy danh sách file link_*.txt từ folder links/"""
    if not os.path.exists("links"):
        return []
    
    # Tìm tất cả file link_*.txt
    link_files = glob.glob("links/link_*.txt")
    
    # Sort theo số
    def sort_key(filename):
        try:
            # Extract số từ link_X.txt
            num = int(filename.split('_')[1].split('.')[0])
            return num
        except:
            return float('inf')
    
    link_files.sort(key=sort_key)
    return link_files

def read_links_from_file(file_path):
    """Đọc links từ file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            links = [line.strip() for line in f if line.strip()]
        return links
    except Exception as e:
        print(f"❌ Lỗi đọc file {file_path}: {e}")
        return []

def get_completed_chapters(output_folder):
    """Lấy danh sách các chương đã cào thành công"""
    if not os.path.exists(output_folder):
        return set()
    
    completed = set()
    
    # Tìm tất cả file .txt trong folder
    txt_files = glob.glob(os.path.join(output_folder, "*.txt"))
    
    for txt_file in txt_files:
        try:
            # Extract số chương từ tên file (ví dụ: "5.txt" -> 5)
            filename = os.path.basename(txt_file)
            chapter_num = int(filename.replace('.txt', ''))
            
            # Kiểm tra file có nội dung hợp lệ không (>100 ký tự)
            file_size = os.path.getsize(txt_file)
            if file_size > 100:
                completed.add(chapter_num)
        except:
            continue
    
    return completed

def extract_story_number(link_file):
    """Extract số truyện từ tên file link_X.txt"""
    try:
        basename = os.path.basename(link_file)  # link_50.txt
        num = int(basename.split('_')[1].split('.')[0])  # 50
        return num
    except:
        return None

def crawl_story(link_file, resume_mode=False):
    """Cào một truyện hoàn chỉnh"""
    # Extract số truyện từ tên file
    story_number = extract_story_number(link_file)
    if story_number is None:
        print(f"❌ Không thể extract số truyện từ {link_file}")
        return False

    print(f"\n{'='*70}")
    print(f"📚 TRUYỆN {story_number} - {os.path.basename(link_file)}")
    print(f"{'='*70}")

    # Đọc links
    links = read_links_from_file(link_file)
    if not links:
        print("❌ Không có link nào trong file!")
        return False

    print(f"📖 Tổng số chương: {len(links)}")

    # Tạo folder output: chapters/chapters1/, chapters/chapters2/, ...
    output_folder = os.path.join("chapters", f"chapters{story_number}")
    print(f"📁 Folder output: {output_folder}/")
    
    # Kiểm tra chương đã hoàn thành (nếu resume mode)
    completed_chapters = set()
    if resume_mode:
        completed_chapters = get_completed_chapters(output_folder)
        if completed_chapters:
            print(f"✅ Đã có {len(completed_chapters)} chương: {sorted(list(completed_chapters))}")
            print(f"🔄 Sẽ cào tiếp {len(links) - len(completed_chapters)} chương còn lại")
        else:
            print("⚠️  Chưa có chương nào được cào, sẽ cào từ đầu")
    
    # Cào từng chương
    success = 0
    failed_chapters = []
    skipped_chapters = []
    
    for i, link in enumerate(links, 1):
        # Bỏ qua nếu chương đã hoàn thành (resume mode)
        if resume_mode and i in completed_chapters:
            print(f"⏭️  [{i}] Đã có file, bỏ qua...")
            skipped_chapters.append(i)
            success += 1  # Tính là thành công
            continue
        
        if crawl_link(link, i, output_folder):
            success += 1
        else:
            failed_chapters.append(i)
        
        # Delay giữa các chương
        if i < len(links):
            delay = random.uniform(2, 5)
            print(f"⏳ Wait {delay:.1f}s...")
            time.sleep(delay)
    
    # Báo cáo
    print(f"\n{'='*70}")
    print(f"✅ TRUYỆN {story_number} HOÀN TẤT")
    print(f"{'='*70}")
    print(f"📊 Thành công: {success}/{len(links)} chương")
    
    if resume_mode and skipped_chapters:
        print(f"⏭️  Đã bỏ qua: {len(skipped_chapters)} chương (đã có)")
    
    if failed_chapters:
        print(f"❌ Các chương thất bại: {', '.join(map(str, failed_chapters))}")
    
    return success > 0

def show_menu():
    """Hiển thị menu lựa chọn"""
    print("\n" + "="*70)
    print("🕷️ BATCH STORY CRAWLER - MENU")
    print("="*70)
    print("1️⃣  Cào TẤT CẢ truyện từ đầu")
    print("2️⃣  Chọn cào các truyện cụ thể từ đầu")
    print("3️⃣  Cào tiếp (Resume) - Bỏ qua chương đã có")
    print("0️⃣  Thoát chương trình")
    print("="*70)

def get_selected_stories(total_stories):
    """Nhận danh sách số truyện từ người dùng"""
    print(f"\n📚 Tổng số truyện có sẵn: {total_stories}")
    print("📝 Nhập các số truyện cần cào (cách nhau bằng dấu phẩy)")
    print("💡 Ví dụ: 1, 3, 5")
    
    while True:
        try:
            user_input = input("\n🔢 Nhập số truyện: ").strip()
            
            if not user_input:
                print("❌ Vui lòng nhập ít nhất một số truyện!")
                continue
            
            # Parse các số được nhập vào
            story_numbers = []
            for num_str in user_input.split(','):
                num_str = num_str.strip()
                if num_str:
                    num = int(num_str)
                    if 1 <= num <= total_stories:
                        story_numbers.append(num)
                    else:
                        print(f"⚠️  Truyện {num} không hợp lệ (phải từ 1-{total_stories})")
            
            if not story_numbers:
                print("❌ Không có truyện hợp lệ nào được chọn!")
                continue
            
            # Loại bỏ trùng lặp và sắp xếp
            story_numbers = sorted(list(set(story_numbers)))
            
            print(f"\n✅ Đã chọn {len(story_numbers)} truyện: {story_numbers}")
            
            confirm = input("Xác nhận? (y/n): ").lower()
            if confirm in ['y', 'yes', '']:
                return story_numbers
            
        except ValueError:
            print("❌ Vui lòng chỉ nhập số!")
        except KeyboardInterrupt:
            print("\n⏹️ Hủy bỏ...")
            return None

def show_resume_status(link_files):
    """Hiển thị trạng thái các truyện có thể resume"""
    print("\n" + "="*70)
    print("📊 TRẠNG THÁI CÁC TRUYỆN")
    print("="*70)

    resume_candidates = []

    for link_file in link_files:
        story_num = extract_story_number(link_file)
        if story_num is None:
            continue

        links = read_links_from_file(link_file)
        total_chapters = len(links)

        output_folder = os.path.join("chapters", f"chapters{story_num}")
        completed = get_completed_chapters(output_folder)
        completed_count = len(completed)

        status = ""
        if completed_count == 0:
            status = "❌ Chưa cào"
        elif completed_count == total_chapters:
            status = "✅ Hoàn thành"
        else:
            status = f"⏸️  Đang dở ({completed_count}/{total_chapters})"
            resume_candidates.append(link_file)

        print(f"   {story_num}. {os.path.basename(link_file)}")
        print(f"      {status} - {total_chapters} chương")

    print("="*70)
    return resume_candidates

def main():
    """Main function với menu"""
    print("🕷️ BATCH STORY CRAWLER - TRUYENWIKIDICH.NET")
    print("=" * 70)
    print("📁 Input: links/link_1.txt, links/link_2.txt, ...")
    print("📁 Output: chapters/chapters1/, chapters/chapters2/, ...")
    print("=" * 70)
    
    # Kiểm tra folder links
    if not os.path.exists("links"):
        print("\n❌ Không tìm thấy folder links/")
        print("💡 Hãy chạy batch_extractor.py trước để tạo folder links/")
        return
    
    # Lấy danh sách file link
    link_files = get_link_files()
    
    if not link_files:
        print("\n❌ Không tìm thấy file link nào trong folder links/")
        print("💡 Hãy chạy batch_extractor.py trước để tạo các file link")
        return
    
    print(f"\n📚 Tìm thấy {len(link_files)} truyện:")
    for file_path in link_files:
        # Đọc số chương
        story_num = extract_story_number(file_path)
        links = read_links_from_file(file_path)
        print(f"   {story_num}. {os.path.basename(file_path)} - {len(links)} chương")
    
    # Tạo folder chapters chính
    os.makedirs("chapters", exist_ok=True)
    
    # Loop menu chính
    while True:
        show_menu()
        
        try:
            choice = input("\n🎯 Lựa chọn của bạn: ").strip()
            
            if choice == "0":
                print("\n👋 Tạm biệt!")
                break
                
            elif choice == "1":
                # Cào tất cả truyện từ đầu
                print(f"\n🚀 SẼ CÀO TẤT CẢ {len(link_files)} TRUYỆN TỪ ĐẦU")
                confirm = input("Xác nhận? (y/n): ").lower()

                if confirm in ['y', 'yes', '']:
                    total_success = 0

                    for idx, link_file in enumerate(link_files):
                        if crawl_story(link_file, resume_mode=False):
                            total_success += 1

                        # Delay giữa các truyện
                        if idx < len(link_files) - 1:
                            delay = 5
                            print(f"\n⏳ Chờ {delay}s trước khi cào truyện tiếp theo...")
                            time.sleep(delay)
                    
                    # Báo cáo tổng kết
                    print(f"\n{'='*70}")
                    print(f"🎉 HOÀN TẤT TẤT CẢ TRUYỆN")
                    print(f"{'='*70}")
                    print(f"📊 Thành công: {total_success}/{len(link_files)} truyện")
                    print(f"📁 Dữ liệu lưu trong: chapters/chapters1/, chapters/chapters2/, ...")
                else:
                    print("⏹️ Hủy bỏ...")
                    
            elif choice == "2":
                # Chọn cào truyện cụ thể từ đầu
                print(f"\n📚 Nhập số truyện theo TÊN FILE (ví dụ: link_50.txt → nhập 50)")
                story_numbers = get_selected_stories(len(link_files))

                if story_numbers:
                    # Tìm link_file tương ứng với số được nhập
                    selected_files = []
                    for story_num in story_numbers:
                        # Tìm file có tên link_{story_num}.txt
                        found = False
                        for link_file in link_files:
                            if extract_story_number(link_file) == story_num:
                                selected_files.append(link_file)
                                found = True
                                break
                        if not found:
                            print(f"⚠️  Không tìm thấy file link_{story_num}.txt")

                    if selected_files:
                        total_success = 0

                        for idx, link_file in enumerate(selected_files):
                            if crawl_story(link_file, resume_mode=False):
                                total_success += 1

                            # Delay giữa các truyện
                            if idx < len(selected_files) - 1:
                                delay = 5
                                print(f"\n⏳ Chờ {delay}s trước khi cào truyện tiếp theo...")
                                time.sleep(delay)
                    
                    # Báo cáo tổng kết
                    print(f"\n{'='*70}")
                    print(f"🎉 HOÀN TẤT CÁC TRUYỆN ĐÃ CHỌN")
                    print(f"{'='*70}")
                    print(f"📊 Thành công: {total_success}/{len(story_numbers)} truyện")
            
            elif choice == "3":
                # Resume mode - cào tiếp
                resume_candidates = show_resume_status(link_files)
                
                if not resume_candidates:
                    print("\n💡 Không có truyện nào đang dở!")
                    print("   Tất cả truyện hoặc chưa bắt đầu hoặc đã hoàn thành")
                    continue
                
                print(f"\n💡 Có {len(resume_candidates)} truyện có thể resume")
                print("📝 Chọn cách thức:")
                print("   a - Resume TẤT CẢ truyện đang dở")
                print("   s - Chọn truyện cụ thể để resume")
                
                sub_choice = input("\n🎯 Lựa chọn (a/s): ").lower().strip()
                
                if sub_choice == 'a':
                    # Resume tất cả
                    print(f"\n🔄 SẼ RESUME TẤT CẢ {len(resume_candidates)} TRUYỆN ĐANG DỞ")
                    confirm = input("Xác nhận? (y/n): ").lower()

                    if confirm in ['y', 'yes', '']:
                        total_success = 0

                        for idx, link_file in enumerate(resume_candidates):
                            if crawl_story(link_file, resume_mode=True):
                                total_success += 1

                            # Delay giữa các truyện
                            if idx < len(resume_candidates) - 1:
                                delay = 5
                                print(f"\n⏳ Chờ {delay}s trước khi cào truyện tiếp theo...")
                                time.sleep(delay)
                        
                        print(f"\n{'='*70}")
                        print(f"🎉 HOÀN TẤT RESUME")
                        print(f"{'='*70}")
                        print(f"📊 Thành công: {total_success}/{len(resume_candidates)} truyện")
                    else:
                        print("⏹️ Hủy bỏ...")
                
                elif sub_choice == 's':
                    # Chọn truyện cụ thể để resume
                    print(f"\n📚 Nhập số truyện theo TÊN FILE (ví dụ: link_50.txt → nhập 50)")
                    story_numbers = get_selected_stories(len(link_files))

                    if story_numbers:
                        # Tìm link_file tương ứng với số được nhập
                        selected_files = []
                        for story_num in story_numbers:
                            found = False
                            for link_file in link_files:
                                if extract_story_number(link_file) == story_num:
                                    selected_files.append(link_file)
                                    found = True
                                    break
                            if not found:
                                print(f"⚠️  Không tìm thấy file link_{story_num}.txt")

                        if selected_files:
                            total_success = 0

                            for idx, link_file in enumerate(selected_files):
                                if crawl_story(link_file, resume_mode=True):
                                    total_success += 1

                                # Delay giữa các truyện
                                if idx < len(selected_files) - 1:
                                    delay = 5
                                    print(f"\n⏳ Chờ {delay}s trước khi cào truyện tiếp theo...")
                                    time.sleep(delay)
                        
                        print(f"\n{'='*70}")
                        print(f"🎉 HOÀN TẤT RESUME CÁC TRUYỆN ĐÃ CHỌN")
                        print(f"{'='*70}")
                        print(f"📊 Thành công: {total_success}/{len(story_numbers)} truyện")
                else:
                    print("⏹️ Hủy bỏ...")
                    
            else:
                print("❌ Lựa chọn không hợp lệ! Vui lòng chọn 0, 1, 2 hoặc 3")
                
        except KeyboardInterrupt:
            print("\n\n⏹️ Đang thoát chương trình...")
            break
        except Exception as e:
            print(f"❌ Lỗi: {e}")

if __name__ == "__main__":
    main()