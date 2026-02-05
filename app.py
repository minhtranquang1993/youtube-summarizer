import streamlit as st
import logic
import os

# Page Config
st.set_page_config(
    page_title="YouTube AI Tool",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for "Premium" feel
st.markdown("""
<style>
    .stButton>button {
        width: 100%;
        border-radius: 5px;
        height: 3em;
        background-color: #FF4B4B;
        color: white;
    }
    .stTextArea>div>div>textarea {
        background-color: #262730;
        color: white;
    }
    .main .block-container {
        padding-top: 2rem;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.title("🎬 YouTube AI Tool")
    st.markdown("---")
    st.markdown("""
    **Công cụ tất cả trong một:**
    - 📝 Tóm tắt video YouTube
    - 📜 Lấy Transcript
    - 🎙️ Transcribe Audio/Video
    """)
    st.markdown("---")
    st.caption("Powered by Gemini 2.0 Flash & Deepgram")

# Main Content
st.title("✨ Công cụ Xử lý Video & Audio")

# Tabs
tab1, tab2 = st.tabs(["📝 Tóm tắt Video", "🎙️ Transcript & Audio"])

# --- TAB 1: TÓM TẮT ---
with tab1:
    st.header("Tóm tắt nội dung YouTube")
    st.caption("Nhập danh sách link video, mỗi link một dòng.")
    
    urls_input = st.text_area("Danh sách Video URLs", height=150, placeholder="https://youtube.com/watch?v=...\nhttps://youtu.be/...")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        if st.button("🚀 Bắt đầu Tóm tắt"):
            if not urls_input.strip():
                st.warning("Vui lòng nhập ít nhất một link video!")
            else:
                urls = [line.strip() for line in urls_input.split('\n') if line.strip()]
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                results_container = st.container()
                
                for i, url in enumerate(urls):
                    status_text.text(f"Đang xử lý ({i+1}/{len(urls)}): {url}...")
                    video_id = logic.extract_video_id(url)
                    
                    if video_id:
                        with st.spinner(f"Đang gọi Gemini cho video {i+1}..."):
                            try:
                                summary = logic.summarize_video(url)
                                with results_container:
                                    st.success(f"✅ Đã xong: {url}")
                                    with st.expander(f"📄 Kết quả Tóm tắt - Video {i+1}", expanded=True):
                                        st.markdown(summary)
                                        st.code(summary, language="markdown") # For easy copying
                            except Exception as e:
                                st.error(f"❌ Lỗi video {url}: {str(e)}")
                    else:
                        st.error(f"❌ Link không hợp lệ: {url}")
                    
                    progress_bar.progress((i + 1) / len(urls))
                
                status_text.success("🎉 Đã hoàn tất xử lý tất cả video!")

# --- TAB 2: TRANSCRIPT ---
with tab2:
    st.header("Lấy Transcript & Transcribe file")
    
    mode = st.radio("Chọn chế độ:", ["YouTube Transcript", "File Audio/Video"], horizontal=True)
    
    if mode == "YouTube Transcript":
        yt_url = st.text_input("🔗 Nhập link YouTube", placeholder="https://youtube.com/watch?v=...")
        
        if st.button("📜 Lấy Transcript"):
            if not yt_url:
                st.warning("Vui lòng nhập link!")
            else:
                video_id = logic.extract_video_id(yt_url)
                if not video_id:
                    st.error("❌ Link video không hợp lệ.")
                else:
                    with st.spinner("Đang tải transcript..."):
                        transcript = logic.get_youtube_transcript(video_id)
                        if transcript.startswith("Lỗi") or transcript.startswith("Video"):
                             st.error(transcript)
                        else:
                            st.subheader("Nội dung Transcript:")
                            st.text_area("Kết quả", value=transcript, height=300)
                            st.download_button("💾 Tải xuống .txt", transcript, file_name=f"transcript_{video_id}.txt")
                            
    else: # File Upload
        uploaded_file = st.file_uploader("📂 Chọn file Audio/Video", type=['mp3', 'wav', 'mp4', 'webm', 'm4a', 'ogg', 'flac'])
        
        if uploaded_file is not None:
            st.info(f"Đã chọn: {uploaded_file.name} ({uploaded_file.size / 1024:.2f} KB)")
            
            if st.button("🎙️ Bắt đầu Transcribe Check"):
                # Save temp file
                temp_dir = "temp"
                if not os.path.exists(temp_dir):
                    os.makedirs(temp_dir)
                
                file_path = os.path.join(temp_dir, uploaded_file.name)
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                with st.spinner("Đang gửi đến Deepgram (có thể mất vài phút)..."):
                    result = logic.transcribe_file(file_path)
                    
                    # Clean up
                    try:
                        os.remove(file_path)
                    except:
                        pass
                    
                    if result.startswith("Lỗi"):
                        st.error(result)
                    else:
                        st.subheader("Kết quả Transcribe:")
                        st.text_area("Nội dung", value=result, height=300)
                        st.download_button("💾 Tải xuống .txt", result, file_name=f"transcribe_{uploaded_file.name}.txt")
