#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script crawl lại chương 1 của tất cả truyện để verify folder đúng/sai
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import time
import re
import os
import glob
import difflib

def setup_driver():
    """Setup Chrome ẩn danh"""
    options = Options()
    options.add_argument("--incognito")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1200,800")
    options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    options.add_argument("--headless=new")  # Chạy ngầm
    return webdriver.Chrome(options=options)

def extract_content(html):
    """Extract content từ truyenwikidich.net"""
    soup = BeautifulSoup(html, 'html.parser')
    div = soup.find('div', {'id': 'bookContentBody'})

    if not div:
        return None

    # Xóa quảng cáo
    ads_ids = ['tpads_article_top_container', 'tpads_article_middle_container',
               'tpads_article_bottom_container', 'pc_article_right']

    for ads_id in ads_ids:
        ads_element = soup.find('div', {'id': ads_id})
        if ads_element:
            ads_element.decompose()

    for ads in div.find_all('div', class_=['tpm-unit', 'content-body-wrapper']):
        ads.decompose()

    for div_tag in div.find_all('div'):
        div_id = div_tag.get('id', '')
        if any(keyword in div_id for keyword in ['div-ub-', 'ads', 'tpads']):
            div_tag.decompose()

    for unwanted in div.find_all(['script', 'style', 'iframe', 'ins', 'a']):
        unwanted.decompose()

    content = div.get_text(separator='\n', strip=True)
    return clean_text(content)

def clean_text(text):
    """Làm sạch text"""
    if not text:
        return ""

    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'http[s]?://\S+', '', text)
    text = re.sub(r'\S+@\S+', '', text)
    text = re.sub(r'[^\w\s\u00C0-\u1EF9\u2000-\u206F\u2E00-\u2E7F\.,!?;:\-\(\)\[\]"""''…]', '', text)

    lines = text.split('\n')
    cleaned_lines = []

    for line in lines:
        line = line.strip()
        if not line:
            cleaned_lines.append('')
            continue

        skip_patterns = [
            r'edit của .+', r'đọc xong nhớ .+', r'theo dõi .+ page',
            r'ngày nào cũng có truyện', r'hoài không chán', r'bản convert',
            r'dịch hay nhất', r'—{2,}', r'\.{3,}', r'bổn văn', r'pS:',
            r'vì quảng đại',
        ]

        skip_line = False
        for pattern in skip_patterns:
            if re.search(pattern, line, re.IGNORECASE):
                skip_line = True
                break

        if skip_line:
            continue

        if len(line) < 10 and not (line.startswith('"') or line.startswith('"')):
            continue

        cleaned_lines.append(line)

    text = '\n'.join(cleaned_lines)
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)

    return text.strip()

def crawl_chapter_1(url):
    """Crawl chương 1"""
    driver = setup_driver()

    try:
        driver.get(url)
        time.sleep(3)  # Đợi load

        html = driver.page_source
        content = extract_content(html)

        return content if content and len(content) > 100 else None

    except Exception as e:
        print(f"      ❌ Lỗi crawl: {e}")
        return None

    finally:
        driver.quit()

def read_links_from_file(file_path):
    """Đọc links từ file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            links = [line.strip() for line in f if line.strip()]
        return links
    except:
        return []

def read_chapter_content(file_path):
    """Đọc nội dung chapter"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except:
        return ""

def get_similarity_ratio(content1, content2):
    """Tính độ tương đồng giữa 2 đoạn text (0-1)"""
    # So sánh 1000 ký tự đầu
    s1 = content1[:1000] if content1 else ""
    s2 = content2[:1000] if content2 else ""

    return difflib.SequenceMatcher(None, s1, s2).ratio()

def extract_story_number(link_file):
    """Extract số truyện từ tên file link_X.txt"""
    try:
        basename = os.path.basename(link_file)
        num = int(basename.split('_')[1].split('.')[0])
        return num
    except:
        return None

