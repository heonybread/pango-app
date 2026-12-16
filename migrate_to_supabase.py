r"""
로컬 PC의 기존 PANGO 데이터(data/*.json, data/ar_vocab/*.json, results/*.json)를
Supabase(pango_store 테이블)로 한 번에 업로드하는 마이그레이션 스크립트입니다.

사용 방법 (PowerShell):
    $env:SUPABASE_URL = "https://xxxxx.supabase.co"
    $env:SUPABASE_KEY = "eyJhbGciOi..."   # Supabase Settings > API > service_role 키
    .\.venv\Scripts\python.exe migrate_to_supabase.py
"""
import argparse
import base64
import json
import os
import sys

import storage


def _diagnose_credentials():
    url, key = storage._supabase_creds()
    proj_from_url = ""
    if "://" in url and ".supabase.co" in url:
        proj_from_url = url.split("://", 1)[1].split(".supabase.co", 1)[0]
    prefix = key[:12] if len(key) >= 12 else key
    print(f"🔗 연결 대상 URL: {url}")
    print(f"🔑 키 형식 확인: {prefix}... (길이 {len(key)}자)")
    if "•" in key or "*" in key or "여기에" in key:
        print("❌ 키가 마스킹(•••)되었거나 예시 문구가 그대로 들어 있습니다. 대시보드의 복사(Copy) 버튼으로 전체 키를 복사해 주세요.")
        sys.exit(1)
    if key.startswith("sb_publishable_"):
        print("❌ Publishable(공개) 키입니다. Secret key(sb_secret_...) 또는 Legacy 탭의 service_role 키를 사용해 주세요.")
        sys.exit(1)
    if key.count(".") == 2:
        try:
            payload_b64 = key.split(".")[1]
            payload_b64 += "=" * (-len(payload_b64) % 4)
            claims = json.loads(base64.urlsafe_b64decode(payload_b64).decode("utf-8"))
            ref = claims.get("ref", "")
            role = claims.get("role", "")
            print(f"   (JWT 정보: project={ref}, role={role})")
            if ref and proj_from_url and ref != proj_from_url:
                print(f"❌ 프로젝트 불일치! URL은 '{proj_from_url}'인데, 키는 '{ref}' 프로젝트의 키입니다.")
                sys.exit(1)
            if role == "anon":
                print("❌ anon(공개) 키입니다. Legacy 탭에서 'service_role' 키를 복사해 주세요.")
                sys.exit(1)
        except Exception:
            pass


def collect_local_docs(include_config=False):
    base = storage.BASE_DIR
    docs = []
    for folder in ("data", "results"):
        root_dir = os.path.join(base, folder)
        if not os.path.exists(root_dir):
            continue
        for root, _, files in os.walk(root_dir):
            for fname in sorted(files):
                if not fname.endswith(".json"):
                    continue
                full = os.path.join(root, fname)
                rel = os.path.relpath(full, base).replace("\\", "/")
                if not include_config and rel == "data/config.json":
                    continue
                if "/books_cache/" in rel:
                    continue
                docs.append((rel, full))
    return docs


def main():
    parser = argparse.ArgumentParser(description="Upload local PANGO JSON data to Supabase.")
    parser.add_argument("--include-config", action="store_true", help="Also upload data/config.json")
    parser.add_argument("--dry-run", action="store_true", help="List files without uploading")
    args = parser.parse_args()

    docs = collect_local_docs(include_config=args.include_config)
    print(f"발견된 로컬 JSON 문서: {len(docs)}개")

    if args.dry_run:
        for rel, _ in docs:
            print(f"  [DRY-RUN] {rel}")
        return

    if not storage.is_cloud_enabled():
        print("❌ SUPABASE_URL 및 SUPABASE_KEY 환경변수(또는 .streamlit/secrets.toml)가 설정되지 않았습니다.")
        print('   예시: $env:SUPABASE_URL="https://xxxx.supabase.co"; $env:SUPABASE_KEY="your-service-role-key"')
        sys.exit(1)

    _diagnose_credentials()

    ok_count = 0
    for idx, (rel, full) in enumerate(docs):
        try:
            with open(full, "r", encoding="utf-8") as f:
                payload = json.load(f)
            storage.save_json(rel, payload)
            ok_count += 1
            print(f"  ✅ {rel}")
        except Exception as e:
            print(f"  ❌ {rel}: {e}")
            if idx == 0:
                print("\n⚠️ 첫 번째 문서에서 인증/연결 오류가 발생해 중단했습니다. 위 URL과 키를 확인해 주세요.")
                sys.exit(1)

    print(f"\n완료! 총 {ok_count} / {len(docs)}개 문서가 Supabase로 업로드되었습니다.")


if __name__ == "__main__":
    main()
