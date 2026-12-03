
import streamlit as st
import subprocess
import os
import tempfile
import glob
from urllib.parse import urlparse

st.set_page_config(
    page_title="AI Video Clipping Tool | DeepCliping AI",
    page_icon="🎬",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #10121b;
    color: white;
}
h1, h2, h3 {
    color: white !important;
}
.main-title {
    text-align: center;
    font-size: 42px;
    font-weight: 800;
    padding: 20px;
}
.subtitle {
    text-align: center;
    color: #a5a9bd;
    font-size: 18px;
    margin-bottom: 30px;
}
.stButton button {
    background: linear-gradient(90deg,#7057ff,#a044ff);
    color: white;
    border-radius: 10px;
    border: none;
    font-weight: bold;
    padding: 12px;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="main-title">🎬 DeepCliping AI</div>',
    unsafe_allow_html=True
)
st.markdown(
    '<div class="subtitle">Turn Long Videos Into Viral Shorts</div>',
    unsafe_allow_html=True
)

st.divider()

st.subheader("📹 Select Your Video")

source = st.radio(
    "Choose video source",
    ["Upload Video", "YouTube Link"],
    horizontal=True
)

uploaded_file = None
youtube_url = ""

if source == "Upload Video":
    uploaded_file = st.file_uploader(
        "Upload your video",
        type=["mp4", "mov", "mkv", "avi"]
    )

else:
    youtube_url = st.text_input(
        "Paste YouTube Video URL",
        placeholder="https://www.youtube.com/watch?v=..."
    )

st.divider()

st.subheader("⚙️ Clip Settings")

col1, col2 = st.columns(2)

with col1:
    clip_duration = st.select_slider(
        "Clip Duration",
        options=[15, 30, 45, 60, 90],
        value=30
    )

with col2:
    video_quality = st.selectbox(
        "Video Format",
        ["9:16 Vertical (Shorts)", "16:9 Landscape"]
    )

generate = st.button(
    "🚀 Generate Clips",
    use_container_width=True
)

if generate:

    if source == "Upload Video" and not uploaded_file:
        st.warning("Please upload a video first.")

    elif source == "YouTube Link" and not youtube_url:
        st.warning("Please paste a YouTube link.")

    else:
        with tempfile.TemporaryDirectory() as temp_dir:

            input_path = os.path.join(temp_dir, "input.mp4")
            output_dir = os.path.join(temp_dir, "clips")
            os.makedirs(output_dir)

            try:
                if source == "Upload Video":
                    with open(input_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())

                else:
                    domain = urlparse(youtube_url).hostname or ""
                    allowed = (
                        domain == "youtube.com"
                        or domain.endswith(".youtube.com")
                        or domain == "youtu.be"
                    )

                    if not allowed:
                        st.error("Please enter a valid YouTube URL.")
                        st.stop()

                    import yt_dlp

                    options = {
                        "format": "bestvideo*+bestaudio/best",
                        "outtmpl": os.path.join(temp_dir, "source.%(ext)s"),
                        "merge_output_format": "mp4",
                        "noplaylist": True,
                        "quiet": True
                    }

                    with yt_dlp.YoutubeDL(options) as ydl:
                        ydl.download([youtube_url])

                    files = glob.glob(
                        os.path.join(temp_dir, "source.*")
                    )

                    if not files:
                        raise Exception("Video download failed.")

                    input_path = files[0]

                probe = subprocess.run(
                    [
                        "ffprobe", "-v", "error",
                        "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1",
                        input_path
                    ],
                    capture_output=True,
                    text=True,
                    check=True
                )

                total_duration = float(probe.stdout.strip())

                if video_quality.startswith("9:16"):
                    video_filter = (
                        "scale=720:1280:"
                        "force_original_aspect_ratio=increase,"
                        "crop=720:1280"
                    )
                else:
                    video_filter = (
                        "scale=1280:720:"
                        "force_original_aspect_ratio=increase,"
                        "crop=1280:720"
                    )

                st.success("Video loaded successfully!")

                progress = st.progress(0)
                clip_number = 1
                clip_files = []

                for start in range(
                    0, int(total_duration), clip_duration
                ):
                    output_path = os.path.join(
                        output_dir,
                        f"clip_{clip_number}.mp4"
                    )

                    subprocess.run(
                        [
                            "ffmpeg", "-y",
                            "-ss", str(start),
                            "-i", input_path,
                            "-t", str(clip_duration),
                            "-vf", video_filter,
                            "-c:v", "libx264",
                            "-preset", "veryfast",
                            "-c:a", "aac",
                            "-movflags", "+faststart",
                            output_path
                        ],
                        capture_output=True,
                        check=True
                    )

                    with open(output_path, "rb") as f:
                        clip_data = f.read()

                    clip_files.append(
                        (clip_number, clip_data)
                    )

                    clip_number += 1

                    progress.progress(
                        min(
                            (start + clip_duration) / total_duration,
                            1.0
                        )
                    )

                st.success(
                    f"🎉 {len(clip_files)} clips created successfully!"
                )

                st.subheader("🎬 Your Generated Clips")

                for number, clip_data in clip_files:
                    with st.expander(f"Clip {number}"):
                        st.video(clip_data)

                        st.download_button(
                            f"⬇️ Download Clip {number}",
                            data=clip_data,
                            file_name=f"DeepCliping_Short_{number}.mp4",
                            mime="video/mp4",
                            key=f"download_{number}",
                            use_container_width=True
                        )

            except Exception as e:
                st.error(f"Something went wrong: {e}")

st.divider()

st.markdown(
    "<center>🎬 DeepCliping AI | Create Your Own Shorts</center>",
    unsafe_allow_html=True
)
