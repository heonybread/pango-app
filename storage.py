import copy
import json
import os
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TABLE_NAME = "pango_store"
CACHE_TTL_SEC = 5.0

_DOC_CACHE = {}   # doc_key -> (ts, data_or_sentinel)
_LIST_CACHE = {}  # (prefix, recursive) -> (ts, [doc_keys])
_MISSING = object()


def get_secret(name, default=""):
    """환경변수 또는 st.secrets에서 비밀값을 안전하게 조회합니다."""
    env_val = os.environ.get(name)
    if env_val is not None and str(env_val).strip() != "":
        return str(env_val).strip()

    try:
        import streamlit as st

        if name in st.secrets:
            val = st.secrets[name]
            if val is not None and str(val).strip() != "":
                return str(val).strip()
        # [supabase] 섹션 지원 (url / key)
        if name == "SUPABASE_URL" and "supabase" in st.secrets:
            val = st.secrets["supabase"].get("url", "")
            if val:
                return str(val).strip()
        if name == "SUPABASE_KEY" and "supabase" in st.secrets:
            val = st.secrets["supabase"].get("key", "")
            if val:
                return str(val).strip()
    except Exception:
        pass
    return default


def _supabase_creds():
    url = get_secret("SUPABASE_URL", "").strip().rstrip("/")
    if url.endswith("/rest/v1"):
        url = url[:-8].rstrip("/")
    key = get_secret("SUPABASE_KEY", "").strip()
    return url, key


def is_cloud_enabled():
    """SUPABASE_URL과 SUPABASE_KEY가 모두 설정되어 있으면 True를 반환합니다."""
    url, key = _supabase_creds()
    return bool(url and key)


def get_storage_status():
    url, _ = _supabase_creds()
    if is_cloud_enabled():
        return {"mode": "supabase", "label": "☁️ Supabase 클라우드 DB", "url": url}
    return {"mode": "local", "label": "💻 로컬 파일 저장", "url": BASE_DIR}


def clear_cache():
    _DOC_CACHE.clear()
    _LIST_CACHE.clear()


def _norm_key(doc_key):
    key = str(doc_key).replace("\\", "/").strip()
    while key.startswith("./"):
        key = key[2:]
    return key.lstrip("/")


def _local_path(doc_key):
    parts = _norm_key(doc_key).split("/")
    return os.path.join(BASE_DIR, *parts)


def _sb_request(method, path_with_query, body=None, extra_headers=None, timeout=12):
    url, key = _supabase_creds()
    full_url = f"{url}/rest/v1/{path_with_query}"
    headers = {
        "apikey": key,
        "Accept": "application/json",
    }
    # 레거시 JWT 키(eyJ...)는 Authorization Bearer 헤더가 필요하고,
    # 신규 Supabase 키(sb_secret_... / sb_publishable_...)는 apikey 헤더만 사용합니다.
    if not key.startswith("sb_"):
        headers["Authorization"] = f"Bearer {key}"
    data_bytes = None
    if body is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
        data_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
    if extra_headers:
        headers.update(extra_headers)

    req = urllib.request.Request(full_url, data=data_bytes, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            if not raw:
                return None
            return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="ignore")
        except Exception:
            pass
        raise RuntimeError(f"Supabase HTTP {e.code}: {detail or e.reason}") from e


def _invalidate_lists_for(doc_key):
    _LIST_CACHE.clear()


def load_json(doc_key, default=None):
    """JSON 문서를 불러옵니다 (클라우드 모드: Supabase / 로컬 모드: 디스크 파일)."""
    key = _norm_key(doc_key)

    if is_cloud_enabled():
        now = time.monotonic()
        cached = _DOC_CACHE.get(key)
        if cached and (now - cached[0]) < CACHE_TTL_SEC:
            val = cached[1]
            return copy.deepcopy(default) if val is _MISSING else copy.deepcopy(val)

        q_key = urllib.parse.quote(key, safe="")
        rows = _sb_request("GET", f"{TABLE_NAME}?doc_key=eq.{q_key}&select=data")
        if isinstance(rows, list) and rows:
            val = rows[0].get("data")
            _DOC_CACHE[key] = (now, copy.deepcopy(val))
            return copy.deepcopy(val)
        _DOC_CACHE[key] = (now, _MISSING)
        return copy.deepcopy(default)

    # Local mode
    path = _local_path(key)
    if not os.path.exists(path):
        return copy.deepcopy(default)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return copy.deepcopy(default)


