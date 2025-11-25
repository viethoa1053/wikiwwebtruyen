#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test Proxy cho Edge TTS
Kiểm tra từng proxy xem có lấy được voice không
"""

import asyncio
import edge_tts
import os
from datetime import datetime

# Danh sách proxy cần test
PROXY_LIST = [
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@166.0.152.21:19271",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@149.19.197.217:32378",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@199.7.142.191:23831",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@200.229.24.212:26921",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@199.7.142.165:48007",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@200.229.24.6:19838",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@199.7.142.21:42118",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@206.125.175.127:44982",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@206.125.175.161:39951",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@172.111.171.77:25599",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@180.149.35.164:41980",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@172.111.171.240:10160",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@206.125.175.105:43895",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@180.149.35.240:36669",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@206.125.175.7:31770",
        ]
# Text test ngắn
TEST_TEXT = "Xin chào, đây là test voice cho proxy. Nếu bạn nghe được thì proxy hoạt động tốt."

# Voice sử dụng
VOICE = "vi-VN-HoaiMyNeural"

# Thư mục lưu file test
TEST_DIR = "test_proxy_output"

async def test_single_proxy(proxy: str, index: int):
    """Test 1 proxy"""
    print(f"\n{'='*60}")
    print(f"🔍 TEST PROXY #{index + 1}")
    print(f"{'='*60}")
    print(f"📡 Proxy: {proxy.split('@')[1] if '@' in proxy else proxy}")
    
    output_file = os.path.join(TEST_DIR, f"proxy_{index + 1}_test.mp3")
    
    try:
        # Tạo voice với proxy
        print(f"⏳ Đang tạo voice...")
        start_time = datetime.now()
        
        communicate = edge_tts.Communicate(TEST_TEXT, VOICE, proxy=proxy)
        await communicate.save(output_file)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Kiểm tra file
        if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
            file_size = os.path.getsize(output_file) / 1024  # KB
            print(f"✅ THÀNH CÔNG!")
            print(f"   ⏱️  Thời gian: {duration:.2f}s")
            print(f"   📊 Kích thước: {file_size:.1f} KB")
            print(f"   📁 File: {output_file}")
            return True
        else:
            print(f"❌ THẤT BẠI: File không được tạo hoặc rỗng")
            return False
            
    except asyncio.TimeoutError:
        print(f"❌ THẤT BẠI: Timeout (quá 30s)")
        return False
    except Exception as e:
        print(f"❌ THẤT BẠI: {str(e)}")
        return False

async def test_no_proxy():
    """Test KHÔNG dùng proxy (direct connection)"""
    print(f"\n{'='*60}")
    print(f"🔍 TEST KHÔNG PROXY (Direct Connection)")
    print(f"{'='*60}")
    
    output_file = os.path.join(TEST_DIR, "no_proxy_test.mp3")
    
    try:
        print(f"⏳ Đang tạo voice...")
        start_time = datetime.now()
        
        communicate = edge_tts.Communicate(TEST_TEXT, VOICE)
        await communicate.save(output_file)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
            file_size = os.path.getsize(output_file) / 1024
            print(f"✅ THÀNH CÔNG!")
            print(f"   ⏱️  Thời gian: {duration:.2f}s")
            print(f"   📊 Kích thước: {file_size:.1f} KB")
            print(f"   📁 File: {output_file}")
            return True
        else:
            print(f"❌ THẤT BẠI: File không được tạo")
            return False
            
    except Exception as e:
        print(f"❌ THẤT BẠI: {str(e)}")
        return False

async def main():
    """Hàm chính"""
    print("🎬 TEST PROXY CHO EDGE TTS")
    print("="*60)
    print(f"📝 Text test: {TEST_TEXT}")
    print(f"🎤 Voice: {VOICE}")
    print(f"📦 Tổng số proxy: {len(PROXY_LIST)}")
    print("="*60)
    
    # Tạo thư mục test
    os.makedirs(TEST_DIR, exist_ok=True)
    
    # Test không proxy trước
    print("\n🚀 Bước 1: Test KHÔNG PROXY")
    no_proxy_result = await test_no_proxy()
    
    # Test từng proxy
    print("\n🚀 Bước 2: Test TỪNG PROXY")
    results = []
    
    for i, proxy in enumerate(PROXY_LIST):
        result = await test_single_proxy(proxy, i)
        results.append({
            'index': i + 1,
            'proxy': proxy.split('@')[1] if '@' in proxy else proxy,
            'success': result
        })
        
        # Delay giữa các test
        if i < len(PROXY_LIST) - 1:
            print(f"\n⏳ Chờ 2s trước khi test proxy tiếp theo...")
            await asyncio.sleep(2)
    
    # Báo cáo kết quả
    print(f"\n{'='*60}")
    print(f"📊 BÁO CÁO KẾT QUẢ")
    print(f"{'='*60}")
    
    print(f"\n🔌 KHÔNG PROXY: {'✅ HOẠT ĐỘNG' if no_proxy_result else '❌ KHÔNG HOẠT ĐỘNG'}")
    
    print(f"\n📡 PROXY:")
    success_count = 0
    working_proxies = []
    
    for result in results:
        status = "✅ HOẠT ĐỘNG" if result['success'] else "❌ KHÔNG HOẠT ĐỘNG"
        print(f"   Proxy #{result['index']}: {status}")
        print(f"      {result['proxy']}")
        
        if result['success']:
            success_count += 1
            working_proxies.append(PROXY_LIST[result['index'] - 1])
    
    print(f"\n📈 THỐNG KÊ:")
    print(f"   • Tổng proxy test: {len(PROXY_LIST)}")
    print(f"   • Proxy hoạt động: {success_count}")
    print(f"   • Proxy lỗi: {len(PROXY_LIST) - success_count}")
    print(f"   • Tỷ lệ thành công: {success_count/len(PROXY_LIST)*100:.1f}%")
    
    if working_proxies:
        print(f"\n✅ PROXY HOẠT ĐỘNG TốT:")
        for i, proxy in enumerate(working_proxies, 1):
            print(f"   {i}. {proxy}")
    else:
        print(f"\n⚠️  KHÔNG CÓ PROXY NÀO HOẠT ĐỘNG!")
        if no_proxy_result:
            print(f"💡 Khuyến nghị: Sử dụng chế độ KHÔNG PROXY")
    
    print(f"\n📁 File test được lưu trong: {TEST_DIR}/")
    print(f"🎧 Bạn có thể nghe thử các file .mp3 để kiểm tra chất lượng")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⏹️  Đã dừng test")
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")