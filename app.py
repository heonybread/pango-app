import streamlit as st
import socket
import sys

# Windows Socket Stability Patch (WinError 10014 Fix)
if sys.platform == "win32":
    # Patch socket.bind
    _orig_bind = socket.socket.bind
    def _patched_bind(self, address):
        if isinstance(address, tuple) and (address[0] == "" or address[0] is None):
            address = ("127.0.0.1", address[1])
        try:
            return _orig_bind(self, address)
        except OSError as e:
            if getattr(e, 'winerror', None) == 10014 and isinstance(address, tuple):
                return _orig_bind(self, ("127.0.0.1", address[1]))
            raise
    socket.socket.bind = _patched_bind

    # Patch socket.listen (this is where tornado's bind_sockets actually crashes)
    _orig_listen = socket.socket.listen
    def _patched_listen(self, backlog=None):
        try:
            if backlog is None:
                return _orig_listen(self)
            return _orig_listen(self, backlog)
        except OSError as e:
            if getattr(e, 'winerror', None) == 10014:
                try:
                    return _orig_listen(self, 0)
                except OSError:
                    return _orig_listen(self)
            raise
    socket.socket.listen = _patched_listen

import pandas as pd
from datetime import datetime
import db
import utils
import os
import shutil
import importlib
import socket
import streamlit.components.v1 as components
import storage
import config_manager
import ar_vocab_ui
import claw_game_ui
import gugudan_game_ui
import kids_game_ui
import typing_game_ui
import weekly_planner_ui
import elementary_english_ui

# Ensure all modules are up to date (forces reload on every script run)
importlib.reload(storage)
importlib.reload(db)
importlib.reload(config_manager)
importlib.reload(utils)
importlib.reload(ar_vocab_ui)
importlib.reload(claw_game_ui)
importlib.reload(gugudan_game_ui)
importlib.reload(kids_game_ui)
importlib.reload(typing_game_ui)
importlib.reload(weekly_planner_ui)
importlib.reload(elementary_english_ui)
import time
import io
import zipfile

# Persistent Upload Directory
UPLOAD_TEMP_DIR = "temp_ocr_uploads"
if not os.path.exists(UPLOAD_TEMP_DIR):
    os.makedirs(UPLOAD_TEMP_DIR)

def create_mobile_zip():
    """Create a ZIP file of the mobile app source code in memory."""
    buf = io.BytesIO()
    mobile_dir = "mobile"
    if os.path.exists(mobile_dir):
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(mobile_dir):
                for file in files:
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, mobile_dir)
                    zf.write(full_path, arcname=rel_path)
    buf.seek(0)
    return buf.getvalue()

def get_cached_photos():
    """Load binary photo data from the local cache folder."""
    photos = []
    if os.path.exists(UPLOAD_TEMP_DIR):
        # Sort by filename (timestamp) to maintain order
        files = sorted(os.listdir(UPLOAD_TEMP_DIR))
        for f in files:
            if f.endswith((".png", ".jpg", ".jpeg")):
                with open(os.path.join(UPLOAD_TEMP_DIR, f), "rb") as file:
                    photos.append(file.read()) # Store as bytes
    return photos

def save_photos_to_cache(uploaded_files):
    """Save uploaded files to local disk for cross-session persistence."""
    # DO NOT wipe old cache here (cumulative to prevent data loss on flicker)
    if uploaded_files:
        ts = int(time.time() * 1000)
        for i, f in enumerate(uploaded_files):
            ext = f.name.split(".")[-1] if "." in f.name else "png"
            # Unique name to prevent overwriting
            path = os.path.join(UPLOAD_TEMP_DIR, f"photo_{ts}_{i}.{ext}")
            with open(path, "wb") as file:
                file.write(f.getvalue())

def clear_cache():
    """Wipe the local cache folder."""
    if os.path.exists(UPLOAD_TEMP_DIR):
        for f in os.listdir(UPLOAD_TEMP_DIR):
            try:
                os.remove(os.path.join(UPLOAD_TEMP_DIR, f))
            except:
                pass

def sync_uploads_to_disk():
    """Immediately check for uploads in session state and persist to disk."""
    if "ocr_file_uploader" in st.session_state and st.session_state.ocr_file_uploader:
        # Check if we already processed this set of files to avoid infinite loops/duplicates
        last_processed = st.session_state.get('last_processed_files', [])
        current_names = [f.name for f in st.session_state.ocr_file_uploader]
        
        if last_processed != current_names:
            save_photos_to_cache(st.session_state.ocr_file_uploader)
            st.session_state.last_processed_files = current_names
            # Small toast to confirm to user on mobile
            st.toast("📷 사진이 서버에 안전하게 보관되었습니다.", icon="✅")

# Initialize and sync uploads at top-level
if "manual_input_rows" not in st.session_state:
    st.session_state.manual_input_rows = 1
sync_uploads_to_disk()

def get_default_date_index(available_dates):
    """
    Returns the index of the date closest to today in the future.
    If no future dates exist, returns the index of the closest past date (newest past date).
    """
    if not available_dates:
        return 0
    
    today_str = datetime.now().strftime("%Y-%m-%d")
    
    # Filter future or today dates
    future_dates = [d for d in available_dates if d >= today_str]
    if future_dates:
        # Closest future date is the smallest of future dates
        target_date = min(future_dates)
    else:
        # If no future dates, return the newest past date (closest to today)
        target_date = max(available_dates)
        
    try:
        return available_dates.index(target_date)
    except ValueError:
        return 0


def get_local_ip():
    """Returns the local IP address of the machine using a stable hostname lookup to avoid WinError 10014 on Windows."""
    try:
        import socket
        # Stable method: Get IP from hostname
        name = socket.gethostname()
        try:
            # Prefer gethostbyname_ex to avoid single-homed lookup issues
            addrs = socket.gethostbyname_ex(name)[2]
            for addr in addrs:
                if not addr.startswith("127."):
                    return addr
        except:
            pass
        
        # Fallback to simple gethostbyname if _ex fails
        return socket.gethostbyname(name)
    except Exception:
        # Final fallback to standard localhost
        return '127.0.0.1'
import google.generativeai as genai
from PIL import Image

# Config/Resource Cache for AI
@st.cache_resource
def setup_ai(api_key):
    if api_key:
        genai.configure(api_key=api_key)
        # 저비용·고한도 Flash-Lite 모델 우선 사용 (gemini-2.5-flash 무료 20회/일 한도 초과 방지)
        return genai.GenerativeModel("gemini-3.1-flash-lite-preview")
    return None

LOCAL_KIDS_HINTS = utils.LOCAL_KIDS_HINTS

LOCAL_PHONICS_MAP = {
    "beat": [
        {"chunk": "B", "sound_ko": "ㅂ", "phonics_desc": "B는 두 입술을 가볍게 닫았다 떼며 [b](브) 소리를 내요!"},
        {"chunk": "ea", "sound_ko": "이-", "phonics_desc": "모음 e와 a가 다정하게 손을 잡고 길게 [i:](이-) 소리를 내요!"},
        {"chunk": "t", "sound_ko": "트", "phonics_desc": "T는 혀끝을 윗니 뒤쪽 잇몸에 댔다 떼며 바람을 뿜듯 [t](트) 소리를 내요!"}
    ],
    "bow": [
        {"chunk": "B", "sound_ko": "ㅂ", "phonics_desc": "B는 입술을 모았다가 떼며 [b](브) 소리를 내요!"},
        {"chunk": "ow", "sound_ko": "아우", "phonics_desc": "o와 w가 만나 입을 크게 벌렸다가 둥글게 오므리며 [aʊ](아우) 소리를 내요!"}
    ],
    "clap": [
        {"chunk": "C", "sound_ko": "ㅋ", "phonics_desc": "C는 목구멍 뒤쪽에서 공기를 쉭 터뜨리며 건조한 [k](크/크) 소리를 내요!"},
        {"chunk": "l", "sound_ko": "ㄹ", "phonics_desc": "L은 혀끝을 윗니 안쪽에 꼭 붙이면서 부드럽게 [l](을ㄹ) 소리를 내요!"},
        {"chunk": "a", "sound_ko": "애", "phonics_desc": "A는 입을 아래로 크고 넓게 벌리면서 맑게 [æ](애) 소리를 내요!"},
        {"chunk": "p", "sound_ko": "프", "phonics_desc": "P는 두 입술을 다물었다가 팍 터뜨리는 바람 소리로 [p](프) 소리를 내요!"}
    ],
    "hum": [
        {"chunk": "H", "sound_ko": "ㅎ", "phonics_desc": "H는 입을 편히 벌리고 목구멍에서 한숨을 포옥 쉬듯 [h](흐) 소리를 내요!"},
        {"chunk": "u", "sound_ko": "어", "phonics_desc": "U는 턱을 툭 내리고 입을 짧게 벌려 편안한 단모음 [ʌ](어) 소리를 내요!"},
        {"chunk": "m", "sound_ko": "음", "phonics_desc": "M은 두 입술을 꾹 닫고 코로 소리를 울리며 [m](음-) 소리를 내요!"}
    ],
    "note": [
        {"chunk": "N", "sound_ko": "ㄴ", "phonics_desc": "N은 혀끝을 입천장 넓은 곳에 대고 콧소리를 섞어 [n](느) 소리를 내요!"},
        {"chunk": "o", "sound_ko": "오우", "phonics_desc": "끝에 있는 마법사 e의 힘으로 자기 이름 소리 그대로인 장모음 [oʊ](오우) 소리가 나요!"},
        {"chunk": "t", "sound_ko": "트", "phonics_desc": "T는 혀끝을 강하게 튕기며 [t](트) 소리를 냅니다."},
        {"chunk": "e", "sound_ko": "무음", "phonics_desc": "단어 맨 끝에 있는 e는 '소리 없는 마법의 e(Silent E)'라 소리가 나지 않고 앞 모음 소리만 바꿔줘요!"}
    ],
    "audience": [
        {"chunk": "au", "sound_ko": "아-", "phonics_desc": "a와 u가 만나 길게 입을 벌리며 [ɔ:](아-) 소리를 내요!"},
        {"chunk": "di", "sound_ko": "디", "phonics_desc": "D[ㄷ] 소리와 단모음 i[이]가 만나 [di](디) 소리가 납니다."},
        {"chunk": "ence", "sound_ko": "언스", "phonics_desc": "e와 n이 만나 [언], c와 e가 만나 [스] 소리가 나며 [언스]로 발음돼요!"}
    ],
    "recital": [
        {"chunk": "re", "sound_ko": "리", "phonics_desc": "R[ㄹ] 소리와 e[이]가 합쳐져서 [ri](리) 소리를 내요!"},
        {"chunk": "ci", "sound_ko": "사이", "phonics_desc": "C가 모음 i 앞에서 [s] 소리로 변해 i와 만나 [saɪ](사이) 소리를 내요!"},
        {"chunk": "tal", "sound_ko": "틀", "phonics_desc": "t[트] 소리와 a, l[을]이 빠르게 만나 가볍게 [təl](틀) 소리가 납니다."}
    ],
    "tune": [
        {"chunk": "t", "sound_ko": "트", "phonics_desc": "T는 혀끝을 잇몸에 튕겨 [t](트) 소리를 냅니다."},
        {"chunk": "u", "sound_ko": "유", "phonics_desc": "단어 끝 e의 마법으로 u가 자기 알파벳 이름 소리인 [ju:](유) 장모음 소리를 내요!"},
        {"chunk": "ne", "sound_ko": "ㄴ", "phonics_desc": "n은 받침 [ㄴ] 소리를 내고, 맨 끝 e는 소리를 내지 않는 묵음이에요!"}
    ],
    "vibration": [
        {"chunk": "vi", "sound_ko": "바이", "phonics_desc": "V[ㅂ] 소리와 i[아이]가 만나 [vaɪ](바이) 소리를 냅니다."},
        {"chunk": "bra", "sound_ko": "브레이", "phonics_desc": "b[ㅂ] + r[ㄹ] 소리에 a가 장모음 [eɪ](에이)로 읽혀 [breɪ](브레이) 소리가 납니다."},
        {"chunk": "tion", "sound_ko": "션", "phonics_desc": "t-i-o-n이 모여 하나의 덩어리로 [ʃən](션) 소리를 냅니다."}
    ]
}

def generate_fallback_phonics_guide(word):
    """
    AI 응답 실패 시 또는 등록되지 않은 단어들에 대한 고품질 파닉스 소리 조합 가이드 생성
    """
    if not word:
        return "소리를 들으며 알파벳을 차근차근 조립해 보아요! ✨"
    w_lower = word.lower().strip()
    first_char = w_lower[0].upper()
    first_char_map = {
        'A': '애', 'B': 'ㅂ(브)', 'C': 'ㅋ(크)', 'D': 'ㄷ(드)', 'E': '에',
        'F': 'ㅍ(프)', 'G': 'ㄱ(그)', 'H': 'ㅎ(흐)', 'I': '이', 'J': 'ㅈ(즈)',
        'K': 'ㅋ(크)', 'L': 'ㄹ(을)', 'M': 'ㅁ(음)', 'N': 'ㄴ(느)', 'O': '아/오',
        'P': 'ㅍ(프)', 'Q': '쿠', 'R': 'ㄹ(르)', 'S': 'ㅅ(스)', 'T': 'ㅌ(트)',
        'U': '어', 'V': 'ㅂ(브)', 'W': '우', 'X': '크스', 'Y': '이/야', 'Z': 'ㅈ(즈)'
    }
    char_sound = first_char_map.get(first_char, '소리')
    return f"이 단어는 첫 글자 '{first_char}'가 [{char_sound}] 소리를 내며 시작해요! 상단의 🔊 단어 소리 듣기 버튼을 누르고 원어민 성우의 목소리를 집중해서 들으면서 전체 소리의 결합 원리를 귀로 따라가며 조립해 보세요! ✨"

# Session State Initialization (Keep at top for robustness)
init_vars = {
    'test_started': False,
    'current_index': 0,
    'user_answers': [],
    'test_data': [],
    'manual_input_rows': 1,
    'answer_revealed': False,
    'show_feedback': False,
    'is_correct': False,
    'feedback_idx': -1,
    'menu_selection': "주간 계획표",
    'selected_test_date_str': "",
    'show_add_tabs': False,
    'handwriting_mode': False,
    'ocr_result': "",
    'show_date_modal': False,
    'last_calendar_click': "",
    'photos_ready': [],
    'history_detail_record': None,
    'coin_unlocked': False,
    'hearts': 3,  # 게임형 라이프 시스템
    'show_coin_alert': False,
    'coin_alert_msg': "",
    'paper_manual_grading': False,
    'paper_manual_results': {},
    'incorrect_practice_mode': False,
    'incorrect_practice_idx': 0,
    'incorrect_practice_date': None, # New: track which date is being practiced
}
for var, val in init_vars.items():
    if var not in st.session_state:
        st.session_state[var] = val


# 업로드 감지 및 디스크 동기화 (최상단 실행 - 리셋 대비 2중 안전장치)
sync_uploads_to_disk()


# Dialog Definitions
@st.dialog("🔔 적용 결과 알림")
def coin_alert_modal(msg):
    st.markdown(f"#### {msg}")
    st.markdown("---")
    if st.button("확인", width='stretch', type="primary"):
        st.session_state.show_coin_alert = False
        st.rerun()

@st.dialog("📅 날짜 작업 선택")
def date_action_modal(sel_date):
    # Re-fetch data within the dialog scope to ensure freshness
    from db import get_test_metadata, get_available_dates, save_test_metadata
    
    available_dates = get_available_dates()
    meta = get_test_metadata(sel_date)
    has_data = sel_date in available_dates
    
    st.markdown(f"**선택된 날짜:** {sel_date} " + ("`(데이터 있음 📘)`" if has_data else "`(데이터 없음)`"))
    st.markdown("---")
    
    st.subheader("📝 일정 및 시험 범위 입력")
    col_input, col_btn = st.columns([3, 1])
    with col_input:
        new_scope = st.text_input("시험 범위 (예: Day 1-3)", value=meta.get("scope", ""), label_visibility="collapsed", placeholder="시험 범위 입력...", key=f"modal_scope_input_{sel_date}")
    with col_btn:
        if st.button("저장 💾", type="primary", width='stretch'):
            save_test_metadata(sel_date, {"scope": new_scope})
            st.session_state.show_date_modal = False
            st.rerun()
            
    st.markdown("---")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("➕ 단어 데이터 추가", width='stretch', type="secondary"):
            st.session_state.calendar_action = "add_words"
            st.session_state.show_date_modal = False
            st.rerun()
    with col2:
        if st.button("🚀 스케줄/시험 시작", width='stretch', type="primary"):
            st.session_state.selected_test_date_str = sel_date
            st.session_state.menu_selection = "시험 보기"
            st.session_state.answer_revealed = False
            st.session_state.hint_requested = False
            st.session_state.calendar_action = None
            st.session_state.show_date_modal = False
            st.rerun()

# Page Config
st.set_page_config(
    page_title="PANGO",
    layout="wide",
    page_icon="static/pango_icon_192.png"
)

