
import streamlit as st
import subprocess
import tempfile
import os
import glob
import sys
from pathlib import Path
from urllib.parse import urlparse

st.set_page_config(
    page_title="DeepCliping AI",
    page_icon="🎬",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #080b16;
    color: white;
}
h1, h2, h3, p, label {
    color: white !important;
}
.block-container {
    max-width: 1100px;
    padding-top: 2rem;
}
div.stButton > button,
div.stDownloadButton > button {
    background: linear-gradient(90deg,#813fff,#287bff);
    color: white;
    border: 0;
    border-radius: 10px;
    min-height: 45px;
    font-weight: bold;
}
.stTextInput input {
    background: #171b30;
    color: white;
}
</style>
""", unsafe_allow_html=True)

st.title("🎬 DeepCliping AI")
st.subheader("Turn YouTube Videos Into Short Clips")
st.write("Paste a YouTube link and automatically create short videos.")

st.markdown("---")

youtube_url = st.text_input(
    "🔗 Paste YouTube Video Link",
    placeholder="https://www.youtube.com/watch?v=..."
)

col1, col2 = st.columns(2)

with col1:
    clip_duration = st.selectbox(
        "Clip Duration",
        [15, 30, 45, 60, 90],
        index=1
    )

with col2:
    video_format = st.selectbox(
        "Video Format",
        ["9:16 Vertical Shorts", "16:9 Landscape"]
    )

generate = st.button(
    "⚡ Generate My Clips",
    use_container_width=True
)

if generate:
    if not youtube_url.strip():
        st.error("Please paste a YouTube link.")
        st.stop()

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

    try:
        with st.spinner("Downloading and preparing your video..."):

            with tempfile.TemporaryDirectory() as temp_dir:

                output_template = os.path.join(
                    temp_dir, "video.%(ext)s"
                )

                download = subprocess.run(
                    [
                        sys.executable, "-m", "yt_dlp",
                        "--no-playlist",
                        "-f", "bestvideo*+bestaudio/best",
                        "--merge-output-format", "mp4",
                        "-o", output_template,
                        youtube_url.strip()
                    ],
                    capture_output=True,
                    text=True,
                    timeout=1800
                )

                if download.returncode != 0:
                    raise Exception(
                        download.stderr[-2000:]
                        or "YouTube video could not be downloaded."
                    )

                files = glob.glob(
                    os.path.join(temp_dir, "video.*")
                )

                if not files:
                    raise Exception("Downloaded video not found.")

                input_path = files[0]

        with tempfile.TemporaryDirectory() as clip_dir:
            # Downloaded video is copied into the clip workspace.
            import shutil
            local_video = os.path.join(clip_dir, "input.mp4")
            shutil.copy2(input_path, local_video)

            probe = subprocess.run(
                [
                    "ffprobe", "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    local_video
                ],
                capture_output=True,
                text=True
            )

            if probe.returncode != 0:
                raise Exception("Could not read video duration.")

            total_duration = float(probe.stdout.strip())

            if video_format.startswith("9:16"):
                width, height = 720, 1280
            else:
                width, height = 1280, 720

            video_filter = (
                f"scale={width}:{height}:"
                "force_original_aspect_ratio=increase,"
                f"crop={width}:{height}"
            )

            clips = []
            start = 0
            number = 1
            total_clips = int(
                (total_duration + clip_duration - 1) // clip_duration
            )

            progress = st.progress(0)
            status = st.empty()

            while start < total_duration:
                length = min(
                    clip_duration,
                    total_duration - start
                )

                if length < 1:
                    break

                output_path = os.path.join(
                    clip_dir, f"clip_{number}.mp4"
                )

                status.write(f"Creating clip {number} of {total_clips}...")

                result = subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-ss", str(start),
                        "-i", local_video,
                        "-t", str(length),
                        "-vf", video_filter,
                        "-c:v", "libx264",
                        "-preset", "veryfast",
                        "-crf", "23",
                        "-c:a", "aac",
                        "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart",
                        output_path
                    ],
                    capture_output=True,
                    text=True
                )

                if result.returncode != 0:
                    raise Exception(result.stderr[-1500:])

                with open(output_path, "rb") as f:
                    clips.append({
                        "name": f"DeepCliping_Clip_{number}.mp4",
                        "data": f.read()
                    })

                number += 1
                start += clip_duration
                progress.progress(
                    min(start / total_duration, 1.0)
                )

            status.empty()
            progress.empty()

            st.session_state["clips"] = clips

        st.success("Your clips are ready!")

    except subprocess.TimeoutExpired:
        st.error("Video processing took too long. Try a shorter video.")
    except Exception as e:
        st.error(f"Something went wrong: {e}")

if st.session_state.get("clips"):
    st.markdown("---")
    st.header("🎉 Your Clips Are Ready!")

    for i, clip in enumerate(st.session_state["clips"]):
        st.subheader(f"🎬 Clip {i + 1}")
        st.video(clip["data"])

        st.download_button(
            "⬇️ Download Clip",
            data=clip["data"],
            file_name=clip["name"],
            mime="video/mp4",
            key=f"download_{i}"
        )

st.markdown("---")
st.caption("DeepCliping AI | Create. Clip. Share.")
