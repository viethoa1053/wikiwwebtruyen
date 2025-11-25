# 🎙️ OpenAI Edge TTS - Hướng Dẫn Sử Dụng

Hệ thống Text-to-Speech tiếng Việt sử dụng OpenAI Edge TTS API với Docker.

---

## 🪟 HƯỚNG DẪN ĐẦY ĐỦ CHO WINDOWS

### 📥 Bước 1: Cài đặt Docker Desktop

#### 1.1. Tải Docker Desktop:
- Truy cập: https://www.docker.com/products/docker-desktop
- Click "Download for Windows"
- Tải file `Docker Desktop Installer.exe`

#### 1.2. Cài đặt:
1. Chạy file `Docker Desktop Installer.exe`
2. Tick vào "Use WSL 2 instead of Hyper-V" (khuyến nghị)
3. Click "OK" để cài đặt
4. Chờ cài đặt hoàn tất (khoảng 5-10 phút)
5. Click "Close and restart" để khởi động lại máy

#### 1.3. Khởi động Docker Desktop:
1. Sau khi restart, mở Docker Desktop từ Start Menu
2. Chờ Docker khởi động (icon Docker ở System Tray sẽ chuyển xanh)
3. Nếu có popup yêu cầu update WSL2, click link và cài đặt

---

### ✅ Bước 2: Kiểm tra Docker đã sẵn sàng

#### 2.1. Mở Command Prompt hoặc PowerShell:
- Nhấn `Windows + R`
- Gõ: `cmd`
- Nhấn Enter

#### 2.2. Kiểm tra Docker version:
```cmd
docker --version
```

**Kết quả mong muốn:**
```
Docker version 27.x.x, build xxxxxxx
```

#### 2.3. Test Docker hoạt động:
```cmd
docker run hello-world
```

Nếu thấy message "Hello from Docker!" là OK!

---

### 🚀 Bước 3: Chạy OpenAI Edge TTS Server

#### 3.1. Pull và chạy container:
```cmd
docker run -d -p 5050:5050 --name edge-tts-server -e REQUIRE_API_KEY=False travisvn/openai-edge-tts:latest
```

**Giải thích:**
- `-d`: Chạy background
- `-p 5050:5050`: Mở port 5050
- `--name edge-tts-server`: Đặt tên container
- `-e REQUIRE_API_KEY=False`: Tắt yêu cầu API key

#### 3.2. Kiểm tra container đang chạy:
```cmd
docker ps
```

**Kết quả mong muốn:**
```
CONTAINER ID   IMAGE                              STATUS
xxxxxxxxxxxx   travisvn/openai-edge-tts:latest   Up X seconds
```

---

### 🧪 Bước 4: Test API

#### 4.1. Test server đã sẵn sàng:
```cmd
curl http://localhost:5050/v1/models
```

**Kết quả:**
```json
{"models":[{"id":"tts-1"},{"id":"tts-1-hd"},{"id":"gpt-4o-mini-tts"}]}
```

#### 4.2. Xem giọng tiếng Việt:
```cmd
curl "http://localhost:5050/v1/voices/all" | findstr "vi-VN"
```

**Kết quả:**
```
"vi-VN-HoaiMyNeural"  (Nữ)
"vi-VN-NamMinhNeural" (Nam)
```

---

### 🎵 Bước 5: Tạo file audio tiếng Việt

#### 5.1. Tạo audio giọng nữ:
```cmd
curl -X POST http://localhost:5050/v1/audio/speech -H "Content-Type: application/json" -d "{\"input\":\"Xin chào, tôi là trợ lý AI. Rất vui được gặp bạn!\",\"voice\":\"vi-VN-HoaiMyNeural\",\"response_format\":\"mp3\"}" --output giong_nu.mp3
```

#### 5.2. Tạo audio giọng nam:
```cmd
curl -X POST http://localhost:5050/v1/audio/speech -H "Content-Type: application/json" -d "{\"input\":\"Xin chào, tôi là trợ lý AI. Rất vui được gặp bạn!\",\"voice\":\"vi-VN-NamMinhNeural\",\"response_format\":\"mp3\"}" --output giong_nam.mp3
```

