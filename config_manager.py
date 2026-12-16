import os

import storage

CONFIG_KEY = "data/config.json"

def get_config():
    data = storage.load_json(CONFIG_KEY, default={})
    return data if isinstance(data, dict) else {}

def save_config(config_data):
    storage.save_json(CONFIG_KEY, config_data if isinstance(config_data, dict) else {})

def get_gemini_api_key():
    secret_key = storage.get_secret("GEMINI_API_KEY", "")
    if secret_key:
        return secret_key
    return get_config().get("gemini_api_key", "")

def save_gemini_api_key(key):
    cfg = get_config()
    cfg["gemini_api_key"] = key
    save_config(cfg)

# ─── 코인 관리 비밀번호 ───────────────────────────────────────────
def get_coin_password():
    """환경변수/Secrets(VOCABANK_COIN_PASSWORD, COIN_PASSWORD) → config.json 순으로 반환."""
    for env_name in ("VOCABANK_COIN_PASSWORD", "COIN_PASSWORD"):
        val = storage.get_secret(env_name, "")
        if val:
            return val
    return get_config().get("coin_password", "")

def save_coin_password(password):
    """비밀번호를 config.json에 저장 (환경변수가 설정된 경우에는 사용 권장)."""
    cfg = get_config()
    cfg["coin_password"] = password
    save_config(cfg)

def check_coin_password(input_pw):
    """입력한 비밀번호가 맞는지 확인. 비밀번호 미설정 시 True 반환."""
    stored = get_coin_password()
    if not stored:
        return True  # 비밀번호 미설정 → 잠금 없음
    return input_pw == stored


# ─── AR 시험 사이트 URL 설정 ──────────────────────────────────────
DEFAULT_AR_QUIZ_URL = "https://global-zone60.renaissance-go.com/sdp/search?classId=0b8bca07-29bb-4881-8d5e-457bc3520fb0"


def get_ar_quiz_url():
    url = str(get_config().get("ar_quiz_url", "") or "").strip()
    if not url or url.rstrip("/") in (
        "https://global-zone60.renaissance-go.com",
        "https://global-zone60.renaissance-go.com/sdp",
        "https://global-zone60.renaissance-go.com/sdp/discover?classId=0b8bca07-29bb-4881-8d5e-457bc3520fb0",
        "https://global-zone60.renaissance-go.com/dsp/discover?classId=0b8bca07-29bb-4881-8d5e-457bc3520fb0",
    ):
        return DEFAULT_AR_QUIZ_URL
    return url


def save_ar_quiz_url(url):
    cfg = get_config()
    clean = str(url or "").strip()
    if clean and not clean.startswith(("http://", "https://")):
        clean = "https://" + clean
    cfg["ar_quiz_url"] = clean or DEFAULT_AR_QUIZ_URL
    save_config(cfg)


