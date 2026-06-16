import os
# Disable Hugging Face symlinks on Windows to prevent WinError 1314 privilege error
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"

import subprocess
import json
import re
import time
import datetime
from faster_whisper import WhisperModel
from config import get_app_dir, get_binary_path

# Directory to save processed downloads
DOWNLOADS_DIR = os.path.join(get_app_dir(), 'downloads')
os.makedirs(DOWNLOADS_DIR, exist_ok=True)

# Active tasks store to monitor progress in real-time
# task_id -> { 'status': str, 'percent': int, 'step': str, 'error': str, 'file': str }
tasks_status = {}

def seconds_to_srt_time(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def update_status(task_id, status=None, percent=None, step=None, error=None, file_path=None):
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
        # Save relative URL path for the client
        tasks_status[task_id]['file'] = f"/downloads/{os.path.basename(file_path)}"

def fetch_metadata(url):
    try:
        cmd = ['yt-dlp', '--dump-json', '--skip-download', '--no-warnings', url]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, encoding='utf-8')
        data = json.loads(result.stdout)
        
        duration = data.get('duration', 0)
        duration_str = str(datetime.timedelta(seconds=duration)) if duration else "Unknown"
        
        return {
            'title': data.get('title', 'Unknown Title'),
            'duration': duration,
            'duration_str': duration_str,
            'thumbnail': data.get('thumbnail', ''),
            'id': data.get('id', ''),
            'uploader': data.get('uploader', 'Unknown Uploader'),
            'description': data.get('description', '')[:200] + '...' if data.get('description') else ''
        }
    except Exception as e:
        return {'error': str(e)}

def parse_yt_dlp_progress(line, task_id, base_percent=0, scale=1.0):
    # Regex to capture download percentage: e.g. [download]  12.5% of ~15.20MiB
    percent_match = re.search(r'\[download\]\s+(\d+\.\d+)%', line)
    if percent_match:
        percent = float(percent_match.group(1))
        # Map [0, 100] to a range inside [base_percent, base_percent + scale * 100]
        mapped_percent = int(base_percent + (percent * scale))
        update_status(task_id, status=f"Downloading: {percent}%", percent=min(mapped_percent, 99))

def generate_srt_captions(audio_path, srt_path, task_id):
    update_status(task_id, status="Loading Whisper Speech-to-Text Model...", percent=70, step="whisper_load")
    # Load model (tiny for maximum speed and lower memory usage)
    model = WhisperModel("tiny", device="cpu", compute_type="int8")
    
    update_status(task_id, status="Transcribing audio and generating captions...", percent=80, step="transcribe")
    segments, info = model.transcribe(audio_path, beam_size=5)
    
    with open(srt_path, 'w', encoding='utf-8') as f:
        for i, segment in enumerate(segments, 1):
            start = seconds_to_srt_time(segment.start)
            end = seconds_to_srt_time(segment.end)
            text = segment.text.strip()
            
            # Write to SRT format
            f.write(f"{i}\n")
            f.write(f"{start} --> {end}\n")
            f.write(f"{text}\n\n")
            
            # Estimate progress based on transcription segment times relative to video duration
            progress_est = 80 + int((segment.end / max(info.duration, 1)) * 10)
            update_status(task_id, status=f"Transcribing: '{text[:25]}...'", percent=min(progress_est, 90))