# ── 클라우드 배포용 가족 비밀번호 잠금 (Secrets에 APP_PASSWORD 설정 시에만 활성화) ──
_app_pw = storage.get_secret("APP_PASSWORD", "")
if _app_pw and not st.session_state.get("pango_app_unlocked", False):
    st.markdown(
        """
        <div style="max-width:400px;margin:64px auto 18px auto;text-align:center;
                    background:linear-gradient(135deg,#E6F9FB 0%,#F3F0FF 100%);
                    border:2px solid #B4ECF2;border-radius:22px;padding:28px 24px;">
          <div style="font-size:2rem;font-weight:900;color:#0EA5B7;margin-bottom:4px;">PANGO</div>
          <div style="font-size:0.92rem;font-weight:700;color:#516B7A;">배우면 팡! 성장하면 고고!</div>
          <div style="font-size:0.86rem;color:#64748B;margin-top:10px;">가족 비밀번호를 입력해 주세요 🔒</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, _col_pw, _ = st.columns([1.2, 1.6, 1.2])
    with _col_pw:
        with st.form("pango_app_gate_form"):
            _entered = st.text_input("비밀번호", type="password", placeholder="비밀번호 입력", label_visibility="collapsed")
            if st.form_submit_button("🔓 입장하기", type="primary", use_container_width=True):
                if _entered == _app_pw:
                    st.session_state.pango_app_unlocked = True
                    st.rerun()
                else:
                    st.error("비밀번호가 맞지 않습니다.")
    st.stop()

# Render Global Notifications
if st.session_state.get("show_coin_alert", False):
    coin_alert_modal(st.session_state.get("coin_alert_msg", ""))

# 파친코 슬롯 리워드 트리거
# (Now handled directly in quiz loop using CSS overlay for maximum reliability)

# Custom CSS — PANGO Brand Design System
st.markdown("""
    <style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');

    :root {
        --pango-key: #0EA5B7;
        --pango-key-deep: #0B8496;
        --pango-key-soft: #E6F9FB;
        --pango-key-border: #B4ECF2;
        --pango-violet: #7C6BF0;
        --pango-violet-soft: #F3F0FF;
        --pango-violet-border: #D9D2FF;
        --pango-mint: #2EC486;
        --pango-mint-soft: #ECFDF5;
        --pango-mint-border: #A7F3D0;
        --pango-amber: #FF9F2E;
        --pango-amber-soft: #FFF7ED;
        --pango-amber-border: #FED7AA;
        --pango-ink: #0F2937;
        --pango-muted: #516B7A;
        --pango-bg: #F3FAFB;
        --pango-surface: #FFFFFF;
        --pango-line: #D6ECEF;
    }

    html, body, [class*="css"] {
        font-family: 'Pretendard', 'Apple SD Gothic Neo', 'Malgun Gothic', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--pango-ink);
    }

    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(circle at 6% 4%, rgba(96, 219, 242, 0.14) 0%, transparent 34%),
            radial-gradient(circle at 94% 6%, rgba(124, 107, 240, 0.10) 0%, transparent 32%),
            radial-gradient(circle at 86% 92%, rgba(165, 221, 138, 0.12) 0%, transparent 34%),
            var(--pango-bg) !important;
        min-height: 100vh;
    }

    [data-testid="stHeader"] {
        background: rgba(243, 250, 251, 0.78) !important;
        backdrop-filter: blur(10px);
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #EBF8FA 0%, #F4F7FF 58%, #EEFBF5 100%) !important;
        border-right: 1.5px solid var(--pango-line) !important;
    }

    [data-testid="stSidebar"][aria-expanded="true"] {
        min-width: 270px !important;
        width: 270px !important;
        max-width: 82vw !important;
    }

    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        scrollbar-gutter: auto !important;
        padding-left: 22px !important;
        padding-right: 22px !important;
    }

    [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        padding-left: 0 !important;
        padding-right: 0 !important;
    }

    [data-testid="stSidebar"] div.stButton > button {
        padding-left: 0.35rem !important;
        padding-right: 0.35rem !important;
        overflow: hidden !important;
    }

    [data-testid="stSidebar"] div.stButton > button p {
        white-space: nowrap !important;
        font-size: 0.88rem !important;
    }

    [data-testid="stSidebar"] [data-testid="stHorizontalBlock"] {
        gap: 0.4rem !important;
    }

    [data-testid="stSidebar"] hr {
        border-color: var(--pango-line) !important;
        margin: 14px 0 !important;
    }

    .main {
        background: transparent;
        min-height: 100vh;
    }

    [data-testid="stMainBlockContainer"],
    .main .block-container {
        padding-top: 2.2rem !important;
        padding-left: 22px !important;
        padding-right: 22px !important;
        max-width: 100% !important;
    }

    h1 {
        color: var(--pango-ink) !important;
        text-align: center;
        font-family: 'Pretendard', 'Inter', sans-serif !important;
        font-weight: 900 !important;
        letter-spacing: -0.6px !important;
        padding-top: 0.2rem !important;
        margin-top: 0 !important;
        padding-bottom: 0.55rem !important;
    }
    h2, h3 {
        color: var(--pango-ink) !important;
        font-weight: 800 !important;
        letter-spacing: -0.3px !important;
    }

    /* ── PANGO Unified Buttons ── */
    div.stButton > button,
    div.stDownloadButton > button,
    div.stLinkButton > a,
    div.stFormSubmitButton > button {
        border-radius: 12px !important;
        font-weight: 700 !important;
        letter-spacing: -0.2px !important;
        transition: all 0.18s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }

    div.stButton > button[kind="primary"],
    div.stButton > button[data-testid="baseButton-primary"],
    div.stFormSubmitButton > button[kind="primary"],
    div.stFormSubmitButton > button[data-testid="baseButton-primary"],
    div.stLinkButton > a[kind="primary"] {
        background: linear-gradient(135deg, var(--pango-key) 0%, var(--pango-mint) 100%) !important;
        color: #FFFFFF !important;
        font-weight: 800 !important;
        border: none !important;
        box-shadow: 0 4px 14px rgba(14, 165, 183, 0.26) !important;
    }
    div.stButton > button[kind="primary"] *,
    div.stButton > button[data-testid="baseButton-primary"] *,
    div.stFormSubmitButton > button[kind="primary"] *,
    div.stFormSubmitButton > button[data-testid="baseButton-primary"] *,
    div.stLinkButton > a[kind="primary"] * {
        color: #FFFFFF !important;
        font-weight: 800 !important;
    }
    div.stButton > button[kind="primary"]:hover,
    div.stButton > button[data-testid="baseButton-primary"]:hover,
    div.stFormSubmitButton > button[kind="primary"]:hover,
    div.stFormSubmitButton > button[data-testid="baseButton-primary"]:hover,
    div.stLinkButton > a[kind="primary"]:hover {
        background: linear-gradient(135deg, var(--pango-key-deep) 0%, #22B076 100%) !important;
        color: #FFFFFF !important;
        font-weight: 800 !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 18px rgba(14, 165, 183, 0.34) !important;
    }
    div.stButton > button[kind="primary"]:hover *,
    div.stButton > button[data-testid="baseButton-primary"]:hover *,
    div.stFormSubmitButton > button[kind="primary"]:hover *,
    div.stFormSubmitButton > button[data-testid="baseButton-primary"]:hover *,
    div.stLinkButton > a[kind="primary"]:hover * {
        color: #FFFFFF !important;
        font-weight: 800 !important;
    }

    div.stButton > button[kind="secondary"],
    div.stButton > button[data-testid="baseButton-secondary"],
    div.stDownloadButton > button,
    div.stLinkButton > a[kind="secondary"] {
        background: var(--pango-surface) !important;
        color: var(--pango-ink) !important;
        border: 1.5px solid #CFE8EC !important;
        box-shadow: 0 2px 6px rgba(15, 41, 55, 0.04) !important;
    }
    div.stButton > button[kind="secondary"]:hover,
    div.stButton > button[data-testid="baseButton-secondary"]:hover,
    div.stDownloadButton > button:hover,
    div.stLinkButton > a[kind="secondary"]:hover {
        background: var(--pango-key-soft) !important;
        border-color: var(--pango-key) !important;
        color: var(--pango-key-deep) !important;
        transform: translateY(-1px) !important;
    }

    /* ── PANGO Cards: Metrics, Expanders, Containers, Inputs, Tabs ── */
    div[data-testid="stMetric"] {
        background: var(--pango-surface) !important;
        border: 1.5px solid var(--pango-line) !important;
        border-radius: 16px !important;
        padding: 14px 18px !important;
        box-shadow: 0 4px 14px rgba(15, 41, 55, 0.045) !important;
    }
    div[data-testid="stMetricLabel"] {
        color: var(--pango-muted) !important;
        font-weight: 700 !important;
    }
    div[data-testid="stMetricValue"] {
        color: var(--pango-ink) !important;
        font-weight: 900 !important;
    }

    div[data-testid="stExpander"] {
        background: var(--pango-surface) !important;
        border: 1.5px solid var(--pango-line) !important;
        border-radius: 15px !important;
        box-shadow: 0 2px 10px rgba(15, 41, 55, 0.035) !important;
        overflow: hidden;
    }
    div[data-testid="stExpander"] summary:hover {
        background: var(--pango-key-soft) !important;
        color: var(--pango-key-deep) !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 16px !important;
        border-color: var(--pango-line) !important;
        background: rgba(255, 255, 255, 0.88) !important;
    }

    div[data-testid="stAlert"] {
        border-radius: 14px !important;
        border-width: 1.5px !important;
    }

    div[data-testid="stTabs"] button[role="tab"] {
        border-radius: 10px 10px 0 0 !important;
        font-weight: 700 !important;
        color: var(--pango-muted) !important;
    }
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: var(--pango-key-deep) !important;
    }

    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div,
    textarea {
        border-radius: 11px !important;
        border-color: #CBE5E9 !important;
        background-color: #FFFFFF !important;
    }
    div[data-baseweb="input"] > div:focus-within,
    div[data-baseweb="select"] > div:focus-within,
    textarea:focus {
        border-color: var(--pango-key) !important;
        box-shadow: 0 0 0 3px rgba(14, 165, 183, 0.16) !important;
    }

    .example-container {
        text-align: center;
        padding: 40px;
        background: linear-gradient(180deg, #FFFFFF 0%, #F7FDFD 100%);
        border: 2px solid var(--pango-key-border);
        border-radius: 22px;
        box-shadow: 0 8px 24px rgba(14, 165, 183, 0.08);
        margin-bottom: 20px;
    }
    
    /* Hide the scramble bridge receiver text inputs visually while preserving DOM functionality */
    div[data-testid="stTextInput"]:has(input[aria-label="TEST_SCRAMBLE_INPUT_RECEIVER"]),
    div[data-testid="stTextInput"]:has(input[aria-label="KIDS_SCRAMBLE_INPUT_RECEIVER"]) {
        position: absolute !important;
        opacity: 0 !important;
        width: 1px !important;
        height: 1px !important;
        overflow: hidden !important;
        left: -9999px !important;
        margin: 0px !important;
        padding: 0px !important;
    }
    
    /* --- [Minecraft Pixel Font] --- */
    @import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap');

    /* --- [Minecraft Heart HUD - Fixed Top Right] --- */
    .mc-heart-hud {
        position: fixed;
        top: 60px;
        right: 20px;
        z-index: 99999;
        display: flex;
        gap: 6px;
        background: rgba(0,0,0,0.6);
        padding: 8px 12px;
        border: 3px solid #555;
        border-bottom: 3px solid #222;
        border-right: 3px solid #222;
        image-rendering: pixelated;
    }
    .mc-heart {
        font-size: 22px;
        filter: drop-shadow(2px 2px 0px #000);
        transition: transform 0.1s;
    }
    .mc-heart-empty {
        font-size: 22px;
        filter: grayscale(1) opacity(0.35);
    }
    .mc-heart.lose {
        animation: mc-lose-heart 0.4s ease forwards;
    }
    @keyframes mc-lose-heart {
        0% { transform: scale(1.4); filter: drop-shadow(0 0 6px red); }
        100% { transform: scale(0); opacity: 0; }
    }

    /* --- [Minecraft Try Again Overlay] --- */
    .mc-try-again-overlay {
        position: fixed;
        top: 0; left: 0;
        width: 100%; height: 100%;
        background: rgba(0,0,0,0.75);
        z-index: 99998;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        animation: mc-overlay-fadein 0.1s ease, mc-overlay-fadeout 0.4s ease 1.4s forwards;
        pointer-events: none;
    }
    .mc-try-again-box {
        background: #3c3c3c;
        border: 4px solid #888;
        border-bottom-color: #222;
        border-right-color: #222;
        padding: 30px 50px;
        text-align: center;
    }
    .mc-try-again-text {
        font-family: 'Press Start 2P', monospace;
        font-size: 2.2rem;
        color: #ff5555;
        text-shadow: 3px 3px 0px #000, -1px -1px 0 #000;
        letter-spacing: 2px;
        animation: mc-text-bounce 0.3s ease;
    }
    .mc-try-again-sub {
        font-family: 'Press Start 2P', monospace;
        font-size: 0.8rem;
        color: #aaaaaa;
        margin-top: 15px;
        text-shadow: 1px 1px 0 #000;
    }
    @keyframes mc-text-bounce {
        0% { transform: scale(0.5); }
        70% { transform: scale(1.1); }
        100% { transform: scale(1); }
    }
    @keyframes mc-overlay-fadein {
        from { opacity: 0; } to { opacity: 1; }
    }
    @keyframes mc-overlay-fadeout {
        from { opacity: 1; } to { opacity: 0; visibility: hidden; }
    }

    /* --- [Premium 3-Reel Slot Machine] --- */
    .slot-machine-3reel {
        display: flex;
        gap: 10px;
        background: #222;
        padding: 15px;
        border: 8px solid gold;
        border-radius: 20px;
        box-shadow: 0 0 40px rgba(255,215,0,0.5);
        margin-bottom: 15px;
    }
    .reel-window {
        width: 80px;
        height: 100px;
        background: #000;
        border-radius: 10px;
        overflow: hidden;
        position: relative;
        border: 2px solid #444;
    }
    .reel-strip {
        position: absolute;
        width: 100%;
        display: flex;
        flex-direction: column;
        align-items: center;
    }
    .reel-item {
        font-size: 50px;
        height: 100px;
        line-height: 100px;
        font-weight: 900;
        color: gold;
        text-shadow: 0 0 10px gold;
    }
    
    /* Sequential Reel Animations - Slowed down for drama */
    .reel-1 { animation: slot-spin-1 3.0s cubic-bezier(0.45, 0.05, 0.55, 0.95) forwards; }
    .reel-2 { animation: slot-spin-2 4.0s cubic-bezier(0.45, 0.05, 0.55, 0.95) forwards; }
    .reel-3 { animation: slot-spin-3 5.0s cubic-bezier(0.45, 0.05, 0.55, 0.95) forwards; }

    @keyframes slot-spin-1 { 0% { transform: translateY(0); } 100% { transform: translateY(-800px); } }
    @keyframes slot-spin-2 { 0% { transform: translateY(0); } 100% { transform: translateY(-800px); } }
    @keyframes slot-spin-3 { 0% { transform: translateY(0); } 100% { transform: translateY(-800px); } }
    .example-text {
        font-size: 2.5rem;
        color: #0F2937;
        font-weight: 600;
        line-height: 1.4;
    }
    .feedback-container {
        text-align: center;
        height: 150px;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 20px;
    }
    .correct-icon {
        font-size: 8rem;
        color: #4CAF50;
        animation: scale-up 0.5s ease;
    }
    .incorrect-icon {
        font-size: 5rem;
        color: #f44336;
        animation: shake 0.5s ease;
    }
    @keyframes scale-up {
        0% { transform: scale(0); }
        100% { transform: scale(1); }
    }
    @keyframes shake {
        0%, 100% { transform: translateX(0); }
        25% { transform: translateX(-10px); }
        75% { transform: translateX(10px); }
    }
    .bottom-input {
        position: fixed;
        bottom: 0;
        left: 0;
        width: 100%;
        background: white;
        padding: 20px;
        box-shadow: 0 -4px 10px rgba(0,0,0,0.1);
        z-index: 1000;
    }
    /* 박수 애니메이션 */
    @keyframes clap {
        0% { transform: scale(1); }
        50% { transform: scale(1.2) rotate(5deg); }
        100% { transform: scale(1); }
    }
    .clap-emoji {
        font-size: 80px;
        display: inline-block;
        animation: clap 0.5s ease-in-out infinite;
    }
    
    /* 격려 애니메이션 */
    @keyframes pulse {
        0% { transform: scale(1); opacity: 1; }
        50% { transform: scale(1.1); opacity: 0.8; }
        100% { transform: scale(1); opacity: 1; }
    }
    .encourage-emoji {
        font-size: 80px;
        display: inline-block;
        animation: pulse 1s ease-in-out infinite;
    }
    
    /* Pixel Art Heart Styles */
    .pixel-heart-container {
        display: flex;
        justify-content: center;
        align-items: center;
        width: 100%;
        height: 100px;
        perspective: 1000px;
    }
    
    .pixel-heart {
        position: relative;
        width: 10px;
        height: 10px;
        background: #dc3545;
        box-shadow: 
            10px 0 #dc3545, 20px 0 #dc3545, 40px 0 #dc3545, 50px 0 #dc3545,
            0 10px #dc3545, 10px 10px #dc3545, 20px 10px #dc3545, 30px 10px #dc3545, 40px 10px #dc3545, 50px 10px #dc3545, 60px 10px #dc3545,
            0 20px #dc3545, 10px 20px #dc3545, 20px 20px #dc3545, 30px 20px #dc3545, 40px 20px #dc3545, 50px 20px #dc3545, 60px 20px #dc3545,
            0 30px #dc3545, 10px 30px #dc3545, 20px 30px #dc3545, 30px 30px #dc3545, 40px 30px #dc3545, 50px 30px #dc3545, 60px 30px #dc3545,
            10px 40px #dc3545, 20px 40px #dc3545, 30px 40px #dc3545, 40px 40px #dc3545, 50px 40px #dc3545,
            20px 50px #dc3545, 30px 50px #dc3545, 40px 50px #dc3545,
            30px 60px #dc3545;
        transform-origin: center center;
        animation: pixel-shatter 1.5s ease-out forwards;
    }
    
    @keyframes pixel-shatter {
        0% { transform: scale(1); opacity: 1; }
        20% { transform: scale(1.2) rotate(10deg); filter: brightness(1.2); }
        40% { transform: scale(1.2) rotate(-10deg); }
        100% { 
            transform: scale(3) rotate(20deg); 
            opacity: 0; 
            filter: blur(15px) saturate(2);
        }
    }
    
    /* Feedback Overlay Auto-Hide */
    .feedback-overlay {
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(255,255,255,0.9);
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        z-index: 100;
        border-radius: 15px;
        animation: overlay-fadeout 5.5s forwards;
        pointer-events: none; /* Let clicks pass through as it fades */
    }
    
    @keyframes overlay-fadeout {
        0% { opacity: 1; pointer-events: auto; }
        80% { opacity: 1; pointer-events: auto; }
        100% { opacity: 0; pointer-events: none; visibility: hidden; }
    }
    
    .shattered-heart {
        display: none; /* Replaced by pixel-heart */
    }

    /* Falling Coins Animation */
    @keyframes coin-fall {
        0% { transform: translateY(-100px) rotate(0deg); opacity: 1; }
        100% { transform: translateY(100vh) rotate(720deg); opacity: 0; }
    }
    .coin-particle {
        position: fixed;
        top: -50px;
        font-size: 2.5rem; /* Slightly larger */
        z-index: 1000000; /* Above everything */
        pointer-events: none;
        animation: coin-fall 4s linear forwards; /* 2s -> 4s */
    }
    
    /* 피드백 오버레이 스타일 */
    .feedback-overlay {
        position: fixed;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        z-index: 9999;
        text-align: center;
        background-color: rgba(255, 255, 255, 0.9);
        padding: 50px;
        border-radius: 30px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
        border: 5px solid #f0f2f6;
        pointer-events: none; /* 클릭 방해 금지 */
    }
    .feedback-icon-large {
        font-size: 150px;
        line-height: 1;
        margin-bottom: 20px;
    }
    
    /* 날짜 배지 스타일 */
    .date-badge {
        display: inline-block;
        padding: 5px 15px;
        margin: 5px;
        background-color: var(--pango-key);
        color: white;
        border-radius: 20px;
        font-weight: bold;
        cursor: pointer;
        transition: all 0.25s ease;
        border: 2px solid var(--pango-key);
    }
    .date-badge:hover {
        background-color: var(--pango-key-soft);
        color: var(--pango-key-deep);
    }
    
    /* Mobile & Tablet Portrait Responsiveness */
    @media (max-width: 1024px) {
        .example-text {
            font-size: 1.2rem !important; /* Reduced from 1.5rem */
        }
        .example-container {
            position: fixed !important;
            bottom: 85px !important; /* Above the fixed form */
            left: 0 !important;
            width: 100% !important;
            background: white !important;
            z-index: 999 !important;
            padding: 15px !important; /* Slightly more compact */
            margin-bottom: 0px !important;
            border-radius: 0px !important; /* Flat bottom to match form */
            box-shadow: 0 -2px 10px rgba(0,0,0,0.05) !important;
        }
        .feedback-overlay {
            top: 30% !important; /* 위쪽으로 이동하여 키보드에 가려지지 않게 함 */
            transform: translate(-50%, -30%) !important;
            padding: 30px !important;
            width: 80% !important;
        }
        .feedback-icon-large {
            font-size: 80px !important;
        }
        .clap-emoji, .encourage-emoji {
            font-size: 50px !important;
        }
        h2 {
            font-size: 1.2rem !important;
        }
        /* 모바일/태블릿에서도 사이드바 열기 버튼이 있는 header를 유지 */
        [data-testid="stHeader"] {
            display: flex !important;
            background: rgba(243, 250, 251, 0.88) !important;
        }
        [data-testid="stMainBlockContainer"],
        .main .block-container {
            padding-top: 2.4rem !important;
            padding-left: 22px !important;
            padding-right: 22px !important;
            padding-bottom: 48px !important;
            margin-bottom: 0rem !important;
            max-width: 100% !important;
        }
    }

    @media (max-width: 600px) {
        [data-testid="stMainBlockContainer"],
        .main .block-container {
            padding-top: 2.5rem !important;
            padding-left: 10px !important;
            padding-right: 10px !important;
            padding-bottom: 40px !important;
        }
        h1 {
            font-size: 1.5rem !important;
            padding-bottom: 0.35rem !important;
        }
        div[role="radiogroup"] label {
            padding: 8px 12px !important;
            min-width: auto !important;
            font-size: 0.88rem !important;
        }
    }
    
    /* Coin Indicator */
    .coin-indicator {
        position: fixed !important;
        top: 15px !important;
        right: 20px !important;
        background: linear-gradient(135deg, #FF9F2E 0%, #FFB838 100%);
        padding: 6px 16px;
        border-radius: 999px;
        box-shadow: 0 6px 18px rgba(255, 159, 46, 0.34) !important;
        color: white;
        font-weight: 800;
        z-index: 999999 !important; /* Maximized priority */
        display: flex;
        align-items: center;
        gap: 8px;
        border: 2px solid rgba(255,255,255,0.65);
        font-family: 'Pretendard', 'Inter', sans-serif;
    }
    @media (max-width: 600px) {
        /* Coin Indicator Mobile Stability */
        .coin-indicator {
            top: 10px !important;
            right: 10px !important;
            font-size: 0.8rem !important;
            padding: 3px 10px !important;
        }
    }
    .coin-icon {{
        font-size: 1.2rem;
    }}

    /* --- 고급 코인 애니메이션 (Fly & Roll) : CSS Only for 100% Reliability --- */
    /* Pachinko Slot Mode Activated - Fly animation removed for stability */

    @keyframes slot-roll-css {
        0% { transform: translateY(20px); opacity: 0; }
        100% { transform: translateY(0); opacity: 1; }
    }
    
    .coin-indicator span:last-child {
        display: inline-block;
    }
    
    /* Touch-optimized Radio Buttons for Entry Mode */
    [data-testid="stRadio"] > div {
        flex-direction: row !important;
        flex-wrap: wrap !important;
        gap: 10px !important;
    }
    div[role="radiogroup"] label {
        background-color: #ffffff !important;
        padding: 11px 18px !important;
        border-radius: 12px !important;
        border: 1.5px solid #CFE8EC !important;
        box-shadow: 0 2px 6px rgba(15,41,55,0.04) !important;
        cursor: pointer !important;
        min-width: 116px !important;
        text-align: center !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        transition: all 0.18s ease !important;
    }
    div[role="radiogroup"] label:hover {
        border-color: var(--pango-key) !important;
        background-color: var(--pango-key-soft) !important;
    }
    div[role="radiogroup"] label:has(input:checked),
    div[role="radiogroup"] label:has(input:checked):hover {
        background: linear-gradient(135deg, var(--pango-key) 0%, var(--pango-violet) 100%) !important;
        color: #FFFFFF !important;
        font-weight: 800 !important;
        border-color: transparent !important;
        box-shadow: 0 4px 12px rgba(14,165,183,0.28) !important;
    }
    div[role="radiogroup"] label:has(input:checked) *,
    div[role="radiogroup"] label:has(input:checked):hover *,
    div[role="radiogroup"] label:has(input:checked) p,
    div[role="radiogroup"] label:has(input:checked) span {
        color: #FFFFFF !important;
        font-weight: 800 !important;
    }
    div[role="radiogroup"] > label > div:first-child {
        display: none !important; /* Hide circular radio dot */
    }
    /* Hide ONLY 0px inline srcdoc helper iframes (PWA injector, audio) — never custom components like streamlit_calendar */
    div[data-testid="stElementContainer"]:has(iframe[srcdoc][height="0"]) {
        position: absolute !important;
        width: 0 !important;
        height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
        pointer-events: none !important;
    }
    </style>
    """, unsafe_allow_html=True)

# ── 태블릿/모바일 홈 화면 추가(PWA) 아이콘 & 매니페스트 <head> 주입 ──
components.html(
    """
    <script>
    (function() {
      try {
        const doc = window.parent.document;
        const head = doc.head || doc.getElementsByTagName("head")[0];
        if (!head) return;

        const ver = "pango2";
        const base = window.parent.location.origin;

        // 기존 Streamlit 기본 favicon / 오래된 manifest·touch-icon 제거
        head.querySelectorAll(
          'link[rel="icon"], link[rel="shortcut icon"], link[rel="apple-touch-icon"], link[rel="apple-touch-icon-precomposed"], link[rel="manifest"]'
        ).forEach(el => {
          if (el.getAttribute("data-pango-pwa") !== ver) {
            el.remove();
          }
        });

        if (head.getAttribute("data-pango-pwa-ready") === ver) return;
        head.setAttribute("data-pango-pwa-ready", ver);

        function addLink(attrs) {
          const link = doc.createElement("link");
          link.setAttribute("data-pango-pwa", ver);
          for (const [k, v] of Object.entries(attrs)) link.setAttribute(k, v);
          head.appendChild(link);
        }

        function setMeta(name, content) {
          let m = head.querySelector(`meta[name="${name}"]`);
          if (!m) {
            m = doc.createElement("meta");
            m.setAttribute("name", name);
            head.appendChild(m);
          }
          m.setAttribute("content", content);
        }

        addLink({ rel: "manifest", href: `${base}/app/static/manifest.json?v=${ver}` });
        addLink({ rel: "icon", type: "image/png", sizes: "192x192", href: `${base}/app/static/pango_icon_192.png?v=${ver}` });
        addLink({ rel: "icon", type: "image/png", sizes: "512x512", href: `${base}/app/static/pango_icon_512.png?v=${ver}` });
        addLink({ rel: "shortcut icon", type: "image/png", href: `${base}/app/static/pango_icon_192.png?v=${ver}` });
        addLink({ rel: "apple-touch-icon", sizes: "180x180", href: `${base}/app/static/pango_apple_touch_icon.png?v=${ver}` });
        addLink({ rel: "apple-touch-icon-precomposed", sizes: "180x180", href: `${base}/app/static/pango_apple_touch_icon.png?v=${ver}` });

        setMeta("application-name", "PANGO");
        setMeta("apple-mobile-web-app-title", "PANGO");
        setMeta("apple-mobile-web-app-capable", "yes");
        setMeta("mobile-web-app-capable", "yes");
        setMeta("apple-mobile-web-app-status-bar-style", "default");
        setMeta("theme-color", "#0EA5B7");
        setMeta("msapplication-TileImage", `${base}/app/static/pango_icon_192.png?v=${ver}`);
        setMeta("msapplication-TileColor", "#0EA5B7");

        // Service Worker 등록 (지원 환경에서 PWA 설치 향상)
        if ("serviceWorker" in window.parent.navigator) {
          window.parent.navigator.serviceWorker
            .register("/app/static/service-worker.js?v=" + ver)
            .catch(() => {});
        }
      } catch (e) {}
    })();
    </script>
    """,
    height=0,
)


def show_pachinko_animation(new_total):
    """순수 CSS 애니메이션 요소를 삽입하여 보안 환경에서도 완벽히 작동하도록 합니다."""
    import time
    ts = int(time.time() * 1000)
    # 고유 ID를 부여하여 매번 애니메이션이 새로 실행되도록 함
    st.markdown(f'<div id="coin-anim-{ts}" class="reward-coin-css">🪙</div>', unsafe_allow_html=True)

def show_falling_coins():
    """정답 시 화면에 동전이 쏟아지는 효과를 보여줍니다."""
    import random
    coins_html = ""
    # Increased from 15 to 40 for more density
    for i in range(40):
        left = random.randint(0, 100)
        delay = random.uniform(0, 2) # Increased delay range
        duration = random.uniform(2.5, 4.0) # Increased duration range
        coins_html += f'<div class="coin-particle" style="left: {left}%; animation-delay: {delay}s; animation-duration: {duration}s;">🪙</div>'
    st.markdown(coins_html, unsafe_allow_html=True)

def play_sound(sound_url):
    """메인 DOM에 직접 주입하여 브라우저의 오디오 채널을 강제로 엽니다."""
    sound_id = f"audio_{int(time.time() * 1000)}"
    # 브라우저 정책상 '사용자 상호작용'이 필요함. 
    # 이전에 어떤 클릭이라도 있었다면 아래 스크립트가 오디오를 재생할 수 있습니다.
    sound_html = f"""
        <div style="display:none;">
            <audio id="{sound_id}" src="{sound_url}" preload="auto"></audio>
            <script>
                (function() {{
                    const playAudio = () => {{
                        const audio = document.getElementById('{sound_id}');
                        if (audio) {{
                            audio.volume = 0.5;
                            audio.play().catch(e => console.log('Final sound attempt failed:', e));
                        }}
                    }};
                    // 즉시 실행 시도 및 짧은 지연 후 재시도
                    playAudio();
                    setTimeout(playAudio, 100);
                }})();
            </script>
        </div>
    """
    st.markdown(sound_html, unsafe_allow_html=True)

# 🎰 3-Reel 슬롯 머신용 효과음 (네트워크 차단 방지를 위해 안정적인 주소 사용)
B64_JACKPOT_SOUND = "https://www.soundjay.com/misc/sounds/slot-machine-payout-01.mp3"


# ── PANGO 사이드바 로고 (최상단) ─────────────────────────
import base64

def get_img_base64(path):
    try:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except:
        return ""

logo_b64 = get_img_base64("static/pango_logo.png")

# query_params로 홈 이동 처리 (숨김 버튼 불필요)
_qp = st.query_params.to_dict()
if _qp.get("nav") == "home":
    st.query_params.clear()
    st.session_state.menu_selection = "주간 계획표"
    st.session_state.pop("weekly_planner_mount_state", None)
    st.session_state.calendar_action = None
    st.session_state.coin_unlocked = False
    st.session_state.answer_revealed = False
    st.session_state.hint_requested = False
    st.session_state.test_started = False
    st.rerun()

# 사이드바 로고 HTML — onclick 으로 ?nav=home 이동
_logo_img = f'<img class="sb-logo-img" src="data:image/png;base64,{logo_b64}">' if logo_b64 else "🎓"
st.sidebar.markdown(f"""
<style>
#sb-logo-wrap {{
    display: flex;
    align-items: center;
    gap: 12px;
    cursor: pointer;
    padding: 13px 13px;
    background: linear-gradient(135deg, rgba(255,255,255,0.96) 0%, rgba(230,249,251,0.92) 60%, rgba(243,240,255,0.92) 100%);
    border-radius: 18px;
    margin-bottom: 18px;
    user-select: none;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
    border: 1.5px solid #B4ECF2;
    box-shadow: 0 6px 18px rgba(14,165,183,0.12);
}}
#sb-logo-wrap:hover {{
    background: linear-gradient(135deg, #FFFFFF 0%, #E6F9FB 55%, #F3F0FF 100%);
    transform: translateY(-2px);
    border-color: #0EA5B7;
    box-shadow: 0 10px 24px rgba(14,165,183,0.20);
}}
#sb-logo-wrap:active {{
    transform: translateY(0);
}}
.sb-logo-img {{
    width: 56px;
    height: 56px;
    border-radius: 15px;
    object-fit: cover;
    box-shadow: 0 5px 14px rgba(14,165,183,0.24);
    border: 2px solid #FFFFFF;
    flex-shrink: 0;
}}
.sb-title-wrap {{
    display: flex;
    flex-direction: column;
    line-height: 1.15;
}}
.sb-title {{
    font-size: 1.48rem;
    font-weight: 900;
    background: linear-gradient(135deg, #0EA5B7 0%, #2EC486 48%, #7C6BF0 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: 0.5px;
    font-family: 'Pretendard', 'Inter', sans-serif;
    white-space: nowrap;
}}
.sb-subtitle {{
    font-size: 0.72rem;
    font-weight: 700;
    color: #516B7A;
    letter-spacing: -0.3px;
    margin-top: 3px;
    white-space: nowrap;
}}
.sb-sec-hdr {{
    display: flex;
    align-items: center;
    gap: 7px;
    margin: 14px 2px 7px 2px;
    font-size: 0.78rem;
    font-weight: 800;
    color: #516B7A;
    letter-spacing: 0.2px;
}}
.sb-sec-dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
}}
</style>
<a href="?nav=home" target="_self" style="text-decoration:none; color:inherit;">
  <div id="sb-logo-wrap">
    {_logo_img}
    <div class="sb-title-wrap">
      <span class="sb-title">PANGO</span>
      <span class="sb-subtitle">배우면 팡! 성장하면 고고!</span>
    </div>
  </div>
