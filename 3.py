#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Story Batch Processor - Enhanced Version
THÊM: Option tái sử dụng voice đã có sẵn
THÊM: Kiểm tra dung lượng ổ cứng
THÊM: Dọn dẹp file temp tự động
"""

import os
import asyncio
import logging
import re
import random
import time
import shutil
import psutil
from pathlib import Path
from datetime import datetime
from typing import List, Tuple

import edge_tts
from pydub import AudioSegment
import cv2
import numpy as np

# Cấu hình logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('story_batch.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class StoryBatchProcessor:
    """Xử lý batch các story thành video với tái sử dụng voice"""
    
    def __init__(self):
        self.voice = "vi-VN-HoaiMyNeural"
        self.proxy_list = [
            "http://muaproxy68c82366a6335:zq7bdolojirvmwkc@23.95.159.174:11297",
            
            "http://muaproxy68c82366a6335:zq7bdolojirvmwkc@198.12.102.236:31291",
            "http://muaproxy68c82366a6335:zq7bdolojirvmwkc@198.12.102.210:44857",
            "http://muaproxy68c82366a6335:zq7bdolojirvmwkc@66.225.234.179:44722",
            "http://muaproxy68c82366a6335:zq7bdolojirvmwkc@23.95.159.103:29501",
        ]
        self.current_proxy_index = 0
        
        # Cấu hình thư mục
        self.story_dir = "story"
        self.thumbnail_dir = "thumbnail"
        self.output_dir = "output_videos"
        self.temp_dir = "temp_batch"
        self.radio_audio_dir = "radio_audio"  # Thư mục chứa opening.mp3 và ending.mp3
        
        # Tạo thư mục nếu chưa có
        for folder in [self.story_dir, self.thumbnail_dir, self.output_dir, self.temp_dir]:
            os.makedirs(folder, exist_ok=True)
    
    def check_disk_space(self, min_gb: float = 5.0) -> bool:
        """Kiểm tra dung lượng ổ cứng còn lại"""
        try:
            disk_usage = psutil.disk_usage('.')
            free_gb = disk_usage.free / (1024**3)
            
            logger.info(f"💾 Dung lượng còn lại: {free_gb:.2f} GB")
            
            if free_gb < min_gb:
                logger.error(f"❌ Dung lượng không đủ! Cần ít nhất {min_gb} GB, chỉ còn {free_gb:.2f} GB")
                return False
            
            return True
            
        except Exception as e:
            logger.warning(f"⚠️ Không thể kiểm tra dung lượng: {e}")
            return True  # Tiếp tục nếu không kiểm tra được
    
    def cleanup_temp_files(self, story_number: str = None):
        """Dọn dẹp file temp để tiết kiệm dung lượng"""
        try:
            if story_number:
                # Dọn dẹp temp của 1 story cụ thể
                story_temp_dir = os.path.join(self.temp_dir, f"story_{story_number}")
                if os.path.exists(story_temp_dir):
                    # Chỉ xóa các file segment, giữ lại combined_audio.mp3
                    for file in os.listdir(story_temp_dir):
                        if file.startswith("segment_") and file.endswith(".mp3"):
                            file_path = os.path.join(story_temp_dir, file)
                            os.remove(file_path)
                    logger.info(f"🧹 Đã dọn dẹp file temp cho story {story_number}")
            else:
                # Dọn dẹp toàn bộ temp
                if os.path.exists(self.temp_dir):
                    shutil.rmtree(self.temp_dir)
                    os.makedirs(self.temp_dir, exist_ok=True)
                    logger.info("🧹 Đã dọn dẹp toàn bộ file temp")
                    
        except Exception as e:
            logger.warning(f"⚠️ Lỗi dọn dẹp temp: {e}")
    
    def get_stories_with_voice(self) -> List[str]:
        """Lấy danh sách stories đã có voice (có file segment trong temp)"""
        stories_with_voice = []
        
        if not os.path.exists(self.temp_dir):
            return stories_with_voice
        
        for item in os.listdir(self.temp_dir):
            item_path = os.path.join(self.temp_dir, item)
            if os.path.isdir(item_path) and item.startswith("story_"):
                story_number = item.replace("story_", "")
                
                # Kiểm tra có file segment không
                has_segments = False
                for file in os.listdir(item_path):
                    if file.startswith("segment_") and file.endswith(".mp3"):
                        has_segments = True
                        break
                
                if has_segments:
                    stories_with_voice.append(story_number)
        
        # Sort theo số
        try:
            stories_with_voice.sort(key=lambda x: int(x) if x.isdigit() else float('inf'))
        except:
            stories_with_voice.sort()
        
        return stories_with_voice
    
    def check_voice_completeness(self, story_number: str) -> Tuple[bool, int, int]:
        """Kiểm tra xem voice của story đã hoàn chỉnh chưa"""
        story_temp_dir = os.path.join(self.temp_dir, f"story_{story_number}")
        
        if not os.path.exists(story_temp_dir):
            return False, 0, 0
        
        # Đếm số file segment
        segment_count = 0
        for file in os.listdir(story_temp_dir):
            if file.startswith("segment_") and file.endswith(".mp3"):
                segment_count += 1
        
        # Đọc story để tính số segment cần thiết
        story_file = os.path.join(self.story_dir, f"{story_number}.txt")
        if not os.path.exists(story_file):
            return False, 0, 0
        
        story_content = self.read_story_file(story_file)
        if not story_content:
            return False, 0, 0
        
        segments = self.split_story_into_segments(story_content)
        expected_segments = len(segments)
        
        is_complete = segment_count == expected_segments
        return is_complete, segment_count, expected_segments
    
    def get_existing_voice_files(self, story_number: str) -> List[str]:
        """Lấy danh sách file voice đã có của story"""
        story_temp_dir = os.path.join(self.temp_dir, f"story_{story_number}")
        voice_files = []
        
        if not os.path.exists(story_temp_dir):
            return voice_files
        
        # Tìm tất cả file segment và sort theo thứ tự
        segment_files = []
        for file in os.listdir(story_temp_dir):
            if file.startswith("segment_") and file.endswith(".mp3"):
                segment_files.append(file)
        
        # Sort theo số segment
        segment_files.sort(key=lambda x: int(x.replace("segment_", "").replace(".mp3", "")))
        
        # Tạo đường dẫn đầy đủ
        for file in segment_files:
            voice_files.append(os.path.join(story_temp_dir, file))
        
        return voice_files
            
    def get_next_proxy(self):
        """Lấy proxy tiếp theo theo vòng tròn"""
        if not self.proxy_list:
            return None
        
        proxy = self.proxy_list[self.current_proxy_index]
        self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxy_list)
        
        logger.info(f"🔄 Sử dụng proxy: {proxy.split('@')[1] if '@' in proxy else proxy}")
        return proxy
        
    def read_story_file(self, file_path: str) -> str:
        """Đọc nội dung story từ file txt"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            logger.info(f"📖 Đọc story: {len(content)} ký tự từ {os.path.basename(file_path)}")
            return content
        except Exception as e:
            logger.error(f"❌ Lỗi đọc file {file_path}: {e}")
            return ""
            
    def split_story_into_segments(self, story_text: str) -> List[str]:
        """Tách câu chuyện thành các đoạn 2000-4000 ký tự"""
        logger.info("🔪 Bắt đầu tách câu chuyện...")
        
        # Làm sạch text
        story_text = story_text.strip()
        story_text = re.sub(r'\s+', ' ', story_text)
        
        # Tách thành các câu dựa vào dấu chấm
        sentences = []
        current_sentence = ""
        
        for char in story_text:
            current_sentence += char
            if char == '.':
                stripped = current_sentence.strip()
                if stripped and len(stripped) > 10:
                    sentences.append(stripped)
                    current_sentence = ""
        
        # Thêm phần còn lại nếu có
        if current_sentence.strip():
            sentences.append(current_sentence.strip())
        
        logger.info(f"📝 Đã tách thành {len(sentences)} câu")
        
        # Ghép các câu thành segments 2000-4000 ký tự
        segments = []
        current_segment = ""
        
        for sentence in sentences:
            potential_segment = current_segment + " " + sentence if current_segment else sentence
            
            if len(potential_segment) <= 4000:
                current_segment = potential_segment
            else:
                if current_segment and len(current_segment) >= 2000:
                    segments.append(current_segment.strip())
                    current_segment = sentence
                else:
                    current_segment = potential_segment
        
        # Thêm segment cuối
        if current_segment:
            segments.append(current_segment.strip())
        
        logger.info(f"📊 Đã tạo {len(segments)} segments:")
        for i, seg in enumerate(segments, 1):
            logger.info(f"   Segment {i}: {len(seg)} ký tự")
        
        return segments
    
    async def text_to_speech_segment(self, text: str, output_path: str) -> bool:
        """Chuyển text thành speech cho 1 segment với proxy rotation"""
        try:
            logger.info(f"🎵 Đang tạo voice cho segment: {len(text)} ký tự")
            
            # Kiểm tra dung lượng trước khi tạo voice
            if not self.check_disk_space(1.0):  # Cần ít nhất 1GB
                return False
            
            # Lấy proxy tiếp theo
            proxy = self.get_next_proxy()
            
            # Tạo voice
            communicate = edge_tts.Communicate(text, self.voice, proxy=proxy)
            await communicate.save(output_path)
            
            # Kiểm tra file
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                logger.info(f"✅ Tạo voice thành công: {os.path.basename(output_path)}")
                
                # DELAY 3-5 giây để tránh 429
                delay = random.uniform(3, 5)
                logger.info(f"⏳ Delay {delay:.1f}s để tránh rate limit...")
                await asyncio.sleep(delay)
                
                return True
            else:
                logger.error(f"❌ Không thể tạo voice: {output_path}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Lỗi tạo voice: {str(e)}")
            return False
    
    async def create_voice_for_segments(self, segments: List[str], story_number: str) -> List[str]:
        """Tạo voice cho tất cả segments"""
        logger.info(f"🎶 Bắt đầu tạo voice cho story {story_number} - {len(segments)} segments...")
        
        voice_files = []
        story_temp_dir = os.path.join(self.temp_dir, f"story_{story_number}")
        os.makedirs(story_temp_dir, exist_ok=True)
        
        for i, segment in enumerate(segments, 1):
            voice_file = os.path.join(story_temp_dir, f"segment_{i}.mp3")
            
            # Kiểm tra file đã tồn tại chưa
            if os.path.exists(voice_file) and os.path.getsize(voice_file) > 0:
                logger.info(f"♻️ Tái sử dụng voice có sẵn: segment_{i}.mp3")
                voice_files.append(voice_file)
                continue
            
            success = await self.text_to_speech_segment(segment, voice_file)
            
            if success:
                voice_files.append(voice_file)
            else:
                logger.error(f"❌ Không thể tạo voice cho segment {i}")
                return []
        
        logger.info(f"✅ Hoàn thành tạo voice cho story {story_number}")
        return voice_files
    
    def combine_audio_segments(self, voice_files: List[str], output_path: str) -> bool:
        """Ghép các file audio thành 1 file hoàn chỉnh với opening và ending"""
        try:
            logger.info(f"🔧 Đang ghép {len(voice_files)} file audio với opening/ending...")
            
            # Kiểm tra dung lượng
            if not self.check_disk_space(2.0):  # Cần ít nhất 2GB
                return False
            
            # Load opening và ending
            opening_path = os.path.join(self.radio_audio_dir, "opening.mp3")
            ending_path = os.path.join(self.radio_audio_dir, "ending.mp3")
            
            opening_audio = None
            ending_audio = None
            
            # Kiểm tra và load opening
            if os.path.exists(opening_path):
                opening_audio = AudioSegment.from_mp3(opening_path)
                logger.info(f"✅ Load opening: {len(opening_audio)/1000:.1f}s")
            else:
                logger.warning(f"⚠️ Không tìm thấy opening: {opening_path}")
            
            # Kiểm tra và load ending
            if os.path.exists(ending_path):
                ending_audio = AudioSegment.from_mp3(ending_path)
                logger.info(f"✅ Load ending: {len(ending_audio)/1000:.1f}s")
            else:
                logger.warning(f"⚠️ Không tìm thấy ending: {ending_path}")
            
            # Ghép main audio
            main_audio = AudioSegment.empty()
            silence = AudioSegment.silent(duration=1000)  # 1 giây im lặng
            
            for i, voice_file in enumerate(voice_files, 1):
                if not os.path.exists(voice_file):
                    logger.error(f"❌ File không tồn tại: {voice_file}")
                    return False
                
                segment_audio = AudioSegment.from_mp3(voice_file)
                main_audio += segment_audio
                
                # Thêm im lặng giữa các segment (trừ segment cuối)
                if i < len(voice_files):
                    main_audio += silence
                
                logger.info(f"✅ Đã ghép main segment {i}/{len(voice_files)}")
            
            # Ghép final audio: opening + main + ending
            final_audio = AudioSegment.empty()
            
            if opening_audio:
                final_audio += opening_audio
                logger.info("✅ Đã thêm opening")
            
            final_audio += main_audio
            logger.info("✅ Đã thêm main audio")
            
            if ending_audio:
                final_audio += ending_audio
                logger.info("✅ Đã thêm ending")
            
            # Xuất file audio hoàn chỉnh
            final_audio.export(output_path, format="mp3")
            logger.info(f"✅ Đã tạo file audio hoàn chỉnh: {os.path.basename(output_path)}")
            logger.info(f"⏱️ Thời lượng tổng: {len(final_audio) / 1000:.1f} giây")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Lỗi ghép audio: {str(e)}")
            return False
    
    def create_video_from_image_and_audio(self, image_path: str, audio_path: str, 
                                        output_path: str, quality: str = "4k") -> bool:
        """Tạo video từ ảnh và audio"""
        try:
            logger.info(f"🎬 Bắt đầu tạo video chất lượng {quality}...")
            
            # Kiểm tra dung lượng
            if not self.check_disk_space(3.0):  # Cần ít nhất 3GB để tạo video
                return False
            
            # Cấu hình độ phân giải
            quality_settings = {
                "4k": {"width": 3840, "height": 2160, "bitrate": "15000k", "fps": 30},
                "1440p": {"width": 2560, "height": 1440, "bitrate": "8000k", "fps": 30},
                "1080p": {"width": 1920, "height": 1080, "bitrate": "5000k", "fps": 30},
                "720p": {"width": 1280, "height": 720, "bitrate": "3000k", "fps": 30}
            }
            
            if quality not in quality_settings:
                quality = "1080p"
            
            settings = quality_settings[quality]
            target_width = settings["width"]
            target_height = settings["height"]
            bitrate = settings["bitrate"]
            fps = settings["fps"]
            
            # Đọc audio để lấy thời lượng
            audio = AudioSegment.from_mp3(audio_path)
            duration_seconds = len(audio) / 1000.0
            
            logger.info(f"⏱️ Thời lượng video: {duration_seconds:.1f} giây")
            
            # Đọc và resize ảnh
            img = cv2.imread(image_path)
            if img is None:
                logger.error(f"❌ Không thể đọc ảnh: {image_path}")
                return False
            
            height, width = img.shape[:2]
            
            # Tính toán để giữ tỷ lệ ảnh
            scale = min(target_width/width, target_height/height)
            new_width = int(width * scale)
            new_height = int(height * scale)
            
            # Resize ảnh
            if quality == "4k":
                img_resized = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_LANCZOS4)
            else:
                img_resized = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
            
            # Tạo canvas đen và đặt ảnh vào giữa
            canvas = np.zeros((target_height, target_width, 3), dtype=np.uint8)
            y_offset = (target_height - new_height) // 2
            x_offset = (target_width - new_width) // 2
            canvas[y_offset:y_offset+new_height, x_offset:x_offset+new_width] = img_resized
            
            # Tạo video
            total_frames = int(duration_seconds * fps)
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            temp_video = output_path.replace('.mp4', '_temp.mp4')
            out = cv2.VideoWriter(temp_video, fourcc, fps, (target_width, target_height))
            
            logger.info(f"🎞️ Đang tạo {total_frames} frames...")
            
            for frame_num in range(total_frames):
                frame = canvas.copy()
                
                # Thêm hiệu ứng zoom nhẹ cho 4K
                if quality == "4k" and frame_num > 0:
                    progress = frame_num / total_frames
                    zoom_factor = 1.0 + (progress * 0.05)
                    
                    if zoom_factor > 1.001:
                        center_x, center_y = target_width // 2, target_height // 2
                        M = cv2.getRotationMatrix2D((center_x, center_y), 0, zoom_factor)
                        frame = cv2.warpAffine(frame, M, (target_width, target_height))
                
                out.write(frame)
                
                if frame_num % (fps * 10) == 0:
                    progress = (frame_num / total_frames) * 100
                    logger.info(f"📊 Tiến độ: {progress:.1f}%")
            
            out.release()
            
            # Ghép audio vào video bằng ffmpeg
            logger.info(f"🔧 Đang ghép audio...")
            
            if quality == "4k":
                cmd = f'ffmpeg -i "{temp_video}" -i "{audio_path}" -c:v libx264 -preset slow -crf 18 -b:v {bitrate} -maxrate {bitrate} -bufsize {int(bitrate.replace("k", "")) * 2}k -c:a aac -b:a 320k -strict experimental -y "{output_path}"'
            else:
                cmd = f'ffmpeg -i "{temp_video}" -i "{audio_path}" -c:v libx264 -preset medium -crf 20 -b:v {bitrate} -c:a aac -b:a 192k -strict experimental -y "{output_path}"'
            
            result = os.system(cmd)
            
            if result == 0:
                # Xóa file temp
                if os.path.exists(temp_video):
                    os.remove(temp_video)
                
                if os.path.exists(output_path):
                    file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
                    logger.info(f"✅ Đã tạo video thành công: {os.path.basename(output_path)}")
                    logger.info(f"📊 Kích thước file: {file_size_mb:.1f} MB")
                    return True
                else:
                    logger.error("❌ File video không được tạo")
                    return False
            else:
                logger.error("❌ Lỗi khi ghép audio vào video")
                return False
            
        except Exception as e:
            logger.error(f"❌ Lỗi tạo video: {str(e)}")
            return False
    
    async def process_single_story(self, story_number: str, quality: str = "4k", 
                                 reuse_voice: bool = False) -> bool:
        """Xử lý 1 story thành video với option tái sử dụng voice"""
        try:
            logger.info(f"\n🚀 Bắt đầu xử lý story {story_number}")
            
            # Kiểm tra dung lượng tổng thể
            if not self.check_disk_space(5.0):  # Cần ít nhất 5GB
                logger.error("❌ Dung lượng ổ cứng không đủ!")
                return False
            
            # Kiểm tra file story
            story_file = os.path.join(self.story_dir, f"{story_number}.txt")
            if not os.path.exists(story_file):
                logger.error(f"❌ Không tìm thấy file story: {story_file}")
                return False
            
            # Kiểm tra file thumbnail
            thumbnail_extensions = ['.png', '.jpg', '.jpeg']
            thumbnail_path = None
            for ext in thumbnail_extensions:
                thumb_path = os.path.join(self.thumbnail_dir, f"{story_number}{ext}")
                if os.path.exists(thumb_path):
                    thumbnail_path = thumb_path
                    break
            
            if not thumbnail_path:
                logger.error(f"❌ Không tìm thấy thumbnail cho story {story_number}")
                return False
            
            logger.info(f"📖 Story file: {os.path.basename(story_file)}")
            logger.info(f"🖼️ Thumbnail: {os.path.basename(thumbnail_path)}")
            
            voice_files = []
            
            if reuse_voice:
                # Tái sử dụng voice có sẵn
                logger.info("♻️ CHẾ ĐỘ: Tái sử dụng voice có sẵn")
                
                # Kiểm tra voice completeness
                is_complete, current_count, expected_count = self.check_voice_completeness(story_number)
                
                if is_complete:
                    logger.info(f"✅ Voice đầy đủ: {current_count}/{expected_count} segments")
                    voice_files = self.get_existing_voice_files(story_number)
                else:
                    logger.warning(f"⚠️ Voice không đầy đủ: {current_count}/{expected_count} segments")
                    logger.info("🔄 Chuyển sang chế độ tạo voice mới...")
                    reuse_voice = False
            
            if not reuse_voice:
                # Tạo voice mới
                logger.info("🎵 CHẾ ĐỘ: Tạo voice mới")
                
                # Đọc story
                story_content = self.read_story_file(story_file)
                if not story_content:
                    return False
                
                # Tách story thành segments
                segments = self.split_story_into_segments(story_content)
                if not segments:
                    return False
                
                # Tạo voice cho các segments
                voice_files = await self.create_voice_for_segments(segments, story_number)
                if not voice_files:
                    return False
            
            # Ghép audio (bao gồm opening và ending)
            story_temp_dir = os.path.join(self.temp_dir, f"story_{story_number}")
            combined_audio_path = os.path.join(story_temp_dir, "combined_audio.mp3")
            
            # Kiểm tra nếu đã có combined_audio và reuse_voice = True
            if reuse_voice and os.path.exists(combined_audio_path) and os.path.getsize(combined_audio_path) > 0:
                logger.info("♻️ Tái sử dụng audio đã ghép sẵn")
            else:
                if not self.combine_audio_segments(voice_files, combined_audio_path):
                    return False
            
            # Tạo video
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"{story_number}.mp4"
            output_path = os.path.join(self.output_dir, output_filename)
            
            if not self.create_video_from_image_and_audio(
                thumbnail_path, combined_audio_path, output_path, quality
            ):
                return False
            
            # Dọn dẹp file segment temp để tiết kiệm dung lượng
            self.cleanup_temp_files(story_number)
            
            logger.info(f"🎉 Hoàn thành story {story_number}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Lỗi xử lý story {story_number}: {str(e)}")
            return False
    
    def get_available_stories(self) -> List[str]:
        """Lấy danh sách các story có sẵn"""
        stories = []
        
        # Tìm tất cả file .txt trong thư mục story
        if os.path.exists(self.story_dir):
            for file in os.listdir(self.story_dir):
                if file.endswith('.txt'):
                    story_number = file.replace('.txt', '')
                    stories.append(story_number)
        
        # Sort theo số
        try:
            stories.sort(key=lambda x: int(x) if x.isdigit() else float('inf'))
        except:
            stories.sort()
        
        return stories
    
    def parse_story_numbers(self, input_str: str) -> List[str]:
        """Parse chuỗi input thành danh sách story numbers"""
        try:
            # Loại bỏ khoảng trắng và tách theo dấu phẩy
            numbers = [num.strip() for num in input_str.split(',') if num.strip()]
            
            # Kiểm tra tính hợp lệ
            valid_numbers = []
            available_stories = self.get_available_stories()
            
            for num in numbers:
                if num in available_stories:
                    valid_numbers.append(num)
                else:
                    logger.warning(f"⚠️ Story {num} không tồn tại, bỏ qua...")
            
            return valid_numbers
            
        except Exception as e:
            logger.error(f"❌ Lỗi parse story numbers: {e}")
            return []
    
    async def process_selected_stories(self, story_numbers: List[str], quality: str = "4k", 
                                     reuse_voice: bool = False):
        """Xử lý các story được chọn"""
        if not story_numbers:
            logger.error("❌ Không có story nào được chọn")
            return
        
        mode_text = "TÁI SỬ DỤNG VOICE" if reuse_voice else "TẠO VOICE MỚI"
        logger.info(f"🎯 XỬ LÝ STORIES - CHẾ ĐỘ: {mode_text}")
        logger.info("="*60)
        logger.info(f"📚 Stories được chọn: {', '.join(story_numbers)}")
        logger.info(f"🎥 Chất lượng video: {quality}")
        
        if reuse_voice:
            # Hiển thị trạng thái voice của từng story
            logger.info("\n📊 TRẠNG THÁI VOICE:")
            for story_number in story_numbers:
                is_complete, current, expected = self.check_voice_completeness(story_number)
                status = "✅ Hoàn chỉnh" if is_complete else f"⚠️ Thiếu ({current}/{expected})"
                logger.info(f"   Story {story_number}: {status}")
        
        # Thống kê
        success_count = 0
        failed_stories = []
        
        for i, story_number in enumerate(story_numbers, 1):
            logger.info(f"\n{'='*60}")
            logger.info(f"📋 [{i}/{len(story_numbers)}] XỬ LÝ STORY {story_number}")
            logger.info(f"{'='*60}")
            
            success = await self.process_single_story(story_number, quality, reuse_voice)
            
            if success:
                success_count += 1
                logger.info(f"✅ Story {story_number} THÀNH CÔNG")
            else:
                failed_stories.append(story_number)
                logger.error(f"❌ Story {story_number} THẤT BẠI")
        
        # Báo cáo kết quả
        logger.info(f"\n{'='*60}")
        logger.info(f"🏁 KẾT QUẢ CUỐI CÙNG")
        logger.info(f"{'='*60}")
        logger.info(f"📊 Tổng số stories: {len(story_numbers)}")
        logger.info(f"✅ Thành công: {success_count}")
        logger.info(f"❌ Thất bại: {len(failed_stories)}")
        logger.info(f"📈 Tỷ lệ thành công: {success_count/len(story_numbers)*100:.1f}%")
        
        if failed_stories:
            logger.info(f"\n❌ Stories thất bại: {', '.join(failed_stories)}")
        
        logger.info(f"\n💾 Video được lưu trong: {self.output_dir}")
    
    async def process_all_stories(self, quality: str = "4k"):
        """Xử lý tất cả các story có sẵn"""
        logger.info("🎬 BẮT ĐẦU XỬ LÝ BATCH STORIES")
        logger.info("="*60)
        
        # Lấy danh sách stories
        stories = self.get_available_stories()
        if not stories:
            logger.error("❌ Không tìm thấy story nào trong thư mục story/")
            return
        
        logger.info(f"📚 Tìm thấy {len(stories)} stories: {', '.join(stories)}")
        logger.info(f"🎥 Chất lượng video: {quality}")
        
        # Thống kê
        success_count = 0
        failed_stories = []
        
        for i, story_number in enumerate(stories, 1):
            logger.info(f"\n{'='*60}")
            logger.info(f"📋 [{i}/{len(stories)}] XỬ LÝ STORY {story_number}")
            logger.info(f"{'='*60}")
            
            success = await self.process_single_story(story_number, quality, False)
            
            if success:
                success_count += 1
                logger.info(f"✅ Story {story_number} THÀNH CÔNG")
            else:
                failed_stories.append(story_number)
                logger.error(f"❌ Story {story_number} THẤT BẠI")
        
        # Báo cáo kết quả
        logger.info(f"\n{'='*60}")
        logger.info(f"🏁 KẾT QUẢ CUỐI CÙNG")
        logger.info(f"{'='*60}")
        logger.info(f"📊 Tổng số stories: {len(stories)}")
        logger.info(f"✅ Thành công: {success_count}")
        logger.info(f"❌ Thất bại: {len(failed_stories)}")
        logger.info(f"📈 Tỷ lệ thành công: {success_count/len(stories)*100:.1f}%")
        
        if failed_stories:
            logger.info(f"\n❌ Stories thất bại: {', '.join(failed_stories)}")
        
        logger.info(f"\n💾 Video được lưu trong: {self.output_dir}")

