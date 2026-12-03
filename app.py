
import streamlit as st
import yt_dlp
import subprocess
import tempfile
import os
import json
import math
from pathlib import Path

st.set_page_config(
    page_title="DeepCliping AI",
    page_icon="🎬",
    layout="wide"
)

# ---------- DESIGN ----------
st.markdown("""
<style>
.stApp {
    background: radial-gradient(circle at top left, #211044 0%, #090b18 45%, #070914 100%);
    color: #ffffff;
}
.block-container {
    max-width: 1200px;
    padding-top: 2rem;
}
.hero {
    padding: 32px;
    border: 1px solid #49317b;
    border-radius: 22px;
    background: linear-gradient(120deg, #21113f, #101b3b);
    margin-bottom: 25px;
}
.hero h1 {
    font-size: 42px;
    margin: 0;
    background: linear-gradient(90deg, #c084fc, #60a5fa);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero p { color: #c4b5fd; font-size: 17px; }
.stButton button {
    background: linear-gradient(90deg, #9333ea, #2563eb);
    color: white;
    border: 0;
    border-radius: 10px;
    padding: 10px 22px;
    font-weight: bold;
}
.stDownloadButton button {
    background: #202b50;
    color: white;
    border: 1px solid #6750a4;
    border-radius: 9px;
}
div[data-testid="stTextInput"] input {
    background: #11162b;
    color: white;
    border: 1px solid #554080;
}
.panel {
    background: #11162b;
    border: 1px solid #302650;
    padding: 18px;
    border-radius: 15px;
}
.small {
    color: #a5a5c7;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
    <h1>🎬 DeepCliping AI</h1>
    <p>Turn long videos into vertical short clips — faster and easier.</p>
    <span>AI clipping workspace · Shorts · Reels · YouTube</span>
</div>
""", unsafe_allow_html=True)

# ---------- HELPERS ----------
def run_command(command):
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr[-2500:])
    return result.stdout.strip()


def get_duration(video_path):
    output = run_command([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(video_path)
    ])
    return float(output)


def download_youtube(url, folder):
    output_template = str(Path(folder) / "source.%(ext)s")

    options = {
        "format": "best[ext=mp4]/best",
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "merge_output_format": "mp4",
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])

    files = [
        p for p in Path(folder).glob("source.*")
        if p.is_file() and p.suffix.lower() not in [".part", ".ytdl"]
    ]

    if not files:
        raise RuntimeError("Video download nahi ho paya. YouTube ne request block ki ho sakti hai.")

    return files[0]


def make_clips(video_path, folder, clip_length, aspect):
    duration = get_duration(video_path)
    total_clips = math.ceil(duration / clip_length)
    clips = []

    if aspect == "9:16 Shorts":
        size_filter = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    elif aspect == "1:1 Square":
        size_filter = "scale=1080:1080:force_original_aspect_ratio=increase,crop=1080:1080"
    else:
        size_filter = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080"

    for index in range(total_clips):
        start = index * clip_length
        length = min(clip_length, duration - start)

        if length < 3:
            continue

        output = Path(folder) / f"clip_{index + 1}.mp4"

        run_command([
            "ffmpeg", "-y",
            "-ss", str(start),
            "-i", str(video_path),
            "-t", str(length),
            "-vf", size_filter,
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "128k",
            "-movflags", "+faststart",
            str(output)
        ])

        clips.append({
            "name": f"Clip {index + 1}",
            "start": start,
            "duration": length,
            "data": output.read_bytes()
        })

    return clips


# ---------- MAIN UI ----------
left, right = st.columns([1.5, 1])

with left:
    st.markdown("### 🚀 Create your clips")
    source_type = st.radio(
        "Video source",
        ["YouTube link", "Upload video"],
        horizontal=True
    )

    youtube_url = ""
    uploaded_video = None

    if source_type == "YouTube link":
        youtube_url = st.text_input(
            "Paste YouTube video URL",
            placeholder="https://www.youtube.com/watch?v=..."
        )
    else:
        uploaded_video = st.file_uploader(
            "Upload your video",
            type=["mp4", "mov", "mkv", "webm"]
        )

with right:
    st.markdown("### ⚙️ Clip settings")
    aspect = st.selectbox(
        "Video format",
        ["9:16 Shorts", "16:9 Landscape", "1:1 Square"]
    )
    clip_length = st.slider(
        "Clip length (seconds)",
        min_value=15,
        max_value=60,
        value=30,
        step=5
    )

st.markdown("""
<div class="panel">
<b>✨ Auto Clip Mode</b><br>
<span class="small">
This starter version divides the video into short sections.
It does not yet identify viral moments using AI.
</span>
</div>
""", unsafe_allow_html=True)

if st.button("✨ Generate Clips", use_container_width=True):
    if source_type == "YouTube link" and not youtube_url.strip():
        st.error("Pehle YouTube link paste karein.")
    elif source_type == "Upload video" and uploaded_video is None:
        st.error("Pehle video upload karein.")
    else:
        try:
            with st.spinner("Video process ho raha hai... Please wait."):
                with tempfile.TemporaryDirectory() as temp_dir:
                    if source_type == "YouTube link":
                        video_path = download_youtube(youtube_url.strip(), temp_dir)
                    else:
                        video_path = Path(temp_dir) / "uploaded_video.mp4"
                        video_path.write_bytes(uploaded_video.getvalue())

                    clips = make_clips(
                        video_path,
                        temp_dir,
                        clip_length,
                        aspect
                    )

                    st.session_state["deepcliping_clips"] = clips

            st.success(f"{len(clips)} clips ready!")
        except Exception as error:
            st.error("Video process nahi ho paya.")
            st.code(str(error))

# ---------- RESULTS ----------
clips = st.session_state.get("deepcliping_clips", [])

if clips:
    st.markdown("---")
    st.markdown("## 🎞️ Your generated clips")
    st.caption(f"{len(clips)} clips created · Download each clip separately")

    for clip in clips:
        with st.container(border=True):
            st.markdown(f"### {clip['name']}")
            st.caption(
                f"Start: {clip['start']} sec · "
                f"Duration: {round(clip['duration'])} sec"
            )

            st.video(clip["data"])
            st.download_button(
                label=f"⬇️ Download {clip['name']}",
                data=clip["data"],
                file_name=f"deepcliping_{clip['name'].lower().replace(' ', '_')}.mp4",
                mime="video/mp4",
                key=f"download_{clip['name']}"
            )

st.markdown("---")
st.markdown(
    "<center><span class='small'>DeepCliping AI · Create. Clip. Share.</span></center>",
    unsafe_allow_html=True
)

