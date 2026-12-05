import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="DeepCliping AI", page_icon="🎬", layout="wide")

# ---------- Styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: Inter, sans-serif; }
.stApp { background: radial-gradient(circle at 10% 0%, #24134b 0, #0b0b18 38%, #080a13 100%); color: #f5f3ff; }
.block-container { max-width: 1180px; padding-top: 2rem; }
.hero { padding: 28px; border: 1px solid #39305e; border-radius: 22px;
        background: linear-gradient(120deg, rgba(91,45,168,.30), rgba(23,86,150,.18)); }
.hero h1 { font-size: 2.35rem; margin: 0; font-weight: 800; }
.hero p { color: #c8c2dc; margin: 8px 0 0 0; }
.panel { padding: 20px; border: 1px solid #302b4a; border-radius: 18px;
         background: rgba(18,18,34,.88); margin-bottom: 14px; }
.metric { padding: 16px; border-radius: 16px; background: #15152a; border: 1px solid #302b4a; }
.metric b { font-size: 1.5rem; color: #c4a7ff; }
div.stButton > button { border-radius: 12px; border: 1px solid #7c4dff;
  background: linear-gradient(90deg,#7c3aed,#2563eb); color: white; font-weight: 700; }
div[data-testid="stDownloadButton"] button { border-radius: 10px; }
small, .muted { color: #aaa5c2; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🎬 DeepCliping AI</h1>
  <p>Turn long videos into vertical Shorts, Reels and TikToks — with AI-selected highlights.</p>
</div>
""", unsafe_allow_html=True)
st.write("")

# ---------- Helpers ----------
def run_cmd(command):
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        message = (result.stderr or result.stdout or "Unknown FFmpeg error")[-2500:]
        raise RuntimeError(message)
    return result.stdout

def get_duration(video_path):
    output = run_cmd([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)
    ])
    return float(output.strip())

def download_youtube(url, folder):
    try:
        import yt_dlp
    except ImportError:
        raise RuntimeError("yt-dlp package missing. requirements.txt check karo.")
    output_template = str(Path(folder) / "source.%(ext)s")
    options = {
        "outtmpl": output_template,
        "format": "best[ext=mp4]/best",
        "merge_output_format": "mp4",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "retries": 2,
        "socket_timeout": 30,
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])
    files = [p for p in Path(folder).glob("source.*") if p.is_file() and p.stat().st_size > 10000]
    if not files:
        raise RuntimeError("YouTube se video download nahi hua. Video public hona chahiye aur download allowed hona chahiye. MP4 upload karke try karo.")
    return max(files, key=lambda p: p.stat().st_size)

def parse_json(text):
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end < start:
        raise ValueError("AI response JSON format mein nahi aaya. Dobara try karo.")
    return json.loads(cleaned[start:end + 1])

def analyze_video(video_path, api_key, max_clips, clip_length):
    client = genai.Client(api_key=api_key)
    uploaded = client.files.upload(file=str(video_path))
    prompt = f"""
Analyze this video and select up to {max_clips} interesting, self-contained vertical-short moments.
Each clip should be between 20 and {clip_length} seconds. Do not overlap clips.
Return ONLY valid JSON in this exact structure:
{{
 "clips": [
  {{
   "title": "short catchy title",
   "start": 12.0,
   "end": 48.0,
   "reason": "why this moment is engaging",
   "captions": [
    {{"start": 12.0, "end": 14.2, "text": "spoken words or concise accurate caption"}}
   ]
  }}
 ]
}}
Use timestamps in seconds from the start of the ORIGINAL video. Captions must be concise and only include words you can confidently hear/understand. If exact speech is unclear, use short descriptive captions instead of inventing dialogue. Keep clips within the requested duration. Return fewer clips if needed.
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[uploaded, prompt],
        config=types.GenerateContentConfig(temperature=0.2, response_mime_type="application/json"),
    )
    return parse_json(response.text)

def srt_time(seconds):
    ms = max(0, int(round(seconds * 1000)))
    hours, ms = divmod(ms, 3600000)
    minutes, ms = divmod(ms, 60000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"

def write_srt(captions, clip_start, clip_end, srt_path):
    lines = []
    index = 1
    for item in captions or []:
        try:
            start = max(float(item["start"]), clip_start)
            end = min(float(item["end"]), clip_end)
            text = str(item["text"]).strip()
            if end <= start or not text:
                continue
            lines.extend([
                str(index),
                f"{srt_time(start - clip_start)} --> {srt_time(end - clip_start)}",
                text,
                ""
            ])
            index += 1
        except (KeyError, TypeError, ValueError):
            continue
    Path(srt_path).write_text("\n".join(lines), encoding="utf-8")

def render_clip(source, clip, out_path, burn_captions=True):
    start = float(clip["start"])
    end = float(clip["end"])
    duration = end - start
    if duration < 5:
        raise ValueError("AI ne bahut chhota clip diya. Dobara analyze karo.")
    with tempfile.TemporaryDirectory() as temp_dir:
        srt_path = Path(temp_dir) / "captions.srt"
        write_srt(clip.get("captions", []), start, end, srt_path)
        has_subtitles = burn_captions and srt_path.stat().st_size > 0
        # Scale-to-fill then center crop to a 9:16 canvas.
        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
        if has_subtitles:
            escaped = str(srt_path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
            vf += f",subtitles='{escaped}':force_style='FontName=Arial,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=100'"
        run_cmd([
            "ffmpeg", "-y", "-ss", str(start), "-i", str(source), "-t", str(duration),
            "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out_path)
        ])

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## ⚙️ Clip settings")
    max_clips = st.slider("Maximum clips", 1, 8, 4)
    clip_length = st.slider("Maximum clip length (seconds)", 20, 90, 45, step=5)
    captions_on = st.toggle("Burn captions into video", value=True)
    st.markdown("---")
    st.caption("Tip: Clear speech and good audio usually produce better captions.")

# ---------- Main workflow ----------
left, right = st.columns([1.25, 0.75], gap="large")
with left:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.subheader("🚀 Create your clips")
    source_mode = st.radio("Choose video source", ["YouTube link", "Upload video"], horizontal=True)
    youtube_url = ""
    uploaded_file = None
    if source_mode == "YouTube link":
        youtube_url = st.text_input("YouTube video URL", placeholder="https://www.youtube.com/watch?v=...")
        st.caption("Only use videos you own or have permission to download and edit.")
    else:
        uploaded_file = st.file_uploader("Upload a video", type=["mp4", "mov", "mkv", "webm"])
    start_button = st.button("✨ Analyze video & create clips", use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with right:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.subheader("✨ What this version does")
    st.write("• AI highlight selection")
    st.write("• Vertical 9:16 video export")
    st.write("• AI-generated caption overlays")
    st.write("• MP4 preview and download")
    st.caption("Face tracking, animated word-by-word captions, viral scoring and saved clip history are planned next upgrades—not included in this first working version.")
    st.markdown('</div>', unsafe_allow_html=True)

api_key = None
try:
    api_key = st.secrets.get("GEMINI_API_KEY", None)
except Exception:
    pass
if not api_key:
    st.info("Pehle Streamlit App → Settings → Secrets mein GEMINI_API_KEY add hona chahiye. API key chat ya GitHub par share mat karna.")

if start_button:
    if not api_key:
        st.error("Gemini API key nahi mili. Streamlit Secrets mein GEMINI_API_KEY check karo.")
    elif source_mode == "YouTube link" and not youtube_url.strip():
        st.warning("YouTube URL paste karo.")
    elif source_mode == "Upload video" and uploaded_file is None:
        st.warning("Pehle video upload karo.")
    else:
        with tempfile.TemporaryDirectory() as work_dir:
            try:
                progress = st.progress(0, text="Video ready ki ja rahi hai...")
                if source_mode == "Upload video":
                    source_path = Path(work_dir) / uploaded_file.name
                    source_path.write_bytes(uploaded_file.getbuffer())
                else:
                    source_path = download_youtube(youtube_url.strip(), work_dir)
                if source_path.stat().st_size < 10000:
                    raise RuntimeError("Video file empty ya bahut chhoti hai.")
                duration = get_duration(source_path)
                progress.progress(25, text="AI video ke highlights dhoondh raha hai...")
                result = analyze_video(source_path, api_key, max_clips, clip_length)
                clips = result.get("clips", [])
                if not clips:
                    raise RuntimeError("AI ko suitable highlights nahi mile. Dusri video try karo.")
                valid_clips = []
                for item in clips:
                    try:
                        start, end = float(item["start"]), float(item["end"])
                        if 0 <= start < end <= duration and end - start >= 5:
                            valid_clips.append(item)
                    except (KeyError, TypeError, ValueError):
                        continue
                if not valid_clips:
                    raise RuntimeError("AI ke timestamps valid nahi the. Dobara try karo.")
                st.session_state["deepclip_results"] = []
                progress.progress(45, text="Vertical clips render ho rahe hain...")
                for index, clip in enumerate(valid_clips[:max_clips], start=1):
                    output_path = Path(work_dir) / f"deepclip_{index}.mp4"
                    render_clip(source_path, clip, output_path, captions_on)
                    st.session_state["deepclip_results"].append({
                        "title": str(clip.get("title", f"Clip {index}")),
                        "reason": str(clip.get("reason", "")),
                        "bytes": output_path.read_bytes(),
                        "filename": f"DeepCliping_Short_{index}.mp4",
                        "start": float(clip["start"]),
                        "end": float(clip["end"]),
                    })
                    progress.progress(45 + int(index / len(valid_clips[:max_clips]) * 50),
                                      text=f"Clip {index} ready...")
                progress.progress(100, text="Done! Tumhare clips ready hain.")
                st.success(f"{len(st.session_state['deepclip_results'])} clips ready!")
            except Exception as exc:
                st.error(f"Processing error: {exc}")
                st.caption("Agar YouTube link fail ho, usi video ko MP4 ke roop mein upload karke test karo. Private, age-restricted ya blocked videos supported nahi ho sakte.")

if st.session_state.get("deepclip_results"):
    st.markdown("## 🎉 Your generated clips")
    for index, clip in enumerate(st.session_state["deepclip_results"], start=1):
        with st.container(border=True):
            st.markdown(f"### {index}. {clip['title']}")
            st.caption(f"{clip['start']:.1f}s – {clip['end']:.1f}s  ·  {clip['reason']}")
            st.video(clip["bytes"])
            st.download_button(
                "⬇️ Download MP4",
                data=clip["bytes"],
                file_name=clip["filename"],
                mime="video/mp4",
                key=f"download_{index}",
                use_container_width=True,
            )

st.markdown("---")
st.caption("DeepCliping AI • Built for creators • Use only content you have rights to process.")

ffmpeg

streamlit>=1.40.0
yt-dlp>=2025.1.15
google-genai>=1.0.0