def show_menu():
    """Hiển thị menu lựa chọn"""
    print("\n" + "="*60)
    print("🎬 STORY BATCH PROCESSOR - MENU LỰUA CHỌN")
    print("="*60)
    print("1️⃣  Xử lý TẤT CẢ stories trong thư mục")
    print("2️⃣  Xử lý CHỌN LỌC stories theo chỉ định")
    print("3️⃣  TÁI SỬ DỤNG VOICE - Ghép video từ voice có sẵn")
    print("4️⃣  Dọn dẹp file temp")
    print("0️⃣  Thoát chương trình")
    print("="*60)

def get_quality_choice():
    """Lựa chọn chất lượng video"""
    print("\n🎥 CHỌN CHẤT LƯỢNG VIDEO:")
    print("1. 4K Ultra HD (3840x2160) - Bitrate 15Mbps")
    print("2. 1440p QHD (2560x1440) - Bitrate 8Mbps") 
    print("3. 1080p Full HD (1920x1080) - Bitrate 5Mbps")
    print("4. 720p HD (1280x720) - Bitrate 3Mbps")
    
    while True:
        try:
            choice = input("\n📺 Nhập lựa chọn (1-4) [mặc định: 1]: ").strip()
            if not choice:
                choice = "1"
            
            quality_map = {
                "1": "4k",
                "2": "1440p", 
                "3": "1080p",
                "4": "720p"
            }
            
            if choice in quality_map:
                selected_quality = quality_map[choice]
                print(f"✅ Đã chọn chất lượng: {selected_quality}")
                return selected_quality
            else:
                print("❌ Lựa chọn không hợp lệ, vui lòng nhập 1-4")
                
        except KeyboardInterrupt:
            print("\n⏹️  Hủy bỏ")
            return None

