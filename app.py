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
