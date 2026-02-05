"""
Tổng Hợp Tool Linh Tinh
- Tab 1: Tóm tắt video YouTube với Gemini AI
- Tab 2: Lấy transcript từ YouTube (youtube_transcript_api) hoặc file audio/video (Deepgram)
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import re
import json
import urllib.request
import urllib.error

# ========== CẤU HÌNH ==========
# Gemini API keys
API_KEYS = [
    "AIzaSyDvzqwwuZNZsmW2JhJb37jYAW0P-6YlvK4",
    "AIzaSyDUVDRgBQ08_DU-yjahJgrp2EdqjklWA5g",
    "AIzaSyA-O-QxfeobvtUFyDKF0HaoUv4H5pl9yIM",
    "AIzaSyCpQNoWbloHhHyp_FxwYND7Sy2rTWUrfpM"
]
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key="

# Deepgram API
DEEPGRAM_KEY = "a2635d7ab5fb6c0e335eaf2bfdd5dfce220219d7"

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


class ToolApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Tổng Hợp Tool Linh Tinh")
        self.root.geometry("850x750")
        self.root.configure(bg='#1a1a2e')

        self.setup_styles()
        self.create_widgets()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')

        style.configure('TFrame', background='#1a1a2e')
        style.configure('TLabel', background='#1a1a2e', foreground='#ffffff', font=('Segoe UI', 10))
        style.configure('Title.TLabel', font=('Segoe UI', 16, 'bold'), foreground='#ff6b6b')
        style.configure('TButton', font=('Segoe UI', 10, 'bold'))
        style.configure('TNotebook', background='#1a1a2e')
        style.configure('TNotebook.Tab', font=('Segoe UI', 10, 'bold'), padding=[15, 8])

    def create_widgets(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title = ttk.Label(main_frame, text="Tổng Hợp Tool Linh Tinh", style='Title.TLabel')
        title.pack(pady=(0, 5))

        subtitle = ttk.Label(main_frame, text="Công cụ YouTube tiện ích", foreground='#888888')
        subtitle.pack(pady=(0, 15))

        # Notebook (Tabs)
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Tab 1: Summarizer
        self.create_summarizer_tab()
        
        # Tab 2: Transcript
        self.create_transcript_tab()

    def create_summarizer_tab(self):
        """Create summarizer tab"""
        tab = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(tab, text="Tóm Tắt")

        # Input section
        input_label = ttk.Label(tab, text="Paste link YouTube (mỗi link một dòng):")
        input_label.pack(anchor=tk.W)

        self.summary_input = scrolledtext.ScrolledText(
            tab,
            height=6,
            font=('Consolas', 10),
            bg='#16213e',
            fg='#ffffff',
            insertbackground='#ffffff',
            selectbackground='#ff6b6b'
        )
        self.summary_input.pack(fill=tk.X, pady=(5, 10))

        # Button frame
        btn_frame = ttk.Frame(tab)
        btn_frame.pack(fill=tk.X, pady=(0, 10))

        self.summarize_btn = tk.Button(
            btn_frame,
            text="Tóm tắt",
            command=self.start_summarize,
            font=('Segoe UI', 11, 'bold'),
            bg='#ff6b6b',
            fg='white',
            activebackground='#ff8e53',
            activeforeground='white',
            border=0,
            padx=30,
            pady=8,
            cursor='hand2'
        )
        self.summarize_btn.pack(side=tk.LEFT)

        self.clear_summary_btn = tk.Button(
            btn_frame,
            text="Xóa kết quả",
            command=self.clear_summary_results,
            font=('Segoe UI', 10),
            bg='#333',
            fg='white',
            activebackground='#444',
            activeforeground='white',
            border=0,
            padx=20,
            pady=8,
            cursor='hand2'
        )
        self.clear_summary_btn.pack(side=tk.LEFT, padx=(10, 0))

        # Progress
        self.summary_progress_var = tk.StringVar(value="")
        self.summary_progress_label = ttk.Label(tab, textvariable=self.summary_progress_var, foreground='#4ecdc4')
        self.summary_progress_label.pack(anchor=tk.W, pady=(0, 5))

        # Results section
        result_label = ttk.Label(tab, text="Kết quả:", foreground='#4ecdc4')
        result_label.pack(anchor=tk.W, pady=(10, 5))

        self.summary_result = scrolledtext.ScrolledText(
            tab,
            height=15,
            font=('Segoe UI', 10),
            bg='#16213e',
            fg='#ffffff',
            insertbackground='#ffffff',
            selectbackground='#4ecdc4',
            wrap=tk.WORD
        )
        self.summary_result.pack(fill=tk.BOTH, expand=True)

        # Copy button
        self.copy_summary_btn = tk.Button(
            tab,
            text="Copy kết quả",
            command=self.copy_summary,
            font=('Segoe UI', 9),
            bg='#4ecdc4',
            fg='#1a1a2e',
            activebackground='#45b7aa',
            border=0,
            padx=15,
            pady=5,
            cursor='hand2'
        )
        self.copy_summary_btn.pack(anchor=tk.E, pady=(10, 0))

    def create_transcript_tab(self):
        """Create transcript tab"""
        tab = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(tab, text="Transcript")

        # YouTube Transcript Section
        yt_label = ttk.Label(tab, text="Link YouTube để lấy transcript:")
        yt_label.pack(anchor=tk.W)

        self.transcript_url_input = tk.Entry(
            tab,
            font=('Consolas', 10),
            bg='#16213e',
            fg='#ffffff',
            insertbackground='#ffffff'
        )
        self.transcript_url_input.pack(fill=tk.X, pady=(5, 10))

        self.get_transcript_btn = tk.Button(
            tab,
            text="Lấy Transcript",
            command=self.start_get_transcript,
            font=('Segoe UI', 11, 'bold'),
            bg='#ff6b6b',
            fg='white',
            activebackground='#ff8e53',
            activeforeground='white',
            border=0,
            padx=30,
            pady=8,
            cursor='hand2'
        )
        self.get_transcript_btn.pack(anchor=tk.W, pady=(0, 20))

        # Separator
        separator = ttk.Separator(tab, orient='horizontal')
        separator.pack(fill=tk.X, pady=10)

        # File Upload Section
        file_label = ttk.Label(tab, text="Hoặc tải file audio/video:")
        file_label.pack(anchor=tk.W)

        file_btn_frame = ttk.Frame(tab)
        file_btn_frame.pack(fill=tk.X, pady=(5, 10))

        self.selected_file_var = tk.StringVar(value="Chưa chọn file")
        self.file_label = ttk.Label(file_btn_frame, textvariable=self.selected_file_var, foreground='#888888')
        self.file_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.browse_btn = tk.Button(
            file_btn_frame,
            text="Chọn file",
            command=self.browse_file,
            font=('Segoe UI', 10),
            bg='#333',
            fg='white',
            activebackground='#444',
            activeforeground='white',
            border=0,
            padx=15,
            pady=5,
            cursor='hand2'
        )
        self.browse_btn.pack(side=tk.RIGHT)

        self.transcribe_file_btn = tk.Button(
            tab,
            text="Transcribe File",
            command=self.start_transcribe_file,
            font=('Segoe UI', 11, 'bold'),
            bg='#ff6b6b',
            fg='white',
            activebackground='#ff8e53',
            activeforeground='white',
            border=0,
            padx=30,
            pady=8,
            cursor='hand2'
        )
        self.transcribe_file_btn.pack(anchor=tk.W, pady=(0, 10))

        # Progress
        self.transcript_progress_var = tk.StringVar(value="")
        self.transcript_progress_label = ttk.Label(tab, textvariable=self.transcript_progress_var, foreground='#4ecdc4')
        self.transcript_progress_label.pack(anchor=tk.W, pady=(0, 5))

        # Results section
        transcript_result_label = ttk.Label(tab, text="Transcript:", foreground='#4ecdc4')
        transcript_result_label.pack(anchor=tk.W, pady=(10, 5))

        self.transcript_result = scrolledtext.ScrolledText(
            tab,
            height=12,
            font=('Segoe UI', 10),
            bg='#16213e',
            fg='#ffffff',
            insertbackground='#ffffff',
            selectbackground='#4ecdc4',
            wrap=tk.WORD
        )
        self.transcript_result.pack(fill=tk.BOTH, expand=True)

        # Copy button
        self.copy_transcript_btn = tk.Button(
            tab,
            text="Copy transcript",
            command=self.copy_transcript,
            font=('Segoe UI', 9),
            bg='#4ecdc4',
            fg='#1a1a2e',
            activebackground='#45b7aa',
            border=0,
            padx=15,
            pady=5,
            cursor='hand2'
        )
        self.copy_transcript_btn.pack(anchor=tk.E, pady=(10, 0))

        self.selected_file_path = None

    # ========== Summarizer Tab Methods ==========
    def start_summarize(self):
        """Bắt đầu tóm tắt trong thread riêng"""
        links_text = self.summary_input.get("1.0", tk.END).strip()
        if not links_text:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập ít nhất một link YouTube!")
            return

        lines = [line.strip() for line in links_text.split('\n') if line.strip()]
        valid_links = []
        for line in lines:
            video_id = extract_video_id(line)
            if video_id:
                valid_links.append(line)

        if not valid_links:
            messagebox.showwarning("Cảnh báo", "Không tìm thấy link YouTube hợp lệ!")
            return

        self.summarize_btn.config(state=tk.DISABLED, text="Đang xử lý...")
        self.summary_result.delete("1.0", tk.END)

        thread = threading.Thread(target=self.process_summary_videos, args=(valid_links,))
        thread.daemon = True
        thread.start()

    def process_summary_videos(self, links):
        """Xử lý các video (chạy trong thread riêng)"""
        total = len(links)

        for i, url in enumerate(links, 1):
            self.summary_progress_var.set(f"Đang xử lý {i}/{total}: {url[:50]}...")
            self.root.update_idletasks()

            if i > 1:
                self.append_summary_result("\n" + "="*60 + "\n\n")

            self.append_summary_result(f"VIDEO {i}: {url}\n")
            self.append_summary_result("-" * 40 + "\n\n")

            summary = summarize_video(url)
            self.append_summary_result(summary + "\n")

        self.summary_progress_var.set(f"Hoàn thành! Đã tóm tắt {total} video.")
        self.summarize_btn.config(state=tk.NORMAL, text="Tóm tắt")

    def append_summary_result(self, text):
        """Thêm text vào kết quả (thread-safe)"""
        self.summary_result.insert(tk.END, text)
        self.summary_result.see(tk.END)
        self.root.update_idletasks()

    def clear_summary_results(self):
        """Xóa kết quả"""
        self.summary_result.delete("1.0", tk.END)
        self.summary_progress_var.set("")

    def copy_summary(self):
        """Copy kết quả vào clipboard"""
        result = self.summary_result.get("1.0", tk.END).strip()
        if result:
            self.root.clipboard_clear()
            self.root.clipboard_append(result)
            self.copy_summary_btn.config(text="Đã copy!")
            self.root.after(2000, lambda: self.copy_summary_btn.config(text="Copy kết quả"))

    # ========== Transcript Tab Methods ==========
    def start_get_transcript(self):
        """Lấy transcript từ YouTube"""
        url = self.transcript_url_input.get().strip()
        if not url:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập link YouTube!")
            return

        video_id = extract_video_id(url)
        if not video_id:
            messagebox.showwarning("Cảnh báo", "Link YouTube không hợp lệ!")
            return

        self.get_transcript_btn.config(state=tk.DISABLED, text="Đang xử lý...")
        self.transcript_result.delete("1.0", tk.END)
        self.transcript_progress_var.set("Đang lấy transcript...")

        thread = threading.Thread(target=self.process_get_transcript, args=(video_id,))
        thread.daemon = True
        thread.start()

    def process_get_transcript(self, video_id):
        """Xử lý lấy transcript"""
        transcript = get_youtube_transcript(video_id)
        self.transcript_result.insert(tk.END, transcript)
        self.transcript_progress_var.set("Hoàn thành!")
        self.get_transcript_btn.config(state=tk.NORMAL, text="Lấy Transcript")

    def browse_file(self):
        """Chọn file audio/video"""
        filetypes = [
            ('Audio/Video files', '*.mp3 *.wav *.mp4 *.webm *.m4a *.ogg *.flac'),
            ('All files', '*.*')
        ]
        file_path = filedialog.askopenfilename(filetypes=filetypes)
        if file_path:
            self.selected_file_path = file_path
            filename = file_path.split('/')[-1].split('\\')[-1]
            self.selected_file_var.set(filename)

    def start_transcribe_file(self):
        """Transcribe file audio/video"""
        if not self.selected_file_path:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn file trước!")
            return

        self.transcribe_file_btn.config(state=tk.DISABLED, text="Đang xử lý...")
        self.transcript_result.delete("1.0", tk.END)
        self.transcript_progress_var.set("Đang transcribe file...")

        thread = threading.Thread(target=self.process_transcribe_file)
        thread.daemon = True
        thread.start()

    def process_transcribe_file(self):
        """Xử lý transcribe file"""
        transcript = transcribe_file(self.selected_file_path)
        self.transcript_result.insert(tk.END, transcript)
        self.transcript_progress_var.set("Hoàn thành!")
        self.transcribe_file_btn.config(state=tk.NORMAL, text="Transcribe File")

    def copy_transcript(self):
        """Copy transcript vào clipboard"""
        result = self.transcript_result.get("1.0", tk.END).strip()
        if result:
            self.root.clipboard_clear()
            self.root.clipboard_append(result)
            self.copy_transcript_btn.config(text="Đã copy!")
            self.root.after(2000, lambda: self.copy_transcript_btn.config(text="Copy transcript"))


def main():
    root = tk.Tk()
    app = ToolApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
