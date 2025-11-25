#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🔍 KIỂM TRA CHƯƠNG THIẾU - Nhanh & Đơn Giản
Báo cáo chi tiết chương nào còn thiếu cho từng truyện
"""

import os
import glob

def read_links_from_file(file_path):
    """Đọc số lượng links từ file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            links = [line.strip() for line in f if line.strip()]
        return len(links)
    except:
        return 0

def read_all_links_from_file(file_path):
    """Đọc TẤT CẢ links từ file (trả về dict {chapter_num: url})"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            links = [line.strip() for line in f if line.strip()]
        
        # Tạo dict: {1: url1, 2: url2, ...}
        links_dict = {}
        for i, link in enumerate(links, 1):
            links_dict[i] = link
        
        return links_dict
    except:
        return {}

def get_completed_chapters(output_folder):
    """Lấy danh sách các chương đã có (file > 100 bytes)"""
    if not os.path.exists(output_folder):
        return set()
    
    completed = set()
    txt_files = glob.glob(os.path.join(output_folder, "*.txt"))
    
    for txt_file in txt_files:
        try:
            filename = os.path.basename(txt_file)
            chapter_num = int(filename.replace('.txt', ''))
            
            # Chỉ tính file có nội dung (>100 bytes)
            file_size = os.path.getsize(txt_file)
            if file_size > 100:
                completed.add(chapter_num)
        except:
            continue
    
    return completed

def format_missing_chapters(missing_chapters):
    """Format danh sách chương thiếu thành dạng dễ đọc (vd: 1-5, 7, 10-12)"""
    if not missing_chapters:
        return "Không có"
    
    missing_sorted = sorted(list(missing_chapters))
    
    # Nhóm các số liên tiếp
    ranges = []
    start = missing_sorted[0]
    end = missing_sorted[0]
    
    for i in range(1, len(missing_sorted)):
        if missing_sorted[i] == end + 1:
            end = missing_sorted[i]
        else:
            if start == end:
                ranges.append(str(start))
            else:
                ranges.append(f"{start}-{end}")
            start = missing_sorted[i]
            end = missing_sorted[i]
    
    # Thêm range cuối cùng
    if start == end:
        ranges.append(str(start))
    else:
        ranges.append(f"{start}-{end}")
    
    return ", ".join(ranges)

def check_all_stories():
    """Kiểm tra tất cả truyện và báo cáo"""
    
    print("=" * 80)
    print("🔍 KIỂM TRA CHƯƠNG THIẾU - TẤT CẢ TRUYỆN")
    print("=" * 80)
    
    # Kiểm tra folder links
    if not os.path.exists("links"):
        print("\n❌ Không tìm thấy folder links/")
        return
    
    # Lấy danh sách file link
    link_files = glob.glob("links/link_*.txt")
    
    if not link_files:
        print("\n❌ Không tìm thấy file link nào trong folder links/")
        return
    
    # Sort theo số
    def sort_key(filename):
        try:
            num = int(filename.split('_')[1].split('.')[0])
            return num
        except:
            return float('inf')
    
    link_files.sort(key=sort_key)
    
    print(f"\n📚 Tìm thấy {len(link_files)} truyện\n")
    
    # Thống kê tổng
    total_stories = 0
    complete_stories = 0
    incomplete_stories = 0
    stories_with_few_missing = []  # Thiếu 1-3 chương
    all_missing_links = []  # ✨ LƯU TẤT CẢ LINK THIẾU để in cuối cùng
    
    # Kiểm tra từng truyện
    for i, link_file in enumerate(link_files, 1):
        total_stories += 1
        
        # Đọc tổng số chương
        total_chapters = read_links_from_file(link_file)
        
        if total_chapters == 0:
            print(f"⚠️  TRUYỆN {i} - {os.path.basename(link_file)}")
            print(f"    ❌ File link lỗi hoặc rỗng!\n")
            continue
        
        # Lấy chương đã có
        output_folder = os.path.join("chapters", f"chapters{i}")
        completed = get_completed_chapters(output_folder)
        completed_count = len(completed)
        
        # Tìm chương thiếu
        all_chapters = set(range(1, total_chapters + 1))
        missing_chapters = all_chapters - completed
        missing_count = len(missing_chapters)
        
        # In tiêu đề truyện
        print(f"{'='*80}")
        print(f"📖 TRUYỆN {i} - {os.path.basename(link_file)}")
        print(f"{'='*80}")
        
        # Trạng thái
        if missing_count == 0:
            print(f"✅ HOÀN THÀNH: {completed_count}/{total_chapters} chương")
            complete_stories += 1
        else:
            incomplete_stories += 1
            print(f"⚠️  CHƯA ĐỦ: {completed_count}/{total_chapters} chương")
            print(f"❌ THIẾU: {missing_count} chương")
            
            # Cảnh báo đặc biệt nếu thiếu ít
            if 1 <= missing_count <= 3:
                print(f"🔥 CHÚ Ý: Chỉ thiếu {missing_count} chương! Nên crawl bổ sung!")
                stories_with_few_missing.append((i, missing_count, missing_chapters, link_file))
                
                # ✨ LƯU link vào list để in cuối
                all_links = read_all_links_from_file(link_file)
                for chapter_num in sorted(missing_chapters):
                    if chapter_num in all_links:
                        all_missing_links.append({
                            'story_num': i,
                            'story_file': os.path.basename(link_file),
                            'chapter_num': chapter_num,
                            'url': all_links[chapter_num]
                        })
            
            # Hiển thị chương thiếu
            missing_formatted = format_missing_chapters(missing_chapters)
            print(f"📝 Chương thiếu: {missing_formatted}")
        
        print()  # Dòng trắng
    
    # Báo cáo tổng kết
    print("=" * 80)
    print("📊 TỔNG KẾT")
    print("=" * 80)
    print(f"📚 Tổng số truyện: {total_stories}")
    print(f"✅ Hoàn thành: {complete_stories} truyện")
    print(f"⚠️  Chưa đủ: {incomplete_stories} truyện")
    
    if stories_with_few_missing:
        print(f"\n🔥 CẦN CHÚ Ý - {len(stories_with_few_missing)} truyện thiếu rất ít:")
        for story_num, count, missing, link_file in stories_with_few_missing:
            missing_formatted = format_missing_chapters(missing)
            print(f"   • Truyện {story_num}: thiếu {count} chương ({missing_formatted})")
    
    print("=" * 80)
    
    # ✨✨✨ PHẦN TỔNG HỢP LINK - IN Ở CUỐI CÙNG ✨✨✨
    if all_missing_links:
        print("\n" + "🔥" * 40)
        print("🔗 TỔNG HỢP LINK CÁC CHƯƠNG THIẾU ÍT (1-3 CHƯƠNG)")
        print("📋 COPY CÁC LINK NÀY ĐỂ CRAWL THỦ CÔNG")
        print("🔥" * 40)
        
        current_story = None
        for item in all_missing_links:
            # In header cho mỗi truyện
            if current_story != item['story_num']:
                current_story = item['story_num']
                print(f"\n{'='*80}")
                print(f"📖 TRUYỆN {item['story_num']} - {item['story_file']}")
                print(f"{'='*80}")
            
            # In link của chương
            print(f"📄 Chương {item['chapter_num']}: {item['url']}")
        
        print("\n" + "🔥" * 40)
        print(f"✅ Tổng cộng: {len(all_missing_links)} chương cần crawl thủ công")
        print("🔥" * 40)
    else:
        print("\n🎉 KHÔNG CÓ TRUYỆN NÀO THIẾU ÍT! (hoặc tất cả đã hoàn thành)")
    
    print("\n" + "=" * 80)

def check_specific_story():
    """Kiểm tra một truyện cụ thể"""
    
    # Lấy danh sách truyện
    link_files = glob.glob("links/link_*.txt")
    
    if not link_files:
        print("\n❌ Không tìm thấy file link nào!")
        return
    
    def sort_key(filename):
        try:
            num = int(filename.split('_')[1].split('.')[0])
            return num
        except:
            return float('inf')
    
    link_files.sort(key=sort_key)
    
    print(f"\n📚 Có {len(link_files)} truyện")
    
    try:
        story_num = int(input("Nhập số truyện muốn kiểm tra: "))
        
        if story_num < 1 or story_num > len(link_files):
            print(f"❌ Truyện {story_num} không tồn tại!")
            return
        
        link_file = link_files[story_num - 1]
        
        # Kiểm tra
        total_chapters = read_links_from_file(link_file)
        output_folder = os.path.join("chapters", f"chapters{story_num}")
        completed = get_completed_chapters(output_folder)
        completed_count = len(completed)
        
        all_chapters = set(range(1, total_chapters + 1))
        missing_chapters = all_chapters - completed
        missing_count = len(missing_chapters)
        
        print(f"\n{'='*80}")
        print(f"📖 TRUYỆN {story_num} - {os.path.basename(link_file)}")
        print(f"{'='*80}")
        print(f"📊 Tổng: {total_chapters} chương")
        print(f"✅ Đã có: {completed_count} chương")
        print(f"❌ Thiếu: {missing_count} chương")
        
        if missing_count > 0:
            missing_formatted = format_missing_chapters(missing_chapters)
            print(f"📝 Chương thiếu: {missing_formatted}")
            
            # ✨ IN RA LINK của các chương thiếu (nếu không quá nhiều)
            if missing_count <= 10:
                print(f"\n🔗 LINK CÁC CHƯƠNG THIẾU:")
                all_links = read_all_links_from_file(link_file)
                for chapter_num in sorted(missing_chapters):
                    if chapter_num in all_links:
                        print(f"   📄 Chương {chapter_num}: {all_links[chapter_num]}")
            else:
                print(f"\n⚠️  Thiếu quá nhiều chương ({missing_count}), không hiển thị link")
                print(f"💡 Nên dùng chức năng Resume trong 2promax.py")
        else:
            print(f"🎉 HOÀN THÀNH!")
        
        print("=" * 80)
        
    except ValueError:
        print("❌ Vui lòng nhập số!")
    except KeyboardInterrupt:
        print("\n❌ Đã hủy")

def main():
    """Menu chính"""
    print("\n" + "=" * 80)
    print("🔍 KIỂM TRA CHƯƠNG THIẾU")
    print("=" * 80)
    print("1️⃣  Kiểm tra TẤT CẢ truyện")
    print("2️⃣  Kiểm tra một truyện cụ thể")
    print("0️⃣  Thoát")
    print("=" * 80)
    
    try:
        choice = input("\n🎯 Lựa chọn: ").strip()
        
        if choice == "1":
            check_all_stories()
        elif choice == "2":
            check_specific_story()
        elif choice == "0":
            print("👋 Tạm biệt!")
        else:
            print("❌ Lựa chọn không hợp lệ!")
            
    except KeyboardInterrupt:
        print("\n\n👋 Tạm biệt!")
    except Exception as e:
        print(f"❌ Lỗi: {e}")

if __name__ == "__main__":
    main()