#### 5.3. Mở file để nghe:
```cmd
start giong_nu.mp3
start giong_nam.mp3
```

---

### 💻 Bước 6: Tạo script Python để sử dụng

#### 6.1. Tạo file `tts_client.py`:
```python
import requests
import os

def text_to_speech(text, voice="vi-VN-HoaiMyNeural", output_file="output.mp3"):
    """
    Chuyển text thành audio

    Args:
        text: Nội dung cần đọc
        voice: Giọng đọc (vi-VN-HoaiMyNeural hoặc vi-VN-NamMinhNeural)
        output_file: Tên file output
    """
    url = "http://localhost:5050/v1/audio/speech"

    headers = {
        "Content-Type": "application/json"
    }

    data = {
        "input": text,
        "voice": voice,
        "response_format": "mp3",
        "speed": 1.0
    }

    try:
        response = requests.post(url, headers=headers, json=data, timeout=30)

        if response.status_code == 200:
            with open(output_file, 'wb') as f:
                f.write(response.content)
            print(f"✅ Đã tạo file: {output_file}")
            return True
        else:
            print(f"❌ Lỗi: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        return False

def list_vietnamese_voices():
    """Xem danh sách giọng tiếng Việt"""
    url = "http://localhost:5050/v1/voices/all"

    try:
        response = requests.get(url)
        voices = response.json()['voices']

        vi_voices = [v for v in voices if v['language'] == 'vi-VN']

        print("\n📢 Giọng tiếng Việt có sẵn:")
        for voice in vi_voices:
            print(f"  - {voice['name']}: {voice['gender']}")

        return vi_voices
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        return []

# Test
if __name__ == "__main__":
    # Xem danh sách giọng
    list_vietnamese_voices()

    # Tạo audio giọng nữ
    text_to_speech(
        text="Chào mừng bạn đến với hệ thống text to speech tiếng Việt",
        voice="vi-VN-HoaiMyNeural",
        output_file="demo_nu.mp3"
    )

    # Tạo audio giọng nam
    text_to_speech(
        text="Chào mừng bạn đến với hệ thống text to speech tiếng Việt",
        voice="vi-VN-NamMinhNeural",
        output_file="demo_nam.mp3"
    )

    print("\n✅ Hoàn tất!")

    # Tự động mở file để nghe
    os.system("start demo_nu.mp3")
    os.system("start demo_nam.mp3")
```

#### 6.2. Cài đặt thư viện:
```cmd
pip install requests
```

#### 6.3. Chạy script:
```cmd
python tts_client.py
```

---

### 📝 Bước 7: Tạo file batch (.bat) để dùng nhanh

#### 7.1. Tạo file `create_audio.bat`:
```batch
@echo off
chcp 65001 >nul
echo ================================
echo    TEXT TO SPEECH TIẾNG VIỆT
echo ================================
echo.

set /p text="Nhập nội dung cần đọc: "

echo.
echo Chọn giọng:
echo 1. Giọng nữ (HoaiMy)
echo 2. Giọng nam (NamMinh)
echo.
set /p choice="Chọn (1/2): "

if "%choice%"=="1" (
    set voice=vi-VN-HoaiMyNeural
    set gender=nu
) else (
    set voice=vi-VN-NamMinhNeural
    set gender=nam
)

set filename=audio_%gender%_%date:~-4%%date:~-7,2%%date:~-10,2%_%time:~0,2%%time:~3,2%%time:~6,2%.mp3
set filename=%filename: =0%

echo.
echo Đang tạo file...
curl -X POST http://localhost:5050/v1/audio/speech -H "Content-Type: application/json" -d "{\"input\":\"%text%\",\"voice\":\"%voice%\",\"response_format\":\"mp3\"}" --output "%filename%"

echo.
echo ✅ Đã tạo file: %filename%
start "" "%filename%"

pause
```

#### 7.2. Chạy file batch:
- Double click file `create_audio.bat`
- Nhập nội dung cần đọc
- Chọn giọng (1 hoặc 2)
- File audio sẽ tự động tạo và phát

---

### 🛠️ Bước 8: Các lệnh quản lý Docker hữu ích

**Xem logs:**
```cmd
docker logs edge-tts-server
```

**Dừng server:**
```cmd
docker stop edge-tts-server
```

