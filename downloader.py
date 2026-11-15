import os
# Disable Hugging Face symlinks on Windows to prevent WinError 1314 privilege error
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"

import subprocess
import json
import re
import time
import datetime
import requests
import yt_dlp
from config import get_app_dir, get_binary_path

# Directory to save processed downloads (safe for Vercel/serverless environments)
DOWNLOADS_DIR = os.path.join(get_app_dir(), 'downloads')
os.makedirs(DOWNLOADS_DIR, exist_ok=True)

# Active tasks store to monitor progress in real-time
tasks_status = {}

def extract_video_id(url):
    """Extract standard 11-char YouTube video ID from any format URL."""
    if not url:
        return ''
    patterns = [
        r'(?:v=|\/shorts\/|\/embed\/|youtu\.be\/|\/v\/|watch\?v%3D)([a-zA-Z0-9_-]{11})',
        r'^([a-zA-Z0-9_-]{11})$'
    ]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return ''

def seconds_to_srt_time(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def update_status(task_id, status=None, percent=None, step=None, error=None, file_path=None):
    if not task_id:
        return
    if task_id not in tasks_status:
        tasks_status[task_id] = {'status': 'Initializing...', 'percent': 0, 'step': 'init', 'error': None, 'file': None}
    
    if status is not None:
        tasks_status[task_id]['status'] = status
    if percent is not None:
        tasks_status[task_id]['percent'] = percent
    if step is not None:
        tasks_status[task_id]['step'] = step
    if error is not None:
        tasks_status[task_id]['error'] = error
    if file_path is not None:
        tasks_status[task_id]['file'] = f"/downloads/{os.path.basename(file_path)}"

def fetch_metadata(url):
    """
    Fetch comprehensive video metadata, stream URLs, high-res thumbnails,
    hidden SEO tags, chapters, and subtitle tracks.
    """
    video_id = extract_video_id(url)
    clean_url = f"https://www.youtube.com/watch?v={video_id}" if video_id else url
    
    ydl_opts = {
        'skip_download': True,
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'socket_timeout': 15,
        'extractor_args': {
            'youtube': {
                'player_client': ['android', 'web']
            }
        }
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            data = ydl.extract_info(clean_url, download=False)
            
        duration = data.get('duration', 0) or 0
        duration_str = str(datetime.timedelta(seconds=int(duration))) if duration else "0:00"
        
        # High-res thumbnails list
        v_id = data.get('id') or video_id
        thumbnails = [
            {
                'quality': '1080p Full HD (MaxRes)',
                'name': 'maxresdefault',
                'url': f"https://img.youtube.com/vi/{v_id}/maxresdefault.jpg",
                'width': 1920,
                'height': 1080
            },
            {
                'quality': '720p HD (HQ)',
                'name': 'hqdefault',
                'url': f"https://img.youtube.com/vi/{v_id}/hqdefault.jpg",
                'width': 1280,
                'height': 720
            },
            {
                'quality': '480p Medium (MQ)',
                'name': 'mqdefault',
                'url': f"https://img.youtube.com/vi/{v_id}/mqdefault.jpg",
                'width': 640,
                'height': 480
            },
            {
                'quality': '360p Standard (SD)',
                'name': 'sddefault',
                'url': f"https://img.youtube.com/vi/{v_id}/sddefault.jpg",
                'width': 480,
                'height': 360
            }
        ]
        
        # Process streams and formats
        formats_raw = data.get('formats', [])
        clean_formats = []
        preview_stream_url = ""
        best_audio_url = ""
        
        # Progressive MP4 formats (both video + audio, browser-playable)
        progressive_formats = []
        video_only_formats = []
        audio_only_formats = []
        
        for f in formats_raw:
            f_url = f.get('url', '')
            if not f_url:
                continue
                
            vcodec = f.get('vcodec', 'none')
            acodec = f.get('acodec', 'none')
            height = f.get('height') or 0
            ext = f.get('ext', '')
            filesize = f.get('filesize') or f.get('filesize_approx') or 0
            filesize_mb = round(filesize / (1024 * 1024), 1) if filesize else None
            
            # Progressive (both video and audio)
            if vcodec != 'none' and acodec != 'none' and ext == 'mp4':
                progressive_formats.append({
                    'format_id': f.get('format_id'),
                    'resolution': f"{height}p" if height else "Standard",
                    'height': height,
                    'ext': ext,
                    'filesize_mb': filesize_mb,
                    'url': f_url,
                    'tbr': f.get('tbr')
                })
                # Keep highest resolution progressive stream as preview stream
                if not preview_stream_url or height > 360:
                    preview_stream_url = f_url
                    
            # Audio-only streams
            elif vcodec == 'none' and acodec != 'none':
                audio_only_formats.append({
                    'format_id': f.get('format_id'),
                    'ext': ext,
                    'abr': f.get('abr') or 128,
                    'filesize_mb': filesize_mb,
                    'url': f_url
                })
                if not best_audio_url or (f.get('abr') or 0) > 128:
                    best_audio_url = f_url
                    
            # High-res video only (1080p, 1440p, 4K)
            elif vcodec != 'none' and acodec == 'none' and ext in ['mp4', 'webm']:
                if height >= 720:
                    video_only_formats.append({
                        'format_id': f.get('format_id'),
                        'resolution': f"{height}p",
                        'height': height,
                        'ext': ext,
                        'filesize_mb': filesize_mb,
                        'url': f_url
                    })
                    
        # Sort progressive by height descending
        progressive_formats.sort(key=lambda x: x.get('height', 0), reverse=True)
        if progressive_formats and not preview_stream_url:
            preview_stream_url = progressive_formats[0]['url']
            
        # Detect available subtitles
        subs = data.get('subtitles', {}) or {}
        auto_subs = data.get('automatic_captions', {}) or {}
        available_sub_langs = list(set(list(subs.keys()) + list(auto_subs.keys())))
        
        # Tags for creator SEO
        tags = data.get('tags', []) or []
        
        # Chapters
        chapters = []
        for ch in data.get('chapters') or []:
            chapters.append({
                'title': ch.get('title'),
                'start_time': ch.get('start_time'),
                'end_time': ch.get('end_time')
            })
            
        return {
            'id': v_id,
            'title': data.get('title', 'YouTube Video'),
            'duration': duration,
            'duration_str': duration_str,
            'thumbnail': data.get('thumbnail') or f"https://img.youtube.com/vi/{v_id}/hqdefault.jpg",
            'uploader': data.get('uploader') or data.get('channel') or 'Creator',
            'channel_url': data.get('channel_url') or f"https://www.youtube.com/channel/{data.get('channel_id', '')}",
            'view_count': data.get('view_count', 0),
            'like_count': data.get('like_count', 0),
            'description': data.get('description', '')[:500],
            'tags': tags,
            'thumbnails': thumbnails,
            'chapters': chapters,
            'subtitles_available': available_sub_langs[:10],
            'preview_stream_url': preview_stream_url,
            'best_audio_url': best_audio_url,
            'progressive_formats': progressive_formats[:4],
            'audio_formats': audio_only_formats[:3]
        }
    except Exception as e:
        # Fallback to basic oEmbed and standard YouTube thumbnails
        try:
            oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
            resp = requests.get(oembed_url, timeout=5)
            if resp.status_code == 200:
                oe = resp.json()
                return {
                    'id': video_id,
                    'title': oe.get('title', 'YouTube Video'),
                    'duration': 60,
                    'duration_str': '1:00',
                    'thumbnail': f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg",
                    'uploader': oe.get('author_name', 'YouTube Channel'),
                    'channel_url': oe.get('author_url', ''),
                    'view_count': 0,
                    'like_count': 0,
                    'description': 'Direct YouTube video metadata via fallback.',
                    'tags': ['youtube', 'video', 'shorts'],
                    'thumbnails': [
                        {'quality': '1080p Full HD', 'name': 'maxresdefault', 'url': f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"},
                        {'quality': '720p HD', 'name': 'hqdefault', 'url': f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"}
                    ],
                    'chapters': [],
                    'subtitles_available': ['en'],
                    'preview_stream_url': '',
                    'best_audio_url': '',
                    'progressive_formats': [],
                    'audio_formats': []
                }
        except Exception:
            pass
        return {'error': str(e)}

def fetch_subtitles(url, lang='en'):
    """
    Fetch timed subtitle cues for a video.
    Returns clean list: [{'start': 1.2, 'end': 3.5, 'text': 'Hello world'}]
    """
    video_id = extract_video_id(url)
    clean_url = f"https://www.youtube.com/watch?v={video_id}" if video_id else url
    
    ydl_opts = {
        'skip_download': True,
        'quiet': True,
        'no_warnings': True,
        'writesubtitles': True,
        'writeautomaticsub': True
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            data = ydl.extract_info(clean_url, download=False)
            
        subs = data.get('subtitles', {}) or {}
        auto_subs = data.get('automatic_captions', {}) or {}
        
        target_tracks = subs.get(lang) or auto_subs.get(lang)
        if not target_tracks and lang != 'en':
            target_tracks = subs.get('en') or auto_subs.get('en')
        if not target_tracks:
            # Fallback to any available language track
            all_tracks = list(subs.values()) + list(auto_subs.values())
            if all_tracks:
                target_tracks = all_tracks[0]
                
        if not target_tracks:
            return {'cues': [], 'message': 'No subtitles found for this video'}
            
        # Prefer json3 format
        json3_track = next((t for t in target_tracks if t.get('ext') == 'json3'), None)
        if json3_track and json3_track.get('url'):
            res = requests.get(json3_track['url'], timeout=10).json()
            events = res.get('events', [])
            cues = []
            for ev in events:
                if 'segs' in ev:
                    text = ''.join(s.get('utf8', '') for s in ev['segs']).strip()
                    if text and text != '\n':
                        start = round(ev.get('tStartMs', 0) / 1000.0, 2)
                        duration = round(ev.get('dDurationMs', 0) / 1000.0, 2)
                        cues.append({
                            'start': start,
                            'end': round(start + duration, 2),
                            'text': text
                        })
            return {'cues': cues, 'lang': lang}
            
        # Fallback to vtt
        vtt_track = next((t for t in target_tracks if t.get('ext') == 'vtt'), None)
        if vtt_track and vtt_track.get('url'):
            vtt_content = requests.get(vtt_track['url'], timeout=10).text
            cues = []
            pattern = r'(\d{2}:\d{2}:\d{2}\.\d{3}|\d{2}:\d{2}\.\d{3}) --> (\d{2}:\d{2}:\d{2}\.\d{3}|\d{2}:\d{2}\.\d{3})\n(.*?)(?=\n\n|\Z)'
            for match in re.finditer(pattern, vtt_content, re.DOTALL):
                def parse_time(t_str):
                    parts = t_str.split(':')
                    if len(parts) == 3:
                        h, m, s = parts
                        return float(h)*3600 + float(m)*60 + float(s)
                    else:
                        m, s = parts
                        return float(m)*60 + float(s)
                cues.append({
                    'start': round(parse_time(match.group(1)), 2),
                    'end': round(parse_time(match.group(2)), 2),
                    'text': re.sub(r'<[^>]+>', '', match.group(3)).strip()
                })
            return {'cues': cues, 'lang': lang}
            
        return {'cues': [], 'message': 'No parseable subtitle format available'}
    except Exception as e:
        return {'cues': [], 'error': str(e)}

def parse_yt_dlp_progress(line, task_id, base_percent=0, scale=1.0):
    percent_match = re.search(r'\[download\]\s+(\d+\.\d+)%', line)
    if percent_match:
        percent = float(percent_match.group(1))
        mapped_percent = int(base_percent + (percent * scale))
        update_status(task_id, status=f"Downloading: {percent}%", percent=min(mapped_percent, 99))

def generate_srt_captions(audio_path, srt_path, task_id, video_url=None):
    """
    Generate SRT captions using YouTube timed captions first (fast & accurate),
    or Whisper STT if local Whisper is available.
    """
    # Try fetching YouTube captions first
    if video_url:
        try:
            update_status(task_id, status="Retrieving high-accuracy timed captions...", percent=75, step="captions")
            subs_res = fetch_subtitles(video_url, lang='en')
            cues = subs_res.get('cues', [])
            if cues:
                with open(srt_path, 'w', encoding='utf-8') as f:
                    for i, cue in enumerate(cues, 1):
                        f.write(f"{i}\n")
                        f.write(f"{seconds_to_srt_time(cue['start'])} --> {seconds_to_srt_time(cue['end'])}\n")
                        f.write(f"{cue['text']}\n\n")
                return
        except Exception:
            pass

    # If YouTube captions not available, attempt local Whisper if installed
    try:
        from faster_whisper import WhisperModel
        update_status(task_id, status="Loading AI Whisper Speech Model...", percent=75, step="whisper_load")
        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        update_status(task_id, status="Transcribing audio with Whisper...", percent=82, step="transcribe")
        segments, info = model.transcribe(audio_path, beam_size=5)
        
        with open(srt_path, 'w', encoding='utf-8') as f:
            for i, segment in enumerate(segments, 1):
                start = seconds_to_srt_time(segment.start)
                end = seconds_to_srt_time(segment.end)
                text = segment.text.strip()
                f.write(f"{i}\n")
                f.write(f"{start} --> {end}\n")
                f.write(f"{text}\n\n")
    except ImportError:
        # Whisper not installed (e.g. serverless environment)
        # Create minimal fallback subtitles
        with open(srt_path, 'w', encoding='utf-8') as f:
            f.write("1\n00:00:00,000 --> 00:00:30,000\nCreatorStudio Short\n\n")

def burn_captions_to_video(input_video_path, srt_path, output_video_path, task_id, caption_style='hormozi'):
    update_status(task_id, status="Rendering animated captions into video...", percent=92, step="burn_captions")
    
    cwd = os.path.dirname(input_video_path)
    srt_filename = os.path.basename(srt_path)
    input_filename = os.path.basename(input_video_path)
    output_filename = os.path.basename(output_video_path)
    
    # Custom viral caption styling presets
    if caption_style == 'hormozi':
        # Bold yellow text with heavy black outline (Alex Hormozi viral style)
        style = "FontName=Arial Black,FontSize=22,PrimaryColour=&H0000FFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=3,Shadow=2,Alignment=2,MarginV=60"
    elif caption_style == 'neon':
        # Glowing cyan text
        style = "FontName=Arial,FontSize=20,PrimaryColour=&H00FFFF00,OutlineColour=&H00FF00FF,BorderStyle=1,Outline=2,Alignment=2,MarginV=50"
    else:
        # Clean white text with subtle dark background box
        style = "FontName=Arial,FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=1,Alignment=2,MarginV=45"
        
    subtitle_filter = f"subtitles={srt_filename}:force_style='{style}'"
    
    cmd = [
        get_binary_path('ffmpeg'), '-y',
        '-i', input_filename,
        '-vf', subtitle_filter,
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '22',
        '-c:a', 'aac', '-b:a', '128k',
        output_filename
    ]
    
    process = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if process.returncode != 0:
        raise Exception(f"FFmpeg caption burning failed: {process.stderr}")

def process_download(url, download_type, quality='best', trim_start=0, trim_duration=30, short_style='crop', add_captions=False, task_id=None, caption_style='hormozi'):
    """
    Background worker for processing video, MP3, or Shorts on server/desktop.
    """
    try:
        timestamp = int(time.time())
        update_status(task_id, status="Initializing download...", percent=5, step="init")
        
        raw_video_filename = f"raw_{task_id}_{timestamp}.mp4"
        raw_video_path = os.path.join(DOWNLOADS_DIR, raw_video_filename)
        
        yt_bin = get_binary_path('yt-dlp')
        ffmpeg_bin = get_binary_path('ffmpeg')
        
        if download_type == 'mp3':
            update_status(task_id, status="Extracting 320kbps MP3 Audio...", percent=10, step="download")
            output_mp3_filename = f"audio_{task_id}_{timestamp}.mp3"
            output_mp3_path = os.path.join(DOWNLOADS_DIR, output_mp3_filename)
            
            cmd = [
                yt_bin, '-x',
                '--audio-format', 'mp3',
                '--audio-quality', '0',
                '-N', '4',
                '-o', output_mp3_path,
                url
            ]
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')
            for line in process.stdout:
                parse_yt_dlp_progress(line, task_id, base_percent=10, scale=0.85)
            process.wait()
            
            if process.returncode != 0:
                raise Exception("yt-dlp failed to download audio.")
                
            update_status(task_id, status="Completed successfully!", percent=100, step="done", file_path=output_mp3_path)
            return

        elif download_type == 'video':
            update_status(task_id, status="Downloading high-quality video...", percent=10, step="download")
            
            format_str = 'bestvideo+bestaudio/best'
            if quality == '1080p':
                format_str = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]'
            elif quality == '720p':
                format_str = 'bestvideo[height<=720]+bestaudio/best[height<=720]'
            elif quality == '480p':
                format_str = 'bestvideo[height<=480]+bestaudio/best[height<=480]'
                
            cmd = [
                yt_bin, '-f', format_str,
                '--merge-output-format', 'mp4',
                '-N', '4',
                '-o', raw_video_path,
                url
            ]
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')
            for line in process.stdout:
                parse_yt_dlp_progress(line, task_id, base_percent=10, scale=0.5 if add_captions else 0.85)
            process.wait()
            
            if process.returncode != 0:
                raise Exception("yt-dlp failed to download video.")
                
            final_path = raw_video_path
            
            if add_captions:
                update_status(task_id, status="Generating timed subtitles...", percent=65, step="captions")
                audio_temp_filename = f"audio_{task_id}_{timestamp}.mp3"
                audio_temp_path = os.path.join(DOWNLOADS_DIR, audio_temp_filename)
                
                subprocess.run([ffmpeg_bin, '-y', '-i', raw_video_path, '-vn', '-acodec', 'libmp3lame', '-ar', '16000', audio_temp_path], capture_output=True)
                
                srt_filename = f"subs_{task_id}_{timestamp}.srt"
                srt_path = os.path.join(DOWNLOADS_DIR, srt_filename)
                generate_srt_captions(audio_temp_path, srt_path, task_id, video_url=url)
                
                final_video_filename = f"captioned_{task_id}_{timestamp}.mp4"
                final_video_path = os.path.join(DOWNLOADS_DIR, final_video_filename)
                burn_captions_to_video(raw_video_path, srt_path, final_video_path, task_id, caption_style=caption_style)
                final_path = final_video_path
                
                for f_tmp in [raw_video_path, audio_temp_path, srt_path]:
                    try:
                        os.remove(f_tmp)
                    except Exception:
                        pass
                        
            update_status(task_id, status="Completed successfully!", percent=100, step="done", file_path=final_path)
            return

        elif download_type == 'short':
            update_status(task_id, status="Downloading raw video...", percent=10, step="download")
            
            cmd = [
                yt_bin, '-f', 'bestvideo[height<=1080]+bestaudio/best[height<=1080]',
                '--merge-output-format', 'mp4',
                '-N', '4',
                '-o', raw_video_path,
                url
            ]
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')
            for line in process.stdout:
                parse_yt_dlp_progress(line, task_id, base_percent=10, scale=0.4)
            process.wait()
            
            if process.returncode != 0:
                raise Exception("yt-dlp failed to download raw video.")
                
            update_status(task_id, status="Styling and cropping to 9:16 Shorts...", percent=55, step="edit")
            edited_filename = f"edited_{task_id}_{timestamp}.mp4"
            edited_path = os.path.join(DOWNLOADS_DIR, edited_filename)
            
            if short_style == 'crop':
                # Center crop 9:16 vertical
                ffmpeg_cmd = [
                    ffmpeg_bin, '-y',
                    '-ss', str(trim_start),
                    '-i', raw_video_path,
                    '-t', str(trim_duration),
                    '-vf', 'crop=ih*9/16:ih,scale=1080:1920',
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '22',
                    '-c:a', 'aac', '-b:a', '128k',
                    edited_path
                ]
            else:
                # Blurred background complex filter graph
                ffmpeg_cmd = [
                    ffmpeg_bin, '-y',
                    '-ss', str(trim_start),
                    '-i', raw_video_path,
                    '-t', str(trim_duration),
                    '-filter_complex', '[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:5[bg];[0:v]scale=1080:-1[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[outv]',
                    '-map', '[outv]',
                    '-map', '0:a?',
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '22',
                    '-c:a', 'aac', '-b:a', '128k',
                    edited_path
                ]
                
            ffmpeg_process = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
            if ffmpeg_process.returncode != 0:
                raise Exception(f"FFmpeg styling/trimming failed: {ffmpeg_process.stderr}")
                
            try:
                os.remove(raw_video_path)
            except Exception:
                pass
                
            final_path = edited_path
            
            if add_captions:
                update_status(task_id, status="Extracting captions for Shorts...", percent=68, step="captions")
                audio_temp_filename = f"audio_{task_id}_{timestamp}.mp3"
                audio_temp_path = os.path.join(DOWNLOADS_DIR, audio_temp_filename)
                
                subprocess.run([ffmpeg_bin, '-y', '-i', edited_path, '-vn', '-acodec', 'libmp3lame', '-ar', '16000', audio_temp_path], capture_output=True)
                
                srt_filename = f"subs_{task_id}_{timestamp}.srt"
                srt_path = os.path.join(DOWNLOADS_DIR, srt_filename)
                generate_srt_captions(audio_temp_path, srt_path, task_id, video_url=url)
                
                final_video_filename = f"short_captioned_{task_id}_{timestamp}.mp4"
                final_video_path = os.path.join(DOWNLOADS_DIR, final_video_filename)
                burn_captions_to_video(edited_path, srt_path, final_video_path, task_id, caption_style=caption_style)
                final_path = final_video_path
                
                for f_tmp in [edited_path, audio_temp_path, srt_path]:
                    try:
                        os.remove(f_tmp)
                    except Exception:
                        pass
                        
            update_status(task_id, status="Completed successfully!", percent=100, step="done", file_path=final_path)
            return

    except Exception as e:
        import traceback
        traceback.print_exc()
        update_status(task_id, status="Failed", error=str(e), step="error")