async def main():
    """Hàm chính với menu lựa chọn"""
    print("🎬 STORY BATCH PROCESSOR - 4K ULTRA HD + VOICE REUSE")
    print("="*60)
    print("📁 Cấu trúc thư mục:")
    print("   story/         - Chứa 1.txt, 2.txt, ... (nội dung câu chuyện)")
    print("   thumbnail/     - Chứa 1.png, 2.png, ... (ảnh thumbnail)")
    print("   radio_audio/   - Chứa opening.mp3, ending.mp3")
    print("   temp_batch/    - Chứa voice segments tạm thời (có thể tái sử dụng)")
    print("   output_videos/ - Lưu video kết quả")
    print("="*60)
    
    # Khởi tạo processor
    processor = StoryBatchProcessor()
    
    # Kiểm tra thư mục
    stories = processor.get_available_stories()
    stories_with_voice = processor.get_stories_with_voice()
    
    if not stories:
        print("❌ Không tìm thấy story nào!")
        print("💡 Hãy tạo file story/1.txt, story/2.txt, ...")
        return
    
    print(f"📚 Tìm thấy {len(stories)} stories: {', '.join(stories)}")
    
    if stories_with_voice:
        print(f"♻️  Stories có voice sẵn: {', '.join(stories_with_voice)}")
        
        # Hiển thị chi tiết trạng thái voice
        print("\n📊 TRẠNG THÁI VOICE CHI TIẾT:")
        for story in stories_with_voice:
            is_complete, current, expected = processor.check_voice_completeness(story)
            status = "✅ Hoàn chỉnh" if is_complete else f"⚠️ Thiếu ({current}/{expected})"
            print(f"   Story {story}: {status}")
    else:
        print("🔍 Chưa có story nào có voice sẵn")
    
    try:
        while True:
            show_menu()
            
            try:
                choice = input("\n🎯 Nhập lựa chọn của bạn: ").strip()
                
                if choice == "0":
                    print("👋 Tạm biệt!")
                    break
                    
                elif choice == "1":
                    # Xử lý tất cả stories
                    print(f"\n🎬 CHẾ ĐỘ: Xử lý TẤT CẢ {len(stories)} stories")
                    
                    # Chọn chất lượng
                    quality = get_quality_choice()
                    if quality is None:
                        continue
                    
                    print(f"\n🚀 Bắt đầu xử lý tất cả stories với chất lượng {quality}...")
                    print("⚠️  Quá trình có thể mất nhiều thời gian do:")
                    print("   • Render video chất lượng cao")
                    print("   • Delay chống rate limit (3-5s mỗi segment)")
                    print("   • Ghép opening/ending cho từng video")
                    
                    confirm = input(f"\n❓ Xác nhận xử lý {len(stories)} stories? (y/N): ").strip().lower()
                    if confirm in ['y', 'yes']:
                        await processor.process_all_stories(quality)
                    else:
                        print("⏹️  Đã hủy bỏ")
                        
                elif choice == "2":
                    # Xử lý stories được chọn
                    print(f"\n🎯 CHẾ ĐỘ: Xử lý stories ĐƯỢC CHỌN")
                    print(f"📚 Stories có sẵn: {', '.join(stories)}")
                    
                    story_input = input(f"\n📝 Nhập số stories cần xử lý (ví dụ: 2,13,5): ").strip()
                    
                    if not story_input:
                        print("❌ Không có input, quay lại menu...")
                        continue
                    
                    # Parse story numbers
                    selected_stories = processor.parse_story_numbers(story_input)
                    
                    if not selected_stories:
                        print("❌ Không có story hợp lệ nào được chọn")
                        continue
                    
                    print(f"\n✅ Stories sẽ được xử lý: {', '.join(selected_stories)}")
                    
                    # Chọn chất lượng
                    quality = get_quality_choice()
                    if quality is None:
                        continue
                    
                    print(f"\n🚀 Bắt đầu xử lý {len(selected_stories)} stories được chọn...")
                    
                    confirm = input(f"\n❓ Xác nhận xử lý stories {', '.join(selected_stories)}? (y/N): ").strip().lower()
                    if confirm in ['y', 'yes']:
                        await processor.process_selected_stories(selected_stories, quality, False)
                    else:
                        print("⏹️  Đã hủy bỏ")
                
                elif choice == "3":
                    # Tái sử dụng voice có sẵn
                    if not stories_with_voice:
                        print("❌ Không có story nào có voice sẵn!")
                        print("💡 Hãy chạy option 1 hoặc 2 trước để tạo voice")
                        continue
                    
                    print(f"\n♻️  CHẾ ĐỘ: TÁI SỬ DỤNG VOICE")
                    print(f"📚 Stories có voice sẵn: {', '.join(stories_with_voice)}")
                    
                    # Hiển thị trạng thái voice
                    print("\n📊 TRẠNG THÁI VOICE:")
                    for story in stories_with_voice:
                        is_complete, current, expected = processor.check_voice_completeness(story)
                        status = "✅ Hoàn chỉnh" if is_complete else f"⚠️ Thiếu ({current}/{expected})"
                        print(f"   Story {story}: {status}")
                    
                    story_input = input(f"\n📝 Nhập stories cần ghép video (ví dụ: 6,7): ").strip()
                    
                    if not story_input:
                        print("❌ Không có input, quay lại menu...")
                        continue
                    
                    # Parse và validate stories có voice
                    selected_stories = []
                    input_stories = [s.strip() for s in story_input.split(',') if s.strip()]
                    
                    for story in input_stories:
                        if story in stories_with_voice:
                            selected_stories.append(story)
                        else:
                            print(f"⚠️ Story {story} không có voice sẵn, bỏ qua...")
                    
                    if not selected_stories:
                        print("❌ Không có story hợp lệ nào có voice sẵn")
                        continue
                    
                    print(f"\n✅ Stories sẽ tái sử dụng voice: {', '.join(selected_stories)}")
                    
                    # Chọn chất lượng
                    quality = get_quality_choice()
                    if quality is None:
                        continue
                    
                    print(f"\n♻️  Bắt đầu ghép video từ voice có sẵn...")
                    print("💡 Chế độ này sẽ:")
                    print("   • Tái sử dụng voice segments đã có")
                    print("   • Bỏ qua bước tạo voice (tiết kiệm thời gian)")
                    print("   • Chỉ thực hiện ghép audio + tạo video")
                    
                    confirm = input(f"\n❓ Xác nhận tái sử dụng voice cho stories {', '.join(selected_stories)}? (y/N): ").strip().lower()
                    if confirm in ['y', 'yes']:
                        await processor.process_selected_stories(selected_stories, quality, True)
                    else:
                        print("⏹️  Đã hủy bỏ")
                
                elif choice == "4":
                    # Dọn dẹp file temp
                    print(f"\n🧹 CHẾ ĐỘ: Dọn dẹp file temp")
                    
                    if os.path.exists(processor.temp_dir):
                        # Tính dung lượng temp hiện tại
                        temp_size = 0
                        for root, dirs, files in os.walk(processor.temp_dir):
                            for file in files:
                                file_path = os.path.join(root, file)
                                try:
                                    temp_size += os.path.getsize(file_path)
                                except:
                                    pass
                        
                        temp_size_mb = temp_size / (1024 * 1024)
                        print(f"📊 Dung lượng temp hiện tại: {temp_size_mb:.1f} MB")
                        
                        if temp_size_mb > 0:
                            print("⚠️  Việc dọn dẹp sẽ xóa:")
                            print("   • Tất cả file voice segments")
                            print("   • Tất cả file audio đã ghép")
                            print("   • Bạn sẽ phải tạo lại voice nếu cần")
                            
                            confirm = input(f"\n❓ Xác nhận dọn dẹp {temp_size_mb:.1f} MB file temp? (y/N): ").strip().lower()
                            if confirm in ['y', 'yes']:
                                processor.cleanup_temp_files()
                                print("✅ Đã dọn dẹp file temp thành công!")
                            else:
                                print("⏹️  Đã hủy bỏ")
                        else:
                            print("✅ Thư mục temp đã sạch!")
                    else:
                        print("✅ Không có file temp nào cần dọn dẹp")
                        
                else:
                    print("❌ Lựa chọn không hợp lệ, vui lòng nhập 0-4")
                    
            except EOFError:
                print("\n👋 Tạm biệt!")
                break
                
    except KeyboardInterrupt:
        print(f"\n⏹️  Dừng bởi người dùng")
    except Exception as e:
        print(f"\n❌ Lỗi không mong muốn: {e}")

if __name__ == "__main__":
    asyncio.run(main())