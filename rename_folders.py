#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script rename folders từ chapters29-50 thành chapters30-51
"""

import os
import shutil

def main():
    """Rename các folder chapters"""
    print("🔄 RENAME FOLDERS")
    print("="*70)
    print("Sẽ rename:")
    print("  chapters29 → chapters30")
    print("  chapters30 → chapters31")
    print("  ...")
    print("  chapters50 → chapters51")
    print("="*70)

    # Kiểm tra các folder tồn tại
    folders_to_rename = []
    for i in range(29, 51):
        old_folder = f"chapters/chapters{i}"
        if os.path.exists(old_folder):
            folders_to_rename.append(i)
        else:
            print(f"⚠️  chapters{i} không tồn tại, bỏ qua")

    if not folders_to_rename:
        print("\n❌ Không tìm thấy folder nào để rename!")
        return

    print(f"\n📋 Tìm thấy {len(folders_to_rename)} folders: {folders_to_rename}")

    # Kiểm tra xem folder đích có bị trùng không
    conflicts = []
    for i in folders_to_rename:
        new_folder = f"chapters/chapters{i+1}"
        if os.path.exists(new_folder):
            conflicts.append((i, i+1))

    if conflicts:
        print(f"\n⚠️  CẢNH BÁO: Có {len(conflicts)} folders bị trùng tên!")
        for old, new in conflicts:
            print(f"   chapters{old} → chapters{new} (chapters{new} đã tồn tại)")
        print("\n💡 Cần rename từ số lớn xuống số nhỏ để tránh xung đột!")

    print("\n🚀 Sẽ rename theo thứ tự NGƯỢC (50→51, 49→50, ..., 29→30)")
    print("   để tránh xung đột tên folder")

    confirm = input("\n❓ Tiếp tục? (y/n): ").lower().strip()
    if confirm not in ['y', 'yes']:
        print("⏹️  Đã hủy!")
        return

    # Rename từ số lớn xuống nhỏ
    success = 0
    failed = 0

    for i in reversed(folders_to_rename):
        old_folder = f"chapters/chapters{i}"
        new_folder = f"chapters/chapters{i+1}"

        try:
            shutil.move(old_folder, new_folder)
            print(f"✅ chapters{i} → chapters{i+1}")
            success += 1
        except Exception as e:
            print(f"❌ chapters{i} → chapters{i+1} - Lỗi: {e}")
            failed += 1

    print("\n" + "="*70)
    print(f"📊 KẾT QUẢ:")
    print(f"✅ Thành công: {success}/{len(folders_to_rename)}")
    if failed > 0:
        print(f"❌ Thất bại: {failed}/{len(folders_to_rename)}")
    print("="*70)

if __name__ == "__main__":
    main()
