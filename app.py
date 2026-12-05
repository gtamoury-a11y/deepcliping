import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="DeepCliping AI",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: Inter, sans-serif; }
.stApp {
    background:
      radial-gradient(circle at 12% 8%, rgba(111,45,189,.22), transparent 30%),
      radial-gradient(circle at 88% 18%, rgba(0,150,255,.15), transparent 28%),
      #080914;
    color: #f5f4ff;
}
.block-container { padding-top: 2rem; max-width: 1200px; }
.hero {
    padding: 28px 30px; border: 1px solid rgba(155,105,255,.35);
    border-radius: 22px; background: linear-gradient(115deg,rgba(86,35,150,.28),rgba(0,105,180,.16));
    box-shadow: 0 10px 45px rgba(0,0,0,.25); margin-bottom: 24px;
}
.hero h1 { font-size: 2.5rem; font-weight: 800; margin: 0; }
.hero p { color: #b9b8d2; margin: 8px 0 0; }
.panel {
    padding: 20px; border-radius: 18px; border: 1px solid rgba(140,120,220,.25);
    background: rgba(20,20,39,.82); margin-bottom: 16px;
}
div.stButton > button, div.stDownloadButton > button {
    border: 0; border-radius: 11px; color: white; font-weight: 700;
    background: linear-gradient(100deg,#792cff,#087bdb); min-height: 44px;
}
div.stButton > button:hover, div.stDownloadButton > button:hover {
    border: 1px solid #b69aff; color: white; filter: brightness(1.12);
}
[data-testid="stSidebar"] { background: #101022; border-right: 1px solid #292044; }
small, .muted { color: #aaa8c5; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🎬 DeepCliping AI</h1>
  <p>Turn long videos into vertical short clips — faster and easier.</p>
  <p>AI clipping workspace · Shorts · Reels · YouTube</p>
</div>
""", unsafe_allow_html=True)

# ---------- Helpers ----------
def ffmpeg_path():
    return shutil.which("ffmpeg")

def safe_filename(name):
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name or "video")
    return name[:80] or "video"

def download_youtube(url, output_dir):
    """Download a video with yt-dlp. Requires a working YouTube-compatible JS runtime."""
    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError("yt-dlp install nahi hua. requirements.txt check karein.") from exc

    output_template = str(Path(output_dir) / "source.%(ext)s")
    options = {
        "format": "bestvideo*+bestaudio/best",
        "outtmpl": output_template,
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": False,
        "retries": 3,
        "fragment_retries": 3,
        # Use Node.js as the JavaScript runtime for YouTube extraction.
        "js_runtimes": {"node": {}},
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])

    candidates = [
        p for p in Path(output_dir).glob("source.*")
        if p.is_file() and p.suffix.lower() in {".mp4", ".mkv", ".webm", ".mov"}
    ]
    if not candidates:
        raise RuntimeError(
            "YouTube se video file nahi mili. Video private, restricted, ya YouTube ne request block ki ho sakti hai."
        )
    return str(max(candidates, key=lambda p: p.stat().st_size))

def make_clip(source, output_file, start, duration, aspect):
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError(
            "FFmpeg server par nahi mila. Streamlit deployment mein FFmpeg install karna zaroori hai."
        )

    if aspect == "9:16 (Shorts / Reels)":
        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    elif aspect == "1:1 (Square)":
        vf = "scale=1080:1080:force_original_aspect_ratio=increase,crop=1080:1080"
    else:
        vf = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080"

    command = [
        ffmpeg, "-y", "-ss", str(start), "-i", source, "-t", str(duration),
        "-vf", vf, "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "23", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", output_file
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0 or not Path(output_file).exists():
        details = (result.stderr or "Unknown FFmpeg error")[-1800:]
        raise RuntimeError(f"Clip create nahi hui:\n{details}")

def get_duration(path):
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True
    )
    try:
        return float(result.stdout.strip())
    except (ValueError, TypeError):
        return None

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## ⚙️ Clip Settings")
    clip_length = st.select_slider("Clip duration", options=[15, 20, 30, 45, 60], value=30)
    aspect = st.selectbox(
        "Video format",
        ["9:16 (Shorts / Reels)", "16:9 (YouTube)", "1:1 (Square)"],
    )
    max_clips = st.slider("Number of clips", min_value=1, max_value=10, value=3)
    st.caption("Auto Clip Mode yahan video ko barabar sections mein divide karta hai. AI viral-moment detection abhi enabled nahi hai.")

# ---------- Input ----------
left, right = st.columns([1.25, 0.75], gap="large")
with left:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.subheader("🚀 Add your video")
    source_choice = st.radio("Choose video source", ["YouTube link", "Upload video"], horizontal=True)
    youtube_url = ""
    uploaded_video = None
    if source_choice == "YouTube link":
        youtube_url = st.text_input("YouTube URL", placeholder="https://www.youtube.com/watch?v=...")
    else:
        uploaded_video = st.file_uploader(
            "Upload video file", type=["mp4", "mov", "mkv", "webm"]
        )
    st.markdown("</div>", unsafe_allow_html=True)

with right:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.subheader("✨ Output")
    st.write(f"**Format:** {aspect}")
    st.write(f"**Clip length:** {clip_length} seconds")
    st.write(f"**Maximum clips:** {max_clips}")
    st.caption("Clips are saved as MP4 files.")
    st.markdown("</div>", unsafe_allow_html=True)

generate = st.button("✨ Generate Clips", type="primary", use_container_width=True)

if generate:
    if not ffmpeg_path():
        st.error("FFmpeg available nahi hai. Deployment environment mein FFmpeg install karein.")
    elif source_choice == "YouTube link" and not youtube_url.strip():
        st.warning("Pehle YouTube link paste karein.")
    elif source_choice == "Upload video" and uploaded_video is None:
        st.warning("Pehle ek video upload karein.")
    elif source_choice == "YouTube link" and not re.match(r"^https?://", youtube_url.strip()):
        st.warning("Valid YouTube URL paste karein.")
    else:
        with tempfile.TemporaryDirectory() as work_dir:
            try:
                with st.spinner("Video prepare ho rahi hai..."):
                    if source_choice == "YouTube link":
                        source_path = download_youtube(youtube_url.strip(), work_dir)
                    else:
                        source_path = str(Path(work_dir) / safe_filename(uploaded_video.name))
                        with open(source_path, "wb") as f:
                            f.write(uploaded_video.getbuffer())

                duration = get_duration(source_path)
                if not duration or duration < 1:
                    st.error("Video ki duration read nahi ho paayi. Valid video file try karein.")
                else:
                    possible_clips = min(max_clips, int(duration // clip_length))
                    if possible_clips < 1:
                        st.warning(f"Video {clip_length} seconds se chhoti hai. Clip duration kam karein.")
                    else:
                        st.success(f"Video ready! Duration: {int(duration // 60)} min {int(duration % 60)} sec")
                        st.subheader("🎞️ Your clips")
                        progress = st.progress(0)
                        for index in range(possible_clips):
                            start_time = index * (duration / possible_clips)
                            actual_length = min(clip_length, duration - start_time)
                            output_path = str(Path(work_dir) / f"deepclip_{index + 1}.mp4")
                            make_clip(source_path, output_path, start_time, actual_length, aspect)

                            st.markdown(f"**Clip {index + 1}** · {int(start_time)}s – {int(start_time + actual_length)}s")
                            st.video(output_path)
                            with open(output_path, "rb") as clip_file:
                                st.download_button(
                                    f"⬇️ Download Clip {index + 1}",
                                    data=clip_file.read(),
                                    file_name=f"DeepCliping_Clip_{index + 1}.mp4",
                                    mime="video/mp4",
                                    key=f"download_{index + 1}",
                                    use_container_width=True,
                                )
                            progress.progress((index + 1) / possible_clips)
                        st.info("Note: Auto Clip Mode abhi equal sections banata hai; yeh AI se viral moments select nahi karta aur captions generate nahi karta.")
            except Exception as error:
                st.error(f"Video process nahi ho paayi: {error}")
                st.caption("YouTube videos par HTTP 403 ya JavaScript runtime error aaye to woh YouTube/yt-dlp access issue ho sakta hai. Uploaded video se processing test karein.")

st.markdown("---")
st.caption("DeepCliping AI · Shorts · Reels · YouTube")