**Khởi động lại:**
```cmd
docker start edge-tts-server
```

**Xóa container:**
```cmd
docker stop edge-tts-server
docker rm edge-tts-server
```

**Chạy lại từ đầu:**
```cmd
docker run -d -p 5050:5050 --name edge-tts-server -e REQUIRE_API_KEY=False travisvn/openai-edge-tts:latest
```

---

### ⚙️ Bước 9: Tùy chỉnh nâng cao

**Điều chỉnh tốc độ đọc:**
```cmd
curl -X POST http://localhost:5050/v1/audio/speech -H "Content-Type: application/json" -d "{\"input\":\"Đọc nhanh hơn\",\"voice\":\"vi-VN-HoaiMyNeural\",\"speed\":1.5}" --output fast.mp3
```

Tốc độ: `0.25` (rất chậm) → `4.0` (rất nhanh)

**Đổi định dạng audio:**
```cmd
curl -X POST http://localhost:5050/v1/audio/speech -H "Content-Type: application/json" -d "{\"input\":\"Test\",\"voice\":\"vi-VN-HoaiMyNeural\",\"response_format\":\"wav\"}" --output test.wav
```

**Định dạng hỗ trợ:** `mp3`, `opus`, `aac`, `flac`, `wav`, `pcm`

---

## ❌ Xử lý lỗi thường gặp

### Lỗi 1: "docker: command not found"
**Giải pháp:**
- Kiểm tra Docker Desktop đã mở chưa
- Restart lại Command Prompt
- Restart lại máy tính

### Lỗi 2: Port 5050 đã được sử dụng
```cmd
# Đổi sang port khác (ví dụ 8080)
docker run -d -p 8080:5050 --name edge-tts-server -e REQUIRE_API_KEY=False travisvn/openai-edge-tts:latest

# Sử dụng port mới
curl http://localhost:8080/v1/audio/speech ...
```

### Lỗi 3: Container không chạy
```cmd
# Xem logs để biết lỗi
docker logs edge-tts-server

# Xóa và chạy lại
docker rm -f edge-tts-server
docker run -d -p 5050:5050 --name edge-tts-server -e REQUIRE_API_KEY=False travisvn/openai-edge-tts:latest
```

---

## 🎯 Kiểm tra hoàn tất

Chạy lệnh này để test tổng thể:
```cmd
curl -X POST http://localhost:5050/v1/audio/speech -H "Content-Type: application/json" -d "{\"input\":\"Hệ thống đã hoạt động thành công!\",\"voice\":\"vi-VN-HoaiMyNeural\"}" --output success.mp3 && start success.mp3
```

Nếu nghe được giọng nói → **Hoàn tất!** ✅

---

## 📚 Cấu trúc dự án

```
wikitruyennet/
├── README.md                 # File này
├── 3promax.py               # Version sử dụng Edge TTS qua proxy
├── 4promax.py               # Version sử dụng Local TTS API
├── tts_client.py            # Python client để sử dụng TTS API
├── create_audio.bat         # Batch script tạo audio nhanh
├── chapters/                # Thư mục chứa các bộ truyện
│   ├── chapters1/
│   ├── chapters2/
│   └── ...
├── thumbnail/               # Thư mục chứa ảnh thumbnail
├── output_episodes/         # Thư mục chứa video đã render
├── temp_episodes/           # Thư mục tạm cho audio segments
└── radio_audio/            # Thư mục chứa opening/ending
    ├── opening.mp3
    └── ending.mp3
```

---

## 🚀 Sử dụng script tự động

### Chạy 3promax.py (sử dụng proxy):
```cmd
python 3promax.py
```

### Chạy 4promax.py (sử dụng local API):
```cmd
python 4promax.py
```

**Yêu cầu:**
- Python 3.7+
- ffmpeg (để render video)
- Docker Desktop đang chạy (cho 4promax.py)

---

## 📞 Hỗ trợ

Nếu gặp vấn đề, vui lòng:
1. Kiểm tra Docker Desktop đã chạy chưa
2. Kiểm tra port 5050 có bị chiếm không
3. Xem logs: `docker logs edge-tts-server`

---

**Chúc bạn sử dụng thành công!** 🎉