</a>
""", unsafe_allow_html=True)

_cur_menu = st.session_state.menu_selection
_admin_menus = {"데이터 추가", "코인 관리", "환경 설정"}

def _sb_section(label, dot_color):
    st.sidebar.markdown(
        f'<div class="sb-sec-hdr"><span class="sb-sec-dot" style="background:{dot_color};"></span><span>{label}</span></div>',
        unsafe_allow_html=True,
    )

# ── 1. 학습 · 계획 ──────────────────────────────────────────────
_sb_section("학습 · 계획", "#0EA5B7")
if st.sidebar.button("📅 주간 계획표", width="stretch", type="primary" if _cur_menu == "주간 계획표" else "secondary", key="sb_weekly_planner_btn"):
    st.session_state.menu_selection = "주간 계획표"
    st.session_state.test_started = False
    st.session_state.pop("weekly_planner_mount_state", None)
    st.rerun()

if st.sidebar.button("📖 단어 공부", width="stretch", type="primary" if _cur_menu == "단어 공부" else "secondary", key="sb_kids_study_btn"):
    st.session_state.menu_selection = "단어 공부"
    st.session_state.test_started = False
    st.rerun()

if st.sidebar.button("📚 AR 독서 단어장", width="stretch", type="primary" if _cur_menu == "AR 단어장" else "secondary", key="sb_ar_vocab_btn"):
    st.session_state.menu_selection = "AR 단어장"
    st.session_state.test_started = False
    st.rerun()

if st.sidebar.button("📘 초등 영어", width="stretch", type="primary" if _cur_menu == "초등 영어" else "secondary", key="sb_elementary_english_btn"):
    st.session_state.menu_selection = "초등 영어"
    st.session_state.test_started = False
    st.rerun()

# ── 2. 시험 · 복습 ──────────────────────────────────────────────
_sb_section("시험 · 복습", "#2EC486")
col_test1, col_test2 = st.sidebar.columns([1, 1])
with col_test1:
    if st.button("시험 보기", width="stretch", type="primary" if _cur_menu == "시험 보기" else "secondary", key="sb_exam_btn"):
        st.session_state.menu_selection = "시험 보기"
        st.session_state.answer_revealed = False
        st.session_state.hint_requested = False
        st.rerun()
with col_test2:
    if st.button("즉시시험", width="stretch", type="secondary", key="sb_quick_exam_btn"):
        available_dates = db.get_available_dates()
        if available_dates:
            from datetime import datetime
            today = datetime.now()
            def date_diff(d_str):
                try:
                    d = datetime.strptime(d_str, "%Y-%m-%d")
                    return abs((d - today).days)
                except:
                    return 9999

            target_date = min(available_dates, key=date_diff)
            raw_data = db.load_test_data(target_date)

            if isinstance(raw_data, list) and raw_data:
                import random
                random.shuffle(raw_data)
                st.session_state.menu_selection = "시험 보기"
                st.session_state.selected_test_date_str = target_date
                st.session_state.test_data = raw_data
                st.session_state.current_index = 0
                st.session_state.user_answers = []
                st.session_state.test_started = True
                st.session_state.answer_revealed = False
                st.session_state.hint_requested = False
                st.session_state.test_result_saved = False
                st.rerun()
            else:
                st.sidebar.error("데이터 없음")
        else:
            st.sidebar.error("저장된 시험 없음")

col_rev1, col_rev2 = st.sidebar.columns([1, 1])
with col_rev1:
    if st.button("오답 노트", width="stretch", type="primary" if _cur_menu == "오답 노트" else "secondary", key="sb_wrong_note_btn"):
        st.session_state.menu_selection = "오답 노트"
        st.session_state.test_started = False
        st.rerun()
with col_rev2:
    if st.button("시험 기록", width="stretch", type="primary" if _cur_menu == "시험 기록" else "secondary", key="sb_exam_history_btn"):
        st.session_state.menu_selection = "시험 기록"
        st.session_state.test_started = False
        st.rerun()

st.session_state.handwriting_mode = st.sidebar.toggle("✍️ 그리기 모드 (Pen)", value=st.session_state.handwriting_mode)
if st.session_state.handwriting_mode:
    st.sidebar.caption("💡 캔버스에 직접 답을 써보세요!")

# ── 3. 게임 · 연습 ──────────────────────────────────────────────
_sb_section("게임 · 연습", "#7C6BF0")
if st.sidebar.button("🎮 키즈 게임", width="stretch", type="primary" if _cur_menu == "키즈 게임" else "secondary", key="sb_kids_game_btn"):
    st.session_state.menu_selection = "키즈 게임"
    st.session_state.test_started = False
    st.session_state.kids_game_started = False
    st.session_state.kids_claw_active = False
    st.session_state.kids_claw_summary = None
    st.session_state.kids_battle_active = False
    st.session_state.kids_battle_summary = None
    st.rerun()

if st.sidebar.button("⌨️ 영타 연습 게임", width="stretch", type="primary" if _cur_menu == "영타 연습" else "secondary", key="sb_typing_game_btn"):
    st.session_state.menu_selection = "영타 연습"
    st.session_state.test_started = False
    st.rerun()

if st.sidebar.button("🚀 구구단 우주 탐험대", width="stretch", type="primary" if _cur_menu == "구구단 게임" else "secondary", key="sb_gugudan_game_btn"):
    st.session_state.menu_selection = "구구단 게임"
    st.session_state.test_started = False
    st.session_state.gugudan_active = False
    st.rerun()

# ── 4. 관리자 (부모님) 전용 영역 ──────────────────────────────────
st.sidebar.markdown("---")
with st.sidebar.expander("👨‍👩‍👦 관리자 (부모님)", expanded=(_cur_menu in _admin_menus)):
    if st.button("📝 데이터 추가 / 관리", width="stretch", type="primary" if _cur_menu == "데이터 추가" else "secondary", key="sb_admin_data_btn"):
        st.session_state.menu_selection = "데이터 추가"
        st.session_state.calendar_action = None
        st.session_state.show_date_modal = False
        st.session_state.test_started = False
        st.rerun()

    if st.button("💰 코인 관리", width="stretch", type="primary" if _cur_menu == "코인 관리" else "secondary", key="sb_admin_coin_btn"):
        st.session_state.menu_selection = "코인 관리"
        st.session_state.coin_unlocked = False
        st.session_state.test_started = False
        st.rerun()

    if st.button("⚙️ 환경 설정 (AI 기능)", width="stretch", type="primary" if _cur_menu == "환경 설정" else "secondary", key="sb_admin_settings_btn"):
        st.session_state.menu_selection = "환경 설정"
        st.session_state.test_started = False
        st.rerun()

    # 모바일 사진 수신 현황 (데이터 추가 화면일 때 실시간 표시)
    if _cur_menu == "데이터 추가":
        files = sorted(os.listdir(UPLOAD_TEMP_DIR))
        if files:
            st.markdown(f"**📂 사진 수신 완료 ({len(files)}장)**")
            for f in files[-3:]:
                st.caption(f"✅ {f}")
            if len(files) > 3:
                st.caption(f"...외 {len(files)-3}장 더 있음")
            if st.button("🗑️ 수신 사진 전체 삭제", key="clear_sidebar_btn", width="stretch"):
                clear_cache()
                st.rerun()

    st.markdown("---")
    if storage.is_cloud_enabled():
        st.caption("☁️ **클라우드 DB 연결됨** (Supabase)\nPC · 태블릿 어디서나 자동 동기화")
    else:
        local_ip = get_local_ip()
        server_url = f"http://{local_ip}:8501"
        st.caption(f"📱 모바일 연결 (동일 Wi-Fi)\n`{server_url}`")
        qr_api = f"https://api.qrserver.com/v1/create-qr-code/?size=140x140&data={server_url}"
        st.image(qr_api, caption="QR 스캔으로 열기", width=135)

menu = st.session_state.menu_selection

# 1. 데이터 추가 화면
if menu == "데이터 추가":
    if 'audio_unlocked' not in st.session_state:
        st.session_state.audio_unlocked = False
    if 'selected_date_str' not in st.session_state:
        st.session_state.selected_date_str = datetime.now().strftime("%Y-%m-%d")
        
    date_str = st.session_state.selected_date_str
    action = st.session_state.get("calendar_action")
    
    # CASE 1: Calendar View (No action selected)
    if not action:
        st.title("🗓️ 학습 데이터 및 일정 관리")
        st.markdown("날짜를 선택하여 **학습 범위를 지정**하거나 **단어 데이터를 추가/관리**하세요.")
        
        from streamlit_calendar import calendar
        
        available_dates = db.get_available_dates()
        all_meta = db.get_all_test_metadata()
        
        calendar_events = []
        for d in available_dates:
            scope = all_meta.get(d, {}).get("scope", "")
            title = scope if scope else "데이터 있음 📘"
            calendar_events.append({
                "title": title,
                "start": d,
                "end": d,
                "backgroundColor": "#1e88e5",
                "borderColor": "#1565c0",
                "textColor": "#ffffff"
            })
            
        for d, meta in all_meta.items():
            if d not in available_dates:
                scope = meta.get("scope", "")
                if scope:
                    calendar_events.append({
                        "title": f"📝 {scope}",
                        "start": d,
                        "end": d,
                        "backgroundColor": "#fbc02d",
                        "borderColor": "#f9a825",
                        "textColor": "#000000"
                    })

        calendar_options = {
            "timeZone": "Asia/Seoul",
            "initialDate": date_str,
            "selectable": True,
            "headerToolbar": {"left": "prev,next today", "center": "title", "right": ""},
            "height": 600,
        }
        
        cal_state = calendar(
            events=calendar_events,
            options=calendar_options,
            key="main_test_calendar",
            custom_css="""
            .fc-event-title { font-weight: 600; font-size: 0.9em; cursor: pointer; }
            .fc-daygrid-day-number { color: #333; font-weight: 500; }
            .fc-day-today { background-color: #f0f8ff !important; }
            """
        )
        
        new_date = None
        if cal_state and isinstance(cal_state, dict):
            if cal_state.get("callback") == "dateClick":
                new_date = cal_state["dateClick"].get("dateStr", cal_state["dateClick"]["date"])[:10]
            elif cal_state.get("callback") == "eventClick":
                new_date = cal_state["eventClick"].get("event", {}).get("start", "")[:10]
        
        # Click fingerprinting
        current_click_id = str(new_date) + str(cal_state.get("callback", ""))
        if new_date and st.session_state.get("last_calendar_click") != current_click_id:
            st.session_state.selected_date_str = new_date
            st.session_state.show_date_modal = True
            st.session_state.last_calendar_click = current_click_id
            st.rerun()
            
        if st.session_state.get("show_date_modal"):
            date_action_modal(st.session_state.selected_date_str)

    # CASE 2: Data Entry/Management (Calendar hidden for stability)
    else:
        st.title(f"📁 {date_str} 학습 관리")
        
        col_back, col_info = st.columns([1, 4])
        with col_back:
            if st.button("⬅️ 달력으로 돌아가기", width='stretch'):
                st.session_state.calendar_action = None
                st.rerun()
        with col_info:
            scope = db.get_test_metadata(date_str).get("scope", "범위 미지정")
            st.success(f"현재 일정/범위: **{scope}**")

        st.markdown("---")
        
        # Mobile-friendly navigation
        entry_mode = st.radio(
            "", # 빈 문자열로 문구 제거
            ["📅 데이터 관리", "📄 엑셀 업로드", "📄 PDF 업로드", "➕ 직접 입력", "📸 스마트 사진 인식"],
            horizontal=True,
            label_visibility="collapsed",
            key="entry_mode_selector"
        )
        
        st.markdown("---")

        if entry_mode == "📅 데이터 관리":
            manage_data = db.load_test_data(date_str)
            if not manage_data:
                st.subheader("📅 저장된 데이터 관리")
                st.info("이 날짜에 저장된 단어가 없습니다.")
            else:
                col_title, col_btn = st.columns([4, 1])
                with col_title:
                    st.subheader("📅 저장된 데이터 관리")
                
                btn_placeholder = col_btn.empty()
                
                # Ensure all entries have 'meaning'
                for item in manage_data:
                    if "meaning" not in item:
                        item["meaning"] = ""
                        
                m_df = pd.DataFrame(manage_data)
                
                # Reorder columns to place meaning nicely if it exists
                cols_order = ["word", "meaning", "example"]
                existing_cols = [c for c in cols_order if c in m_df.columns]
                other_cols = [c for c in m_df.columns if c not in cols_order]
                m_df = m_df[existing_cols + other_cols]
                
                edited_df = st.data_editor(m_df, width='stretch', num_rows="dynamic", key=f"data_editor_{date_str}")
                
                with btn_placeholder:
                    st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)
                    if st.button("💾 변경사항 저장", type="primary", key=f"save_btn_{date_str}", width='stretch'):
                        new_data = edited_df.to_dict(orient="records")
                        api_key = config_manager.get_gemini_api_key()
                        with st.spinner("AI가 비어있는 뜻과 힌트를 채우는 중..."):
                            new_data = utils.fetch_word_details_with_gemini(new_data, api_key)
                        db.save_test_data(date_str, new_data)
                        st.toast("✅ 데이터가 성공적으로 수정/저장되었습니다.", icon="✅")
                        st.rerun()

        elif entry_mode == "📄 엑셀 업로드":
            st.subheader("Excel 파일 업로드")
            col1, col2 = st.columns([2, 1])
            with col1:
                st.info("엑셀 파일은 '단어'와 '예문' 컬럼을 포함해야 합니다. '뜻' 컬럼이 있으면 함께 불러옵니다.")
            with col2:
                sample_file = utils.create_sample_excel()
                st.download_button(
                    label="📁 샘플 엑셀 다운로드",
                    data=sample_file,
                    file_name="voca_sample.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            
            uploaded_excel = st.file_uploader("엑셀 파일 선택 (여러 개 가능)", type=["xlsx", "xls"], key="excel_uploader_stable", accept_multiple_files=True)
            
            if uploaded_excel:
                all_data = []
                for uploaded_file in uploaded_excel:
                    try:
                        df = pd.read_excel(uploaded_file)
                        if "단어" in df.columns and "예문" in df.columns:
                            if "뜻" in df.columns:
                                data = df[["단어", "예문", "뜻"]].rename(columns={"단어": "word", "예문": "example", "뜻": "meaning"}).to_dict('records')
                            else:
                                data = df[["단어", "예문"]].rename(columns={"단어": "word", "예문": "example"}).to_dict('records')
                                for d in data:
                                    d["meaning"] = ""
                            all_data.extend(data)
                        else:
                            st.error(f"'{uploaded_file.name}'에 '단어'와 '예문' 컬럼이 없습니다.")
                    except Exception as e:
                        st.error(f"'{uploaded_file.name}' 읽기 오류: {e}")
                
                if all_data:
                    st.write(f"총 {len(all_data)}개의 단어 로드됨")
                    st.dataframe(pd.DataFrame(all_data), width='stretch')
                    if st.button(f"📥 {len(all_data)}개 단어 모두 저장하기", key="excel_save_btn"):
                        existing = db.load_test_data(date_str)
                        api_key = config_manager.get_gemini_api_key()
                        with st.spinner("AI가 단어 뜻과 힌트를 채우는 중..."):
                            all_data_with_details = utils.fetch_word_details_with_gemini(all_data, api_key)
                        db.save_test_data(date_str, existing + all_data_with_details)
                        st.success(f"{date_str}에 {len(all_data)}개의 단어가 합산 저장되었습니다!")
                        st.rerun()

        elif entry_mode == "📄 PDF 업로드":
            st.subheader("📄 PDF 파일 업로드 및 자동 추출")
            st.info(
                "💡 PDF 파일명에서 날짜(예: `2026-12-03.pdf`)를 인식하여 단어와 예문을 자동 저장합니다.  \n"
                "⚡ **저비용 모드 자동 적용:** 텍스트 PDF는 **0토큰 로컬 추출**, 스캔 PDF·뜻/힌트는 **초경량 Flash-Lite 모델**을 우선 사용하며 한도 초과(429) 시 자동 우회합니다."
            )
            pdf_free_only = st.toggle(
                "⚡ 초절약 모드 (AI 힌트 생략 · 무료 사전 뜻만 채우기)",
                value=False,
                key="pdf_free_only_toggle",
                help="켜면 디지털 PDF 업로드 시 Gemini API를 0회 호출하고 무료 사전으로만 뜻을 채웁니다.",
            )
            
            uploaded_pdfs = st.file_uploader(
                "PDF 파일 선택 (여러 개 가능)", 
                type=["pdf"], 
                accept_multiple_files=True, 
                key="pdf_uploader"
            )
            
            if uploaded_pdfs:
                from utils import extract_vocab_from_pdf
                import re
                
                # Prevent duplicate processing on page reruns
                if "processed_pdf_files" not in st.session_state:
                    st.session_state.processed_pdf_files = {}
                    
                for uploaded_file in uploaded_pdfs:
                    # 1. Parse date from filename (matches YYYY-MM-DD)
                    match = re.search(r'(\d{4}-\d{2}-\d{2})', uploaded_file.name)
                    if not match:
                        st.error(f"❌ '{uploaded_file.name}': 파일 이름에 날짜 형식(YYYY-MM-DD)이 포함되어 있지 않습니다. (예시: 2026-07-09.pdf)")
                        continue
                        
                    target_date = match.group(1)
                    file_cache_key = f"{uploaded_file.name}_{getattr(uploaded_file, 'file_id', uploaded_file.size)}"
                    existing_on_disk = db.load_test_data(target_date)
                    
                    # 사용자가 해당 날짜 데이터를 삭제했으면 세션 캐시도 자동 무효화
                    if file_cache_key in st.session_state.processed_pdf_files and not existing_on_disk:
                        st.session_state.processed_pdf_files.pop(file_cache_key, None)

                    if file_cache_key in st.session_state.processed_pdf_files:
                        result = st.session_state.processed_pdf_files[file_cache_key]
                        c_ok, c_re = st.columns([4.2, 1.3])
                        with c_ok:
                            st.success(f"✅ '{uploaded_file.name}' 파일이 분석되어 {target_date} 단어장에 {len(result)}개의 단어가 등록되었습니다.")
                        with c_re:
                            if st.button("🔄 다시 분석", key=f"reparse_pdf_{file_cache_key}", use_container_width=True):
                                st.session_state.processed_pdf_files.pop(file_cache_key, None)
                                st.rerun()
                        st.dataframe(pd.DataFrame(result), width='stretch')
                        continue
                        
                    try:
                        with st.spinner(f"⏳ '{uploaded_file.name}' 저비용 모드로 전 페이지 분석 중..."):
                            pdf_bytes = uploaded_file.getvalue()
                            api_key = config_manager.get_gemini_api_key()
                            parsed_data = extract_vocab_from_pdf(
                                pdf_bytes,
                                api_key=api_key,
                                include_kids_hint=(not pdf_free_only),
                            )
                            
                            if parsed_data:
                                # Save to database (이미 같은 날짜에 있는 단어는 중복 추가 방지)
                                existing = db.load_test_data(target_date)
                                existing_words = {str(x.get("word", "")).strip().lower() for x in existing}
                                new_only = [
                                    item for item in parsed_data
                                    if str(item.get("word", "")).strip().lower() not in existing_words
                                ]
                                with st.spinner(f"뜻과 힌트를 경량 모드로 채우는 중... (신규 {len(new_only)}개)"):
                                    if new_only:
                                        enriched_new = utils.fetch_word_details_with_gemini(
                                            new_only,
                                            api_key,
                                            free_only=pdf_free_only,
                                        )
                                        db.save_test_data(target_date, existing + enriched_new)
                                    else:
                                        enriched_new = []
                                
                                final_list = db.load_test_data(target_date)
                                st.session_state.processed_pdf_files[file_cache_key] = final_list
                                st.success(
                                    f"🎉 '{uploaded_file.name}' 분석 성공! 총 {len(parsed_data)}개 추출 "
                                    f"(신규 {len(enriched_new)}개 추가 · {target_date} 전체 {len(final_list)}개)"
                                )
                                st.dataframe(pd.DataFrame(final_list), width='stretch')
                            else:
                                st.warning(f"⚠️ '{uploaded_file.name}': 파일에서 단어 또는 예문을 추출하지 못했습니다. PDF 내용의 텍스트가 올바른 형식인지 확인해주세요.")
                    except Exception as e:
                        st.error(f"❌ '{uploaded_file.name}' 분석 중 오류 발생: {e}")

        elif entry_mode == "➕ 직접 입력":
            st.subheader("단어 직접 입력")
            words = []
            meanings = []
            examples = []
            for i in range(st.session_state.get('manual_input_rows', 1)):
                col_w, col_m, col_e = st.columns([1, 1, 2])
                with col_w:
                    w = st.text_input(f"단어 {i+1}", key=f"word_in_{i}")
                with col_m:
                    m = st.text_input(f"뜻 {i+1} (비워두면 AI 자동 입력)", key=f"mean_in_{i}")
                with col_e:
                    e = st.text_input(f"예문 {i+1}", key=f"ex_in_{i}")
                if w and e:
                    words.append(w)
                    meanings.append(m)
                    examples.append(e)

            if st.button("➕ 행 추가", key="add_row_btn"):
                st.session_state.manual_input_rows = st.session_state.get('manual_input_rows', 1) + 1
                st.rerun()
                
            if st.button("입력 완료 및 저장", type="primary", key="manual_save_btn"):
                if words:
                    data_to_save = [{"word": w, "meaning": m, "example": e} for w, m, e in zip(words, meanings, examples)]
                    existing = db.load_test_data(date_str)
                    api_key = config_manager.get_gemini_api_key()
                    with st.spinner("AI가 비어있는 단어 뜻과 힌트를 채우는 중..."):
                        data_to_save_with_details = utils.fetch_word_details_with_gemini(data_to_save, api_key)
                    db.save_test_data(date_str, existing + data_to_save_with_details)
                    st.success(f"{len(data_to_save_with_details)}개의 단어를 추가했습니다.")
                    st.session_state.manual_input_rows = 1
                    st.rerun()
                else:
                    st.warning("단어와 예문을 먼저 입력해주세요.")

        elif entry_mode == "📸 스마트 사진 인식":
            st.subheader("📸 AI 스마트 사진 인식 (내 컴퓨터 업로드)")
            # 브랜드 로고 상단 배치
            st.sidebar.image("static/pango_logo.png", width='stretch')
            api_key = config_manager.get_gemini_api_key()
            if not api_key:
                st.warning("환경 설정에서 Gemini API 키를 등록해주세요.")
            else:
                st.info("💡 컴퓨터에 있는 사진을 업로드하면 AI가 단어와 뜻, 예문을 자동으로 추출합니다.")
                
                uploaded_images = st.file_uploader(
                    "📸 사진 선택", 
                    type=["png", "jpg", "jpeg"], 
                    accept_multiple_files=True,
                    key="manual_uploader"
                )
                
                if uploaded_images:
                    import time
                    ts = int(time.time() * 1000)
                    for i, f in enumerate(uploaded_images):
                        ext = f.name.split(".")[-1] if "." in f.name else "png"
                        save_path = os.path.join(UPLOAD_TEMP_DIR, f"manual_{ts}_{i}.{ext}")
                        if not os.path.exists(save_path):
                            with open(save_path, "wb") as f_out:
                                f_out.write(f.getvalue())
                    st.success(f"✅ {len(uploaded_images)}장의 사진이 등록되었습니다.")

                # --- 이미지 목록 및 분석 ---
                files = os.listdir(UPLOAD_TEMP_DIR) if os.path.exists(UPLOAD_TEMP_DIR) else []
                files = sorted([f for f in files if f.startswith("manual_")])
                ready_count = len(files)
                
                if ready_count > 0:
                    st.success(f"🚀 {ready_count}장의 사진이 분석 대기 중입니다.")
                    with st.expander("🖼️ 사진 미리보기"):
                        cols = st.columns(4)
                        for i, f_name in enumerate(files):
                            f_path = os.path.join(UPLOAD_TEMP_DIR, f_name)
                            with cols[i % 4]:
                                try:
                                    st.image(f_path, width='stretch')
                                    st.caption(f"✅ {f_name[:12]}...") 
                                except Exception:
                                    st.error("이미지 오류")

                    c1, c2 = st.columns([3, 1])
                    with c1:
                        if st.button("🔍 AI 분석 시작하기 (저비용 Flash-Lite)", type="primary", key="run_ai_btn", width='stretch'):
                            with st.spinner("저비용 Flash-Lite 모델로 사진을 분석 중입니다..."):
                                try:
                                    import json
                                    img_bytes_list = []
                                    for f_name in files:
                                        f_path = os.path.join(UPLOAD_TEMP_DIR, f_name)
                                        with open(f_path, "rb") as img_f:
                                            img_bytes_list.append(img_f.read())

                                    if img_bytes_list:
                                        extracted = utils.extract_vocab_from_images(
                                            img_bytes_list,
                                            api_key=api_key,
                                            include_kids_hint=True,
                                        )
                                        st.session_state.ocr_result = json.dumps(extracted, ensure_ascii=False, indent=2)
                                        st.success(f"✅ 분석 완료! ({len(extracted)}개 단어 추출)")
                                        st.rerun()
                                except Exception as e:
                                    st.error(f"오류: {e}")
                    with c2:
                        if st.button("🗑️ 비우기", key="clear_all_photos"):
                            for f in os.listdir(UPLOAD_TEMP_DIR):
                                os.remove(os.path.join(UPLOAD_TEMP_DIR, f))
                            st.rerun()
                else:
                    st.warning("분석할 사진이 없습니다. 위에서 사진을 업로드해주세요.")

            if st.session_state.get('ocr_result'):
                st.markdown("---")
                st.subheader("📝 추출 결과")
                st.code(st.session_state.ocr_result, language="json")
                
                try:
                    import json
                    parsed_ocr_data = json.loads(st.session_state.ocr_result)
                    if isinstance(parsed_ocr_data, list) and len(parsed_ocr_data) > 0:
                        if st.button(f"📥 추출된 단어 {len(parsed_ocr_data)}개 {date_str} 단어장에 저장하기", type="primary", key="save_ocr_result_btn"):
                            api_key = config_manager.get_gemini_api_key()
                            with st.spinner("단어 정보 보정 중..."):
                                parsed_ocr_data_with_details = utils.fetch_word_details_with_gemini(parsed_ocr_data, api_key)
                            existing = db.load_test_data(date_str)
                            db.save_test_data(date_str, existing + parsed_ocr_data_with_details)
                            st.success(f"✅ {date_str} 단어장에 {len(parsed_ocr_data_with_details)}개의 단어가 성공적으로 저장되었습니다!")
                            st.session_state.ocr_result = ""
                            clear_cache()
                            st.rerun()
                except Exception as e:
                    st.error(f"추출된 데이터를 파싱하지 못했습니다. 형식을 확인해주세요. 오류: {e}")
                
                if st.button("🗑️ 결과 초기화"):
                    st.session_state.ocr_result = ""
                    st.rerun()

        # end of sections


elif menu == "환경 설정":
    st.title("⚙️ 환경 설정")

    # ─── 저장소 연결 상태 ─────────────────────────────────────────
    st.subheader("☁️ 데이터 저장소 상태")
    _st_info = storage.get_storage_status()
    if _st_info["mode"] == "supabase":
        st.success(f"✅ **{_st_info['label']}** 연결됨 (`{_st_info['url']}`)")
    else:
        st.info(f"ℹ️ **{_st_info['label']}** 모드 (`{_st_info['url']}`)\n\nStreamlit Cloud 배포 시 Secrets에 `SUPABASE_URL`, `SUPABASE_KEY`를 입력하면 클라우드 DB로 자동 전환됩니다.")

    st.markdown("---")

    # ─── AI API 키 설정 ───────────────────────────────────────────
    st.subheader("🤖 AI OCR 및 자동 출제 설정")
    st.info("사진을 찍어 단어와 예문을 자동으로 인식하려면 Google Gemini API 키가 필요합니다.")
    current_key = config_manager.get_gemini_api_key()
    with st.form("api_key_form"):
        new_key = st.text_input("Gemini API Key", value=current_key, type="password", placeholder="AI Studio에서 발급받은 키를 입력하세요")
        if st.form_submit_button("저장하기", type="primary"):
            config_manager.save_gemini_api_key(new_key)
            st.success("API 키가 저장되었습니다!")
            st.rerun()
    st.markdown("[🔗 Google AI Studio에서 무료 API 키 발급받기](https://aistudio.google.com/app/apikey)")

    st.markdown("---")

    # ─── 코인 관리 비밀번호 설정 ─────────────────────────────────
    st.subheader("🔒 코인 관리 비밀번호 설정")
    env_pw = os.environ.get("VOCABANK_COIN_PASSWORD", "")
    if env_pw:
        st.success("✅ 환경변수 `VOCABANK_COIN_PASSWORD` 로 비밀번호가 설정되어 있습니다. (우선 적용됨)")
        st.info("환경변수가 설정된 경우 아래 입력값은 무시됩니다.")
    else:
        st.info("""
        💡 **비밀번호 설정 방법 (권장: 환경변수)**  
        PowerShell에서 아래 명령을 실행하세요:  
        `$env:VOCABANK_COIN_PASSWORD = "your_password"`  
        또는 .env 파일을 사용하거나, 아래에서 직접 저장할 수 있습니다.
        """)
    current_coin_pw = config_manager.get_config().get("coin_password", "")
    pw_set = bool(env_pw or current_coin_pw)
    st.markdown(f"현재 상태: {'🔒 비밀번호 **설정됨**' if pw_set else '🔓 비밀번호 **미설정** (코인 관리 잠금 없음)'}")
    with st.form("coin_pw_form"):
        col_pw1, col_pw2 = st.columns(2)
        with col_pw1:
            new_coin_pw = st.text_input("새 비밀번호", type="password", placeholder="새 비밀번호 입력")
        with col_pw2:
            new_coin_pw2 = st.text_input("비밀번호 확인", type="password", placeholder="다시 입력")
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            save_pw_btn = st.form_submit_button("💾 비밀번호 저장", type="primary")
        with col_s2:
            clear_pw_btn = st.form_submit_button("🗑️ 비밀번호 삭제 (잠금 해제)")
        if save_pw_btn:
            if not new_coin_pw:
                st.error("비밀번호를 입력해주세요.")
            elif new_coin_pw != new_coin_pw2:
                st.error("비밀번호가 일치하지 않습니다.")
            else:
                config_manager.save_coin_password(new_coin_pw)
                st.session_state.coin_unlocked = False
                st.success("✅ 비밀번호가 저장되었습니다. 코인 관리 접근 시 비밀번호가 필요합니다.")
                st.rerun()
        if clear_pw_btn:
            config_manager.save_coin_password("")
            st.session_state.coin_unlocked = False
            st.success("🔓 비밀번호가 삭제되었습니다. 코인 관리를 자유롭게 접근할 수 있습니다.")
            st.rerun()

elif menu == "시험 기록":
    # --- 상세보기 화면 ---
    if st.session_state.get("history_detail_record"):
        rec = st.session_state.history_detail_record
        details = rec.get("details", [])

        col_back, col_title = st.columns([1, 5])
        with col_back:
            if st.button("⬅️ 목록으로", width='stretch'):
                st.session_state.history_detail_record = None
                st.rerun()
        with col_title:
            st.title(f"📋 {rec['test_date']} 시험 상세 결과")

        st.markdown(f"""
        <div style="display:flex; gap:20px; margin-bottom:20px; flex-wrap:wrap;">
            <div style="background:linear-gradient(135deg,#43e97b,#38f9d7);padding:18px 30px;border-radius:16px;color:white;font-size:1.2rem;font-weight:bold;box-shadow:0 4px 12px rgba(0,0,0,0.1);">
                ✅ 맞은 문제: {rec['score']}개
            </div>
            <div style="background:linear-gradient(135deg,#f5576c,#f093fb);padding:18px 30px;border-radius:16px;color:white;font-size:1.2rem;font-weight:bold;box-shadow:0 4px 12px rgba(0,0,0,0.1);">
                ❌ 틀린 문제: {rec['total'] - rec['score']}개
            </div>
            <div style="background:linear-gradient(135deg,#4facfe,#00f2fe);padding:18px 30px;border-radius:16px;color:white;font-size:1.2rem;font-weight:bold;box-shadow:0 4px 12px rgba(0,0,0,0.1);">
                📊 정답률: {rec['percentage']}%
            </div>
        </div>
        """, unsafe_allow_html=True)

        if not details:
            st.info("상세 문제 데이터가 없습니다. (이전 버전 기록일 수 있습니다.)")
        else:
            tab_all, tab_correct, tab_wrong = st.tabs([f"전체 ({len(details)})", f"✅ 맞은 문제 ({rec['score']})", f"❌ 틀린 문제 ({rec['total'] - rec['score']})"])

            def render_question_cards(items):
                if not items:
                    st.info("해당 항목이 없습니다.")
                    return
                for i, res in enumerate(items):
                    is_correct = res.get("is_correct", False)
                    status_color = "#d4edda" if is_correct else "#f8d7da"
                    border_color = "#28a745" if is_correct else "#dc3545"
                    status_icon = "✅" if is_correct else "❌"
                    user_ans = res.get("user_input", "") or "(미입력)"
                    st.markdown(f"""
                    <div style="background:{status_color};border-left:5px solid {border_color};border-radius:12px;padding:16px 20px;margin-bottom:12px;box-shadow:0 2px 8px rgba(0,0,0,0.05);">
                        <div style="font-size:1.1rem;font-weight:700;margin-bottom:6px;">{status_icon} {res['word']}</div>
                        <div style="color:#555;margin-bottom:4px;">📝 예문: {res['example']}</div>
                        <div style="color:#333;">내 답: <b>{user_ans}</b> &nbsp;|&nbsp; 정답: <b>{res['word']}</b></div>
                    </div>
                    """, unsafe_allow_html=True)

            with tab_all:
                render_question_cards(details)
            with tab_correct:
                render_question_cards([r for r in details if r.get("is_correct")])
            with tab_wrong:
                render_question_cards([r for r in details if not r.get("is_correct")])

    # --- 목록 화면 ---
    else:
        st.title("📊 시험 결과 기록")
        history = db.get_test_history()

        if not history:
            st.info("아직 저장된 시험 기록이 없습니다. 시험을 완료하면 자동으로 기록됩니다.")
        else:
            total_percentage = float(sum(h['percentage'] for h in history))
            history_count = float(len(history))
            avg_percent = round(total_percentage / history_count, 1)
            st.metric("평균 정답률", f"{avg_percent}%", help="모든 시험 시도의 평균 정답률입니다.")

            st.markdown("---")
            to_delete_filenames = []
            for idx_h, h in enumerate(history):
                score = h.get("score", 0)
                total = h.get("total", 0)
                pct = h.get("percentage", 0)
                attempt_time = h.get("attempt_time", "")
                test_date = h.get("test_date", "")

                pct_color = "#28a745" if pct >= 80 else ("#ffc107" if pct >= 50 else "#dc3545")

                col_info, col_pct, col_btn, col_del = st.columns([3, 1.2, 1.2, 0.6])
                with col_info:
                    st.markdown(f"**📅 {test_date}**  \n🕐 {attempt_time}")
                with col_pct:
                    st.markdown(f"""
                    <div style="font-size:1.4rem;font-weight:bold;color:{pct_color};text-align:center;padding-top:6px;">
                        {score}/{total} ({pct}%)
                    </div>""", unsafe_allow_html=True)
                with col_btn:
                    if st.button("🔍 상세보기", key=f"detail_btn_{idx_h}", width='stretch'):
                        st.session_state.history_detail_record = h
                        st.rerun()
                with col_del:
                    if st.button("🗑️", key=f"del_hist_{idx_h}", width='stretch', help="이 기록 삭제"):
                        db.delete_test_result_by_filename(h.get("_filename", ""))
                        st.success("기록이 삭제되었습니다.")
                        st.rerun()
                st.divider()

            st.markdown("")
            if st.button("🚨 전체 기록 삭제", type="secondary"):
                if db.delete_all_history():
                    st.success("모든 시험 기록이 삭제되었습니다.")
                    st.rerun()

elif menu == "코인 관리":
    # ─── 비밀번호 잠금 확인 ───────────────────────────────────────
    _coin_pw_required = bool(config_manager.get_coin_password())
    if _coin_pw_required and not st.session_state.get("coin_unlocked"):
        st.title("💰 코인 관리")
        st.markdown("""
        <div style="max-width:420px;margin:48px auto;background:linear-gradient(135deg,#FFFFFF 0%,#E6F9FB 100%);border:2px solid #B4ECF2;border-radius:24px;
             padding:40px;box-shadow:0 14px 36px rgba(14,165,183,0.14);text-align:center;">
            <div style="font-size:3.5rem;margin-bottom:12px;">🔒</div>
            <div style="font-size:1.35rem;font-weight:900;color:#0F2937;margin-bottom:8px;">코인 관리 잠금</div>
            <div style="color:#516B7A;font-size:0.95rem;">비밀번호를 입력하세요.</div>
        </div>
        """, unsafe_allow_html=True)
        col_l, col_m, col_r = st.columns([1, 2, 1])
        with col_m:
            with st.form("coin_lock_form"):
                input_pw = st.text_input("비밀번호", type="password", placeholder="비밀번호 입력",
                                         label_visibility="collapsed")
                unlock_btn = st.form_submit_button("🔓 잠금 해제", type="primary",
                                                    width='stretch')
            if unlock_btn:
                if config_manager.check_coin_password(input_pw):
                    st.session_state.coin_unlocked = True
                    st.rerun()
                else:
                    st.error("❌ 비밀번호가 올바르지 않습니다.")
    else:
        st.title("💰 코인 관리")

        # 잠금 재설정 버튼 (비밀번호가 설정된 경우만 표시)
        if _coin_pw_required:
            if st.button("🔒 잠금", key="coin_lock_btn", help="코인 관리를 다시 잠급니다."):
                st.session_state.coin_unlocked = False
                st.rerun()

        stats = db.get_user_stats()
        current_coins = stats.get("total_coins", 0)

        # Current Balance Card (PANGO Brand Uplift)
        st.markdown(f"""
            <div style="background: linear-gradient(135deg, #0B8496 0%, #0EA5B7 48%, #7C6BF0 100%); padding: 34px; border-radius: 24px; text-align: center; color: white; margin-bottom: 28px; box-shadow: 0 16px 36px rgba(14,165,183,0.26); position: relative; overflow: hidden;">
                <div style="position: absolute; top: -20px; right: -16px; font-size: 8rem; opacity: 0.08; transform: rotate(15deg);">🪙</div>
                <div style="font-size: 0.98rem; opacity: 0.88; font-weight: 700; letter-spacing: 1.5px;">PANGO COIN BALANCE</div>
                <div style="font-size: 4rem; font-weight: 900; margin: 10px 0; color: #FFE17D; text-shadow: 0 4px 12px rgba(15,41,55,0.24);">
                    <span style="font-size: 2.5rem; vertical-align: middle; margin-right: 8px;">🪙</span>{current_coins:,}
                </div>
                <div style="font-size: 0.94rem; opacity: 0.9;">배우면 팡! 성장하면 고고! 학습으로 코인을 모아보세요</div>
            </div>
        """, unsafe_allow_html=True)


        col1, col2 = st.columns([1, 1])
        with col1:
            st.subheader("⚙️ 코인 관리 (수동)")
            with st.form("coin_manual_form"):
                action_type = st.selectbox("작업 선택", ["➕ 코인 추가", "➖ 코인 차감"])
                amount = st.number_input("금액", min_value=1, value=10)
                reason = st.text_input("사유", placeholder="예: 특별 보상, 힌트 사용 등")
                
                if st.form_submit_button("✅ 적용하기", type="primary", width='stretch'):
                    if not reason:
                        st.error("사유를 입력해주세요.")
                    else:
                        if "추가" in action_type:
                            success, new_balance = db.manual_add_coins(amount, reason)
                            if success:
                                st.success(f"🪙 {amount}개 추가 완료! (현재: {new_balance:,})")
                                st.rerun()
                            else:
                                st.error("추가에 실패했습니다.")
                        else:
                            if current_coins < amount:
                                st.error("코인이 부족합니다.")
                            else:
                                success, new_balance = db.deduct_coins(amount, reason)
                                if success:
                                    st.success(f"🪙 {amount}개 차감 완료! (현재: {new_balance:,})")
                                    st.rerun()
                                else:
                                    st.error("차감에 실패했습니다.")

        with col2:
            st.subheader("⚡ 빠른 실행 버튼")
            presets = db.get_coin_presets()
            if not presets:
                st.caption("아직 등록된 버튼이 없습니다. 아래에서 추가하세요.")
            else:
                n_cols = min(len(presets), 2)
                p_cols = st.columns(n_cols if n_cols > 0 else 1)
                for pi, preset in enumerate(presets):
                    icon = "➕" if preset["action"] == "+" else "➖"
                    color = "#0EA5B7" if preset["action"] == "+" else "#E55353"
                    with p_cols[pi % n_cols]:
                        st.markdown(f"""
                        <div style="background:white; border: 1.5px solid {color}35; border-left: 5px solid {color}; border-radius:16px; 
                             padding:15px 16px; margin-bottom:12px; box-shadow: 0 4px 14px rgba(15,41,55,0.05); transition: transform 0.2s;">
                            <div style="font-weight:800; font-size:1.05rem; color:#0F2937; margin-bottom:4px;">
                                {icon} {preset['name']}
                            </div>
                            <div style="font-size:1.2rem; color:{color}; font-weight:900;">
                                {"+" if preset["action"] == "+" else "-"}{preset['amount']:,} <span style="font-size:0.8rem; font-weight:500;">COINS</span>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                        c_apply, c_del = st.columns([3, 1])
                        with c_apply:
                            if st.button("적용", key=f"preset_apply_{pi}", width='stretch'):
                                if preset["action"] == "+":
                                    s, nb = db.manual_add_coins(preset["amount"], preset["name"])
                                    if s:
                                        st.session_state.show_coin_alert = True
                                        st.session_state.coin_alert_msg = f"🪙 {preset['name']} 성공!<br/>**+{preset['amount']}**개 지급됨 (잔액: {nb:,})"
                                        st.rerun()
                                else:
                                    if current_coins < preset["amount"]:
                                        st.session_state.show_coin_alert = True
                                        st.session_state.coin_alert_msg = f"❌ 코인이 부족합니다.<br/>필요: {preset['amount']}개, 보유: {current_coins:,}개"
                                        st.rerun()
                                    else:
                                        s, nb = db.deduct_coins(preset["amount"], preset["name"])
                                        if s:
                                            st.session_state.show_coin_alert = True
                                            st.session_state.coin_alert_msg = f"🪙 {preset['name']} 성공!<br/>**-{preset['amount']}**개 차감됨 (잔액: {nb:,})"
                                            st.rerun()
                        with c_del:
                            if st.button("🗑️", key=f"preset_del_{pi}", width='stretch',
                                         help="이 버튼 삭제"):
                                db.delete_coin_preset(pi)
                                st.rerun()

            st.markdown("---")
            st.caption("➕ 새 버튼 추가")
            with st.form("new_preset_form"):
                np_name = st.text_input("버튼명", placeholder="예: 단어시험 만점")
                col_np1, col_np2 = st.columns(2)
                with col_np1:
                    np_action = st.selectbox("유형", ["증가 (➕)", "차감 (➖)"])
                with col_np2:
                    np_amount = st.number_input("금액", min_value=1, value=50)
                if st.form_submit_button("💾 버튼 저장", type="primary", width='stretch'):
                    if not np_name:
                        st.error("버튼명을 입력해주세요.")
                    else:
                        action_char = "+" if "증가" in np_action else "-"
                        db.save_coin_preset(np_name, action_char, np_amount)
                        st.success(f"'{np_name}' 버튼이 등록되었습니다!")
                        st.rerun()


        st.markdown("---")
        st.subheader("📜 코인 이용 내역")
        history = db.get_coin_history()
        if not history:
            st.info("코인 이용 내역이 없습니다.")
        else:
            history_sorted = sorted(history, key=lambda x: x['date'], reverse=True)
            history_df_data = []
            for h in history_sorted:
                amount_str = f"+{h['amount']}" if h['amount'] > 0 else f"{h['amount']}"
                history_df_data.append({
                    "삭제": False,
                    "_original_idx": history.index(h),
                    "일시": h['date'],
                    "변동": amount_str,
                    "사유": h['reason'],
                    "잔액": f"{h['balance']:,}"
                })
            df_history = pd.DataFrame(history_df_data)
            edited_coin_history = st.data_editor(
                df_history,
                hide_index=True,
                width='stretch',
                column_config={"_original_idx": None},
                disabled=["일시", "변동", "사유", "잔액"]
            )
            to_delete_coins = edited_coin_history[edited_coin_history["삭제"] == True]
            if not to_delete_coins.empty:
                if st.button(f"🗑️ 선택한 {len(to_delete_coins)}개 내역 삭제", type="primary"):
                    indices_to_delete = to_delete_coins["_original_idx"].tolist()
                    new_coin_history = [item for i, item in enumerate(history) if i not in indices_to_delete]
                    deleted_items = [item for i, item in enumerate(history) if i in indices_to_delete]
                    db.update_coin_history(new_coin_history, deleted_items)
                    st.success("선택한 내역이 삭제되었습니다.")
                    st.rerun()

        st.markdown("---")
        st.subheader("⚠️ 기록 및 보상 관리")
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            if st.button("🗑️ 전체 내역 삭제", type="secondary", width="stretch"):
                db.delete_all_coin_history()
                st.success("모든 코인 내역이 삭제되었습니다.")
                st.rerun()
        with col_c2:
            if st.button("🔄 정답 보상 내역 초기화", type="secondary", width="stretch",
                         help="기존에 코인을 받은 단어를 다시 풀었을 때 코인을 또 받을 수 있게 합니다."):
                db.reset_rewarded_questions()
                st.success("보상 내역이 초기화되어, 모든 단어에서 다시 코인을 획득할 수 있습니다.")
                st.rerun()


elif menu == "오답 노트":
    st.title("📓 오답 노트")
    st.markdown("시험 날짜별로 틀린 단어들을 확인하고 연습할 수 있습니다.")
    
    by_date = db.get_incorrect_words_by_date()
    
    if not by_date:
        st.info("아직 틀린 단어 기록이 없습니다. 시험을 보면서 실력을 점검해 보세요!")
    else:
        # Check if we are in "Notepad Mode" for a specific date
        if st.session_state.incorrect_practice_date:
            target_date = st.session_state.incorrect_practice_date
            practice_words = by_date.get(target_date, [])
            
            # Remove duplicates in the same date
            seen = set()
            unique_words = []
            for w in practice_words:
                if w['word'] not in seen:
                    unique_words.append(w)
                    seen.add(w['word'])
            
            st.subheader(f"✍️ {target_date} 오답 연습장 (총 {len(unique_words)}개)")
            if st.button("⬅️ 날짜 목록으로 돌아가기"):
                st.session_state.incorrect_practice_date = None
                st.rerun()
            
            # Inject Drawing Overlay JS
            components.html(f"""
            <script>
            (function() {{
                var pd = window.parent.document;

                var existingTools = pd.getElementById("pen-tools");
                if (existingTools) existingTools.remove();
                var existingOverlay = pd.getElementById("drawing-overlay");
                if (existingOverlay) existingOverlay.remove();

                var container = pd.querySelector('.block-container') || pd.querySelector('.main') || pd.body;
                if (pd.defaultView.getComputedStyle(container).position === 'static') {{
                    container.style.position = 'relative';
                }}

                var tools = pd.createElement('div');
                tools.id = "pen-tools";
                tools.style.cssText = `
                    position: fixed;
                    top: 65px;
                    right: 20px;
                    z-index: 999999;
                    display: flex;
                    align-items: center;
                    gap: 6px;
                    padding: 6px 12px;
                    background: rgba(255, 255, 255, 0.95);
                    backdrop-filter: blur(12px);
                    -webkit-backdrop-filter: blur(12px);
                    border-radius: 50px;
                    box-shadow: 0 8px 25px rgba(0,0,0,0.15), 0 2px 5px rgba(0,0,0,0.05);
                    border: 1px solid rgba(200,200,200,0.5);
                    font-family: 'Inter', system-ui, sans-serif;
                    user-select: none;
                    touch-action: none;
                `;

                tools.innerHTML = `
                    <button id="penToggleBtn" style="padding: 6px 14px; font-size: 13px; background: linear-gradient(135deg, #4338ca, #6366f1); color: white; border: none; border-radius: 20px; cursor: pointer; font-weight: bold; box-shadow: 0 2px 6px rgba(67,56,202,0.3); transition: all 0.2s;">✍️ 펜 사용중</button>
                    <div id="penOptionsGroup" style="display: flex; align-items: center; gap: 6px;">
                        <button id="colorBlue" style="width: 24px; height: 24px; border-radius: 50%; background: #4338ca; border: 2px solid white; cursor: pointer; box-shadow: 0 1px 4px rgba(0,0,0,0.3); transition: transform 0.15s;" title="파랑"></button>
                        <button id="colorRed" style="width: 24px; height: 24px; border-radius: 50%; background: #e11d48; border: 2px solid white; cursor: pointer; opacity: 0.5; transition: transform 0.15s;" title="빨강"></button>
                        <button id="colorBlack" style="width: 24px; height: 24px; border-radius: 50%; background: #0f172a; border: 2px solid white; cursor: pointer; opacity: 0.5; transition: transform 0.15s;" title="검정"></button>
                        <div style="width: 1px; height: 16px; background: #ccc; margin: 0 2px;"></div>
                        <button id="eraserBtn" style="padding: 5px 12px; font-size: 12px; background: #f3f4f6; color: #374151; border: 1px solid #d1d5db; border-radius: 15px; cursor: pointer; font-weight: bold; transition: all 0.2s;">🧽 지우개</button>
                    </div>
                `;

                container.appendChild(tools);

                var isPenActive = true;
                var currentMode = "pen";
                var currentColor = "#4338ca";
                var currentLineWidth = 4;
                var isDrawing = false;
                var lastPos = {{ x: 0, y: 0 }};

                var overlay = pd.createElement('canvas');
                overlay.id = "drawing-overlay";
                overlay.style.cssText = `
                    position: absolute;
                    top: 0;
                    left: 0;
                    z-index: 99999;
                    pointer-events: auto;
                    touch-action: none;
                    cursor: crosshair;
                `;
                container.appendChild(overlay);

                function resizeCanvas() {{
                    var width = Math.max(body.scrollWidth, body.offsetWidth, html.clientWidth, html.scrollWidth, html.offsetWidth);
                    var height = Math.max(body.scrollHeight, body.offsetHeight, html.clientHeight, html.scrollHeight, html.offsetHeight);
                    
                    var ctx = overlay.getContext('2d');
                    var tempCanvas = pd.createElement('canvas');
                    tempCanvas.width = overlay.width;
                    tempCanvas.height = overlay.height;
                    if (overlay.width > 0 && overlay.height > 0) {{
                        tempCanvas.getContext('2d').drawImage(overlay, 0, 0);
                    }}
                    
                    overlay.width = width;
                    overlay.height = height;
                    overlay.style.width = width + "px";
                    overlay.style.height = height + "px";
                    
                    if (tempCanvas.width > 0 && tempCanvas.height > 0) {{
                        ctx.drawImage(tempCanvas, 0, 0);
                    }}
                }}

                resizeCanvas();
                window.addEventListener('resize', resizeCanvas);

                var ctx = overlay.getContext('2d');

                function getPos(e) {{
                    var rect = overlay.getBoundingClientRect();
                    var clientX = e.clientX;
                    var clientY = e.clientY;
                    if (e.touches && e.touches.length > 0) {{
                        clientX = e.touches[0].clientX;
                        clientY = e.touches[0].clientY;
                    }} else if (e.changedTouches && e.changedTouches.length > 0) {{
                        clientX = e.changedTouches[0].clientX;
                        clientY = e.changedTouches[0].clientY;
                    }}
                    var scaleX = overlay.width / rect.width;
                    var scaleY = overlay.height / rect.height;
                    return {{
                        x: (clientX - rect.left) * scaleX,
                        y: (clientY - rect.top) * scaleY
                    }};
                }}

                function startDraw(e) {{
                    if (!isPenActive) return;
                    if (e.button !== undefined && e.button !== 0) return;
                    isDrawing = true;
                    lastPos = getPos(e);
                    
                    ctx.beginPath();
                    ctx.moveTo(lastPos.x, lastPos.y);
                    ctx.lineTo(lastPos.x + 0.1, lastPos.y + 0.1);
                    if (currentMode === "eraser") {{
                        ctx.globalCompositeOperation = 'destination-out';
                        ctx.lineWidth = 30;
                    }} else {{
                        ctx.globalCompositeOperation = 'source-over';
                        ctx.strokeStyle = currentColor;
                        ctx.lineWidth = currentLineWidth;
                    }}
                    ctx.stroke();
                }}

                function moveDraw(e) {{
                    if (!isDrawing || !isPenActive) return;
                    e.preventDefault();
                    var pos = getPos(e);
                    ctx.beginPath();
                    ctx.moveTo(lastPos.x, lastPos.y);
                    ctx.lineTo(pos.x, pos.y);
                    ctx.stroke();
                    lastPos = pos;
                }}

                function endDraw(e) {{
                    isDrawing = false;
                }}

                overlay.addEventListener('pointerdown', function(e) {{ startDraw(e); }}, {{ passive: false }});
                overlay.addEventListener('pointermove', function(e) {{ moveDraw(e); }}, {{ passive: false }});
                overlay.addEventListener('pointerup', endDraw);
                overlay.addEventListener('pointercancel', endDraw);

                overlay.addEventListener('touchstart', function(e) {{ if (!window.PointerEvent) startDraw(e); }}, {{ passive: false }});
                overlay.addEventListener('touchmove', function(e) {{ if (!window.PointerEvent) moveDraw(e); }}, {{ passive: false }});
                overlay.addEventListener('touchend', function(e) {{ if (!window.PointerEvent) endDraw(e); }});

                var toggleBtn = tools.querySelector('#penToggleBtn');
                var eraserBtn = tools.querySelector('#eraserBtn');
                var clearBtn = tools.querySelector('#clearBtn');
                var colorBlue = tools.querySelector('#colorBlue');
                var colorRed = tools.querySelector('#colorRed');
                var colorBlack = tools.querySelector('#colorBlack');

                toggleBtn.addEventListener('click', function() {{
                    isPenActive = !isPenActive;
                    if (isPenActive) {{
                        toggleBtn.innerHTML = "✍️ 펜 사용중";
                        toggleBtn.style.background = "linear-gradient(135deg, #4338ca, #6366f1)";
                        overlay.style.pointerEvents = "auto";
                        overlay.style.cursor = "crosshair";
                    }} else {{
                        toggleBtn.innerHTML = "✋ 이동 모드";
                        toggleBtn.style.background = "linear-gradient(135deg, #f59e0b, #d97706)";
                        overlay.style.pointerEvents = "none";
                        overlay.style.cursor = "default";
                    }}
                }});

                function setActiveColor(btn, color) {{
                    currentColor = color;
                    currentMode = "pen";
                    colorBlue.style.opacity = "0.6";
                    colorRed.style.opacity = "0.6";
                    colorBlack.style.opacity = "0.6";
                    btn.style.opacity = "1";
                    eraserBtn.style.background = "#f3f4f6";
                    eraserBtn.style.color = "#374151";
                }}

                colorBlue.addEventListener('click', function() {{ setActiveColor(this, "#4338ca"); }});
                colorRed.addEventListener('click', function() {{ setActiveColor(this, "#e11d48"); }});
                colorBlack.addEventListener('click', function() {{ setActiveColor(this, "#0f172a"); }});

                eraserBtn.addEventListener('click', function() {{
                    if (currentMode === "eraser") {{
                        currentMode = "pen";
                        eraserBtn.style.background = "#f3f4f6";
                        eraserBtn.style.color = "#374151";
                    }} else {{
                        currentMode = "eraser";
                        eraserBtn.style.background = "#374151";
                        eraserBtn.style.color = "#ffffff";
                    }}
                }});

                clearBtn.addEventListener('click', function() {{
                    ctx.clearRect(0, 0, overlay.width, overlay.height);
                }});

                window.addEventListener('beforeunload', function() {{
                    if (tools) tools.remove();
                    if (overlay) overlay.remove();
                }});
            }})();
            </script>
            """, height=0)

            st.markdown("---")
            for i, item in enumerate(unique_words):
                st.markdown(f"""
                <div style="margin-bottom: 30px;">
                    <div style="font-size: 1.2rem; font-weight: bold; color: #0F2937;">{i+1}. {item['word']}</div>
                    <div style="font-size: 0.9rem; color: #7f8c8d; margin-bottom: 10px;">{item['example']}</div>
                    <div style="border-bottom: 2px dashed #ddd; height: 50px; width: 60%; margin-left: 20px;"></div>
                </div>
                """, unsafe_allow_html=True)
            
        else:
            # Main Date Listing
            for d in sorted(by_date.keys(), reverse=True):
                words = by_date[d]
                # Remove duplicates in the same date
                seen = set()
                unique_words = []
                for w in words:
                    if w['word'] not in seen:
                        unique_words.append(w)
                        seen.add(w['word'])
                
                with st.expander(f"📅 {d} ({len(unique_words)}개)"):
                    # Display words as a small table
                    df_d = pd.DataFrame(unique_words)
                    df_d.columns = ["단어", "예문", "입력했던 답"]
                    st.dataframe(df_d, width='stretch', hide_index=True)
                    
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        if st.button("✍️ 연습장 열기", key=f"open_note_{d}", width='stretch'):
                            st.session_state.incorrect_practice_date = d
                            st.rerun()
                    with c2:
                        if st.button("🚀 재시험 보기", key=f"retest_{d}", width='stretch'):
                            import random
                            test_data = [{"word": item["word"], "example": item["example"]} for item in unique_words]
                            random.shuffle(test_data)
                            st.session_state.menu_selection = "시험 보기"
                            st.session_state.test_mode = f"{d} 오답 재시험"
                            st.session_state.test_data = test_data
                            st.session_state.current_index = 0
                            st.session_state.user_answers = []
                            st.session_state.test_started = True
                            st.session_state.answer_revealed = False
                            st.session_state.test_result_saved = False
                            st.rerun()
                    with c3:
                        # Optional: Mark as learned? 
                        pass

            st.markdown("---")
            if st.button("🗑️ 모든 시험 기록 삭제 (초기화)"):
                if db.delete_all_history():
                    st.success("모든 기록이 삭제되었습니다.")
                    st.rerun()

# 2. 시험 보기 화면
elif menu == "시험 보기":
    st.title("🎓 영어 단어 테스트")
    
    available_dates = db.get_available_dates()
    
    if not available_dates:
        st.info("저장된 시험 데이터가 없습니다. '데이터 추가' 메뉴에서 먼저 데이터를 추가해주세요.")
    else:
        # removed: shortcuts section (badge_cols)
        
        if not st.session_state.test_started:
            if st.session_state.test_data: # If we have data but not "started" (returned from menu)
                # Ask to resume or restart
                st.info("💡 진행 중인 시험이 있습니다. 이어서 하시겠습니까?")
                col_res, col_new = st.columns(2)
                with col_res:
                    if st.button("🔄 이어서 하기", width="stretch"):
                        st.session_state.test_started = True
                        st.rerun()
                with col_new:
                    if st.button("🆕 새로 시작하기", width="stretch"):
                        st.session_state.test_started = False
                        st.session_state.test_data = []
                        st.session_state.current_index = 0
                        st.session_state.user_answers = []
                        st.session_state.test_result_saved = False
                        if "paper_answers" in st.session_state: del st.session_state.paper_answers
                        if "paper_file_content" in st.session_state: del st.session_state.paper_file_content
                        st.rerun()
            else:
                if not st.session_state.selected_test_date_str and available_dates:
                    st.session_state.selected_test_date_str = available_dates[0]
                
                if "test_mode" not in st.session_state:
                    st.session_state.test_mode = "단어 맞추기 (1단어씩 진행)"
                
                st.markdown("##### 📝 테스트 방식")
                test_mode_options = [
                    "단어 맞추기 (1단어씩 진행)",
                    "⌨️ 타자 입력 시험 (키보드)",
                    "시험지 테스트 (전체 문제)",
                    "시험지 테스트 (10개 랜덤)",
                ]
                cur_tm = st.session_state.get("test_mode", test_mode_options[0])
                tm_idx = test_mode_options.index(cur_tm) if cur_tm in test_mode_options else 0
                selected_test_mode = st.radio(
                    "방식",
                    test_mode_options,
                    horizontal=True,
                    label_visibility="collapsed",
                    index=tm_idx,
                )
                
                st.markdown("##### 📅 시험 범위 선택")
                col_date, col_start = st.columns([3, 1])
                with col_date:
                    def format_date_with_scope(d):
                        scope = db.get_test_metadata(d).get("scope", "")
                        return f"{d} 📘 {scope}" if scope else f"{d} 📘"
                        
                    selected_date = st.selectbox("시험 날짜 선택", available_dates, 
                                                 label_visibility="collapsed",
                                                 format_func=format_date_with_scope,
                                                 index=available_dates.index(st.session_state.selected_test_date_str) if st.session_state.selected_test_date_str in available_dates else get_default_date_index(available_dates))
                with col_start:
                    start_btn = st.button("시험 시작", width="stretch")
                
                if selected_date != st.session_state.selected_test_date_str:
                    st.session_state.selected_test_date_str = selected_date
                    st.rerun()

                # 빠른 숏컷 버튼 그룹
                st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)
                col_sc1, col_sc2, col_sc3 = st.columns(3)
                with col_sc1:
                    if st.button("➕ 이 날짜에 단어 추가하기", use_container_width=True, key=f"shortcut_add_test_{selected_date}"):
                        st.session_state.menu_selection = "데이터 추가"
                        st.session_state.test_started = False
                        st.rerun()
                with col_sc2:
                    if st.button("📖 이 날짜 단어 공부하기", use_container_width=True, type="primary", key=f"shortcut_study_test_{selected_date}"):
                        st.session_state.menu_selection = "단어 공부"
                        st.session_state.test_started = False
                        raw_data = db.load_test_data(selected_date)
                        if raw_data:
                            api_key = config_manager.get_gemini_api_key()
                            needs_update = any(
                                not item.get("meaning", "").strip() or 
                                not item.get("kids_hint", {}).get("korean_meaning", "").strip()
                                for item in raw_data
                            )
                            if needs_update:
                                with st.spinner("⏳ 단어의 뜻과 힌트 정보를 AI로 채우고 있습니다..."):
                                    raw_data = utils.fetch_word_details_with_gemini(raw_data, api_key)
                                    db.save_test_data(selected_date, raw_data)
                            if "kids_ai_error" in st.session_state:
                                del st.session_state["kids_ai_error"]
                            st.session_state.kids_study_data = raw_data
                            st.session_state.kids_study_index = 0
                            st.session_state.kids_study_started = True
                            st.session_state.kids_study_date_val = selected_date
                            st.session_state.kids_studied_bonus_words = []
                            st.rerun()
                        else:
                            st.error("해당 날짜에 데이터가 없습니다.")
                with col_sc3:
                    if st.button("🎮 이 날짜 키즈 게임하기", use_container_width=True, key=f"shortcut_game_test_{selected_date}"):
                        st.session_state.menu_selection = "키즈 게임"
                        st.session_state.test_started = False
                        st.session_state.kids_game_started = False
                        st.rerun()

                if start_btn:
                    raw_data = db.load_test_data(st.session_state.selected_test_date_str)
                    if isinstance(raw_data, list) and raw_data:
                        # Shuffle data
                        import random
                        random.shuffle(raw_data)
                        
                        # Handle 10 random questions slice
                        if "10개 랜덤" in selected_test_mode:
                            raw_data = raw_data[:10]
                            
                        st.session_state.test_mode = selected_test_mode
                        st.session_state.test_data = raw_data
                        st.session_state.current_index = 0
                        st.session_state.user_answers = []
                        st.session_state.test_started = True
                        st.session_state.answer_revealed = False
                        st.session_state.test_result_saved = False
                        st.session_state.typing_exam_summary = None
                        st.session_state.pop("typing_exam_uid", None)
                        if "paper_answers" in st.session_state: del st.session_state.paper_answers
                        if "paper_file_content" in st.session_state: del st.session_state.paper_file_content
                        st.rerun()
                    else:
                        st.error("해당 날짜에 데이터가 없습니다.")
        else:
            # Test in progress
            # When leaving the test menu, we want to set test_started = False but KEEP test_data
            # This is handled by st.sidebar click not resetting it, and we treat test_started as the "ACTIVE LOOP" flag.
            selected_date = st.session_state.selected_test_date_str
            total = len(st.session_state.test_data)
            
            if "타자 입력" in st.session_state.get("test_mode", ""):
                typing_game_ui.render_typing_exam_mode(selected_date, st.session_state.test_data)

            elif st.session_state.get("test_mode", "").startswith("시험지"):
                # ======== PAPER TEST MODE ========
                st.subheader(f"📝 {selected_date} 시험지 테스트")
                st.caption(f"총 {total}문제가 준비되었습니다.")
                
                show_answers = st.toggle("정답 보기", key="paper_show_answers")
                st.markdown("---")
                
                import streamlit.components.v1 as components
                
                # Floating Pen/Eraser Panel Overlay
                components.html(f"""
                <script>
                (function() {{
                    var pd = window.parent.document;

                    var existingTools = pd.getElementById("pen-tools");
                    if (existingTools) existingTools.remove();
                    var existingOverlay = pd.getElementById("drawing-overlay");
                    if (existingOverlay) existingOverlay.remove();

                    var container = pd.querySelector('.block-container') || pd.querySelector('.main') || pd.body;
                    if (pd.defaultView.getComputedStyle(container).position === 'static') {{
                        container.style.position = 'relative';
                    }}

                    var tools = pd.createElement('div');
                    tools.id = "pen-tools";
                    tools.style.cssText = `
                        position: fixed;
                        top: 65px;
                        right: 20px;
                        z-index: 999999;
                        display: flex;
                        align-items: center;
                        gap: 6px;
                        padding: 6px 12px;
                        background: rgba(255, 255, 255, 0.95);
                        backdrop-filter: blur(12px);
                        -webkit-backdrop-filter: blur(12px);
                        border-radius: 50px;
                        box-shadow: 0 8px 25px rgba(0,0,0,0.15), 0 2px 5px rgba(0,0,0,0.05);
                        border: 1px solid rgba(200,200,200,0.5);
                        font-family: 'Inter', system-ui, sans-serif;
                        user-select: none;
                        touch-action: none;
                    `;

                    tools.innerHTML = `
                        <button id="penToggleBtn" style="padding: 6px 14px; font-size: 13px; background: linear-gradient(135deg, #4338ca, #6366f1); color: white; border: none; border-radius: 20px; cursor: pointer; font-weight: bold; box-shadow: 0 2px 6px rgba(67,56,202,0.3); transition: all 0.2s;">✍️ 펜 사용중</button>
                        <div id="penOptionsGroup" style="display: flex; align-items: center; gap: 6px;">
                            <button id="colorBlue" style="width: 24px; height: 24px; border-radius: 50%; background: #4338ca; border: 2px solid white; cursor: pointer; box-shadow: 0 1px 4px rgba(0,0,0,0.3); transition: transform 0.15s;" title="파랑"></button>
                            <button id="colorRed" style="width: 24px; height: 24px; border-radius: 50%; background: #e11d48; border: 2px solid white; cursor: pointer; opacity: 0.5; transition: transform 0.15s;" title="빨강"></button>
                            <button id="colorBlack" style="width: 24px; height: 24px; border-radius: 50%; background: #0f172a; border: 2px solid white; cursor: pointer; opacity: 0.5; transition: transform 0.15s;" title="검정"></button>
                            <div style="width: 1px; height: 16px; background: #ccc; margin: 0 2px;"></div>
                            <button id="eraserBtn" style="padding: 5px 12px; font-size: 12px; background: #f3f4f6; color: #374151; border: 1px solid #d1d5db; border-radius: 15px; cursor: pointer; font-weight: bold; transition: all 0.2s;">🧽 지우개</button>
                        </div>
                    `;

                    pd.body.appendChild(tools);

                    var isPenActive = true;
                    var currentMode = "pen";
                    var currentColor = "#4338ca";
                    var currentLineWidth = 4;
                    var isDrawing = false;
                    var lastPos = {{ x: 0, y: 0 }};

                    var overlay = pd.createElement('canvas');
                    overlay.id = "drawing-overlay";
                    overlay.style.cssText = `
                        position: absolute;
                        top: 0;
                        left: 0;
                        z-index: 99999;
                        pointer-events: auto;
                        touch-action: none;
                        cursor: crosshair;
                    `;
                    container.appendChild(overlay);

                    function resizeCanvas() {{
                        var body = pd.body;
                        var html = pd.documentElement;
                        var width = Math.max(body.scrollWidth, body.offsetWidth, html.clientWidth, html.scrollWidth, html.offsetWidth);
                        var height = Math.max(body.scrollHeight, body.offsetHeight, html.clientHeight, html.scrollHeight, html.offsetHeight);
                        
                        var ctx = overlay.getContext('2d');
                        var tempCanvas = pd.createElement('canvas');
                        tempCanvas.width = overlay.width;
                        tempCanvas.height = overlay.height;
                        if (overlay.width > 0 && overlay.height > 0) {{
                            tempCanvas.getContext('2d').drawImage(overlay, 0, 0);
                        }}
                        
                        overlay.width = width;
                        overlay.height = height;
                        overlay.style.width = width + "px";
                        overlay.style.height = height + "px";
                        
                        if (tempCanvas.width > 0 && tempCanvas.height > 0) {{
                            ctx.drawImage(tempCanvas, 0, 0);
                        }}
                    }}

                    resizeCanvas();
                    window.addEventListener('resize', resizeCanvas);

                    var ctx = overlay.getContext('2d');

                    function applyStrokeStyle() {{
                        ctx.lineCap = "round";
                        ctx.lineJoin = "round";
                        if (currentMode === "eraser") {{
                            ctx.globalCompositeOperation = 'destination-out';
                            ctx.lineWidth = 35;
                        }} else {{
                            ctx.globalCompositeOperation = 'source-over';
                            ctx.strokeStyle = currentColor;
                            ctx.lineWidth = currentLineWidth;
                        }}
                    }}

                    function getPos(e) {{
                        var rect = overlay.getBoundingClientRect();
                        var clientX = e.clientX;
                        var clientY = e.clientY;
                        if (e.touches && e.touches.length > 0) {{
                            clientX = e.touches[0].clientX;
                            clientY = e.touches[0].clientY;
                        }} else if (e.changedTouches && e.changedTouches.length > 0) {{
                            clientX = e.changedTouches[0].clientX;
                            clientY = e.changedTouches[0].clientY;
                        }}
                        var scaleX = overlay.width / rect.width;
                        var scaleY = overlay.height / rect.height;
                        return {{
                            x: (clientX - rect.left) * scaleX,
                            y: (clientY - rect.top) * scaleY
                        }};
                    }}

                    function startDraw(e) {{
                        if (!isPenActive) return;
                        if (e.button !== undefined && e.button !== 0) return;
                        isDrawing = true;
                        lastPos = getPos(e);
                        
                        applyStrokeStyle();
                        ctx.beginPath();
                        ctx.moveTo(lastPos.x, lastPos.y);
                        ctx.lineTo(lastPos.x + 0.1, lastPos.y + 0.1);
                        ctx.stroke();
                    }}

                    function moveDraw(e) {{
                        if (!isDrawing || !isPenActive) return;
                        e.preventDefault();
                        var pos = getPos(e);
                        applyStrokeStyle();
                        ctx.beginPath();
                        ctx.moveTo(lastPos.x, lastPos.y);
                        ctx.lineTo(pos.x, pos.y);
                        ctx.stroke();
                        lastPos = pos;
                    }}

                    function endDraw(e) {{
                        isDrawing = false;
                    }}

                    overlay.addEventListener('pointerdown', function(e) {{ startDraw(e); }}, {{ passive: false }});
                    overlay.addEventListener('pointermove', function(e) {{ moveDraw(e); }}, {{ passive: false }});
                    overlay.addEventListener('pointerup', endDraw);
                    overlay.addEventListener('pointercancel', endDraw);

                    overlay.addEventListener('touchstart', function(e) {{ if (!window.PointerEvent) startDraw(e); }}, {{ passive: false }});
                    overlay.addEventListener('touchmove', function(e) {{ if (!window.PointerEvent) moveDraw(e); }}, {{ passive: false }});
                    overlay.addEventListener('touchend', function(e) {{ if (!window.PointerEvent) endDraw(e); }});

                    var toggleBtn = tools.querySelector('#penToggleBtn');
                    var eraserBtn = tools.querySelector('#eraserBtn');
                    var colorBlue = tools.querySelector('#colorBlue');
                    var colorRed = tools.querySelector('#colorRed');
                    var colorBlack = tools.querySelector('#colorBlack');

                    function updateUIState() {{
                        if (currentMode === "eraser") {{
                            eraserBtn.style.background = "#e11d48";
                            eraserBtn.style.color = "#ffffff";
                            eraserBtn.style.borderColor = "#be123c";
                            colorBlue.style.opacity = "0.4";
                            colorRed.style.opacity = "0.4";
                            colorBlack.style.opacity = "0.4";
                            colorBlue.style.transform = "scale(1)";
                            colorRed.style.transform = "scale(1)";
                            colorBlack.style.transform = "scale(1)";
                        }} else {{
                            eraserBtn.style.background = "#f3f4f6";
                            eraserBtn.style.color = "#374151";
                            eraserBtn.style.borderColor = "#d1d5db";
                            colorBlue.style.opacity = currentColor === "#4338ca" ? "1" : "0.4";
                            colorRed.style.opacity = currentColor === "#e11d48" ? "1" : "0.4";
                            colorBlack.style.opacity = currentColor === "#0f172a" ? "1" : "0.4";
                            colorBlue.style.transform = currentColor === "#4338ca" ? "scale(1.2)" : "scale(1)";
                            colorRed.style.transform = currentColor === "#e11d48" ? "scale(1.2)" : "scale(1)";
                            colorBlack.style.transform = currentColor === "#0f172a" ? "scale(1.2)" : "scale(1)";
                        }}
                    }}

                    toggleBtn.addEventListener('click', function() {{
                        isPenActive = !isPenActive;
                        if (isPenActive) {{
                            toggleBtn.innerHTML = "✍️ 펜 사용중";
                            toggleBtn.style.background = "linear-gradient(135deg, #4338ca, #6366f1)";
                            overlay.style.pointerEvents = "auto";
                            overlay.style.cursor = "crosshair";
                        }} else {{
                            toggleBtn.innerHTML = "✋ 이동 모드";
                            toggleBtn.style.background = "linear-gradient(135deg, #f59e0b, #d97706)";
                            overlay.style.pointerEvents = "none";
                            overlay.style.cursor = "default";
                        }}
                    }});

                    colorBlue.addEventListener('click', function() {{ currentColor = "#4338ca"; currentMode = "pen"; updateUIState(); }});
                    colorRed.addEventListener('click', function() {{ currentColor = "#e11d48"; currentMode = "pen"; updateUIState(); }});
                    colorBlack.addEventListener('click', function() {{ currentColor = "#0f172a"; currentMode = "pen"; updateUIState(); }});

                    eraserBtn.addEventListener('click', function() {{
                        if (currentMode === "eraser") {{
                            currentMode = "pen";
                        }} else {{
                            currentMode = "eraser";
                        }}
                        updateUIState();
                    }});

                    updateUIState();

                    window.addEventListener('beforeunload', function() {{
                        if (tools) tools.remove();
                        if (overlay) overlay.remove();
                    }});

                    setTimeout(function() {{
                        var q1 = pd.getElementById("q1-anchor");
                        if(q1) {{
                            var headerHeight = 80;
                            var top = q1.getBoundingClientRect().top + pd.defaultView.pageYOffset - headerHeight;
                            pd.defaultView.scrollTo({{top: top, behavior: "smooth"}});
                        }}
                    }}, 800);
                }})();
                </script>
                """, height=0)
                
                # Questions list
                for i, current_item in enumerate(st.session_state.test_data):
                    word = current_item['word']
                    example = current_item['example']
                    inflected_form = current_item.get('inflected_form', None)
                    blanked_example = utils.get_blanked_sentence(example, word, inflected_form)
                    
                    q1_id = 'id="q1-anchor"' if i == 0 else ""
                    st.markdown(f"<div {q1_id} style='font-size: 1.1rem; margin-top: 10px;'><b>Q{i+1}.</b> {blanked_example}</div>", unsafe_allow_html=True)
                    
                    answer_text = word if show_answers else ""
                    st.markdown(f"""
                        <div style='margin: 10px 0 20px 10px; border-bottom: 2px dashed #ccc; height: 35px; width: 80%; opacity: 0.8; display: flex; align-items: center; padding-left: 10px; font-weight: bold; color: #4338ca;'>
                            {answer_text}
                        </div>
                    """, unsafe_allow_html=True)
                
                st.markdown("---")
                col_b1, col_b2, col_b3 = st.columns([1, 1, 1])
                with col_b2:
                    if st.button("⬅️ 메인으로", use_container_width=True, key="paper_back_to_main"):
                        st.session_state.test_started = False
                        st.rerun()

            elif not st.session_state.get("test_mode", "").startswith("시험지"):
                # ======== STANDARD INTERACTIVE MODE ========
                idx = st.session_state.current_index
                if idx < total:
                    current_item = st.session_state.test_data[idx]
                    word = current_item['word']
                    example = current_item['example']
                    inflected_form = current_item.get('inflected_form', None)
                
                    # Header showing progress (Compact for mobile)
                    st.markdown(f"**문제 {idx + 1} / {total}**")
                    
                    # 게임형 하트 HUD (우측 상단 고정)
                    hearts = st.session_state.get('hearts', 3)
                    heart_html = '<div class="mc-heart-hud">'
                    for i in range(3):
                        if i < hearts:
                            heart_html += '<span class="mc-heart">❤️</span>'
                        else:
                            heart_html += '<span class="mc-heart-empty">❤️</span>'
                    heart_html += '</div>'
                    st.markdown(heart_html, unsafe_allow_html=True)
                    
                    # Middle Section: Example and Feedback
                    example_container = st.container()
                    with example_container:
                        blanked = utils.get_blanked_sentence(example, word, inflected_form)
                        st.markdown(f"""
                            <div class="example-container">
                                <div class="example-text">{blanked}</div>
                            </div>
                        """, unsafe_allow_html=True)
                    
                    # 인덱스가 바뀌면 피드백 숨기기 (또는 오답 리셋용 쿨다운 체크)
                    if st.session_state.feedback_idx != idx:
                        st.session_state.show_feedback = False
                    
                    if st.session_state.show_feedback and st.session_state.feedback_idx == idx:
                        with st.container():
                            if st.session_state.is_correct:
                                amount = 10 # 기본 보상 금액
                                # Correct Feedback: Premium 3-Reel Slot Machine
                                st.markdown(f"""
                                    <div class="feedback-overlay">
                                        <div style="color: gold; margin-bottom: 15px; font-weight: bold; font-size: 1.2rem;">JACKPOT! 보상 획득! 🎰</div>
                                        <div class="slot-machine-3reel">
                                            <div class="reel-window"><div class="reel-strip reel-1">
                                                <div class="reel-item">7</div><div class="reel-item">2</div><div class="reel-item">5</div><div class="reel-item">8</div><div class="reel-item">0</div><div class="reel-item">1</div><div class="reel-item">2</div><div class="reel-item">0</div><div class="reel-item">{amount // 10}</div>
                                            </div></div>
                                            <div class="reel-window"><div class="reel-strip reel-2">
                                                <div class="reel-item">7</div><div class="reel-item">0</div><div class="reel-item">5</div><div class="reel-item">1</div><div class="reel-item">2</div><div class="reel-item">3</div><div class="reel-item">4</div><div class="reel-item">5</div><div class="reel-item">{amount % 10}</div>
                                            </div></div>
                                            <div class="reel-window"><div class="reel-strip reel-3">
                                                <div class="reel-item">7</div><div class="reel-item">💰</div><div class="reel-item">0</div><div class="reel-item">10</div><div class="reel-item">BAR</div><div class="reel-item">5</div><div class="reel-item">8</div><div class="reel-item">🍒</div><div class="reel-item">🪙</div>
                                            </div></div>
                                        </div>
                                        <div style="font-size: 2rem; font-weight: bold; color: gold; animation: pulse 0.5s infinite alternate; text-shadow: 0 0 10px gold;">💰 +{amount} COINS!</div>
                                    </div>
                                """, unsafe_allow_html=True)
                                
                                # 슬롯 머신 효과음 재생 (메인 DOM 직접 주입 방식)
                                play_sound(B64_JACKPOT_SOUND)
                                
                                feedback_duration = 5500 # 5.5초 연출 완료 즉시 전환
                            else:
                                # 오답: 하트 감소 + 마인크래프트 Try Again 오버레이
                                current_hearts = st.session_state.get('hearts', 3)
                                current_hearts -= 1
                                if current_hearts <= 0:
                                    current_hearts = 3  # 하트 소진 시 자동 충전
                                st.session_state.hearts = current_hearts
                                
                                # 마인크래프트 Try Again 오버레이 렌더링
                                st.markdown(f"""
                                    <div class="mc-try-again-overlay">
                                        <div class="mc-try-again-box">
                                            <div class="mc-try-again-text">TRY AGAIN</div>
                                            <div class="mc-try-again-sub">Wrong answer...<br>♥ {current_hearts} lives left</div>
                                        </div>
                                    </div>
                                """, unsafe_allow_html=True)
                                feedback_duration = 1600  # 1.6초 연출
                                
                            # Auto-reset state after dynamic duration
                            components.html(f"""
                                <script>
                                setTimeout(() => {{
                                    const btn = window.parent.document.querySelector('button[aria-label="Feedback Reset"]');
                                    if (btn) {{
                                        btn.click();
                                    }}
                                }}, {feedback_duration});
                                </script>
                            """, height=0)
                            # Hidden button for JS to click
                            if st.button("Feedback Reset", key="feedback_reset_btn_vlc", help="hidden"):
                                # 정답인 경우에만 성공 처리를 완료하고 다음 문제로 이동
                                if st.session_state.get('is_correct'):
                                    st.session_state.current_index += 1
                                    st.session_state.answer_revealed = False
                                    st.session_state.is_correct = False
                                
                                st.session_state.show_feedback = False
                                st.rerun()

                    # Coin Display logic
                    stats = db.get_user_stats()
                    # Check if currently rewarded
                    rewarded_keys = stats.get("rewarded_questions", [])
                    current_reward_key = f"{st.session_state.selected_test_date_str}:{word}"
                    is_already_rewarded = current_reward_key in rewarded_keys
                    
                    coin_reward_html = ""
                    if is_already_rewarded:
                        coin_reward_html = '<span style="font-size: 0.8rem; color: #ffd700; margin-left: 5px;">(🪙 획득 완료)</span>'

                    st.markdown(f"""
                        <div class="coin-indicator {'hit-animation' if st.session_state.get('is_correct') else ''}">
                            <span class="coin-icon">🪙</span>
                            <span>{stats.get('total_coins', 0):,}</span>
                        </div>
                    """, unsafe_allow_html=True)
                
                    if is_already_rewarded:
                        st.caption("✅ 이 단어는 이미 코인을 획득했습니다.")

                    # Bottom Section: Scrambled spelling puzzle setup
                    import re
                    state_key_test_scramble = f"test_scramble_{idx}"
                    if state_key_test_scramble not in st.session_state:
                        letters = list(re.sub(r'[^a-zA-Z]', '', word.lower()))
                        import random
                        random.shuffle(letters)
                        letters_with_ids = [{"id": f"tl_{i}_{char}", "char": char} for i, char in enumerate(letters)]
                        st.session_state[state_key_test_scramble] = letters_with_ids
                    
                    letters = st.session_state[state_key_test_scramble]
                    clean_word = re.sub(r'[^a-zA-Z]', '', word).lower()
                    
                    import json
                    json_letters = json.dumps(letters)
                    
                    st.markdown("##### 🧩 아래 글자 카드를 선택하거나 드래그하여 정답 단어를 완성하세요!")
                    
                    raw_scramble_html = """
                    <!DOCTYPE html>
                    <html>
                    <head>
                    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
                    <style>
                      body {
                        font-family: 'Inter', 'Pretendard', sans-serif;
                        margin: 0;
                        padding: 10px;
                        background-color: transparent;
                        user-select: none;
                        touch-action: manipulation;
                      }
                      .game-container {
                        display: flex;
                        flex-direction: column;
                        align-items: center;
                        gap: 20px;
                        width: 100%;
                      }
                      
                      /* Drop Zone (슬롯 영역) */
                      .drop-container {
                        display: flex;
                        justify-content: center;
                        flex-wrap: wrap;
                        gap: 10px;
                        padding: 20px;
                        background: #ffffff;
                        border: 3px solid #e2e8f0;
                        border-radius: 20px;
                        min-height: 80px;
                        width: 95%;
                        max-width: 600px;
                        box-shadow: 0 4px 6px rgba(0,0,0,0.02);
                      }
                      
                      .slot {
                        width: 60px;
                        height: 60px;
                        border: 3px dashed #818cf8;
                        background-color: #f5f3ff;
                        border-radius: 16px;
                        display: flex;
                        justify-content: center;
                        align-items: center;
                        font-size: 2.2rem;
                        font-weight: 900;
                        color: #818cf8;
                        box-shadow: inset 0 2px 6px rgba(129,140,248,0.1);
                        position: relative;
                        transition: all 0.2s;
                        cursor: pointer;
                      }
                      
                      .slot.drag-over {
                        background-color: #ede9fe;
                        border-color: #6366f1;
                        transform: scale(1.05);
                      }

                      /* Drag Zone (문자 카드 선택 영역) */
                      .drag-container {
                        display: flex;
                        justify-content: center;
                        flex-wrap: wrap;
                        gap: 12px;
                        padding: 15px;
                        width: 95%;
                        max-width: 600px;
                        min-height: 80px;
                      }
                      
                      .tile {
                        width: 60px;
                        height: 60px;
                        background: linear-gradient(135deg, #6366f1, #4f46e5);
                        color: white;
                        font-size: 2.2rem;
                        font-weight: 900;
                        line-height: 56px;
                        text-align: center;
                        border-radius: 16px;
                        border-bottom: 5px solid #3730a3;
                        box-shadow: 0 6px 12px rgba(79,70,229,0.25);
                        text-shadow: 1px 2px 3px rgba(0,0,0,0.15);
                        cursor: grab;
                        user-select: none;
                        transition: all 0.15s cubic-bezier(0.4, 0, 0.2, 1);
                      }
                      
                      .tile:active {
                        cursor: grabbing;
                        transform: scale(0.95);
                        box-shadow: 0 2px 4px rgba(79,70,229,0.2);
                      }
                      
                      .tile.dragging {
                        opacity: 0.5;
                        transform: scale(1.1);
                      }
                      
                      /* 제출 버튼 */
                      .btn-submit {
                        background: linear-gradient(135deg, #10b981, #059669);
                        color: white;
                        border: none;
                        padding: 15px 40px;
                        font-size: 1.3rem;
                        font-weight: 800;
                        border-radius: 50px;
                        cursor: pointer;
                        box-shadow: 0 6px 15px rgba(16,185,129,0.3);
                        border-bottom: 4px solid #047857;
                        transition: all 0.1s;
                        width: 95%;
                        max-width: 300px;
                        margin-top: 10px;
                      }
                      .btn-submit:active {
                        transform: translateY(2px);
                        border-bottom-width: 1px;
                        box-shadow: 0 2px 6px rgba(16,185,129,0.2);
                      }
                    </style>
                    </head>
                    <body>
                    <div class="game-container">
                      <div class="drop-container" id="dropContainer"></div>
                      <div class="drag-container" id="dragContainer"></div>
                      <button class="btn-submit" id="submitBtn">🧩 다 맞췄어요! 정답 확인</button>
                    </div>

                    <script>
                      const word = "{clean_word}";
                      const letters = {json_letters};
                      
                      const dropContainer = document.getElementById("dropContainer");
                      const dragContainer = document.getElementById("dragContainer");
                      const submitBtn = document.getElementById("submitBtn");
                      
                      const slots = new Array(word.length).fill(null);
                      
                      for (let i = 0; i < word.length; i++) {
                        const slot = document.createElement("div");
                        slot.className = "slot";
                        slot.dataset.index = i;
                        slot.innerText = "?";
                        
                        slot.addEventListener("dragover", (e) => {
                          e.preventDefault();
                          if (!slots[i]) {
                            slot.classList.add("drag-over");
                          }
                        });
                        
                        slot.addEventListener("dragleave", () => {
                          slot.classList.remove("drag-over");
                        });
                        
                        slot.addEventListener("drop", (e) => {
                          e.preventDefault();
                          slot.classList.remove("drag-over");
                          const tileId = e.dataTransfer.getData("text/plain");
                          handleTilePlace(tileId, i);
                        });
                        
                        slot.addEventListener("click", () => {
                          if (slots[i]) {
                            handleTileRemove(i);
                          }
                        });
                        
                        dropContainer.appendChild(slot);
                      }
                      
                      function renderTiles() {
                        dragContainer.innerHTML = "";
                        letters.forEach(letter => {
                          if (slots.includes(letter.id)) return;
                          
                          const tile = document.createElement("div");
                          tile.className = "tile";
                          tile.id = letter.id;
                          tile.innerText = letter.char.toUpperCase();
                          tile.draggable = true;
                          
                          tile.addEventListener("dragstart", (e) => {
                            tile.classList.add("dragging");
                            e.dataTransfer.setData("text/plain", tile.id);
                          });
                          
                          tile.addEventListener("dragend", () => {
                            tile.classList.remove("dragging");
                          });
                          
                          tile.addEventListener("click", () => {
                            const emptyIndex = slots.indexOf(null);
                            if (emptyIndex !== -1) {
                              handleTilePlace(tile.id, emptyIndex);
                            }
                          });
                          
                          setupTouchDrag(tile);
                          dragContainer.appendChild(tile);
                        });
                      }
                      
                      function handleTilePlace(tileId, slotIndex) {
                        const prevSlotIdx = slots.indexOf(tileId);
                        if (prevSlotIdx !== -1) {
                          slots[prevSlotIdx] = null;
                          const prevSlot = dropContainer.children[prevSlotIdx];
                          prevSlot.innerText = "?";
                          prevSlot.style.borderStyle = "dashed";
                          prevSlot.style.background = "#f5f3ff";
                          prevSlot.style.borderColor = "#818cf8";
                          prevSlot.style.color = "#818cf8";
                          prevSlot.style.boxShadow = "inset 0 2px 6px rgba(129,140,248,0.1)";
                        }
                        
                        slots[slotIndex] = tileId;
                        const tileObj = letters.find(l => l.id === tileId);
                        
                        const slot = dropContainer.children[slotIndex];
                        slot.innerText = tileObj.char.toUpperCase();
                        slot.style.borderStyle = "solid";
                        slot.style.background = "linear-gradient(135deg, #6366f1, #4f46e5)";
                        slot.style.borderColor = "#3730a3";
                        slot.style.color = "white";
                        slot.style.boxShadow = "0 4px 8px rgba(79,70,229,0.2)";
                        
                        renderTiles();
                      }
                      
                      function handleTileRemove(slotIndex) {
                        slots[slotIndex] = null;
                        const slot = dropContainer.children[slotIndex];
                        slot.innerText = "?";
                        slot.style.borderStyle = "dashed";
                        slot.style.background = "#f5f3ff";
                        slot.style.borderColor = "#818cf8";
                        slot.style.color = "#818cf8";
                        slot.style.boxShadow = "inset 0 2px 6px rgba(129,140,248,0.1)";
                        
                        renderTiles();
                      }
                      
                      function setupTouchDrag(tile) {
                        let offsetX = 0, offsetY = 0;
                        
                        tile.addEventListener("touchstart", (e) => {
                          const touch = e.touches[0];
                          offsetX = touch.clientX - tile.getBoundingClientRect().left;
                          offsetY = touch.clientY - tile.getBoundingClientRect().top;
                          tile.classList.add("dragging");
                        }, { passive: true });
                        
                        tile.addEventListener("touchmove", (e) => {
                          const touch = e.touches[0];
                          tile.style.position = "fixed";
                          tile.style.zIndex = "1000";
                          tile.style.left = (touch.clientX - offsetX) + "px";
                          tile.style.top = (touch.clientY - offsetY) + "px";
                        }, { passive: true });
                        
                        tile.addEventListener("touchend", (e) => {
                          tile.classList.remove("dragging");
                          tile.style.position = "static";
                          tile.style.zIndex = "auto";
                          
                          const touch = e.changedTouches[0];
                          const targetEl = document.elementFromPoint(touch.clientX, touch.clientY);
                          let slotEl = null;
                          if (targetEl) {
                            slotEl = targetEl.closest(".slot");
                          }
                          
                          if (slotEl) {
                            const slotIdx = parseInt(slotEl.dataset.index);
                            if (!slots[slotIdx]) {
                              handleTilePlace(tile.id, slotIdx);
                              return;
                            }
                          }
                          renderTiles();
                        });
                      }
                      
                      renderTiles();
                      
                      submitBtn.addEventListener("click", () => {
                        let assembled = "";
                        let isComplete = true;
                        for (let i = 0; i < slots.length; i++) {
                          if (slots[i]) {
                            const tileObj = letters.find(l => l.id === slots[i]);
                            assembled += tileObj.char;
                          } else {
                            isComplete = false;
                          }
                        }
                        
                        if (!isComplete || assembled.length === 0) {
                          alert("모든 빈칸에 글자 카드를 선택하거나 드래그하여 완성한 후 정답 확인을 눌러주세요!");
                          return;
                        }
                        
                        const pw = window.parent;
                        const pd = pw.document;
                        let input = pd.querySelector('input[aria-label="TEST_SCRAMBLE_INPUT_RECEIVER"]');
                        if (!input) {
                          const allInputs = pd.querySelectorAll('div[data-testid="stTextInput"] input');
                          for (let inp of allInputs) {
                            if (inp.getAttribute('aria-label') === "TEST_SCRAMBLE_INPUT_RECEIVER") {
                              input = inp;
                              break;
                            }
                          }
                        }
                        
                        if (input) {
                          input.focus();
                          if (input._valueTracker) {
                            input._valueTracker.setValue(assembled + "_prev");
                          }
                          const nativeSetter = Object.getOwnPropertyDescriptor(pw.HTMLInputElement.prototype, "value").set;
                          nativeSetter.call(input, assembled);
                          input.dispatchEvent(new pw.Event('input', { bubbles: true, cancelable: true }));
                          input.dispatchEvent(new pw.Event('change', { bubbles: true, cancelable: true }));
                          input.dispatchEvent(new pw.KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true }));
                          input.dispatchEvent(new pw.KeyboardEvent('keyup', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true }));
                          input.blur();
                        }
                      });
                    </script>
                    </body>
                    </html>
                    """
                    
                    import streamlit.components.v1 as components
                    test_scramble_html = f"<!-- test_scramble_comp_{idx}_{word}_{clean_word} -->\n" + raw_scramble_html.replace("{clean_word}", clean_word).replace("{json_letters}", json_letters)
                    iframe_height = 360 + max(0, (len(word) - 5) * 18)
                    components.html(test_scramble_html, height=iframe_height)
                    
                    # Bi-directional stream receiver via invisible input block
                    st.markdown('<div style="position: absolute; opacity: 0; width: 1px; height: 1px; overflow: hidden; left: -9999px;">', unsafe_allow_html=True)
                    received_scramble_ans = st.text_input("TEST_SCRAMBLE_INPUT_RECEIVER", key=f"test_scramble_bridge_comp_{idx}_{word}", label_visibility="collapsed")
                    st.markdown('</div>', unsafe_allow_html=True)
                    
                    # Controls panel
                    col_p1, col_p2, col_p3 = st.columns([1.5, 2, 1.5])
                    with col_p1:
                        if st.button("➡️ PASS", use_container_width=True, key=f"test_scramble_pass_btn_{idx}"):
                            if len(st.session_state.user_answers) == st.session_state.current_index:
                                st.session_state.user_answers.append({
                                    "word": word,
                                    "example": example,
                                    "user_input": "",
                                    "is_correct": False
                                })
                            st.session_state.current_index += 1
                            st.session_state.show_feedback = None
                            st.session_state.answer_revealed = False
                            st.session_state.last_processed_test_scramble = None
                            if state_key_test_scramble in st.session_state:
                                del st.session_state[state_key_test_scramble]
                            st.rerun()
                    with col_p3:
                        if st.button("💡 힌트 보기", use_container_width=True, key=f"test_scramble_hint_btn_{idx}"):
                            st.session_state.answer_revealed = True
                            st.rerun()
                    
                    if received_scramble_ans:
                        if st.session_state.get("last_processed_test_scramble") == received_scramble_ans:
                            pass
                        else:
                            st.session_state.last_processed_test_scramble = received_scramble_ans
                            user_answer = received_scramble_ans.lower()
                            
                            # Clear input in DOM
                            components.html("""<script>
                                var input = window.parent.document.querySelector('input[aria-label="TEST_SCRAMBLE_INPUT_RECEIVER"]');
                                if (input) {
                                    if (input._valueTracker) input._valueTracker.setValue("_prev");
                                    var nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
                                    nativeSetter.call(input, "");
                                    input.dispatchEvent(new Event('input', { bubbles: true }));
                                    input.dispatchEvent(new Event('change', { bubbles: true }));
                                }
                            </script>""", height=0)
                            
                            is_correct = utils.check_answer(user_answer, word)
                            
                            st.session_state.is_correct = is_correct
                            st.session_state.show_feedback = True
                            st.session_state.feedback_idx = idx
                            
                            if is_correct:
                                if len(st.session_state.user_answers) == st.session_state.current_index:
                                    st.session_state.user_answers.append({
                                        "word": word,
                                        "example": example,
                                        "user_input": user_answer,
                                        "is_correct": True
                                    })
                                    
                                awarded, new_total = db.add_coins(10, st.session_state.selected_test_date_str, word)
                                if awarded:
                                    st.toast(f"💰 +10 코인 획득!", icon="🪙")
                                
                                st.session_state.show_feedback = True
                                st.session_state.feedback_idx = idx
                                st.session_state.is_correct = True
                                st.rerun() 
                            else:
                                st.session_state.is_correct = False
                                st.toast("틀렸습니다. 다시 시도해 보세요!", icon="❌")
                                st.rerun()

                    if st.session_state.answer_revealed:
                        st.warning(f"정답은 '{word}' 입니다.")

                else:
                    # Results Screen
                    st.header("🏁 테스트 결과")
                    
                    total_questions = len(st.session_state.test_data)
                    
                    # Guard against duplication pushing over total length
                    if len(st.session_state.user_answers) > total_questions:
                        st.session_state.user_answers = st.session_state.user_answers[:total_questions]
                    
                    if not st.session_state.get('test_result_saved', False):
                        correct_count = sum(1 for ans in st.session_state.user_answers if ans['is_correct'])
                        db.save_test_result(st.session_state.selected_test_date_str, correct_count, total_questions, st.session_state.user_answers)
                        st.session_state.test_result_saved = True
                    
                    correct_count = sum(1 for ans in st.session_state.user_answers if ans['is_correct'])
                    st.subheader(f"점수: {correct_count} / {total_questions}")
                    
                    # Display detailed results in a table
                    result_df = pd.DataFrame(st.session_state.user_answers)
                    
                    def highlight_correct(row):
                        return ['background-color: lightgreen' if row.is_correct else 'background-color: lightcoral'] * len(row)
                    
                    # Show results with icons
                    for i, res in enumerate(st.session_state.user_answers):
                        status = "✅" if res['is_correct'] else "❌"
                        with st.expander(f"{status} 문제 {i+1}: {res['word']}"):
                            st.write(f"**예문:** {res['example']}")
                            st.write(f"**입력한 답:** {res['user_input'] if res['user_input'] else '(없음)'}")
                            st.write(f"**실제 정답:** {res['word']}")
                    
                    incorrect_questions = [
                        {"word": ans['word'], "example": ans['example']} 
                        for ans in st.session_state.user_answers if not ans['is_correct']
                    ]
                    
                    col_r1, col_r2, col_r3 = st.columns(3)
                    with col_r1:
                        if st.button("🔄 전체 다시 시험", width="stretch"):
                            st.session_state.test_started = True
                            st.session_state.test_finished = False
                            st.session_state.current_index = 0
                            st.session_state.user_answers = []
                            st.session_state.test_result_saved = False
                            raw_data = db.load_test_data(st.session_state.selected_test_date_str)
                            if isinstance(raw_data, list):
                                import random
                                random.shuffle(raw_data)
                                st.session_state.test_data = raw_data
                            st.rerun()
                    with col_r2:
                        if incorrect_questions:
                            if st.button("❌ 틀린 문제만 다시 풀기", type="primary", width="stretch"):
                                import random
                                random.shuffle(incorrect_questions)
                                st.session_state.test_data = incorrect_questions
                                st.session_state.current_index = 0
                                st.session_state.user_answers = []
                                st.session_state.test_finished = False
                                st.session_state.test_started = True
                                st.session_state.test_result_saved = False
                                st.rerun()
                        else:
                            st.button("✨ 만점! 다시 풀 문제 없음", disabled=True, width="stretch")
                    with col_r3:
                        if st.button("🏠 메인으로", width="stretch"):
                            st.session_state.test_started = False
                            st.session_state.test_finished = False
                            st.session_state.test_result_saved = False
                            st.rerun()

elif menu == "키즈 게임":

    kids_game_ui.render_kids_game_page(get_default_date_index_fn=get_default_date_index)



elif menu == "단어 공부":
    st.title("📖 조잘조잘 키즈 단어 공부방")
    st.markdown("단어들의 소리를 듣고, 요정 피피의 스펠링 암기 마법 팁을 보며 재미있게 예습해요! 🦄")
    
    available_dates = db.get_available_dates()
    if not available_dates:
        st.info("학습 데이터가 없습니다. '데이터 추가' 메뉴에서 단어 데이터를 먼저 등록해 주세요.")
    else:
        if "kids_study_started" not in st.session_state:
            st.session_state.kids_study_started = False
            
        if not st.session_state.kids_study_started:
            st.markdown("#### 📅 공부할 날짜를 골라주세요")
            def format_date_study(d):
                scope = db.get_test_metadata(d).get("scope", "")
                return f"📅 {d} ({scope})" if scope else f"📅 {d}"
            
            sel_date = st.selectbox("날짜 선택", available_dates, format_func=format_date_study, key="kids_study_date_select", index=get_default_date_index(available_dates))
            
            if st.button("공부 시작하기! 🚀", type="primary", use_container_width=True):
                raw_data = db.load_test_data(sel_date)
                if raw_data:
                    # 보정 코드: meaning이나 kids_hint가 비어 있는 단어가 있다면 일괄 채워서 DB에 영구 보정 저장합니다.
                    api_key = config_manager.get_gemini_api_key()
                    needs_update = any(
                        not item.get("meaning", "").strip() or 
                        not item.get("kids_hint", {}).get("korean_meaning", "").strip()
                        for item in raw_data
                    )
                    if needs_update:
                        with st.spinner("⏳ 단어의 뜻과 힌트 정보를 AI로 채우고 있습니다..."):
                            raw_data = utils.fetch_word_details_with_gemini(raw_data, api_key)
                            db.save_test_data(sel_date, raw_data)
                    if "kids_ai_error" in st.session_state:
                        del st.session_state["kids_ai_error"]
                    st.session_state.kids_study_data = raw_data
                    st.session_state.kids_study_index = 0
                    st.session_state.kids_study_started = True
                    st.session_state.kids_study_date_val = sel_date
                    st.session_state.kids_studied_bonus_words = [] # 코인 중복수급 방지용
                    st.rerun()
                else:
                    st.error("해당 날짜에 데이터가 없습니다.")

            # 빠른 숏컷 버튼 그룹
            st.markdown("<div style='margin-top: 25px;'></div>", unsafe_allow_html=True)
            col_sc1, col_sc2, col_sc3 = st.columns(3)
            with col_sc1:
                if st.button("➕ 이 날짜에 단어 추가하기", use_container_width=True, key=f"shortcut_add_study_{sel_date}"):
                    st.session_state.menu_selection = "데이터 추가"
                    st.session_state.test_started = False
                    st.rerun()
            with col_sc2:
                if st.button("🎮 이 날짜 키즈 게임하기", use_container_width=True, type="primary", key=f"shortcut_game_study_{sel_date}"):
                    st.session_state.menu_selection = "키즈 게임"
                    st.session_state.test_started = False
                    st.session_state.kids_game_started = False
                    st.rerun()
            with col_sc3:
                if st.button("🎓 이 날짜 시험 보기", use_container_width=True, key=f"shortcut_test_study_{sel_date}"):
                    st.session_state.menu_selection = "시험 보기"
                    st.session_state.selected_test_date_str = sel_date
                    st.session_state.test_started = False
                    st.session_state.answer_revealed = False
                    st.session_state.hint_requested = False
                    st.rerun()
        else:
            # 공부방 활성화
            study_data = st.session_state.kids_study_data
            s_idx = st.session_state.kids_study_index
            s_total = len(study_data)
            
            # 상단 헤더 바 (다른 날짜 선택 + 보유 코인)
            stats = db.get_user_stats()
            c_hdr1, c_hdr2 = st.columns([2.4, 1.6])
            with c_hdr1:
                if st.button("⬅️ 다른 날짜 선택하기", use_container_width=True, key="kids_study_back_date"):
                    st.session_state.kids_study_started = False
                    st.rerun()
            with c_hdr2:
                st.markdown(
                    f"""
                    <div style="text-align:right;background:#fffbeb;border:1.5px solid #fde68a;border-radius:12px;padding:7px 14px;font-size:1.05rem;font-weight:800;color:#92400e;">
                        🪙 보유 코인: <span style="color:#d97706;">{stats.get('total_coins', 0):,}</span> 코인
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            
            if s_idx < s_total:
                # 토스트 메시지 잔여분 표시
                if "kids_study_toast" in st.session_state:
                    st.toast(st.session_state.kids_study_toast, icon="📖")
                    del st.session_state["kids_study_toast"]

                # 단어 변경 시 최상단 자동 스크롤
                import streamlit.components.v1 as components
                components.html(f"""
                <script>
                    (function() {{
                        function scrollToTop() {{
                            try {{
                                var p = window.parent;
                                if (!p || !p.document) return;
                                var doc = p.document;
                                var targets = [
                                    doc.querySelector('[data-testid="stAppViewContainer"]'),
                                    doc.querySelector('[data-testid="stMain"]'),
                                    doc.querySelector('section.main'),
                                    doc.querySelector('.main'),
                                    doc.documentElement,
                                    doc.body
                                ];
                                targets.forEach(function(t) {{
                                    if (t && typeof t.scrollTo === 'function') {{
                                        t.scrollTo({{ top: 0, behavior: 'smooth' }});
                                    }}
                                }});
                                if (typeof p.scrollTo === 'function') {{
                                    p.scrollTo({{ top: 0, behavior: 'smooth' }});
                                }}
                            }} catch(e) {{}}
                        }}
                        setTimeout(scrollToTop, 50);
                        setTimeout(scrollToTop, 250);
                    }})();
                </script>
                """, height=0)

                item = study_data[s_idx]
                word = item["word"].strip()
                example = item["example"].strip()
                studied_set = set(st.session_state.get("kids_studied_bonus_words", []))

                # 📍 태블릿 친화 상단 이동 바 (드롭다운 미사용 -> 가상 키보드 팝업 완전 방지!)
                st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
                done_badge = " ✅" if word in studied_set else ""

                col_tp1, col_tp2, col_tp3 = st.columns([1.2, 2.8, 1.2])
                with col_tp1:
                    if st.button("⬅️ 이전", use_container_width=True, disabled=(s_idx == 0), key=f"kids_study_top_prev_{s_idx}"):
                        st.session_state.kids_study_index -= 1
                        st.session_state["kids_study_toast"] = f"⬅️ 이전 단어 ({s_idx} / {s_total})로 이동했습니다!"
                        st.rerun()
                with col_tp2:
                    st.markdown(
                        f"""
                        <div style="text-align:center;background:#eff6ff;border:1.5px solid #bfdbfe;border-radius:12px;padding:7px 10px;font-weight:800;color:#1e3a8a;font-size:1.02rem;line-height:1.35;">
                            📘 {s_idx + 1} / {s_total} · <span style="color:#2563eb;">{word}</span>{done_badge}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with col_tp3:
                    if s_idx < s_total - 1:
                        if st.button("다음 ➡️", use_container_width=True, type="primary", key=f"kids_study_top_next_{s_idx}"):
                            st.session_state.kids_study_index += 1
                            next_word_name = study_data[s_idx + 1]["word"].strip()
                            st.session_state["kids_study_toast"] = f"➡️ 다음 단어 '{next_word_name}' ({s_idx + 2} / {s_total})로 이동했습니다!"
                            st.rerun()
                    else:
                        if st.button("🏁 완료!", use_container_width=True, type="primary", key=f"kids_study_top_finish_{s_idx}"):
                            st.session_state.kids_study_started = False
                            st.session_state.menu_selection = "키즈 게임"
                            st.session_state.kids_game_started = False
                            st.toast("🎉 오늘 배울 단어를 전부 공부했어요!", icon="🏆")
                            st.rerun()

                st.progress((s_idx + 1) / s_total)

                # 📍 전체 단어 바로가기 목록 (항상 펼침 · 5열 그리드 · 가상 키보드 안 뜸)
                with st.container(border=True):
                    cols_per_row = 5
                    for row_start in range(0, s_total, cols_per_row):
                        row_cols = st.columns(cols_per_row)
                        for offset in range(cols_per_row):
                            n_idx = row_start + offset
                            if n_idx >= s_total:
                                break
                            nav_word = study_data[n_idx]["word"].strip()
                            is_current = (n_idx == s_idx)
                            done_ic = "✅ " if nav_word in studied_set else ""
                            btn_label = f"{done_ic}{n_idx + 1}. {nav_word}"
                            with row_cols[offset]:
                                if st.button(
                                    btn_label,
                                    key=f"nav_btn_{n_idx}",
                                    use_container_width=True,
                                    type="primary" if is_current else "secondary",
                                ):
                                    st.session_state.kids_study_index = n_idx
                                    st.rerun()

                st.markdown("<hr style='margin: 8px 0 18px 0; border: 1px solid #e2e8f0;'>", unsafe_allow_html=True)
                
                # 힌트 및 AI 팁 로드 (사전 저장된 데이터 사용)
                hint = item.get("kids_hint", {})
                if not hint or not hint.get("korean_meaning", "").strip():
                    hint = utils.generate_fallback_kids_hint(word, example)
                
                # TTS 스크립트
                tts_script = f"""
                <script>
                if (!window.playKidsTTS) {{
                    window.playKidsTTS = function(text) {{
                        if ('speechSynthesis' in window) {{
                            window.speechSynthesis.cancel();
                            var utterance = new SpeechSynthesisUtterance(text);
                            utterance.lang = 'en-US';
                            utterance.rate = 0.8;
                            window.speechSynthesis.speak(utterance);
                        }}
                    }}
                }}
                </script>
                """
                st.markdown(tts_script, unsafe_allow_html=True)
                
                # 0. 공통 헤더 영역 (이모지, 뜻, 소리 듣기)
                normalized_example = utils.normalize_sentence_to_base_word(example, word)
                
                # 공통 TTS 재생용 헬퍼 함수
                def trigger_study_tts(text):
                    import streamlit.components.v1 as components
                    clean_text = text.replace('"', '\\"')
                    components.html(f"""
                    <script>
                        (function() {{
                            if (window.parent && window.parent.playKidsTTS) {{
                                window.parent.playKidsTTS("{clean_text}");
                            }} else if ('speechSynthesis' in window) {{
                                var utterance = new SpeechSynthesisUtterance("{clean_text}");
                                utterance.lang = 'en-US';
                                utterance.rate = 0.8;
                                window.speechSynthesis.speak(utterance);
                            }}
                        }})();
                    </script>
                    """, height=0)

                meaning = item.get("meaning", "").strip()
                meaning_display = f'<div style="font-size: 1.4rem; font-weight: 700; color: #15803d; margin-bottom: 10px;">뜻: {meaning}</div>' if meaning else ""

                st.markdown(f"""
                    <div style="background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%); padding: 25px; border-radius: 20px; text-align: center; border: 3px solid #bbf7d0; box-shadow: 0 4px 6px rgba(0,0,0,0.03); margin-bottom: 20px;">
                        <div style="font-size: 4.5rem; margin-bottom: 5px;">{hint.get('emojis', '⭐')}</div>
                        <div style="font-size: 1.8rem; font-weight: 800; color: #166534; margin-bottom: 5px;">{hint.get('korean_meaning', '')}</div>
                        {meaning_display}
                        <div style="font-size: 1.25rem; color: #15803d; font-style: italic; background-color: #f0fdf4; padding: 10px 15px; border-radius: 12px; border: 2px dashed #bbf7d0; display: inline-block; max-width: 90%;">📖 {normalized_example}</div>
                    </div>
                """, unsafe_allow_html=True)
                
                col_t1, col_t2 = st.columns(2)
                with col_t1:
                    if st.button("🔊 단어 소리 크게 듣기", use_container_width=True, key=f"std_btn_w_{s_idx}"):
                        trigger_study_tts(word)
                with col_t2:
                    if st.button("🔊 전체 예문 소리 듣기", use_container_width=True, key=f"std_btn_ex_{s_idx}"):
                        trigger_study_tts(normalized_example)
                        
                st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)

                # 좌우로 나누어 스펠링 학습과 파닉스 학습을 한 화면에 렌더링!
                col_left, col_right = st.columns([1, 1], gap="medium")
                
                with col_left:
                    st.markdown("#### 📝 1단계: 철자 공부 & 따라 쓰기")
                    
                    spaced_word = " - ".join(list(word.upper()))
                    spelling_tip_html = ""
                    if hint.get("spelling_tip"):
                        spelling_tip_html = f'<div style="margin-top: 10px; font-size: 1.05rem; color: #b45309; background-color: #fffbeb; padding: 15px; border-radius: 15px; border: 2px solid #fcd34d; text-align: left; line-height: 1.5; box-shadow: 0 4px 6px rgba(252,211,77,0.05);">{hint.get("spelling_tip")}</div>'
                    
                    card_html = f"""<div style="background-color: white; padding: 25px; border-radius: 20px; text-align: center; border: 3px solid #a5d6a7; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 20px;">
<div style="font-size: 0.95rem; font-weight: bold; color: #2e7d32; margin-bottom: 10px;">🌟 알파벳 글자 조각 공부 카드</div>
<div style="font-size: 2.2rem; font-weight: 900; letter-spacing: 4px; color: #1b5e20; background: #e8f5e9; padding: 12px 25px; border-radius: 15px; display: inline-block; border: 2px solid #c8e6c9; margin-bottom: 10px; font-family: 'Inter', sans-serif;">{spaced_word}</div>
<br>
{spelling_tip_html}
</div>"""
                    st.markdown(card_html, unsafe_allow_html=True)
                    
                    # 따라 쓰기 마법 연습장
                    st.markdown("##### ✍️ 마법 연습장에 스펠링을 따라 써보세요!")
                    import re
                    clean_target = re.sub(r'[^a-zA-Z]', '', word).lower()
                    write_input = st.text_input("여기에 단어를 입력해 봐요...", placeholder=f"예: {word}", key=f"study_write_{s_idx}")
                    
                    if write_input:
                        clean_input = re.sub(r'[^a-zA-Z]', '', write_input).lower()
                        if clean_input == clean_target:
                            st.success("💖 대단해요! 완벽하게 따라 썼어요!")
                            if word not in st.session_state.kids_studied_bonus_words:
                                st.session_state.kids_studied_bonus_words.append(word)
                                awarded, _ = db.add_coins(2, st.session_state.kids_study_date_val, word)
                                st.toast("👏 스펠링 따라 쓰기 대성공! +2 코인!", icon="🪙")
                                play_sound("https://www.soundjay.com/misc/sounds/bell-ringing-05.mp3")
                                time.sleep(1)
                                st.rerun()
                        else:
                            st.warning("⚠️ 스펠링을 다시 천천히 보고 따라 써보세요! 할 수 있어요! 💪")
                            
                with col_right:
                    st.markdown("#### 🔤 2단계: 파닉스 소리 & 말하기")
                    
                    # 파닉스 소리 가이드 요약 카드를 전시
                    phonics_guide_html = ""
                    if hint.get("phonics_guide"):
                        phonics_guide_html = f"""<div style="margin-bottom: 20px; font-size: 1.15rem; color: #1e3a8a; background-color: #eff6ff; padding: 25px; border-radius: 20px; border: 3px solid #bfdbfe; text-align: left; line-height: 1.6; box-shadow: 0 4px 6px rgba(30,58,138,0.03);">
                            <h5 style="margin-top: 0; color: #2563eb; font-size: 1.2rem; font-weight: bold; margin-bottom: 10px;">🔊 자음과 모음의 결합 소리 마법</h5>
                            {hint.get("phonics_guide")}
                        </div>"""
                        st.markdown(phonics_guide_html, unsafe_allow_html=True)
                    else:
                        st.info("이 단어의 파닉스 가이드를 준비하는 중입니다.")
                    
                    # 입으로 소리 내어 말해보기 보너스 미션
                    st.markdown("<div style='margin-top: 25px;'></div>", unsafe_allow_html=True)
                    st.markdown("🗣️ **큰 소리로 3번 따라 말하고 보너스 받기!**")
                    st.caption("위의 자음/모음 결합 원리에 주의하여, 입 밖으로 단어를 크게 외친 후 보너스를 획득해 봐요!")
                    
                    said_bonus_key = f"said_{word.lower()}_{st.session_state.get('kids_study_date_val', '')}"
                    if "kids_studied_bonus_words" not in st.session_state:
                        st.session_state.kids_studied_bonus_words = []
                        
                    if said_bonus_key in st.session_state.kids_studied_bonus_words:
                        st.button("✅ 말하기 완료! (+2🪙 적립됨)", disabled=True, use_container_width=True, key=f"std_btn_bonus_done_{s_idx}")
                    else:
                        if st.button("🗣️ 3번 크게 말하고 +2🪙 보너스 받기!", type="primary", use_container_width=True, key=f"std_btn_bonus_claim_{s_idx}"):
                            stats = db.get_user_stats()
                            current_coins = stats.get("total_coins", 0)
                            stats["total_coins"] = current_coins + 2
                            db.save_user_stats(stats)
                            db.add_coin_history(2, f"파닉스 말하기 보너스 ({word})")
                            
                            bonus_list = st.session_state.kids_studied_bonus_words
                            bonus_list.append(said_bonus_key)
                            st.session_state.kids_studied_bonus_words = bonus_list
                            
                            st.success("🎉 참 잘했어요! 말하기 성공 +2 코인 적립!")
                            play_sound("https://www.soundjay.com/misc/sounds/cash-register-purchase-01.mp3")
                            st.balloons()
                            time.sleep(1.2)
                            st.rerun()
                    
                    # API Key 및 AI 에러 상태를 학부모에게 친절히 노출
                    # AI 에러 상태가 있을 때만 깔끔한 경고 노출
                    ai_err = st.session_state.get("kids_ai_error")
                    if ai_err:
                        st.error(f"⚠️ AI 힌트 마법 오류: {ai_err}")
                st.markdown("<div style='margin-top: 30px;'></div>", unsafe_allow_html=True)
                
                st.markdown("<div style='margin-top: 30px;'></div>", unsafe_allow_html=True)
                
                # 4. 이전/다음 제어
                c_prev, c_space, c_next = st.columns([1.5, 2, 1.5])
                with c_prev:
                    if st.button("⬅️ 이전 단어", use_container_width=True, disabled=(s_idx == 0), key=f"kids_study_prev_btn_{s_idx}"):
                        st.session_state.kids_study_index -= 1
                        st.session_state["kids_study_toast"] = f"⬅️ 이전 단어 ({s_idx} / {s_total})로 이동했습니다!"
                        st.rerun()
                with c_next:
                    if s_idx < s_total - 1:
                        if st.button("다음 단어 ➡️", use_container_width=True, type="primary", key=f"kids_study_next_btn_{s_idx}"):
                            st.session_state.kids_study_index += 1
                            next_word_name = study_data[s_idx + 1]["word"].strip()
                            st.session_state["kids_study_toast"] = f"➡️ 다음 단어 '{next_word_name}' ({s_idx + 2} / {s_total})로 이동했습니다!"
                            st.rerun()
                    else:
                        if st.button("🏁 공부 완료! 게임하러 가기 🎮", use_container_width=True, type="primary", key=f"kids_study_finish_btn_{s_idx}"):
                            st.session_state.kids_study_started = False
                            st.session_state.menu_selection = "키즈 게임"
                            st.session_state.kids_game_started = False
                            st.toast("🎉 오늘 배울 단어를 전부 공부했어요! 게임에서 실력을 뽐내봐요!", icon="🏆")
                            st.rerun()
                            
            else:
                st.session_state.kids_study_started = False
                st.rerun()


elif menu == "AR 단어장":
    ar_vocab_ui.render_ar_vocab_page()
elif menu == "영타 연습":
    typing_game_ui.render_typing_game_page()
elif menu == "구구단 게임":
    gugudan_game_ui.render_gugudan_game_page()
elif menu == "주간 계획표":
    weekly_planner_ui.render_weekly_planner_page()
elif menu == "초등 영어":
    elementary_english_ui.render_elementary_english_page()

