import re
import json
import urllib.request
import urllib.error

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ========== CẤU HÌNH ==========
# Gemini API keys
env_keys = os.getenv("GEMINI_API_KEYS", "")
API_KEYS = [k.strip() for k in env_keys.split(',') if k.strip()]
if not API_KEYS:
    # Fallback or warning if keys are missing
    print("WARNING: Không tìm thấy GEMINI_API_KEYS trong file .env")

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key="

# Deepgram API
DEEPGRAM_KEY = os.getenv("DEEPGRAM_API_KEY", "")
if not DEEPGRAM_KEY:
     print("WARNING: Không tìm thấy DEEPGRAM_API_KEY trong file .env")

SUMMARY_PROMPT = """Bạn là một trợ lý AI chuyên tóm tắt video YouTube. Hãy tóm tắt video này một cách chi tiết và có cấu trúc.

Định dạng output:
## Tổng quan
[Mô tả ngắn gọn về chủ đề video trong 2-3 câu]

## Các điểm chính
- [Điểm 1]
- [Điểm 2]
- [Điểm 3]
...

## Chi tiết nội dung
[Tóm tắt chi tiết từng phần của video với bullet points]

## Kết luận
[Kết luận và takeaways quan trọng]

Hãy viết bằng tiếng Việt, rõ ràng và dễ hiểu."""


def extract_video_id(url):
    """Trích xuất video ID từ URL YouTube"""
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/)([^&\n?#]+)',
        r'youtube\.com\/shorts\/([^&\n?#]+)'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def summarize_video(url):
    """Gọi Gemini API để tóm tắt video với fallback qua nhiều API keys"""
    payload = {
        "contents": [{
            "parts": [
                {"text": SUMMARY_PROMPT},
                {
                    "fileData": {
                        "mimeType": "video/youtube",
                        "fileUri": url
                    }
                }
            ]
        }],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 2048
        }
    }

    data = json.dumps(payload).encode('utf-8')
    last_error = None
    
    for i, api_key in enumerate(API_KEYS):
        api_url = GEMINI_API_BASE + api_key
        req = urllib.request.Request(
            api_url,
            data=data,
            headers={'Content-Type': 'application/json'}
        )
        
        try:
            with urllib.request.urlopen(req, timeout=120) as response:
                result = json.loads(response.read().decode('utf-8'))
                if result.get('candidates') and result['candidates'][0].get('content'):
                    return result['candidates'][0]['content']['parts'][0]['text']
                last_error = "Không nhận được kết quả từ Gemini"
        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8')
            try:
                error_json = json.loads(error_body)
                last_error = f"API key {i+1}: {error_json.get('error', {}).get('message', str(e))}"
            except:
                last_error = f"API key {i+1}: HTTP {e.code}"
            continue
        except Exception as e:
            last_error = f"API key {i+1}: {str(e)}"
            continue
    
    return f"Lỗi: Tất cả {len(API_KEYS)} API keys đều thất bại. Lỗi cuối: {last_error}"


def get_youtube_transcript(video_id):
    """Lấy transcript từ YouTube qua youtube_transcript_api"""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        
        # Khởi tạo API
        ytt_api = YouTubeTranscriptApi()
        
        # Thử lấy transcript tiếng Việt trước
        try:
            fetched = ytt_api.fetch(video_id, languages=['vi'])
        except:
            # Nếu không có tiếng Việt, thử tiếng Anh
            try:
                fetched = ytt_api.fetch(video_id, languages=['en'])
            except:
                # Lấy transcript mặc định
                fetched = ytt_api.fetch(video_id)
        
        # Chuyển thành text
        text_parts = [snippet.text for snippet in fetched]
        return ' '.join(text_parts)
        
    except Exception as e:
        error_msg = str(e)
        if "Subtitles are disabled" in error_msg or "disabled" in error_msg.lower():
            return "Video này không có phụ đề/transcript"
        elif "No transcript" in error_msg or "not find" in error_msg.lower():
            return "Không tìm thấy transcript cho video này"
        return f"Lỗi: {error_msg}"


def transcribe_file(file_path):
    """Transcribe file audio/video với Deepgram API"""
    # Xác định mime type
    ext = file_path.lower().split('.')[-1]
    mime_types = {
        'mp3': 'audio/mpeg',
        'wav': 'audio/wav',
        'mp4': 'video/mp4',
        'webm': 'video/webm',
        'm4a': 'audio/m4a',
        'ogg': 'audio/ogg',
        'flac': 'audio/flac'
    }
    mime_type = mime_types.get(ext, 'audio/wav')
    
    # Đọc file
    try:
        with open(file_path, 'rb') as f:
            file_data = f.read()
    except Exception as e:
        return f"Lỗi đọc file: {str(e)}"
    
    # Sử dụng model whisper thay vì nova-3 (có thể tương thích tốt hơn)
    url = "https://api.deepgram.com/v1/listen?model=nova-2&smart_format=true&language=vi"
    
    req = urllib.request.Request(
        url,
        data=file_data,
        headers={
            'Authorization': f'Token {DEEPGRAM_KEY}',
            'Content-Type': mime_type
        }
    )
    
    try:
        with urllib.request.urlopen(req, timeout=300) as response:
            result = json.loads(response.read().decode('utf-8'))
            
            # Debug: in ra structure để kiểm tra
            print("Deepgram response:", json.dumps(result, indent=2)[:500])
            
            # Parse response
            try:
                transcript = result['results']['channels'][0]['alternatives'][0]['transcript']
                if transcript:
                    return transcript
                return "File không có nội dung âm thanh rõ ràng để transcribe"
            except (KeyError, IndexError) as e:
                # Thử các path khác
                if 'results' in result:
                    return f"Response structure: {json.dumps(result['results'], indent=2)[:200]}"
                return f"Không thể parse kết quả: {str(e)}"
                
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        try:
            error_json = json.loads(error_body)
            err_msg = error_json.get('err_msg') or error_json.get('error', {}).get('message') or str(error_json)
            return f"Lỗi API: {err_msg}"
        except:
            return f"Lỗi HTTP {e.code}: {error_body[:200]}"
    except Exception as e:
        return f"Lỗi: {str(e)}"
