import json
import mimetypes
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="Deep Ai",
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
  <h1>🎬 Deep Ai</h1>
  <p>Find interesting moments in your videos and turn them into short clips.</p>
  <p>AI video analysis · Shorts · Reels · YouTube</p>
</div>
""", unsafe_allow_html=True)


# ---------- Helpers ----------
def ffmpeg_path():
    return shutil.which("ffmpeg")


def safe_filename(name):
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name or "video")
    return name[:80] or "video"


def get_gemini_key():
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        key = os.getenv("GEMINI_API_KEY", "")
    return str(key).strip()


def download_youtube(url, output_dir):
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


def analyze_video_with_gemini(video_path, duration, max_clips, target_seconds):
    """Upload the video to Gemini, wait for processing, and request highlight timestamps."""
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise RuntimeError("google-genai install nahi hua. requirements.txt mein google-genai check karein.") from exc

    api_key = get_gemini_key()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY Streamlit Secrets mein nahi mila. Manage app → Settings → Secrets check karein.")

    client = genai.Client(api_key=api_key)
    mime_type = mimetypes.guess_type(video_path)[0] or "video/mp4"

    st.write("1/3 · Video Gemini AI par upload ho rahi hai…")
    uploaded = client.files.upload(
        file=video_path,
        config={"mime_type": mime_type},
    )

    status = st.empty()
    deadline = time.time() + 900
    while True:
        state = getattr(uploaded, "state", None)
        state_name = getattr(state, "name", str(state)).upper() if state else ""
        if state_name == "ACTIVE":
            break
        if state_name == "FAILED":
            raise RuntimeError("Gemini video processing fail ho gayi. Chhoti ya MP4 video try karein.")
        if time.time() > deadline:
            raise RuntimeError("Gemini ko video process karne mein bahut time laga. Chhoti video try karein.")
        status.info("2/3 · Gemini video process kar raha hai…")
        time.sleep(5)
        uploaded = client.files.get(name=uploaded.name)

    status.info("3/3 · AI best moments dhoondh raha hai…")
    prompt = f"""