def burn_captions_to_video(input_video_path, srt_path, output_video_path, task_id):
    update_status(task_id, status="Burning captions into video...", percent=92, step="burn_captions")
    
    # On Windows, FFmpeg subtitles filter needs specific path escaping.
    # To bypass it entirely, we execute FFmpeg in the same directory as the subtitle file
    # and reference only the filename in the subtitles filter.
    cwd = os.path.dirname(input_video_path)
    srt_filename = os.path.basename(srt_path)
    input_filename = os.path.basename(input_video_path)
    output_filename = os.path.basename(output_video_path)
    
    # Define subtitle styling: Arial font, font size 18, yellow text, black outline, centered bottom
    # We can use FFmpeg's force_style option for subtitle custom styling
    subtitle_filter = f"subtitles={srt_filename}:force_style='FontName=Arial,FontSize=20,PrimaryColour=&H00FFFF,OutlineColour=&H000000,BorderStyle=1,Outline=2,Alignment=2'"
    
    cmd = [
        'ffmpeg', '-y',
        '-i', input_filename,
        '-vf', subtitle_filter,
        '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '22',
        '-c:a', 'aac', '-b:a', '128k',
        output_filename
    ]
    
    # Run in the correct working directory
    process = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if process.returncode != 0:
        raise Exception(f"FFmpeg caption burning failed: {process.stderr}")