def save_json(doc_key, data):
    """JSON 문서를 저장합니다 (클라우드 모드: Supabase upsert / 로컬 모드: 원자적 파일 쓰기)."""
    key = _norm_key(doc_key)

    if is_cloud_enabled():
        payload = {"doc_key": key, "data": data}
        _sb_request(
            "POST",
            f"{TABLE_NAME}?on_conflict=doc_key",
            body=payload,
            extra_headers={"Prefer": "resolution=merge-duplicates,return=minimal"},
        )
        _DOC_CACHE[key] = (time.monotonic(), copy.deepcopy(data))
        _invalidate_lists_for(key)
        return True

    # Local atomic write
    path = _local_path(key)
    parent = os.path.dirname(path)
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix="pango_", suffix=".tmp", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        raise
    return True


def delete_json(doc_key):
    """JSON 문서를 삭제합니다."""
    key = _norm_key(doc_key)

    if is_cloud_enabled():
        q_key = urllib.parse.quote(key, safe="")
        _sb_request(
            "DELETE",
            f"{TABLE_NAME}?doc_key=eq.{q_key}",
            extra_headers={"Prefer": "return=minimal"},
        )
        _DOC_CACHE[key] = (time.monotonic(), _MISSING)
        _invalidate_lists_for(key)
        return True

    path = _local_path(key)
    if os.path.exists(path):
        os.remove(path)
        return True
    return False


def list_json_keys(prefix, recursive=False):
    """주어진 prefix(예: 'data/', 'data/ar_vocab/', 'results/') 아래의 JSON 문서 키 목록을 반환합니다."""
    norm_prefix = _norm_key(prefix)
    if norm_prefix and not norm_prefix.endswith("/"):
        norm_prefix += "/"

    if is_cloud_enabled():
        cache_k = (norm_prefix, bool(recursive))
        now = time.monotonic()
        cached = _LIST_CACHE.get(cache_k)
        if cached and (now - cached[0]) < CACHE_TTL_SEC:
            return list(cached[1])

        pattern = urllib.parse.quote(f"{norm_prefix}*.json", safe="")
        rows = _sb_request("GET", f"{TABLE_NAME}?doc_key=like.{pattern}&select=doc_key")
        keys = []
        for row in (rows or []):
            dk = str(row.get("doc_key") or "")
            if not dk.startswith(norm_prefix) or not dk.endswith(".json"):
                continue
            rel = dk[len(norm_prefix):]
            if not recursive and "/" in rel:
                continue
            keys.append(dk)
        keys.sort()
        _LIST_CACHE[cache_k] = (now, list(keys))
        return keys

    # Local mode
    base_path = _local_path(norm_prefix.rstrip("/")) if norm_prefix else BASE_DIR
    if not os.path.exists(base_path):
        return []
    keys = []
    if recursive:
        for root, _, files in os.walk(base_path):
            for fname in files:
                if fname.endswith(".json"):
                    rel = os.path.relpath(os.path.join(root, fname), BASE_DIR).replace("\\", "/")
                    keys.append(rel)
    else:
        for fname in os.listdir(base_path):
            full = os.path.join(base_path, fname)
            if fname.endswith(".json") and os.path.isfile(full):
                keys.append(f"{norm_prefix}{fname}")
    keys.sort()
    return keys


def load_many_by_prefix(prefix, recursive=False):
    """prefix 아래의 모든 JSON 문서를 1회 요청으로 한꺼번에 불러옵니다."""
    norm_prefix = _norm_key(prefix)
    if norm_prefix and not norm_prefix.endswith("/"):
        norm_prefix += "/"

    if is_cloud_enabled():
        pattern = urllib.parse.quote(f"{norm_prefix}*.json", safe="")
        rows = _sb_request("GET", f"{TABLE_NAME}?doc_key=like.{pattern}&select=doc_key,data")
        now = time.monotonic()
        result = {}
        keys = []
        for row in (rows or []):
            dk = str(row.get("doc_key") or "")
            if not dk.startswith(norm_prefix) or not dk.endswith(".json"):
                continue
            rel = dk[len(norm_prefix):]
            if not recursive and "/" in rel:
                continue
            val = row.get("data")
            result[dk] = copy.deepcopy(val)
            _DOC_CACHE[dk] = (now, copy.deepcopy(val))
            keys.append(dk)
        keys.sort()
        _LIST_CACHE[(norm_prefix, bool(recursive))] = (now, keys)
        return result

    # Local mode
    out = {}
    for dk in list_json_keys(norm_prefix, recursive=recursive):
        val = load_json(dk, default=None)
        if val is not None:
            out[dk] = val
    return out
