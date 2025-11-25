#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script kiểm tra xem folder chapters nào đang chứa đúng/sai nội dung
"""

import os
import glob
import difflib

def extract_story_number(link_file):
    """Extract số truyện từ tên file link_X.txt"""
    try:
        basename = os.path.basename(link_file)
        num = int(basename.split('_')[1].split('.')[0])
        return num
    except:
        return None

def read_links_from_file(file_path):
    """Đọc links từ file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            links = [line.strip() for line in f if line.strip()]
        return links
    except Exception as e:
        print(f"❌ Lỗi đọc file {file_path}: {e}")
        return []

def read_chapter_content(file_path):
    """Đọc nội dung chapter"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return content
    except:
        return ""

def extract_keywords(content):
    """Extract các từ khóa quan trọng từ nội dung (100 từ đầu tiên)"""
    if not content:
        return set()

    # Lấy 500 ký tự đầu và tách thành từ
    words = content[:500].split()

    # Lọc các từ dài hơn 3 ký tự (bỏ qua từ ngắn như "ta", "là", ...)
    keywords = set()
    for word in words[:100]:
        # Loại bỏ dấu câu
        clean_word = ''.join(c for c in word if c.isalnum())
        if len(clean_word) > 3:
            keywords.add(clean_word.lower())

    return keywords

def get_similarity_ratio(content1, content2):
    """Tính độ tương đồng giữa 2 đoạn text"""
    # So sánh 1000 ký tự đầu
    s1 = content1[:1000] if content1 else ""
    s2 = content2[:1000] if content2 else ""

    return difflib.SequenceMatcher(None, s1, s2).ratio()

def main():
    """Kiểm tra tất cả các folder chapters"""
    print("🔍 KIỂM TRA CÁC FOLDER CHAPTERS")
    print("="*70)

    # Lấy danh sách tất cả folder chapters
    chapter_folders = sorted(glob.glob("chapters/chapters*"),
                            key=lambda x: int(os.path.basename(x).replace('chapters', '')))

    if not chapter_folders:
        print("❌ Không tìm thấy folder chapters nào!")
        return

    print(f"📁 Tìm thấy {len(chapter_folders)} folder chapters\n")

    correct_folders = []
    incorrect_folders = []
    missing_files = []

    for folder in chapter_folders:
        # Extract số folder (ví dụ: chapters49 -> 49)
        try:
            folder_num = int(os.path.basename(folder).replace('chapters', ''))
        except:
            continue

        # Kiểm tra file link tương ứng
        link_file = f"links/link_{folder_num}.txt"
        chapter_file = f"{folder}/1.txt"

        # Kiểm tra file tồn tại
        if not os.path.exists(link_file):
            print(f"⚠️  chapters{folder_num}: Không tìm thấy {link_file}")
            missing_files.append((folder_num, "link file missing"))
            continue

        if not os.path.exists(chapter_file):
            print(f"⚠️  chapters{folder_num}: Không tìm thấy {chapter_file}")
            missing_files.append((folder_num, "chapter file missing"))
            continue

        # Đọc URL đầu tiên từ link file
        links = read_links_from_file(link_file)
        if not links:
            print(f"⚠️  chapters{folder_num}: File {link_file} rỗng")
            missing_files.append((folder_num, "empty link file"))
            continue

        first_url = links[0]

        # Đọc nội dung chapter hiện có
        current_content = read_chapter_content(chapter_file)

        if not current_content or len(current_content) < 100:
            print(f"⚠️  chapters{folder_num}: Nội dung chapter quá ngắn")
            missing_files.append((folder_num, "empty chapter content"))
            continue

        # Extract tên truyện từ URL
        # URL format: .../truyen/ten-truyen/chuong-...
        try:
            story_slug = first_url.split('/truyen/')[1].split('/')[0]
        except:
            story_slug = "unknown"

        # Kiểm tra xem nội dung có chứa các từ khóa liên quan đến URL không
        # Cách đơn giản: extract keywords từ nội dung và xem có liên quan không
        content_keywords = extract_keywords(current_content)

        # Hiển thị thông tin
        print(f"📖 chapters{folder_num}:")
        print(f"   Link: {link_file}")
        print(f"   Story: {story_slug}")
        print(f"   Content length: {len(current_content)} chars")
        print(f"   Sample: {current_content[:80]}...")

        # Đánh dấu tạm là đúng (sẽ cần verify bằng cách khác)
        correct_folders.append(folder_num)
        print(f"   Status: ✅ Có nội dung (cần verify thủ công)\n")

    # Báo cáo tổng kết
    print("="*70)
    print("📊 KẾT QUẢ KIỂM TRA:")
    print("="*70)
    print(f"✅ Folders có nội dung: {len(correct_folders)}")
    print(f"⚠️  Folders thiếu file: {len(missing_files)}")
    print()

    if missing_files:
        print("Chi tiết folders có vấn đề:")
        for num, issue in missing_files:
            print(f"   - chapters{num}: {issue}")

    print("\n💡 LƯU Ý:")
    print("   Script này chỉ kiểm tra file tồn tại, không verify nội dung")
    print("   Để verify chính xác, cần so sánh với nội dung crawl thực tế")
    print("\n📝 KHUYẾN NGHỊ:")
    print("   Vì không thể verify chính xác nội dung mà không crawl lại,")
    print("   nên cách an toàn nhất là:")
    print("   1. Backup folder chapters hiện tại")
    print("   2. Xóa các folder chapters")
    print("   3. Dùng 2promax.py (đã sửa) để cào lại từ đầu")

if __name__ == "__main__":
    main()