You are an expert short-form video editor. Review the supplied video and find up to {max_clips}
interesting, self-contained moments suitable for social-media shorts.
The full video duration is approximately {duration:.1f} seconds.
Aim for clips around {target_seconds} seconds. A clip may be shorter or longer by up to 8 seconds,
but must be at least 8 seconds and no longer than 60 seconds.
Choose moments with a strong hook, funny/emotional/surprising/informative content, or a clear payoff.
Avoid silent gaps, introductions with no payoff, and overlapping clips.
Return ONLY valid JSON in this exact shape:
{{
  "clips": [
    {{
      "start": 12.5,
      "end": 42.0,
      "title": "Short descriptive title",
      "reason": "One short reason this moment is engaging"
    }}
  ]
}}
Timestamps must be seconds from the beginning of the original video.
Do not invent events. Return fewer clips if the video has fewer good moments.
"""
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=[uploaded, prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    raw = response.text or ""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not match:
            raise RuntimeError("Gemini se readable clip timestamps nahi mile. Dobara try karein.")
        data = json.loads(match.group(0))

    clips = []
    for item in data.get("clips", []):
        try:
            start = max(0.0, float(item["start"]))
            end = min(float(duration), float(item["end"]))
        except (KeyError, TypeError, ValueError):
            continue
        if end > start and end - start >= 5:
            clips.append({
                "start": start,
                "end": end,
                "title": str(item.get("title", "AI Highlight"))[:100],
                "reason": str(item.get("reason", ""))[:240],
            })
    clips.sort(key=lambda clip: clip["start"])
    if not clips:
        raise RuntimeError("Gemini ko valid highlight timestamps nahi mile. Dusri video try karein.")
    return clips[:max_clips]


def make_clip(source, output_file, start, duration, aspect):
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError("FFmpeg server par nahi mila. packages.txt mein ffmpeg hona chahiye.")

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


# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## ⚙️ Clip Settings")
    clip_length = st.select_slider("Target clip duration", options=[15, 20, 30, 45, 60], value=30)
    aspect = st.selectbox(
        "Video format",
        ["9:16 (Shorts / Reels)", "16:9 (YouTube)", "1:1 (Square)"],
    )
    max_clips = st.slider("Number of AI highlights", min_value=1, max_value=10, value=3)
    st.caption("Gemini AI video ko analyze karke interesting moments ke timestamps suggest karega. Final selection video content aur AI response par depend karegi.")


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
    st.subheader("✨ AI Output")
    st.write(f"**Format:** {aspect}")
    st.write(f"**Target duration:** {clip_length} seconds")
    st.write(f"**AI highlights:** up to {max_clips}")
    st.caption("Gemini identifies moments; FFmpeg creates downloadable MP4 clips.")
    st.markdown("</div>", unsafe_allow_html=True)

generate = st.button("✨ Find AI Highlights & Create Clips", type="primary", use_container_width=True)

if generate:
    if not ffmpeg_path():
        st.error("FFmpeg available nahi hai. packages.txt mein ffmpeg hona chahiye.")
    elif not get_gemini_key():
        st.error("GEMINI_API_KEY Streamlit Secrets mein nahi mila. Manage app → Settings → Secrets check karein.")
    elif source_choice == "YouTube link" and not youtube_url.strip():
        st.warning("Pehle YouTube link paste karein.")
    elif source_choice == "Upload video" and uploaded_video is None:
        st.warning("Pehle ek video upload karein.")
    elif source_choice == "YouTube link" and not re.match(r"^https?://", youtube_url.strip()):
        st.warning("Valid YouTube URL paste karein.")
    else:
        with tempfile.TemporaryDirectory() as work_dir:
            try:
                with st.spinner("Video prepare ho rahi hai…"):
                    if source_choice == "YouTube link":
                        source_path = download_youtube(youtube_url.strip(), work_dir)
                    else:
                        source_path = str(Path(work_dir) / safe_filename(uploaded_video.name))
                        with open(source_path, "wb") as f:
                            f.write(uploaded_video.getbuffer())

                duration = get_duration(source_path)
                if not duration or duration < 8:
                    st.error("Video ki duration read nahi hui ya video bahut chhoti hai.")
                else:
                    st.success(f"Video ready · {int(duration // 60)} min {int(duration % 60)} sec")
                    clips = analyze_video_with_gemini(
                        source_path, duration, max_clips, clip_length
                    )
                    st.success(f"Gemini ne {len(clips)} highlight moments suggest kiye.")
                    st.subheader("🎞️ Your AI Clips")
                    progress = st.progress(0)
                    for index, clip in enumerate(clips, start=1):
                        start = clip["start"]
                        clip_duration = clip["end"] - clip["start"]
                        output_path = str(Path(work_dir) / f"deep_ai_clip_{index}.mp4")
                        make_clip(source_path, output_path, start, clip_duration, aspect)
                        st.markdown(f"**Clip {index}: {clip['title']}**")
                        st.caption(
                            f"{start:.1f}s – {clip['end']:.1f}s · {clip['reason']}"
                        )
                        st.video(output_path)
                        with open(output_path, "rb") as clip_file:
                            st.download_button(
                                f"⬇️ Download Clip {index}",
                                data=clip_file.read(),
                                file_name=f"Deep_Ai_Clip_{index}.mp4",
                                mime="video/mp4",
                                key=f"download_{index}",
                                use_container_width=True,
                            )
                        progress.progress(index / len(clips))
                    st.info("This first AI version finds highlight timestamps and creates clips. Automatic word-by-word animated captions and face-following reframing are not included yet.")
            except Exception as error:
                st.error(f"Video process nahi ho paayi: {error}")
                st.caption("YouTube download, Gemini quota/API access, video size, ya FFmpeg ki wajah se error aa sakta hai. Uploaded MP4 se pehle test karein.")

st.markdown("---")
st.caption("Deep Ai · AI Highlights · Shorts · Reels")
