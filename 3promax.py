#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auto Episode Batch Processor - FIXED VERSION
Tự động chia MỖI BỘ TRUYỆN thành episodes 240 phút

TÍNH NĂNG:
- ✅ Resume: Tự động bỏ qua video đã tạo xong (>1MB)
- ✅ Reuse Voice: Tái sử dụng segments TTS đã tạo trước đó
- ✅ TTS Song song: 2 segments cùng lúc (ổn định hơn)
- ✅ Retry TTS: Thử hết 15 proxy khi timeout/lỗi
- ✅ Progress Bar: Theo dõi realtime TTS, ghép audio, render video
- ✅ Tạo video ngay: Đủ voice 1 episode → tạo video luôn, không đợi hết
"""

import os
import asyncio
import logging
import re
import random
import shutil
import psutil
import json
import signal
from typing import List, Dict, Tuple, Set
import edge_tts
from pathlib import Path
from tqdm import tqdm
import time

# Ignore SIGHUP để script không bị kill khi terminal đóng hoặc màn hình khóa
signal.signal(signal.SIGHUP, signal.SIG_IGN)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('auto_batch.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)
# "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@166.0.152.21:19271",
#             "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@149.19.197.217:32378",
#             "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@199.7.142.191:23831",
#             "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@200.229.24.212:26921",
#             "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@199.7.142.165:48007",
#             "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@200.229.24.6:19838",
#             "http://muaproxy68f8fca027e5b:rhlrfcwd7g206pfl@199.7.142.21:42118",
class AutoBatchProcessor:
    def __init__(self, target_minutes: int = 240):
        self.voice = "vi-VN-HoaiMyNeural"
        self.proxy_list = [
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@206.125.175.127:44982",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@206.125.175.161:39951",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@172.111.171.77:25599",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@180.149.35.164:41980",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@172.111.171.240:10160",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@206.125.175.105:43895",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@180.149.35.240:36669",
            "http://muaproxy6903946b84f82:dzcfmqoqza9kl7w5@206.125.175.7:31770",
        ]
        self.current_proxy_index = 0

        self.chapters_dir = "chapters"
        self.thumbnail_dir = "thumbnail"
        self.output_dir = "output_episodes"
        self.temp_dir = "temp_episodes"
        self.radio_audio_dir = "radio_audio"
        self.state_file = "episode_state.json"

        for folder in [self.chapters_dir, self.thumbnail_dir, self.output_dir, self.temp_dir]:
            os.makedirs(folder, exist_ok=True)

        self.target_minutes = target_minutes
        self.target_chars = target_minutes * 60 * 25  # 240 phút * 60s * 25 chars/s = 360,000 chars
        self.buffer_chars = 20 * 60 * 25  # Buffer 20 phút = 30,000 chars

        logger.info(f"🎯 Target: {target_minutes} phút/tập ({self.target_chars:,} ký tự)")
        logger.info(f"📊 Buffer: ±20 phút ({self.buffer_chars:,} ký tự)")
    
    def check_disk_space(self, min_gb: float = 5.0) -> bool:
        """Kiểm tra dung lượng ổ cứng"""
        try:
            disk_usage = psutil.disk_usage('.')
            free_gb = disk_usage.free / (1024**3)
            
            if free_gb < min_gb:
                logger.error(f"❌ Dung lượng không đủ! Cần {min_gb}GB, còn {free_gb:.2f}GB")
                return False
            
            logger.info(f"💾 Dung lượng khả dụng: {free_gb:.2f} GB")
            return True
        except Exception as e:
            logger.warning(f"⚠️ Không kiểm tra được dung lượng: {e}")
            return True
    
    def get_stories(self) -> List[str]:
        """Lấy danh sách folders chapters1, chapters2, ..."""
        stories = []
        if os.path.exists(self.chapters_dir):
            for item in os.listdir(self.chapters_dir):
                item_path = os.path.join(self.chapters_dir, item)
                if os.path.isdir(item_path) and item.startswith("chapters"):
                    stories.append(item)
        
        # Sort: chapters1, chapters2, ...
        stories.sort(key=lambda x: int(re.search(r'\d+', x).group()) if re.search(r'\d+', x) else 0)
        return stories
    
    def get_chapters(self, story: str) -> List[str]:
        """Lấy chapters của story (sorted đúng thứ tự 1.txt, 2.txt, ...)"""
        story_path = os.path.join(self.chapters_dir, story)
        chapters = []
        
        for file in os.listdir(story_path):
            if file.endswith('.txt'):
                chapters.append(os.path.join(story_path, file))
        
        # Sort theo số: 1.txt, 2.txt, ..., 10.txt, 11.txt, ...
        def get_chapter_number(path):
            filename = os.path.basename(path)
            match = re.search(r'(\d+)', filename)
            return int(match.group(1)) if match else float('inf')
        
        chapters.sort(key=get_chapter_number)
        return chapters
    
    def read_chapter_content(self, chapter_file: str) -> str:
        """Đọc nội dung chapter"""
        try:
            with open(chapter_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            return re.sub(r'\s+', ' ', content)  # Chuẩn hóa spaces
        except Exception as e:
            logger.error(f"❌ Lỗi đọc {chapter_file}: {e}")
            return ""
    
    def calculate_episodes(self, story: str) -> List[Dict]:
        """
        Tính toán chia episodes cho 1 bộ truyện
        
        Returns:
            List[Dict]: [
                {
                    'episode': 1,
                    'chapters': ['1.txt', '2.txt', '3.txt'],
                    'chapter_files': ['/path/1.txt', ...],
                    'total_chars': 85000,
                    'estimated_minutes': 56.7
                },
                ...
            ]
        """
        chapters = self.get_chapters(story)
        if not chapters:
            logger.warning(f"⚠️ {story} không có chapters!")
            return []
        
        logger.info(f"\n{'='*70}")
        logger.info(f"📚 PHÂN TÍCH BỘ TRUYỆN: {story}")
        logger.info(f"{'='*70}")
        logger.info(f"📖 Tổng số chapters: {len(chapters)}")
        
        # Đọc tất cả chapters và tính ký tự
        chapter_data = []
        total_chars = 0
        
        for chapter_file in chapters:
            content = self.read_chapter_content(chapter_file)
            char_count = len(content)
            total_chars += char_count
            
            chapter_data.append({
                'file': chapter_file,
                'name': os.path.basename(chapter_file),
                'chars': char_count
            })
        
        logger.info(f"📊 Tổng ký tự: {total_chars:,}")
        logger.info(f"⏱️  Tổng thời lượng ước tính: {total_chars / (25 * 60):.1f} phút")
        
        # Chia episodes
        episodes = []
        current_episode = {
            'episode': 1,
            'chapters': [],
            'chapter_files': [],
            'total_chars': 0
        }
        
        for chap in chapter_data:
            # Kiểm tra nếu thêm chapter này vào có vượt ngưỡng không
            potential_chars = current_episode['total_chars'] + chap['chars']
            
            # Điều kiện thêm chapter:
            # 1. Episode rỗng → LUÔN thêm (tránh episode trống)
            # 2. Chưa vượt target + buffer
            if len(current_episode['chapters']) == 0 or potential_chars <= (self.target_chars + self.buffer_chars):
                current_episode['chapters'].append(chap['name'])
                current_episode['chapter_files'].append(chap['file'])
                current_episode['total_chars'] += chap['chars']
            else:
                # Đủ rồi, lưu episode hiện tại
                current_episode['estimated_minutes'] = current_episode['total_chars'] / (25 * 60)
                episodes.append(current_episode.copy())
                
                # Tạo episode mới
                current_episode = {
                    'episode': len(episodes) + 1,
                    'chapters': [chap['name']],
                    'chapter_files': [chap['file']],
                    'total_chars': chap['chars']
                }
        
        # Thêm episode cuối cùng
        if len(current_episode['chapters']) > 0:
            current_episode['estimated_minutes'] = current_episode['total_chars'] / (25 * 60)
            episodes.append(current_episode)
        
        # In bảng phân tích
        logger.info(f"\n{'='*70}")
        logger.info(f"🎬 KẾT QUẢ CHIA EPISODES: {len(episodes)} tập")
        logger.info(f"{'='*70}")
        
        for ep in episodes:
            first_chap = ep['chapters'][0].replace('.txt', '')
            last_chap = ep['chapters'][-1].replace('.txt', '')
            
            logger.info(f"Episode {ep['episode']:02d}:")
            logger.info(f"  📖 Chapters: {first_chap} → {last_chap} ({len(ep['chapters'])} chaps)")
            logger.info(f"  📊 Ký tự: {ep['total_chars']:,}")
            logger.info(f"  ⏱️  Thời lượng: {ep['estimated_minutes']:.1f} phút")
        
        logger.info(f"{'='*70}\n")
        return episodes
    
    def load_state(self) -> Dict[str, Set[int]]:
        """Load state từ JSON file

        Returns:
            {
                "chapters1": {1, 2, 3, 7},
                "chapters2": {1, 2},
                ...
            }
        """
        if not os.path.exists(self.state_file):
            return {}

        try:
            with open(self.state_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Convert list → set
            return {story: set(eps) for story, eps in data.items()}
        except Exception as e:
            logger.warning(f"⚠️  Không đọc được state: {e}")
            return {}

    def save_state(self, state: Dict[str, Set[int]]):
        """Lưu state vào JSON file"""
        try:
            # Convert set → list để JSON serialize
            data = {story: list(eps) for story, eps in state.items()}

            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

        except Exception as e:
            logger.warning(f"⚠️  Không lưu được state: {e}")

    def mark_episode_completed(self, story: str, episode_num: int):
        """Đánh dấu episode đã hoàn thành"""
        state = self.load_state()

        if story not in state:
            state[story] = set()

        state[story].add(episode_num)
        self.save_state(state)

        logger.info(f"💾 Đã lưu state: {story} ep{episode_num:02d}")

    def parse_episode_range(self, range_str: str) -> Set[int]:
        """Parse episode range string

        Examples:
            "8" → {8}
            "3-5" → {3, 4, 5}
            "1,3,5" → {1, 3, 5}
            "1-3,5,7-9" → {1, 2, 3, 5, 7, 8, 9}
        """
        episodes = set()

        for part in range_str.split(','):
            part = part.strip()

            if '-' in part:
                # Range: "3-5"
                try:
                    start, end = part.split('-')
                    start, end = int(start.strip()), int(end.strip())
                    episodes.update(range(start, end + 1))
                except:
                    logger.warning(f"⚠️  Invalid range: {part}")
            else:
                # Single: "8"
                try:
                    episodes.add(int(part))
                except:
                    logger.warning(f"⚠️  Invalid episode: {part}")

        return episodes

    def get_completed_episodes(self, story: str) -> set:
        """Lấy danh sách episodes đã hoàn thành

        Ưu tiên: JSON state > File check (để xử lý TH đã xóa file)
        """
        # 1. Đọc từ state JSON
        state = self.load_state()
        completed_from_state = state.get(story, set())

        # 2. Đọc từ file thực tế (backup check)
        completed_from_files = set()

        if os.path.exists(self.output_dir):
            for file in os.listdir(self.output_dir):
                if file.startswith(f"{story}_ep") and file.endswith('.mp4'):
                    file_path = os.path.join(self.output_dir, file)

                    # Check file size > 1MB (video thật)
                    if os.path.getsize(file_path) > 1_000_000:
                        # Extract episode number: chapters1_ep05.mp4 → 5
                        match = re.search(r'_ep(\d+)\.mp4', file)
                        if match:
                            ep_num = int(match.group(1))
                            completed_from_files.add(ep_num)

        # Merge 2 nguồn (ưu tiên state)
        completed = completed_from_state | completed_from_files

        # Đồng bộ lại state nếu có file mới
        if completed_from_files - completed_from_state:
            state[story] = completed
            self.save_state(state)

        return completed
    
    def get_proxy(self):
        """Lấy proxy tiếp theo (round-robin)"""
        proxy = self.proxy_list[self.current_proxy_index]
        self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxy_list)
        return proxy
    
    def split_segments(self, text: str) -> List[str]:
        """Tách text thành segments 2000-4000 ký tự"""
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Tách thành câu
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
        
        # Ghép thành segments 2000-4000 chars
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
    
    async def tts_segment(self, text: str, output: str, max_retries: int = None) -> bool:
        """Text-to-Speech cho 1 segment với retry - Thử HẾT TẤT CẢ proxy"""
        if max_retries is None:
            max_retries = len(self.proxy_list)  # Thử tất cả proxy (15 lần)

        for attempt in range(max_retries):
            proxy = None
            try:
                proxy = self.get_proxy()
                # Lấy host từ proxy để hiển thị
                proxy_host = proxy.split('@')[-1].split(':')[0] if '@' in proxy else proxy.split('://')[1].split(':')[0]

                communicate = edge_tts.Communicate(text, self.voice, proxy=proxy)
                await communicate.save(output)

                if os.path.exists(output) and os.path.getsize(output) > 0:
                    # Delay chống rate limit
                    await asyncio.sleep(random.uniform(2, 4))
                    return True
                else:
                    logger.warning(f"   ⚠️ File rỗng với proxy {proxy_host}, thử proxy khác...")

            except Exception as e:
                error_msg = str(e)[:100]

                if attempt < max_retries - 1:
                    logger.warning(f"⚠️  TTS thất bại (lần {attempt + 1}/{max_retries}) - Proxy: {proxy_host}")
                    logger.warning(f"   Lỗi: {error_msg}")
                    logger.warning(f"   Đợi 2s rồi thử proxy khác...")
                    await asyncio.sleep(2)
                else:
                    logger.error(f"❌ TTS lỗi sau {max_retries} lần thử TẤT CẢ PROXY")
                    logger.error(f"   Proxy cuối: {proxy_host}")
                    logger.error(f"   Lỗi: {error_msg}")
                    return False

        return False
    
    def check_episode_voice_completeness(self, story: str, episode_num: int, chapter_files: List[str]) -> Tuple[bool, int, int]:
        """
        Kiểm tra voice của episode đã đủ chưa
        
        Returns:
            (is_complete, existing_count, expected_count)
        """
        ep_temp = os.path.join(self.temp_dir, story, f"ep{episode_num:02d}")
        
        if not os.path.exists(ep_temp):
            return False, 0, 0
        
        # Đếm segments hiện có
        existing_segments = [f for f in os.listdir(ep_temp) if f.startswith("chap") and f.endswith(".mp3")]
        existing_count = len(existing_segments)
        
        # Tính expected segments
        expected_count = 0
        for chapter_file in chapter_files:
            content = self.read_chapter_content(chapter_file)
            if content:
                segments = self.split_segments(content)
                expected_count += len(segments)
        
        is_complete = (existing_count == expected_count and existing_count > 0)
        
        return is_complete, existing_count, expected_count
    
    async def tts_batch(self, tasks: List[Tuple[str, str]], max_concurrent: int = 5):
        """Tạo nhiều TTS segments song song"""
        semaphore = asyncio.Semaphore(max_concurrent)

        async def bounded_tts(idx: int, text: str, output: str):
            async with semaphore:
                seg_name = os.path.basename(output)
                logger.info(f"   [{idx+1}/{len(tasks)}] Bắt đầu tạo {seg_name}...")
                result = await self.tts_segment(text, output)
                if result:
                    logger.info(f"   [{idx+1}/{len(tasks)}] ✅ {seg_name}")
                else:
                    logger.error(f"   [{idx+1}/{len(tasks)}] ❌ {seg_name} FAILED")
                return result

        return await asyncio.gather(*[bounded_tts(i, text, output) for i, (text, output) in enumerate(tasks)])

    async def create_episode_audio(self, episode_info: Dict, story: str, reuse_voice: bool = False) -> str:
        """
        Tạo audio cho 1 episode

        Returns:
            str: Path đến file audio hoàn chỉnh, hoặc None nếu lỗi
        """
        ep_num = episode_info['episode']
        chapter_files = episode_info['chapter_files']

        story_temp = os.path.join(self.temp_dir, story)
        ep_temp = os.path.join(story_temp, f"ep{ep_num:02d}")
        os.makedirs(ep_temp, exist_ok=True)

        # Kiểm tra voice completeness nếu reuse
        if reuse_voice:
            is_complete, existing, expected = self.check_episode_voice_completeness(story, ep_num, chapter_files)

            if is_complete:
                logger.info(f"♻️  Tái sử dụng voice: {existing}/{expected} segments")
                # Đủ voice rồi → tạo audio luôn
                return await self._combine_audio(ep_temp, story_temp, ep_num)
            else:
                logger.warning(f"⚠️  Voice không đủ ({existing}/{expected}), tạo thêm...")
                reuse_voice = True  # Giữ lại voice cũ

        # Chuẩn bị danh sách segments cần tạo
        tts_tasks = []
        all_segment_files = []

        for chap_idx, chapter_file in enumerate(chapter_files, 1):
            chapter_name = os.path.basename(chapter_file).replace('.txt', '')

            content = self.read_chapter_content(chapter_file)
            if not content:
                logger.warning(f"  ⚠️  Chapter {chapter_name} trống, bỏ qua")
                continue

            segments = self.split_segments(content)

            for seg_idx, segment in enumerate(segments, 1):
                seg_file = os.path.join(ep_temp, f"chap{chap_idx}_seg{seg_idx}.mp3")
                all_segment_files.append(seg_file)

                # Nếu reuse và file đã có → skip
                if reuse_voice and os.path.exists(seg_file) and os.path.getsize(seg_file) > 0:
                    continue

                # Thêm vào danh sách cần tạo
                tts_tasks.append((segment, seg_file))

        # Tạo TTS song song với progress bar
        if tts_tasks:
            logger.info(f"🎙️  Tạo {len(tts_tasks)} segments (song song 2 luồng)...")

            # Tạo progress bar
            with tqdm(total=len(tts_tasks), desc="TTS Progress", unit="seg", ncols=80,
                     bar_format='{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]') as pbar:

                # Chia nhỏ tasks thành batches
                batch_size = 2
                for i in range(0, len(tts_tasks), batch_size):
                    batch = tts_tasks[i:i+batch_size]
                    results = await self.tts_batch(batch, max_concurrent=2)

                    # Kiểm tra kết quả
                    failed = sum(1 for r in results if not r)
                    if failed > 0:
                        logger.error(f"❌ {failed}/{len(batch)} segments thất bại trong batch")
                        return None

                    pbar.update(len(batch))

            logger.info(f"✅ Tạo xong {len(tts_tasks)} segments mới")

        if not all_segment_files:
            logger.error(f"❌ Không có segment nào!")
            return None

        # Ghép audio từ tất cả segments
        return await self._combine_audio(ep_temp, story_temp, ep_num, all_segment_files)

    async def _combine_audio(self, ep_temp: str, story_temp: str, ep_num: int, segment_files: List[str] = None) -> str:
        """Ghép audio bằng ffmpeg (không load vào RAM)"""

        if segment_files is None:
            segment_files = sorted([
                os.path.join(ep_temp, f) for f in os.listdir(ep_temp)
                if f.startswith("chap") and f.endswith(".mp3")
            ])

        if not segment_files:
            logger.error(f"❌ Không có segment nào để ghép!")
            return None

        logger.info(f"🔧 Ghép {len(segment_files)} segments bằng ffmpeg...")

        output_audio = os.path.join(story_temp, f"ep{ep_num:02d}_audio.mp3")
        concat_list = output_audio.replace(".mp3", "_list.txt")

        try:
            # Tạo file list cho ffmpeg concat
            with open(concat_list, 'w', encoding='utf-8') as f:
                # Opening
                opening_path = os.path.join(self.radio_audio_dir, "opening.mp3")
                if os.path.exists(opening_path):
                    f.write(f"file '{os.path.abspath(opening_path)}'\n")
                    logger.info(f"  ✅ Thêm opening")

                # Main segments
                for seg_file in segment_files:
                    f.write(f"file '{os.path.abspath(seg_file)}'\n")

                logger.info(f"  ✅ Thêm {len(segment_files)} segments chính")

                # Ending
                ending_path = os.path.join(self.radio_audio_dir, "ending.mp3")
                if os.path.exists(ending_path):
                    f.write(f"file '{os.path.abspath(ending_path)}'\n")
                    logger.info(f"  ✅ Thêm ending")

            # Concat bằng ffmpeg
            logger.info(f"  🔧 Đang ghép...")
            cmd = f'ffmpeg -hide_banner -loglevel error -stats -f concat -safe 0 -i "{concat_list}" -c copy -y "{output_audio}" 2>&1'
            result = os.system(cmd)

            # Xóa file list
            if os.path.exists(concat_list):
                os.remove(concat_list)

            if result == 0 and os.path.exists(output_audio):
                # Lấy duration
                probe_cmd = f'ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "{output_audio}"'
                duration_str = os.popen(probe_cmd).read().strip()
                duration_minutes = float(duration_str) / 60 if duration_str else 0

                logger.info(f"✅ Audio hoàn chỉnh: {duration_minutes:.1f} phút")
                return output_audio
            else:
                logger.error(f"❌ ffmpeg concat failed")
                return None

        except Exception as e:
            logger.error(f"❌ Lỗi ghép audio: {e}")
            return None
    
    def cleanup_episode_temp(self, story: str, episode_num: int):
        """Dọn dẹp segments temp sau khi tạo video xong"""
        try:
            ep_temp = os.path.join(self.temp_dir, story, f"ep{episode_num:02d}")
            
            if os.path.exists(ep_temp):
                # Chỉ xóa segments, giữ lại combined audio nếu cần
                for file in os.listdir(ep_temp):
                    if file.startswith("chap") and file.endswith(".mp3"):
                        os.remove(os.path.join(ep_temp, file))
                
                logger.info(f"🧹 Đã dọn dẹp temp cho ep{episode_num:02d}")
        except Exception as e:
            logger.warning(f"⚠️ Lỗi cleanup: {e}")
    
    def create_video(self, audio: str, thumbnail: str, output: str, quality: str = "1080p") -> bool:
        """Tạo video NHANH bằng ffmpeg (thay OpenCV)"""
        try:
            logger.info(f"🎬 Tạo video {quality}...")

            settings = {
                "4k": {"scale": "3840:2160", "bitrate": "15000k"},
                "1440p": {"scale": "2560:1440", "bitrate": "8000k"},
                "1080p": {"scale": "1920:1080", "bitrate": "5000k"},
                "720p": {"scale": "1280:720", "bitrate": "3000k"}
            }
            s = settings.get(quality, settings["1080p"])

            # Lấy duration từ audio
            probe_cmd = f'ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "{audio}"'
            duration_str = os.popen(probe_cmd).read().strip()

            if not duration_str:
                logger.error(f"❌ Không đọc được duration của audio")
                return False

            duration = float(duration_str)
            logger.info(f"  ⏱️  Duration: {duration/60:.1f} phút")

            # Tạo video bằng 1 lệnh ffmpeg duy nhất
            logger.info(f"  🎞️  Rendering với ffmpeg (NHANH!)...")

            cmd = f"""ffmpeg -hide_banner -loglevel warning -stats \
                -loop 1 -i "{thumbnail}" \
                -i "{audio}" \
                -vf "scale={s['scale']}:force_original_aspect_ratio=decrease,pad={s['scale']}:(ow-iw)/2:(oh-ih)/2:color=black,zoompan=z='min(zoom+0.00015,1.05)':d=1:fps=30,fade=in:0:30" \
                -c:v libx264 -preset medium -crf 20 -b:v {s['bitrate']} \
                -c:a aac -b:a 192k \
                -shortest -movflags +faststart \
                -y "{output}" 2>&1 | grep -E "size=.*time=.*bitrate=.*speed=" | grep -v "Last message repeated"
            """

            result = os.system(cmd)

            if result == 0 and os.path.exists(output):
                file_size_mb = os.path.getsize(output) / (1024 * 1024)
                logger.info(f"✅ Video hoàn thành: {file_size_mb:.1f} MB")
                return True
            else:
                logger.error(f"❌ ffmpeg failed (exit code: {result})")
                return False

        except Exception as e:
            logger.error(f"❌ Lỗi tạo video: {e}")
            return False
    
    async def process_story(self, story: str, quality: str = "1080p", resume: bool = False, reuse_voice: bool = False, episode_filter: Set[int] = None):
        """Xử lý 1 bộ truyện → nhiều episodes"""
        logger.info(f"\n{'='*70}")
        logger.info(f"🚀 BỘ TRUYỆN: {story}")
        logger.info(f"{'='*70}")
        
        # Kiểm tra disk space
        if not self.check_disk_space(5.0):
            logger.error(f"❌ Dung lượng không đủ cho {story}")
            return
        
        # Tính toán episodes
        episodes = self.calculate_episodes(story)
        if not episodes:
            logger.error(f"❌ Không thể chia episodes cho {story}")
            return
        
        # Episode filter logic (ưu tiên hơn resume)
        if episode_filter:
            episodes = [ep for ep in episodes if ep['episode'] in episode_filter]
            logger.info(f"🎯 Filter: Chỉ xử lý episodes {sorted(episode_filter)}")

            if not episodes:
                logger.warning(f"⚠️  Không có episode nào trong filter!")
                return

        # Resume logic
        elif resume:
            completed = self.get_completed_episodes(story)
            if completed:
                episodes = [ep for ep in episodes if ep['episode'] not in completed]
                logger.info(f"♻️  Resume: Bỏ qua {len(completed)} episodes đã có")

                if not episodes:
                    logger.info(f"✅ {story} đã hoàn thành trước đó!")
                    return
        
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
        
        logger.info(f"🖼️  Thumbnail: {os.path.basename(thumbnail)}")
        
        # Xử lý từng episode - TẠO VIDEO NGAY KHI ĐỦ VOICE
        success_count = 0
        failed_episodes = []

        logger.info(f"\n🎬 BẮT ĐẦU XỬ LÝ {len(episodes)} EPISODES...")
        logger.info(f"{'='*70}\n")

        for ep_info in episodes:
            ep_num = ep_info['episode']

            logger.info(f"\n{'='*70}")
            logger.info(f"📺 EPISODE {ep_num}/{len(episodes)}")
            logger.info(f"{'='*70}")

            # Kiểm tra video đã tồn tại chưa
            output = os.path.join(self.output_dir, f"{story}_ep{ep_num:02d}.mp4")
            if os.path.exists(output) and os.path.getsize(output) > 1_000_000:
                logger.info(f"✅ Episode {ep_num} đã có sẵn, bỏ qua")
                success_count += 1
                continue

            # Tạo audio (hoặc reuse nếu đủ)
            logger.info(f"🎙️  Bước 1/2: Tạo audio...")
            audio = await self.create_episode_audio(ep_info, story, reuse_voice)
            if not audio:
                logger.error(f"❌ Lỗi audio ep{ep_num}, chuyển sang episode tiếp theo")
                failed_episodes.append(ep_num)
                continue

            # ✅ VALIDATE AUDIO
            if not os.path.exists(audio):
                logger.error(f"❌ File audio không tồn tại: {audio}")
                failed_episodes.append(ep_num)
                continue

            audio_size = os.path.getsize(audio)
            if audio_size < 100000:  # < 100KB = lỗi
                logger.error(f"❌ File audio quá nhỏ ({audio_size} bytes), có thể bị lỗi")
                failed_episodes.append(ep_num)
                continue

            # Validate duration
            probe_cmd = f'ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "{audio}"'
            duration_str = os.popen(probe_cmd).read().strip()
            if not duration_str:
                logger.error(f"❌ Không đọc được duration của audio")
                failed_episodes.append(ep_num)
                continue

            duration_minutes = float(duration_str) / 60
            logger.info(f"  ✅ Audio OK: {duration_minutes:.1f} phút, {audio_size/1024/1024:.1f} MB")

            # TẠO VIDEO VỚI RETRY
            logger.info(f"🎬 Bước 2/2: Tạo video...")

            video_success = False
            max_video_retries = 3

            for retry in range(max_video_retries):
                if retry > 0:
                    logger.warning(f"🔄 Retry {retry}/{max_video_retries}...")

                success = self.create_video(audio, thumbnail, output, quality)

                if success:
                    # Validate video output
                    if os.path.exists(output) and os.path.getsize(output) > 1_000_000:
                        video_success = True
                        logger.info(f"✅ Episode {ep_num} HOÀN THÀNH!")
                        break
                    else:
                        logger.error(f"❌ Video file invalid (size: {os.path.getsize(output) if os.path.exists(output) else 0})")
                        if os.path.exists(output):
                            os.remove(output)  # Xóa file lỗi

                if retry < max_video_retries - 1:
                    logger.warning(f"⏳ Đợi 5s trước khi retry...")
                    await asyncio.sleep(5)

            if video_success:
                success_count += 1

                # Lưu state
                self.mark_episode_completed(story, ep_num)

                # Cleanup temp segments
                self.cleanup_episode_temp(story, ep_num)

                # Xóa audio temp
                if os.path.exists(audio):
                    try:
                        os.remove(audio)
                        logger.info(f"🧹 Đã xóa audio temp")
                    except:
                        pass
            else:
                logger.error(f"❌ Lỗi tạo video ep{ep_num} sau {max_video_retries} lần thử")
                failed_episodes.append(ep_num)
        
        # Báo cáo
        logger.info(f"\n{'='*70}")
        logger.info(f"🎉 {story} HOÀN THÀNH")
        logger.info(f"{'='*70}")
        logger.info(f"✅ Thành công: {success_count}/{len(episodes)} episodes")
        
        if failed_episodes:
            logger.info(f"❌ Thất bại: Episodes {failed_episodes}")
    
    async def batch_process(self, stories: List[str], quality: str = "1080p", resume: bool = False, reuse_voice: bool = False, episode_filter: Set[int] = None):
        """Xử lý batch nhiều bộ truyện"""
        logger.info(f"\n{'='*70}")
        logger.info(f"🎬 BATCH PROCESSOR - {len(stories)} BỘ TRUYỆN")
        logger.info(f"{'='*70}")
        logger.info(f"⏱️  Target: {self.target_minutes} phút/tập")
        logger.info(f"🎥 Quality: {quality}")
        logger.info(f"♻️  Resume: {'BẬT' if resume else 'TẮT'}")
        logger.info(f"🎵 Reuse Voice: {'BẬT' if reuse_voice else 'TẮT'}")
        if episode_filter:
            logger.info(f"🎯 Episode Filter: {sorted(episode_filter)}")

        for i, story in enumerate(stories, 1):
            logger.info(f"\n{'#'*70}")
            logger.info(f"# [{i}/{len(stories)}] {story}")
            logger.info(f"{'#'*70}")

            await self.process_story(story, quality, resume, reuse_voice, episode_filter)
        
        logger.info(f"\n{'='*70}")
        logger.info(f"🏁 HOÀN THÀNH TOÀN BỘ!")
        logger.info(f"{'='*70}")


async def main():
    print("🎬 AUTO EPISODE BATCH PROCESSOR - FIXED VERSION")
    print("="*70)
    print("📖 Tự động chia MỖI BỘ TRUYỆN thành các episodes 240 phút (4 tiếng)")
    print("="*70)

    # Cấu hình
    print("\n⚙️  CẤU HÌNH:")
    target = input("⏱️  Thời lượng/tập (phút) [240]: ").strip()
    target = int(target) if target else 240

    quality_map = {"1": "4k", "2": "1440p", "3": "1080p", "4": "720p"}
    q_choice = input("🎥 Chất lượng (1:4K, 2:1440p, 3:1080p, 4:720p) [3]: ").strip()
    quality = quality_map.get(q_choice, "1080p") if q_choice else "1080p"

    # Tự động resume và reuse voice (mặc định)
    resume = True
    reuse_voice = True

    # Khởi tạo
    processor = AutoBatchProcessor(target)
    stories = processor.get_stories()

    if not stories:
        print("❌ Không có bộ truyện nào trong chapters/")
        return

    print(f"\n📚 TÌM THẤY {len(stories)} BỘ TRUYỆN:")
    for story in stories:
        chapters = processor.get_chapters(story)
        print(f"  • {story}: {len(chapters)} chapters")

    # Lựa chọn
    print("\n🎯 LỰA CHỌN:")
    print("1. Xử lý TẤT CẢ")
    print("2. Chọn bộ truyện cụ thể")
    print("3. Chọn episodes cụ thể (có thể chọn cả bộ truyện + episodes)")

    choice = input("\nChọn [1]: ").strip() or "1"

    episode_filter = None

    if choice == "2":
        selected = input(f"Nhập số (vd: 1,3,5 hoặc chapters1,chapters3): ").strip()

        # Parse input: hỗ trợ cả "1,3,5" và "chapters1,chapters3"
        selected_stories = []
        for item in selected.split(','):
            item = item.strip()

            # Nếu là số thuần → thêm "chapters" vào
            if item.isdigit():
                story_name = f"chapters{item}"
                if story_name in stories:
                    selected_stories.append(story_name)
            # Nếu đã có "chapters" prefix
            elif item in stories:
                selected_stories.append(item)

        stories = selected_stories

    elif choice == "3":
        # Hiển thị episodes breakdown cho từng truyện
        print(f"\n📊 PHÂN TÍCH EPISODES:")
        story_episodes_map = {}
        for story in stories:
            episodes = processor.calculate_episodes(story)
            story_episodes_map[story] = len(episodes)
            print(f"  • {story}: {len(episodes)} episodes")

        # Chọn story trước
        selected = input(f"\nNhập bộ truyện (vd: 1 hoặc chapters1) [tất cả]: ").strip()

        if selected:
            selected_stories = []
            for item in selected.split(','):
                item = item.strip()

                if item.isdigit():
                    story_name = f"chapters{item}"
                    if story_name in stories:
                        selected_stories.append(story_name)
                elif item in stories:
                    selected_stories.append(item)

            stories = selected_stories

            # Hiển thị lại số episodes của story đã chọn
            if len(stories) == 1:
                story = stories[0]
                num_eps = story_episodes_map.get(story, 0)
                print(f"\n📺 {story} có {num_eps} episodes")

        # Chọn episodes
        ep_input = input(f"Nhập episodes (vd: 8 hoặc 3-5 hoặc 1,3,5-7): ").strip()

        if ep_input:
            episode_filter = processor.parse_episode_range(ep_input)

            if not episode_filter:
                print("❌ Episode range không hợp lệ")
                return

    if not stories:
        print("❌ Không có bộ truyện hợp lệ")
        return

    print(f"\n✅ SẼ XỬ LÝ: {', '.join(stories)}")
    if episode_filter:
        print(f"🎯 Episodes: {sorted(episode_filter)}")
    print(f"⏱️  {target}p/tập | 🎥 {quality} | ♻️ Resume: ON | 🎵 Reuse: ON")
    print(f"\n🚀 BẮT ĐẦU XỬ LÝ...")

    # Chạy luôn không cần confirm
    await processor.batch_process(stories, quality, resume, reuse_voice, episode_filter)


if __name__ == "__main__":
    asyncio.run(main())