def process_download(url, download_type, quality='best', trim_start=0, trim_duration=30, short_style='crop', add_captions=False, task_id=None):
    try:
        timestamp = int(time.time())
        update_status(task_id, status="Initializing download...", percent=5, step="init")
        
        # Determine paths
        raw_video_filename = f"raw_{task_id}_{timestamp}.mp4"
        raw_video_path = os.path.join(DOWNLOADS_DIR, raw_video_filename)
        
        if download_type == 'mp3':
            # Handle MP3 download
            update_status(task_id, status="Extracting MP3 Audio...", percent=10, step="download")
            output_mp3_filename = f"audio_{task_id}_{timestamp}.mp3"
            output_mp3_path = os.path.join(DOWNLOADS_DIR, output_mp3_filename)
            
            cmd = [
                'yt-dlp', '-x',
                '--audio-format', 'mp3',
                '--audio-quality', '0',
                '-N', '4',
                '-o', output_mp3_path,
                url
            ]
            
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')
            for line in process.stdout:
                parse_yt_dlp_progress(line, task_id, base_percent=10, scale=0.8)
            
            process.wait()
            if process.returncode != 0:
                raise Exception("yt-dlp failed to download audio.")
            
            update_status(task_id, status="Completed successfully!", percent=100, step="done", file_path=output_mp3_path)
            return
            
        elif download_type == 'video':
            # Handle standard high quality video download
            update_status(task_id, status="Downloading high-quality video...", percent=10, step="download")
            
            # Format selection based on user preference
            format_str = 'bestvideo+bestaudio/best'
            if quality == '1080p':
                format_str = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]'
            elif quality == '720p':
                format_str = 'bestvideo[height<=720]+bestaudio/best[height<=720]'
            elif quality == '480p':
                format_str = 'bestvideo[height<=480]+bestaudio/best[height<=480]'
                
            cmd = [
                'yt-dlp', '-f', format_str,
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
            
            # Burn Captions if requested
            if add_captions:
                update_status(task_id, status="Extracting audio for transcribing...", percent=65, step="extract_audio")
                audio_temp_filename = f"audio_{task_id}_{timestamp}.mp3"
                audio_temp_path = os.path.join(DOWNLOADS_DIR, audio_temp_filename)
                
                # Extract audio
                extract_cmd = ['ffmpeg', '-y', '-i', raw_video_path, '-vn', '-acodec', 'libmp3lame', '-ar', '16000', audio_temp_path]
                subprocess.run(extract_cmd, capture_output=True)
                
                # Transcribe
                srt_filename = f"subs_{task_id}_{timestamp}.srt"
                srt_path = os.path.join(DOWNLOADS_DIR, srt_filename)
                generate_srt_captions(audio_temp_path, srt_path, task_id)
                
                # Burn captions
                final_video_filename = f"captioned_{task_id}_{timestamp}.mp4"
                final_video_path = os.path.join(DOWNLOADS_DIR, final_video_filename)
                burn_captions_to_video(raw_video_path, srt_path, final_video_path, task_id)
                final_path = final_video_path
                
                # Cleanup temp files
                try:
                    os.remove(raw_video_path)
                    os.remove(audio_temp_path)
                    os.remove(srt_path)
                except Exception:
                    pass
            
            update_status(task_id, status="Completed successfully!", percent=100, step="done", file_path=final_path)
            return

        elif download_type == 'short':
            # Handle Shorts formatting: Trim + Vertical formatting (9:16)
            update_status(task_id, status="Downloading raw video...", percent=10, step="download")
            
            # Download best quality up to 1080p for editing
            cmd = [
                'yt-dlp', '-f', 'bestvideo[height<=1080]+bestaudio/best[height<=1080]',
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
            
            # Step 2: Trim and format video using FFmpeg
            update_status(task_id, status="Formatting and trimming to 9:16 Shorts...", percent=55, step="edit")
            edited_filename = f"edited_{task_id}_{timestamp}.mp4"
            edited_path = os.path.join(DOWNLOADS_DIR, edited_filename)
            
            # Run FFmpeg command to trim and apply vertical formatting
            if short_style == 'crop':
                ffmpeg_cmd = [
                    'ffmpeg', '-y',
                    '-ss', str(trim_start),
                    '-i', raw_video_path,
                    '-t', str(trim_duration),
                    '-vf', 'crop=ih*9/16:ih,scale=1080:1920',
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '22',
                    '-c:a', 'aac', '-b:a', '128k',
                    edited_path
                ]
            else:
                # Blurred background complex filter graph requires -filter_complex and mapping
                ffmpeg_cmd = [
                    'ffmpeg', '-y',
                    '-ss', str(trim_start),
                    '-i', raw_video_path,
                    '-t', str(trim_duration),
                    '-filter_complex', '[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:5[bg];[0:v]scale=1080:-1[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[outv]',
                    '-map', '[outv]',
                    '-map', '0:a?',
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '22',
                    '-c:a', 'aac', '-b:a', '128k',
                    edited_path
                ]
            
            ffmpeg_process = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
            if ffmpeg_process.returncode != 0:
                raise Exception(f"FFmpeg styling/trimming failed: {ffmpeg_process.stderr}")
            
            # Standard cleanup of raw download since we have edited version
            try:
                os.remove(raw_video_path)
            except Exception:
                pass
                
            final_path = edited_path
            
            # Burn Captions if requested
            if add_captions:
                update_status(task_id, status="Extracting short audio for transcribing...", percent=65, step="extract_audio")
                audio_temp_filename = f"audio_{task_id}_{timestamp}.mp3"
                audio_temp_path = os.path.join(DOWNLOADS_DIR, audio_temp_filename)
                
                # Extract audio from the trimmed edited clip
                extract_cmd = ['ffmpeg', '-y', '-i', edited_path, '-vn', '-acodec', 'libmp3lame', '-ar', '16000', audio_temp_path]
                subprocess.run(extract_cmd, capture_output=True)
                
                # Transcribe
                srt_filename = f"subs_{task_id}_{timestamp}.srt"
                srt_path = os.path.join(DOWNLOADS_DIR, srt_filename)
                generate_srt_captions(audio_temp_path, srt_path, task_id)
                
                # Burn captions onto the cropped/padded short video
                final_video_filename = f"short_captioned_{task_id}_{timestamp}.mp4"
                final_video_path = os.path.join(DOWNLOADS_DIR, final_video_filename)
                burn_captions_to_video(edited_path, srt_path, final_video_path, task_id)
                final_path = final_video_path
                
                # Cleanup temp files
                try:
                    os.remove(edited_path)
                    os.remove(audio_temp_path)
                    os.remove(srt_path)
                except Exception:
                    pass
            
            update_status(task_id, status="Completed successfully!", percent=100, step="done", file_path=final_path)
            return

    except Exception as e:
        import traceback
        traceback.print_exc()
        update_status(task_id, status="Failed", error=str(e), step="error")
