import streamlit as st
import subprocess
import os
import tempfile

st.set_page_config(page_title="DeepCliping AI", page_icon="🎬", layout="wide")

st.title("🎬 DeepCliping AI")
st.subheader("Turn Long Videos into Short Clips")

st.write("Upload your video and create vertical clips for YouTube Shorts.")

uploaded_file = st.file_uploader(
    "Upload your video",
    type=["mp4", "mov", "mkv", "avi"]
)

if uploaded_file:
    st.video(uploaded_file)

    clip_duration = st.slider(
        "Clip duration (seconds)",
        min_value=15,
        max_value=90,
        value=30
    )

    if st.button("🚀 Generate Clips"):
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "input.mp4")

            with open(input_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            output_dir = os.path.join(temp_dir, "clips")
            os.makedirs(output_dir)

            try:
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
                clip_number = 1

                progress = st.progress(0)

                for start in range(0, int(total_duration), clip_duration):
                    output_path = os.path.join(
                        output_dir, f"clip_{clip_number}.mp4"
                    )

                    subprocess.run(
                        [
                            "ffmpeg", "-y",
                            "-ss", str(start),
                            "-i", input_path,
                            "-t", str(clip_duration),
                            "-vf", "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280",
                            "-c:v", "libx264",
                            "-preset", "ultrafast",
                            "-c:a", "aac",
                            output_path
                        ],
                        capture_output=True,
                        check=True
                    )

                    with open(output_path, "rb") as f:
                        st.download_button(
                            f"⬇️ Download Clip {clip_number}",
                            f.read(),
                            file_name=f"deepcliping_clip_{clip_number}.mp4",
                            mime="video/mp4",
                            key=f"clip_{clip_number}"
                        )

                    clip_number += 1
                    progress.progress(
                        min(start + clip_duration, total_duration) / total_duration
                    )

                st.success(f"Created {clip_number - 1} clips!")

            except Exception as e:
                st.error(f"Error: {e}")

st.divider()
st.caption("DeepCliping AI — Your video, your shorts.")
