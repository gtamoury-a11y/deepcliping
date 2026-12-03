
import streamlit as st
import subprocess
import os
import tempfile
import glob
from urllib.parse import urlparse
from pathlib import Path

st.set_page_config(
    page_title="AI Video Clipping Tool | DeepCliping AI",
    page_icon="🎬",
    layout="wide"
)

# ---------------- CUSTOM DESIGN ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 10% 5%, rgba(113, 54, 255, 0.17), transparent 30%),
        radial-gradient(circle at 90% 10%, rgba(0, 153, 255, 0.13), transparent 28%),
        #080b16;
    color: #ffffff;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 4rem;
}

section[data-testid="stSidebar"] {
    background: #0d1020;
    border-right: 1px solid rgba(145, 105, 255, 0.2);
}

.brand {
    font-size: 27px;
    font-weight: 900;
    letter-spacing: -1px;
    background: linear-gradient(90deg, #b68cff, #48c8ff);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.brand-small {
    color: #858ba7;
    font-size: 12px;
    margin-top: -5px;
}

.hero {
    padding: 35px 10px 30px 10px;
}

.eyebrow {
    display: inline-block;
    padding: 7px 14px;
    border: 1px solid rgba(157, 104, 255, 0.4);
    background: rgba(128, 75, 255, 0.12);
    color: #c7a9ff;
    border-radius: 30px;
    font-size: 12px;
    font-weight: 700;
    margin-bottom: 18px;
}

.hero-title {
    font-size: clamp(35px, 5vw, 57px);
    font-weight: 900;
    line-height: 1.12;
    letter-spacing: -2px;
    color: white;
}

.gradient-text {
    background: linear-gradient(90deg, #a978ff, #40caff);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-description {
    color: #a5abc2;
    font-size: 16px;
    line-height: 1.7;
    max-width: 700px;
    margin-top: 15px;
}

.info-card {
    background: linear-gradient(145deg, rgba(27, 31, 57, 0.95), rgba(15, 19, 37, 0.95));
    border: 1px solid rgba(142, 113, 255, 0.22);
    border-radius: 17px;
    padding: 20px;
    min-height: 115px;
}

.info-number {
    color: #ffffff;
    font-size: 25px;
    font-weight: 800;
}

.info-label {
    color: #929ab5;
    font-size: 13px;
    margin-top: 5px;
}

.section-heading {
    font-size: 23px;
    font-weight: 800;
    color: white;
    margin-top: 32px;
    margin-bottom: 5px;
}

.section-sub {
    color: #929ab5;
    font-size: 13px;
    margin-bottom: 20px;
}

div[data-testid="stFileUploader"] {
    background: rgba(30, 34, 62, 0.55);
    border: 1px dashed #805bdb;
    border-radius: 15px;
    padding: 15px;
}

.stTextInput input, .stSelectbox div[data-baseweb="select"] {
    background: #171b30 !important;
    color: white !important;
    border-radius: 10px !important;
}

.stButton button, .stDownloadButton button {
    background: linear-gradient(90deg, #813fff, #287bff);
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 800;
    min-height: 45px;
    transition: 0.2s;
}

.stButton button:hover, .stDownloadButton button:hover {
    border: 1px solid #b99aff;
    box-shadow: 0 0 20px rgba(124, 74, 255, 0.4);
    color: white;
}

hr {
    border-color: rgba(150, 150, 200, 0.15);
}

.footer {
    text-align: center;
    color: #747d9b;
    padding: 35px 0 10px 0;
    font-size: 12px;
}

label, .stMarkdown, p {
    color: #e8eaff;
}

</style>
""", unsafe_allow_html=True)


# ---------------- SIDEBAR ----------------

with st.sidebar:
    st.markdown('<div class="brand">🎬 DeepCliping AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="brand-small">AI VIDEO CLIPPING STUDIO</div>', unsafe_allow_html=True)

    st.markdown("---")

    page = st.radio(
        "NAVIGATION",
        ["🏠 Dashboard", "✂️ Create Clips", "ℹ️ How It Works"],
        label_visibility="visible"
    )

    st.markdown("---")
    st.markdown("### ✨ Your Studio")
    st.caption("Turn long videos into short clips.")

    st.markdown("---")
    st.caption("🚀 DeepCliping AI")
    st.caption("Version 2.0")


# ---------------- DASHBOARD ----------------

st.markdown("""
<div class="hero">
    <div class="eyebrow">✦ YOUR AI VIDEO CLIPPING STUDIO</div>
    <div class="hero-title">
        Turn Long Videos Into<br>
        <span class="gradient-text">Amazing Short Clips.</span>
    </div>
    <div class="hero-description">
        Create short-form videos from your long videos.
        Upload a video or import a YouTube link, choose your format,
        and generate clips ready to preview and download.
    </div>
</div>
""", unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)

with c1:
    st.markdown("""
    <div class="info-card">
        <div class="info-number">📤 Upload</div>
        <div class="info-label">Upload your own video</div>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown("""
    <div class="info-card">
        <div class="info-number">🔗 YouTube</div>
        <div class="info-label">Import a video using its link</div>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown("""
    <div class="info-card">
        <div class="info-number">⚡ Export</div>
        <div class="info-label">Preview and download your clips</div>
    </div>
    """, unsafe_allow_html=True)


# ---------------- PAGE CONTENT ----------------

if page == "ℹ️ How It Works":
    st.markdown('<div class="section-heading">How DeepCliping AI Works</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Create short videos in a few simple steps.</div>', unsafe_allow_html=True)

    st.markdown("""
    **1. Upload or Import**

    Select a video from your device or provide a YouTube URL.

    **2. Choose Your Settings**

    Select clip duration and video format.

    **3. Generate Clips**

    DeepCliping AI splits your video into smaller clips.

    **4. Preview and Download**

    Watch your clips and download the ones you need.

    ---
    **Important:** The current version splits videos into equal time-based sections.
    Automatic AI highlight detection and viral moment scoring are not yet implemented.
    """)

elif page in ["🏠 Dashboard", "✂️ Create Clips"]:

    st.markdown('<div class="section-heading">✂️ Create Your Clips</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Upload a video or paste a YouTube link to get started.</div>', unsafe_allow_html=True)

    source = st.radio(
        "Choose video source",
        ["Upload Video", "YouTube Link"],
        horizontal=True
    )

    uploaded_file = None
    youtube_url = ""

    if source == "Upload Video":
        uploaded_file = st.file_uploader(
            "Drop your video here",
            type=["mp4", "mov", "mkv", "avi"],
            help="Supported formats: MP4, MOV, MKV and AVI"
        )

    else:
        youtube_url = st.text_input(
            "Paste YouTube video URL",
            placeholder="https://www.youtube.com/watch?v=..."
        )

    st.markdown("### ⚙️ Clip Settings")

    col1, col2 = st.columns(2)

    with col1:
        clip_duration = st.select_slider(
            "Clip Duration",
            options=[15, 30, 45, 60, 90],
            value=30,
            format_func=lambda x: f"{x} seconds"
        )

    with col2:
        video_format = st.selectbox(
            "Video Format",
            ["9:16 Vertical (YouTube Shorts / Reels)", "16:9 Landscape (YouTube)"]
        )

    st.markdown("")

    generate = st.button(
        "⚡ Generate My Clips",
        use_container_width=True
    )

    if generate:

        if source == "Upload Video" and uploaded_file is None:
            st.error("Please upload a video first.")

        elif source == "YouTube Link" and not youtube_url.strip():
            st.error("Please paste a YouTube video URL.")

        else:

            with st.spinner("Preparing your video and generating clips..."):

                try:
                    with tempfile.TemporaryDirectory() as temp_dir:

                        input_path = None

                        # -------- VIDEO UPLOAD --------

                        if source == "Upload Video":
                            extension = Path(uploaded_file.name).suffix or ".mp4"
                            input_path = os.path.join(temp_dir, "input" + extension)

                            with open(input_path, "wb") as f:
                                f.write(uploaded_file.getbuffer())

                        # -------- YOUTUBE DOWNLOAD --------

                        else:
                            parsed = urlparse(youtube_url.strip())
                            host = (parsed.hostname or "").lower()

                            valid_host = (
                                host == "youtu.be"
                                or host == "youtube.com"
                                or host.endswith(".youtube.com")
                            )

                            if parsed.scheme not in ("http", "https") or not valid_host:
                                st.error("Please enter a valid YouTube URL.")
                                st.stop()

                            output_template = os.path.join(temp_dir, "youtube_video.%(ext)s")

                            result = subprocess.run(
                                [
                                    "yt-dlp",
                                    "-f", "bv*+ba/b",
                                    "--merge-output-format", "mp4",
                                    "-o", output_template,
                                    youtube_url.strip()
                                ],
                                capture_output=True,
                                text=True
                            )

                            if result.returncode != 0:
                                raise Exception(
                                    result.stderr[-1500:] or "YouTube download failed."
                                )

                            downloaded_files = glob.glob(
                                os.path.join(temp_dir, "youtube_video.*")
                            )

                            if not downloaded_files:
                                raise Exception("Could not find the downloaded video.")

                            input_path = downloaded_files[0]

                        # -------- GET VIDEO DURATION --------

                        probe = subprocess.run(
                            [
                                "ffprobe",
                                "-v", "error",
                                "-show_entries", "format=duration",
                                "-of", "default=noprint_wrappers=1:nokey=1",
                                input_path
                            ],
                            capture_output=True,
                            text=True
                        )

                        if probe.returncode != 0:
                            raise Exception("Could not read video information. Please check the video.")

                        total_duration = float(probe.stdout.strip())

                        if total_duration <= 0:
                            raise Exception("The video duration is invalid.")

                        # -------- VIDEO FORMAT --------

                        if video_format.startswith("9:16"):
                            width, height = 720, 1280
                        else:
                            width, height = 1280, 720

                        filter_video = (
                            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                            f"crop={width}:{height}"
                        )

                        # -------- CREATE CLIPS --------

                        clips = []
                        start = 0
                        clip_number = 1

                        progress = st.progress(0)
                        status = st.empty()

                        while start < total_duration:

                            remaining = total_duration - start
                            current_length = min(clip_duration, remaining)

                            if current_length < 1:
                                break

                            output_path = os.path.join(
                                temp_dir,
                                f"clip_{clip_number:03d}.mp4"
                            )

                            status.write(f"Creating clip {clip_number}...")

                            command = [
                                "ffmpeg",
                                "-y",
                                "-ss", str(start),
                                "-i", input_path,
                                "-t", str(current_length),
                                "-vf", filter_video,
                                "-c:v", "libx264",
                                "-preset", "veryfast",
                                "-crf", "23",
                                "-c:a", "aac",
                                "-b:a", "128k",
                                "-pix_fmt", "yuv420p",
                                "-movflags", "+faststart",
                                output_path
                            ]

                            result = subprocess.run(
                                command,
                                capture_output=True,
                                text=True
                            )

                            if result.returncode != 0:
                                raise Exception(
                                    result.stderr[-1500:] or "FFmpeg could not create a clip."
                                )

                            if os.path.exists(output_path):
                                with open(output_path, "rb") as video_file:
                                    clips.append({
                                        "name": f"DeepCliping_Clip_{clip_number}.mp4",
                                        "data": video_file.read()
                                    })

                            start += clip_duration
                            clip_number += 1

                            progress.progress(
                                min(start / total_duration, 1.0)
                            )

                        status.empty()
                        progress.empty()

                        if not clips:
                            raise Exception("No clips were generated.")

                        st.session_state["deepcliping_clips"] = clips

                except Exception as e:
                    st.error(f"Something went wrong: {e}")

    # -------- SHOW GENERATED CLIPS --------

    if st.session_state.get("deepcliping_clips"):

        clips = st.session_state["deepcliping_clips"]

        st.markdown("---")
        st.markdown('<div class="section-heading">🎉 Your Clips Are Ready!</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="section-sub">Successfully created {len(clips)} video clips.</div>',
            unsafe_allow_html=True
        )

        for index, clip in enumerate(clips):

            st.markdown(f"### 🎬 Clip {index + 1}")

            st.video(clip["data"])

            st.download_button(
                label=f"⬇️ Download Clip {index + 1}",
                data=clip["data"],
                file_name=clip["name"],
                mime="video/mp4",
                key=f"download_clip_{index}"
            )

            st.markdown("---")


# ---------------- FOOTER ----------------

st.markdown("""
<div class="footer">
    🎬 <b>DeepCliping AI</b><br>
    Create. Clip. Share. Go Viral.<br>
    © 2026 DeepCliping AI
</div>
""", unsafe_allow_html=True)
