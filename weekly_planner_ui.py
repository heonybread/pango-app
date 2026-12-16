import os

import streamlit as st
import streamlit.components.v1 as components

import storage


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PLANNER_DATA_KEY = "data/weekly_planner.json"
PLANNER_DATA_PATH = os.path.join(BASE_DIR, "data", "weekly_planner.json")
COMPONENT_DIR = os.path.join(BASE_DIR, "components", "weekly_planner")

_planner_component = components.declare_component(
    "weekly_planner_board",
    path=COMPONENT_DIR,
)


def _default_planner_state():
    return {
        "profiles": [{"id": "sean01", "name": "Sean"}],
        "pid": "sean01",
        "theme": "pango",
        "updatedAt": 0,
        "data": {"sean01": {"weeks": {}, "routines": []}},
    }


def load_planner_state():
    """주간 계획표 데이터를 불러옵니다 (로컬 파일 또는 Supabase 자동 연동).
    데이터가 아직 없으면 None을 반환하여 클라이언트 localStorage 데이터를 덮어쓰지 않도록 합니다.
    """
    try:
        data = storage.load_json(PLANNER_DATA_KEY, default=None)
        if isinstance(data, dict) and isinstance(data.get("profiles"), list) and data["profiles"]:
            return data
    except Exception:
        pass
    return None


def save_planner_state(state, force=False):
    """주간 계획표 데이터를 안전 저장합니다 (로컬 원자적 저장 또는 Supabase upsert)."""
    if not isinstance(state, dict) or not state.get("profiles"):
        return False

    incoming_ts = 0
    try:
        incoming_ts = int(state.get("updatedAt") or 0)
    except Exception:
        incoming_ts = 0

    if not force:
        existing = load_planner_state()
        if existing is not None:
            try:
                existing_ts = int(existing.get("updatedAt") or 0)
            except Exception:
                existing_ts = 0
            if existing_ts > 0 and incoming_ts > 0 and incoming_ts < existing_ts:
                return False

    storage.save_json(PLANNER_DATA_KEY, state)
    return True


def render_weekly_planner_page():
    """📅 PANGO 주간 계획표 메인 페이지 (Streamlit 공식 양방향 컴포넌트 · 서버 파일 + localStorage 이중 저장)."""
    server_state = load_planner_state()

    returned = _planner_component(
        server_state=server_state,
        default=None,
        key="pango_weekly_planner_board",
    )

    if isinstance(returned, dict):
        new_state = returned.get("state")
        ts = returned.get("ts")
        force = bool(returned.get("force", False))
        if isinstance(new_state, dict) and new_state.get("profiles"):
            if ts and not new_state.get("updatedAt"):
                new_state["updatedAt"] = ts
            last_saved_ts = st.session_state.get("weekly_planner_last_saved_ts")
            if force or (ts and ts != last_saved_ts):
                saved = save_planner_state(new_state, force=force)
                if saved and ts:
                    st.session_state.weekly_planner_last_saved_ts = ts
