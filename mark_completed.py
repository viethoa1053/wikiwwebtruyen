#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script để manually mark episodes là completed trong state
Dùng khi đã upload/xóa video nhưng muốn đánh dấu đã hoàn thành
"""

import json
import os
import sys

STATE_FILE = "episode_state.json"

def load_state():
    """Load state từ JSON"""
    if not os.path.exists(STATE_FILE):
        return {}

    try:
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return {story: set(eps) for story, eps in data.items()}
    except Exception as e:
        print(f"❌ Lỗi đọc state: {e}")
        return {}

def save_state(state):
    """Lưu state vào JSON"""
    try:
        data = {story: sorted(list(eps)) for story, eps in state.items()}
        with open(STATE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"✅ Đã lưu state vào {STATE_FILE}")
    except Exception as e:
        print(f"❌ Lỗi lưu state: {e}")

def parse_episode_range(range_str):
    """Parse episode range string"""
    episodes = set()
    for part in range_str.split(','):
        part = part.strip()
        if '-' in part:
            try:
                start, end = part.split('-')
                start, end = int(start.strip()), int(end.strip())
                episodes.update(range(start, end + 1))
            except:
                print(f"⚠️  Invalid range: {part}")
        else:
            try:
                episodes.add(int(part))
            except:
                print(f"⚠️  Invalid episode: {part}")
    return episodes

def main():
    print("📝 MARK EPISODES AS COMPLETED")
    print("="*70)

    # Load current state
    state = load_state()

    if state:
        print("\n📊 STATE HIỆN TẠI:")
        for story, eps in sorted(state.items()):
            print(f"  {story}: {sorted(eps)}")
    else:
        print("\n📊 Chưa có state nào")

    print("\n" + "="*70)

    # Input
    story = input("Nhập tên bộ truyện (vd: chapters1): ").strip()
    if not story:
        print("❌ Cần nhập tên bộ truyện")
        return

    episodes_str = input("Nhập episodes cần mark (vd: 1-7 hoặc 1,2,3): ").strip()
    if not episodes_str:
        print("❌ Cần nhập episodes")
        return

    # Parse episodes
    episodes = parse_episode_range(episodes_str)
    if not episodes:
        print("❌ Episode range không hợp lệ")
        return

    # Confirm
    print(f"\n🎯 SẼ MARK:")
    print(f"  Bộ truyện: {story}")
    print(f"  Episodes: {sorted(episodes)}")

    confirm = input("\nXác nhận? (y/n) [y]: ").strip().lower()
    if confirm and confirm != 'y':
        print("❌ Đã hủy")
        return

    # Mark
    if story not in state:
        state[story] = set()

    state[story].update(episodes)
    save_state(state)

    print(f"\n✅ ĐÃ MARK {len(episodes)} EPISODES CHO {story}")
    print(f"📊 {story} hiện có: {sorted(state[story])}")

if __name__ == "__main__":
    main()
