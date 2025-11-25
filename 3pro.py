#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auto Episode Batch Processor
Xử lý NHIỀU TRUYỆN liên tục, TỰ ĐỘNG chia episodes theo thời lượng
"""

import os
import asyncio
import logging
import re
import random
import shutil
import psutil
from typing import List, Dict
import edge_tts
from pydub import AudioSegment
import cv2
import numpy as np

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('auto_batch.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class AutoBatchProcessor:
    def __init__(self, target_minutes: int = 60):
        self.voice = "vi-VN-HoaiMyNeural"
        self.proxy_list = [
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@166.0.152.21:19271",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@149.19.197.217:32378",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@199.7.142.191:23831",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@200.229.24.212:26921",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@199.7.142.165:48007",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@200.229.24.6:19838",
            "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@199.7.142.21:42118",
        ]
        self.current_proxy_index = 0
        
        self.chapters_dir = "chapters"
        self.thumbnail_dir = "thumbnail"
        self.output_dir = "output_episodes"
        self.temp_dir = "temp_episodes"
        self.radio_audio_dir = "radio_audio"
        
        for folder in [self.chapters_dir, self.thumbnail_dir, self.output_dir, self.temp_dir]:
            os.makedirs(folder, exist_ok=True)
        
        self.target_minutes = target_minutes
        self.chars_per_second = 25  # 45,000 ký tự = 30 phút
    
    def estimate_duration(self, text: str) -> float:
        """Ước tính thời lượng (giây)"""
        char_count = len(re.sub(r'\s+', ' ', text.strip()))
        return char_count / self.chars_per_second
    
    def get_stories(self) -> List[str]:
        """Lấy danh sách stories"""
        stories = []
        if os.path.exists(self.chapters_dir):
            for item in os.listdir(self.chapters_dir):
                if os.path.isdir(os.path.join(self.chapters_dir, item)):
                    stories.append(item)
        stories.sort()
        return stories
    
    def get_chapters(self, story: str) -> List[str]:
        """Lấy chapters của story (sorted)"""
        story_path = os.path.join(self.chapters_dir, story)
        chapters = []
        for file in os.listdir(story_path):
            if file.endswith('.txt'):
                chapters.append(os.path.join(story_path, file))
        chapters.sort(key=lambda x: int(os.path.basename(x).replace('.txt', '')) 
                     if os.path.basename(x).replace('.txt', '').isdigit() else float('inf'))
        return chapters
    
    def calculate_episodes(self, story: str) -> List[Dict]:
        """Tính toán chia episodes"""
        chapters = self.get_chapters(story)
        if not chapters:
            return []
        
        target_seconds = self.target_minutes * 60
        episodes = []
        current_ep = {'episode': 1, 'chapters': [], 'chapter_files': [], 'duration': 0}
        
        for chapter_file in chapters:
            with open(chapter_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            if not content:
                continue
            
            duration = self.estimate_duration(content)
            potential = current_ep['duration'] + duration
            
            if len(current_ep['chapters']) == 0 or potential <= (target_seconds + 600):
                current_ep['chapters'].append(os.path.basename(chapter_file))
                current_ep['chapter_files'].append(chapter_file)
                current_ep['duration'] += duration
            else:
                episodes.append(current_ep.copy())
                current_ep = {
                    'episode': len(episodes) + 1,
                    'chapters': [os.path.basename(chapter_file)],
                    'chapter_files': [chapter_file],
                    'duration': duration
                }
        
        if len(current_ep['chapters']) > 0:
            episodes.append(current_ep)
        
        return episodes
    
    def get_proxy(self):
        """Lấy proxy"""
        proxy = self.proxy_list[self.current_proxy_index]
        self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxy_list)
        return proxy
    
    def split_segments(self, text: str) -> List[str]:
        """Tách text thành segments 2000-4000 ký tự"""
        text = re.sub(r'\s+', ' ', text.strip())
        sentences = []
        current = ""
        
        for char in text:
            current += char
            if char == '.':
                if len(current.strip()) > 10:
                    sentences.append(current.strip())
                    current = ""
        
        if current.strip():
            sentences.append(current.strip())
        
        segments = []
        current_seg = ""
        
        for sentence in sentences:
            potential = current_seg + " " + sentence if current_seg else sentence
            if len(potential) <= 4000:
                current_seg = potential
            else:
                if current_seg and len(current_seg) >= 2000:
                    segments.append(current_seg.strip())
                    current_seg = sentence
                else:
                    current_seg = potential
        
        if current_seg:
            segments.append(current_seg.strip())
        
        return segments
    
    async def tts_segment(self, text: str, output: str) -> bool:
        """TTS cho segment"""
        try:
            proxy = self.get_proxy()
            communicate = edge_tts.Communicate(text, self.voice, proxy=proxy)
            await communicate.save(output)
            
            if os.path.exists(output) and os.path.getsize(output) > 0:
                await asyncio.sleep(random.uniform(3, 5))
                return True
            return False
        except Exception as e:
            logger.error(f"❌ TTS lỗi: {e}")
            return False
    
    async def create_episode_audio(self, chapter_files: List[str], episode_num: int, story: str) -> str:
        """Tạo audio cho 1 episode"""
        story_temp = os.path.join(self.temp_dir, story)
        ep_temp = os.path.join(story_temp, f"ep{episode_num}")
        os.makedirs(ep_temp, exist_ok=True)
        
        all_segs = []
        seg_counter = 1
        
        for chapter_file in chapter_files:
            with open(chapter_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            if not content:
                continue
            
            segments = self.split_segments(content)
            
            for segment in segments:
                seg_file = os.path.join(ep_temp, f"seg{seg_counter}.mp3")
                
                if os.path.exists(seg_file) and os.path.getsize(seg_file) > 0:
                    all_segs.append(seg_file)
                    seg_counter += 1
                    continue
                
                success = await self.tts_segment(segment, seg_file)
                if success:
                    all_segs.append(seg_file)
                else:
                    return None
                seg_counter += 1
        
        # Ghép audio
        combined = AudioSegment.empty()
        silence = AudioSegment.silent(duration=1000)
        
        # Opening
        opening = os.path.join(self.radio_audio_dir, "opening.mp3")
        if os.path.exists(opening):
            combined += AudioSegment.from_mp3(opening)
        
        # Main
        for i, seg in enumerate(all_segs):
            combined += AudioSegment.from_mp3(seg)
            if i < len(all_segs) - 1:
                combined += silence
        
        # Ending
        ending = os.path.join(self.radio_audio_dir, "ending.mp3")
        if os.path.exists(ending):
            combined += AudioSegment.from_mp3(ending)
        
        output = os.path.join(story_temp, f"ep{episode_num}_audio.mp3")
        combined.export(output, format="mp3")
        return output
    
    def create_video(self, audio: str, thumbnail: str, output: str, quality: str = "1080p") -> bool:
        """Tạo video từ audio + thumbnail"""
        try:
            settings = {
                "4k": {"w": 3840, "h": 2160, "br": "15000k", "fps": 30},
                "1440p": {"w": 2560, "h": 1440, "br": "8000k", "fps": 30},
                "1080p": {"w": 1920, "h": 1080, "br": "5000k", "fps": 30},
                "720p": {"w": 1280, "h": 720, "br": "3000k", "fps": 30}
            }
            s = settings.get(quality, settings["1080p"])
            
            audio_seg = AudioSegment.from_mp3(audio)
            duration = len(audio_seg) / 1000.0
            
            img = cv2.imread(thumbnail)
            if img is None:
                return False
            
            h, w = img.shape[:2]
            scale = min(s['w']/w, s['h']/h)
            new_w, new_h = int(w*scale), int(h*scale)
            
            img_resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_CUBIC)
            canvas = np.zeros((s['h'], s['w'], 3), dtype=np.uint8)
            y_off = (s['h'] - new_h) // 2
            x_off = (s['w'] - new_w) // 2
            canvas[y_off:y_off+new_h, x_off:x_off+new_w] = img_resized
            
            total_frames = int(duration * s['fps'])
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            temp_vid = output.replace('.mp4', '_temp.mp4')
            out = cv2.VideoWriter(temp_vid, fourcc, s['fps'], (s['w'], s['h']))
            
            for _ in range(total_frames):
                out.write(canvas)
            
            out.release()
            
            cmd = f'ffmpeg -i "{temp_vid}" -i "{audio}" -c:v libx264 -preset medium -crf 20 -b:v {s["br"]} -c:a aac -b:a 192k -y "{output}"'
            result = os.system(cmd)
            
            if result == 0 and os.path.exists(output):
                os.remove(temp_vid)
                return True
            return False
        except Exception as e:
            logger.error(f"❌ Video lỗi: {e}")
            return False
    
    async def process_story(self, story: str, quality: str = "1080p"):
        """Xử lý 1 story → nhiều episodes"""
        logger.info(f"\n{'='*60}")
        logger.info(f"🚀 STORY: {story}")
        logger.info(f"{'='*60}")
        
        episodes = self.calculate_episodes(story)
        if not episodes:
            logger.error(f"❌ Không có chapters trong {story}")
            return
        
        logger.info(f"📺 Chia thành {len(episodes)} episodes")
        for ep in episodes:
            logger.info(f"   Ep{ep['episode']:02d}: {', '.join(ep['chapters'])} ({ep['duration']/60:.1f}p)")
        
        # Lấy thumbnail
        story_num = re.search(r'\d+', story)
        story_num = story_num.group() if story_num else story
        
        thumbnail = None
        for ext in ['.png', '.jpg', '.jpeg']:
            thumb = os.path.join(self.thumbnail_dir, f"{story_num}{ext}")
            if os.path.exists(thumb):
                thumbnail = thumb
                break
        
        if not thumbnail:
            logger.error(f"❌ Không có thumbnail: {story_num}.png/jpg")
            return
        
        # Xử lý từng episode
        for ep_info in episodes:
            ep_num = ep_info['episode']
            logger.info(f"\n📺 Episode {ep_num}/{len(episodes)}")
            
            audio = await self.create_episode_audio(ep_info['chapter_files'], ep_num, story)
            if not audio:
                logger.error(f"❌ Lỗi audio ep{ep_num}")
                continue
            
            output = os.path.join(self.output_dir, f"{story}_ep{ep_num:02d}.mp4")
            success = self.create_video(audio, thumbnail, output, quality)
            
            if success:
                logger.info(f"✅ Ep{ep_num} hoàn thành")
            else:
                logger.error(f"❌ Lỗi video ep{ep_num}")
        
        logger.info(f"🎉 {story} HOÀN THÀNH - {len(episodes)} episodes")
    
    async def batch_process(self, stories: List[str], quality: str = "1080p"):
        """Xử lý batch nhiều stories"""
        logger.info(f"\n{'='*60}")
        logger.info(f"🎬 BATCH: {len(stories)} stories")
        logger.info(f"⏱️  Target: {self.target_minutes} phút/tập")
        logger.info(f"🎥 Quality: {quality}")
        logger.info(f"{'='*60}")
        
        for i, story in enumerate(stories, 1):
            logger.info(f"\n[{i}/{len(stories)}] {story}")
            await self.process_story(story, quality)
        
        logger.info(f"\n{'='*60}")
        logger.info(f"🏁 HOÀN THÀNH TOÀN BỘ!")
        logger.info(f"{'='*60}")

async def main():
    print("🎬 AUTO EPISODE BATCH PROCESSOR")
    print("="*60)
    
    # Cấu hình
    target = int(input("⏱️  Thời lượng/tập (phút) [60]: ").strip() or "60")
    
    quality_map = {"1": "4k", "2": "1440p", "3": "1080p", "4": "720p"}
    q_choice = input("🎥 Chất lượng (1:4K, 2:1440p, 3:1080p, 4:720p) [3]: ").strip() or "3"
    quality = quality_map.get(q_choice, "1080p")
    
    processor = AutoBatchProcessor(target)
    stories = processor.get_stories()
    
    if not stories:
        print("❌ Không có story nào!")
        return
    
    print(f"\n📚 Stories: {', '.join(stories)}")
    
    choice = input("\n1. Chạy TẤT CẢ\n2. Chọn stories\nChọn [1]: ").strip() or "1"
    
    if choice == "2":
        selected = input("Nhập stories (vd: chapters1,chapters2): ").strip()
        stories = [s.strip() for s in selected.split(',') if s.strip() in stories]
    
    if not stories:
        print("❌ Không có story hợp lệ")
        return
    
    print(f"\n✅ Sẽ xử lý: {', '.join(stories)}")
    print(f"⏱️  {target}p/tập | 🎥 {quality}")
    
    confirm = input("\nBắt đầu? (y/N): ").strip().lower()
    if confirm in ['y', 'yes']:
        await processor.batch_process(stories, quality)
    else:
        print("❌ Hủy bỏ")

if __name__ == "__main__":
    asyncio.run(main())