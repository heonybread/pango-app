# ☁️ PANGO 무료 클라우드 배포 가이드 (Streamlit Cloud + Supabase)

코드 전환은 모두 완료되어 있습니다. 아래 **4단계(약 10분)**만 진행하시면 PC를 꺼놓아도 태블릿·폰·PC 어디서나 24시간 PANGO를 사용하실 수 있습니다.

---

## 1단계 · Supabase 무료 DB 만들기 (3분)
1. [https://supabase.com](https://supabase.com) 에 접속해 **GitHub 계정으로 로그인** → **New project** 클릭
2. 프로젝트 이름(예: `pango`), Region은 **Northeast Asia (Seoul)** 선택 후 생성
3. 좌측 **SQL Editor** → **New query** 클릭 → 프로젝트 폴더의 `supabase_setup.sql` 내용을 그대로 붙여넣고 **Run** 클릭
4. 좌측 **Project Settings (톱니바퀴) → API** 에서 아래 2개를 복사해 둡니다:
   - **Project URL** (`https://xxxxx.supabase.co`)
   - **service_role** 비밀 키 (*Reveal 눌러서 복사 — 서버 내부 전용이라 안전합니다*)

---

## 2단계 · 기존 로컬 데이터 Supabase로 올리기 (1분)
지금까지 쌓인 단어장·주간계획표·코인·시험기록을 그대로 옮기려면 PowerShell에서 아래 3줄만 실행합니다:
```powershell
$env:SUPABASE_URL = "복사한 Project URL"
$env:SUPABASE_KEY = "복사한 service_role 키"
.\.venv\Scripts\python.exe migrate_to_supabase.py
```
> 완료되면 `✅ data/...` 목록과 함께 기존 데이터가 모두 Supabase에 올라갑니다.

---

## 3단계 · GitHub에 코드 올리기 (3분)
1. [https://github.com/new](https://github.com/new) 에서 새 저장소 생성 (예: `pango-app`, **Private** 권장!)
2. 프로젝트 폴더(`voca-test-app`)에서 커밋 후 푸시:
   ```powershell
   git add .
   git commit -m "Add Supabase cloud storage for PANGO"
   git remote add origin https://github.com/내아이디/pango-app.git
   git push -u origin main
   ```
   *(참고: `.gitignore`에 `data/config.json`, `.streamlit/secrets.toml`을 막아두어 API 키는 올라가지 않습니다.)*

---

## 4단계 · Streamlit Community Cloud 배포 (3분)
1. [https://share.streamlit.io](https://share.streamlit.io) 에 **GitHub 계정으로 로그인** → **Create app** → **Deploy a public/private app from GitHub**
2. 설정 입력:
   - **Repository**: `내아이디/pango-app`
   - **Branch**: `main`
   - **Main file path**: `app.py`
3. **Advanced settings → Secrets** 에 아래 내용 입력 (`.streamlit/secrets.toml.example` 참고):
   ```toml
   SUPABASE_URL = "https://xxxxx.supabase.co"
   SUPABASE_KEY = "복사한 service_role 키"
   APP_PASSWORD = "우리 가족만 아는 비밀번호"
   GEMINI_API_KEY = "기존 Gemini API 키"
   ```
4. **Deploy!** 클릭 → 약 1~2분 후 `https://xxxx.streamlit.app` 주소가 생성됩니다!
5. 배포 후 **관리자 → 환경 설정** 메뉴에서 `✅ ☁️ Supabase 클라우드 DB 연결됨` 표시가 뜨면 완료입니다.
6. 갤럭시 탭 브라우저에서 해당 주소로 접속 → **홈 화면에 추가**하면 PANGO 아이콘 앱으로 24시간 바로 실행됩니다!
