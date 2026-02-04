"""
YouTube Summarizer với Gemini AI
Paste link YouTube và nhận tóm tắt ngay lập tức
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import re
import json
import urllib.request
import urllib.error

# ========== CẤU HÌNH ==========
# Danh sách API keys - tự động chuyển sang key tiếp theo khi gặp lỗi
API_KEYS = [
    "AIzaSyDvzqwwuZNZsmW2JhJb37jYAW0P-6YlvK4",
    "AIzaSyDUVDRgBQ08_DU-yjahJgrp2EdqjklWA5g",
    "AIzaSyA-O-QxfeobvtUFyDKF0HaoUv4H5pl9yIM",
    "AIzaSyCpQNoWbloHhHyp_FxwYND7Sy2rTWUrfpM"
]
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key="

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
    
    # Thử từng API key cho đến khi thành công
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
            # Tiếp tục thử key tiếp theo
            continue
        except Exception as e:
            last_error = f"API key {i+1}: {str(e)}"
            continue
    
    # Tất cả API keys đều thất bại
    return f"Lỗi: Tất cả {len(API_KEYS)} API keys đều thất bại. Lỗi cuối: {last_error}"


class YouTubeSummarizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Summarizer - Gemini AI")
        self.root.geometry("800x700")
        self.root.configure(bg='#1a1a2e')

        self.setup_styles()
        self.create_widgets()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')

        # Configure colors
        style.configure('TFrame', background='#1a1a2e')
        style.configure('TLabel', background='#1a1a2e', foreground='#ffffff', font=('Segoe UI', 10))
        style.configure('Title.TLabel', font=('Segoe UI', 16, 'bold'), foreground='#ff6b6b')
        style.configure('TButton', font=('Segoe UI', 10, 'bold'))

    def create_widgets(self):
        # Main container
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        title = ttk.Label(main_frame, text="YouTube Summarizer", style='Title.TLabel')
        title.pack(pady=(0, 5))

        subtitle = ttk.Label(main_frame, text="Tóm tắt video với Gemini AI", foreground='#888888')
        subtitle.pack(pady=(0, 20))

        # Input section
        input_label = ttk.Label(main_frame, text="Paste link YouTube (mỗi link một dòng):")
        input_label.pack(anchor=tk.W)

        self.input_text = scrolledtext.ScrolledText(
            main_frame,
            height=6,
            font=('Consolas', 10),
            bg='#16213e',
            fg='#ffffff',
            insertbackground='#ffffff',
            selectbackground='#ff6b6b'
        )
        self.input_text.pack(fill=tk.X, pady=(5, 10))

        # Button frame
        btn_frame = ttk.Frame(main_frame)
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

        self.clear_btn = tk.Button(
            btn_frame,
            text="Xóa kết quả",
            command=self.clear_results,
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
        self.clear_btn.pack(side=tk.LEFT, padx=(10, 0))

        # Progress
        self.progress_var = tk.StringVar(value="")
        self.progress_label = ttk.Label(main_frame, textvariable=self.progress_var, foreground='#4ecdc4')
        self.progress_label.pack(anchor=tk.W, pady=(0, 5))

        # Results section
        result_label = ttk.Label(main_frame, text="Kết quả:", foreground='#4ecdc4')
        result_label.pack(anchor=tk.W, pady=(10, 5))

        self.result_text = scrolledtext.ScrolledText(
            main_frame,
            height=20,
            font=('Segoe UI', 10),
            bg='#16213e',
            fg='#ffffff',
            insertbackground='#ffffff',
            selectbackground='#4ecdc4',
            wrap=tk.WORD
        )
        self.result_text.pack(fill=tk.BOTH, expand=True)

        # Copy button
        self.copy_btn = tk.Button(
            main_frame,
            text="Copy kết quả",
            command=self.copy_results,
            font=('Segoe UI', 9),
            bg='#4ecdc4',
            fg='#1a1a2e',
            activebackground='#45b7aa',
            border=0,
            padx=15,
            pady=5,
            cursor='hand2'
        )
        self.copy_btn.pack(anchor=tk.E, pady=(10, 0))

    def start_summarize(self):
        """Bắt đầu tóm tắt trong thread riêng"""
        links_text = self.input_text.get("1.0", tk.END).strip()
        if not links_text:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập ít nhất một link YouTube!")
            return

        # Parse links
        lines = [line.strip() for line in links_text.split('\n') if line.strip()]
        valid_links = []
        for line in lines:
            video_id = extract_video_id(line)
            if video_id:
                valid_links.append(line)

        if not valid_links:
            messagebox.showwarning("Cảnh báo", "Không tìm thấy link YouTube hợp lệ!")
            return

        # Disable button
        self.summarize_btn.config(state=tk.DISABLED, text="Đang xử lý...")
        self.result_text.delete("1.0", tk.END)

        # Start processing thread
        thread = threading.Thread(target=self.process_videos, args=(valid_links,))
        thread.daemon = True
        thread.start()

    def process_videos(self, links):
        """Xử lý các video (chạy trong thread riêng)"""
        total = len(links)

        for i, url in enumerate(links, 1):
            self.progress_var.set(f"Đang xử lý {i}/{total}: {url[:50]}...")
            self.root.update_idletasks()

            # Add separator
            if i > 1:
                self.append_result("\n" + "="*60 + "\n\n")

            self.append_result(f"VIDEO {i}: {url}\n")
            self.append_result("-" * 40 + "\n\n")

            # Summarize
            summary = summarize_video(url)
            self.append_result(summary + "\n")

        # Done
        self.progress_var.set(f"Hoàn thành! Đã tóm tắt {total} video.")
        self.summarize_btn.config(state=tk.NORMAL, text="Tóm tắt")

    def append_result(self, text):
        """Thêm text vào kết quả (thread-safe)"""
        self.result_text.insert(tk.END, text)
        self.result_text.see(tk.END)
        self.root.update_idletasks()

    def clear_results(self):
        """Xóa kết quả"""
        self.result_text.delete("1.0", tk.END)
        self.progress_var.set("")

    def copy_results(self):
        """Copy kết quả vào clipboard"""
        result = self.result_text.get("1.0", tk.END).strip()
        if result:
            self.root.clipboard_clear()
            self.root.clipboard_append(result)
            self.copy_btn.config(text="Đã copy!")
            self.root.after(2000, lambda: self.copy_btn.config(text="Copy kết quả"))


def main():
    root = tk.Tk()
    app = YouTubeSummarizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