def main():
    """Crawl và verify tất cả các folder"""
    print("🕷️  VERIFY TẤT CẢ FOLDER CHAPTERS")
    print("="*70)
    print("⚠️  Script này sẽ crawl lại chương 1 của tất cả truyện")
    print("   Thời gian dự kiến: ~5-10 phút cho 48 truyện")
    print("="*70)

    confirm = input("\n❓ Bạn có muốn tiếp tục? (y/n): ").lower().strip()
    if confirm not in ['y', 'yes', '']:
        print("⏹️  Đã hủy!")
        return

    # Lấy danh sách tất cả folder chapters
    chapter_folders = sorted(glob.glob("chapters/chapters*"),
                            key=lambda x: int(os.path.basename(x).replace('chapters', '')))

    if not chapter_folders:
        print("\n❌ Không tìm thấy folder chapters nào!")
        return

    print(f"\n📁 Tìm thấy {len(chapter_folders)} folder chapters")
    print(f"\n🚀 Bắt đầu crawl và verify...\n")

    correct_folders = []
    incorrect_folders = []
    cant_verify = []

    for idx, folder in enumerate(chapter_folders, 1):
        folder_num = int(os.path.basename(folder).replace('chapters', ''))
        link_file = f"links/link_{folder_num}.txt"
        chapter_file = f"{folder}/1.txt"

        print(f"[{idx}/{len(chapter_folders)}] Checking chapters{folder_num}...")

        # Kiểm tra file tồn tại
        if not os.path.exists(link_file):
            print(f"   ⚠️  Thiếu {link_file}")
            cant_verify.append((folder_num, "missing link file"))
            continue

        if not os.path.exists(chapter_file):
            print(f"   ⚠️  Thiếu {chapter_file}")
            cant_verify.append((folder_num, "missing chapter file"))
            continue

        # Đọc URL chương 1
        links = read_links_from_file(link_file)
        if not links:
            print(f"   ⚠️  File link rỗng")
            cant_verify.append((folder_num, "empty link file"))
            continue

        first_url = links[0]

        # Crawl chương 1
        print(f"   🕷️  Crawling: {first_url[:60]}...")
        crawled_content = crawl_chapter_1(first_url)

        if not crawled_content:
            print(f"   ⚠️  Không crawl được nội dung")
            cant_verify.append((folder_num, "crawl failed"))
            time.sleep(2)  # Delay trước khi crawl tiếp
            continue

        # Đọc nội dung hiện có
        current_content = read_chapter_content(chapter_file)

        if not current_content or len(current_content) < 100:
            print(f"   ⚠️  Nội dung hiện có quá ngắn")
            cant_verify.append((folder_num, "current content too short"))
            time.sleep(2)
            continue

        # So sánh
        similarity = get_similarity_ratio(crawled_content, current_content)

        # Nếu độ tương đồng > 0.8 → coi như đúng
        if similarity >= 0.8:
            print(f"   ✅ ĐÚNG (similarity: {similarity:.2%})")
            correct_folders.append(folder_num)
        else:
            print(f"   ❌ SAI (similarity: {similarity:.2%})")
            print(f"      Crawled: {crawled_content[:100]}...")
            print(f"      Current: {current_content[:100]}...")
            incorrect_folders.append(folder_num)

        # Delay giữa các lần crawl
        time.sleep(2)

    # Báo cáo tổng kết
    print("\n" + "="*70)
    print("📊 KẾT QUẢ VERIFY:")
    print("="*70)
    print(f"✅ Folders ĐÚNG: {len(correct_folders)}")
    if correct_folders:
        print(f"   {correct_folders}")

    print(f"\n❌ Folders SAI: {len(incorrect_folders)}")
    if incorrect_folders:
        print(f"   {incorrect_folders}")

    print(f"\n⚠️  Không verify được: {len(cant_verify)}")
    if cant_verify:
        for num, reason in cant_verify:
            print(f"   - chapters{num}: {reason}")

    print("\n" + "="*70)

    if incorrect_folders:
        print("\n💡 KHUYẾN NGHỊ:")
        print(f"   Các folder SAI cần xóa và cào lại:")
        for num in incorrect_folders:
            print(f"   - rm -rf chapters/chapters{num}")
        print(f"\n   Sau đó dùng 2promax.py option 2 để cào lại các truyện: {incorrect_folders}")

if __name__ == "__main__":
    main()
