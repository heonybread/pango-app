import hashlib
import json
import os
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components

import db
import storage


TYPING_LOG_KEY = "data/typing_records.json"


def _load_typing_records():
    data = storage.load_json(TYPING_LOG_KEY, default=[])
    return data if isinstance(data, list) else []


def _save_typing_record(rec):
    records = _load_typing_records()
    records.insert(0, rec)
    records = records[:100]
    storage.save_json(TYPING_LOG_KEY, records)
    return records


def _collect_vocabank_typing_words():
    """VocaBank 날짜별 단어장에서 영타 낱말 연습용 단어+뜻 목록을 모아옵니다."""
    items = []
    seen = set()
    for d in db.get_available_dates():
        for rec in db.load_test_data(d):
            w = str(rec.get("word") or "").strip()
            m = str(rec.get("meaning") or "").strip()
            if w and w.lower() not in seen and all(c.isascii() for c in w):
                seen.add(w.lower())
                items.append({"w": w, "ko": m})
        if len(items) >= 60:
            break
    return items


def _build_typing_game_html(mode, sub_option, game_uid, custom_words=None):
    """
    초등학생용 5모드 영어 타자 연습 게임 HTML5/JS (무지연 60fps + 실시간 손가락 가이드 + 한/영 감지 + 효과음).
    mode: 'keys' (자리) | 'words' (낱말) | 'sentences' (짧은 문장) | 'rain' (산성비) | 'race' (레이싱)
    """
    cfg_json = json.dumps(
        {
            "mode": mode,
            "sub": sub_option,
            "uid": game_uid,
            "custom_words": custom_words or [],
        },
        ensure_ascii=False,
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * {{ box-sizing: border-box; user-select: none; }}
  body {{
    margin: 0;
    padding: 0;
    font-family: 'Pretendard', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif;
    background: #0f172a;
    color: #f8fafc;
    overflow-x: hidden;
  }}
  .wrap {{
    max-width: 900px;
    margin: 0 auto;
    padding: 12px;
  }}
  /* ── 상단 계기판 HUD ── */
  .hud {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    background: #1e293b;
    border: 2px solid #334155;
    border-radius: 16px;
    padding: 10px 16px;
    margin-bottom: 10px;
  }}
  .hud-group {{
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }}
  .pill {{
    background: #0f172a;
    border: 1px solid #475569;
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 0.88rem;
    font-weight: 800;
    color: #e2e8f0;
  }}
  .pill.cpm {{ border-color: #38bdf8; color: #7dd3fc; }}
  .pill.acc {{ border-color: #4ade80; color: #86efac; }}
  .pill.combo {{ border-color: #fb923c; color: #fed7aa; }}
  .btn-mini {{
    background: #334155;
    color: #f8fafc;
    border: 1px solid #64748b;
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 0.85rem;
    font-weight: 800;
    cursor: pointer;
  }}

  /* 한/영 경고 배너 */
  .ime-alert {{
    display: none;
    background: linear-gradient(90deg, #dc2626, #ea580c);
    color: #fff;
    border-radius: 12px;
    padding: 9px 14px;
    text-align: center;
    font-weight: 900;
    font-size: 0.96rem;
    margin-bottom: 10px;
    animation: pulseWarn 0.9s infinite;
  }}
  @keyframes pulseWarn {{
    0%, 100% {{ transform: scale(1); }}
    50% {{ transform: scale(1.015); }}
  }}

  /* ── 게임 스테이지 카드 ── */
  .stage-card {{
    background: linear-gradient(135deg, #1e1b4b 0%, #0f172a 65%, #172554 100%);
    border: 2.5px solid #3b82f6;
    border-radius: 22px;
    padding: 18px 20px;
    margin-bottom: 12px;
    box-shadow: 0 10px 28px rgba(0,0,0,0.4);
    position: relative;
  }}

  /* 모드 1: 자리 연습 */
  .keys-prompt-wrap {{
    text-align: center;
    padding: 10px 0 8px 0;
  }}
  .finger-guide {{
    display: inline-block;
    background: rgba(56, 189, 248, 0.16);
    border: 1.5px solid #38bdf8;
    color: #bae6fd;
    padding: 6px 16px;
    border-radius: 999px;
    font-size: 0.98rem;
    font-weight: 800;
    margin-bottom: 14px;
  }}
  .target-key-big {{
    width: 112px;
    height: 112px;
    margin: 0 auto 10px auto;
    border-radius: 24px;
    background: linear-gradient(135deg, #38bdf8, #6366f1);
    border: 4px solid #e0f2fe;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 4rem;
    font-weight: 900;
    color: #fff;
    box-shadow: 0 10px 28px rgba(56, 189, 248, 0.45);
    transition: transform 0.1s;
  }}
  .target-key-big.ok {{
    background: linear-gradient(135deg, #22c55e, #10b981);
    transform: scale(1.12);
  }}
  .target-key-big.err {{
    background: linear-gradient(135deg, #ef4444, #dc2626);
    animation: shake 0.3s;
  }}
  .next-queue {{
    display: flex;
    justify-content: center;
    gap: 8px;
    margin-top: 8px;
  }}
  .q-chip {{
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: rgba(255,255,255,0.1);
    border: 1px solid rgba(255,255,255,0.2);
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    font-size: 1.1rem;
    color: #cbd5e1;
  }}

  /* 모드 2: 영어 산성비 */
  .rain-sky {{
    position: relative;
    height: 330px;
    border-radius: 16px;
    background: radial-gradient(circle at 50% 0%, #1e3a8a 0%, #0f172a 75%);
    border: 2px solid #334155;
    overflow: hidden;
    margin-bottom: 10px;
  }}
  .rain-ground {{
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    height: 18px;
    background: linear-gradient(90deg, #065f46, #047857, #065f46);
    border-top: 3px solid #34d399;
  }}
  .rain-drop {{
    position: absolute;
    padding: 7px 14px;
    border-radius: 999px;
    background: linear-gradient(135deg, #2563eb, #1d4ed8);
    border: 2px solid #93c5fd;
    color: #fff;
    font-size: 1.15rem;
    font-weight: 900;
    letter-spacing: 0.6px;
    white-space: nowrap;
    box-shadow: 0 6px 14px rgba(37, 99, 235, 0.45);
    transform: translateX(-50%);
  }}
  .rain-drop.gold {{
    background: linear-gradient(135deg, #d97706, #eab308);
    border-color: #fef08a;
    color: #1c1917;
    box-shadow: 0 0 18px rgba(250, 204, 21, 0.7);
  }}
  .rain-drop .matched {{
    color: #fde047;
    text-decoration: underline;
  }}
  .rain-drop.gold .matched {{
    color: #ffffff;
  }}
  .rain-input-row {{
    display: flex;
    gap: 8px;
    align-items: center;
  }}
  .typing-box {{
    flex: 1;
    background: #ffffff;
    color: #0f172a;
    border: 3px solid #38bdf8;
    border-radius: 14px;
    padding: 12px 16px;
    font-size: 1.35rem;
    font-weight: 900;
    outline: none;
    letter-spacing: 1px;
  }}
  .typing-box:focus {{
    border-color: #facc15;
    box-shadow: 0 0 0 4px rgba(250, 204, 21, 0.25);
  }}

  /* 모드 3: 문장 스피드 레이싱 */
  .race-tracks {{
    background: rgba(0,0,0,0.35);
    border-radius: 16px;
    padding: 12px 14px;
    margin-bottom: 14px;
  }}
  .track-line {{
    position: relative;
    height: 34px;
    border-bottom: 2px dashed rgba(255,255,255,0.2);
    margin-bottom: 8px;
    display: flex;
    align-items: center;
  }}
  .track-line:last-child {{ margin-bottom: 0; border-bottom: none; }}
  .racer-icon {{
    position: absolute;
    font-size: 1.7rem;
    transition: left 0.18s linear;
    transform: scaleX(-1);
  }}
  .racer-label {{
    font-size: 0.78rem;
    font-weight: 800;
    color: #94a3b8;
    margin-left: auto;
    padding-right: 4px;
  }}
  .sentence-display {{
    background: #ffffff;
    color: #94a3b8;
    border-radius: 16px;
    padding: 16px 20px;
    font-size: 1.48rem;
    font-weight: 800;
    line-height: 1.55;
    letter-spacing: 0.5px;
    margin-bottom: 12px;
    word-break: break-word;
  }}
  .ch-done {{ color: #16a34a; }}
  .ch-cur {{
    background: #fef08a;
    color: #0f172a;
    border-bottom: 3px solid #eab308;
    border-radius: 4px;
    padding: 0 2px;
  }}
  .ch-wrong {{
    background: #fecaca;
    color: #b91c1c;
    border-radius: 4px;
  }}

  /* ── 컬러 손가락 가이드 가상 QWERTY 키보드 ── */
  .kb-wrap {{
    background: #1e293b;
    border: 2px solid #334155;
    border-radius: 18px;
    padding: 12px 10px;
    margin-top: 8px;
  }}
  .kb-row {{
    display: flex;
    justify-content: center;
    gap: 5px;
    margin-bottom: 5px;
  }}
  .kb-row:last-child {{ margin-bottom: 0; }}
  .kb-key {{
    min-width: 48px;
    height: 44px;
    border-radius: 10px;
    background: #0f172a;
    border: 2px solid #475569;
    border-bottom: 4px solid #334155;
    color: #e2e8f0;
    font-size: 1rem;
    font-weight: 900;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    transition: all 0.08s;
  }}
  .kb-key.space {{
    min-width: 260px;
    font-size: 0.86rem;
    color: #94a3b8;
  }}
  /* 손가락별 은은한 테두리 색상 */
  .kb-key.f-lp {{ border-color: #f472b6; }} /* 왼새끼 */
  .kb-key.f-lr {{ border-color: #fb923c; }} /* 왼약지 */
  .kb-key.f-lm {{ border-color: #facc15; }} /* 왼중지 */
  .kb-key.f-li {{ border-color: #4ade80; }} /* 왼검지 */
  .kb-key.f-ri {{ border-color: #38bdf8; }} /* 오른검지 */
  .kb-key.f-rm {{ border-color: #818cf8; }} /* 오른중지 */
  .kb-key.f-rr {{ border-color: #c084fc; }} /* 오른약지 */
  .kb-key.f-rp {{ border-color: #fb7185; }} /* 오른새끼 */

  .kb-key.target {{
    background: linear-gradient(135deg, #f59e0b, #ef4444);
    color: #fff;
    border-color: #fef08a;
    transform: scale(1.1);
    box-shadow: 0 0 18px rgba(250, 204, 21, 0.85);
    z-index: 5;
  }}
  .kb-key.pressed {{
    transform: translateY(3px);
    background: #22c55e;
    color: #fff;
  }}
  .kb-legend {{
    display: flex;
    justify-content: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 8px;
    font-size: 0.76rem;
    color: #94a3b8;
  }}
  .kb-dot {{
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    margin-right: 3px;
    vertical-align: middle;
  }}

  /* 종료 화면 */
  .end-card {{
    display: none;
    text-align: center;
    background: linear-gradient(135deg, #1e1b4b, #312e81);
    border: 3px solid #facc15;
    border-radius: 22px;
    padding: 26px 20px;
  }}
  .end-grid {{
    display: flex;
    justify-content: center;
    gap: 12px;
    flex-wrap: wrap;
    margin: 14px 0 18px 0;
  }}
  .end-box {{
    background: rgba(255,255,255,0.1);
    border-radius: 14px;
    padding: 10px 18px;
    min-width: 115px;
  }}
  .save-btn {{
    background: linear-gradient(135deg, #f59e0b, #eab308);
    color: #1c1917;
    border: none;
    border-bottom: 4px solid #a16207;
    border-radius: 16px;
    padding: 13px 26px;
    font-size: 1.1rem;
    font-weight: 900;
    cursor: pointer;
  }}
  @keyframes shake {{
    0%, 100% {{ transform: translateX(0); }}
    25% {{ transform: translateX(-8px); }}
    75% {{ transform: translateX(8px); }}
  }}
  @media (max-width: 680px) {{
    .kb-key {{ min-width: 28px; height: 36px; font-size: 0.82rem; }}
    .kb-key.space {{ min-width: 150px; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hud">
    <div class="hud-group">
      <span class="pill" id="hudProgress">준비!</span>
      <span class="pill cpm" id="hudCpm">⚡ 0 타/분</span>
      <span class="pill acc" id="hudAcc">🎯 100%</span>
      <span class="pill combo" id="hudCombo">🔥 0 콤보</span>
    </div>
    <div class="hud-group">
      <span class="pill" id="hudHearts" style="display:none;">❤️❤️❤️❤️❤️</span>
      <button class="btn-mini" id="sfxBtn" type="button">🔊 효과음 ON</button>
      <button class="btn-mini" id="restartBtn" type="button">🔄 다시 시작</button>
    </div>
  </div>

  <div class="ime-alert" id="imeAlert">🇰🇷 → 🇺🇸 한글 키보드가 켜져 있어요! [한/영] 키를 눌러 영어(ABC)로 바꿔주세요!</div>

  <div id="playArea">
    <!-- 모드 1: 자리 연습 -->
    <div class="stage-card" id="modeKeys" style="display:none;">
      <div class="keys-prompt-wrap">
        <div class="finger-guide" id="fingerGuide">👆 왼손 검지로 [ F ] 를 눌러보세요!</div>
        <div class="target-key-big" id="targetKeyBig">F</div>
        <div style="font-size:0.86rem;color:#94a3b8;">키보드를 직접 누르거나, 아래 화면 키보드를 클릭해도 연습할 수 있어요!</div>
        <div class="next-queue" id="nextQueue"></div>
      </div>
    </div>

    <!-- 모드 2: 영어 산성비 -->
    <div class="stage-card" id="modeRain" style="display:none;">
      <div class="rain-sky" id="rainSky">
        <div class="rain-ground"></div>
      </div>
      <div class="rain-input-row">
        <input class="typing-box" id="rainInput" type="text" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" placeholder="내려오는 영어 단어를 입력하고 Enter 또는 Space!" />
      </div>
    </div>

    <!-- 모드 3: 문장 스피드 레이싱 -->
    <div class="stage-card" id="modeRace" style="display:none;">
      <div class="race-tracks">
        <div class="track-line">
          <span class="racer-icon" id="playerCar" style="left:2%;">🏎️</span>
          <span class="racer-label">나 (Player)</span>
        </div>
        <div class="track-line">
          <span class="racer-icon" id="botCar" style="left:2%;">🐇</span>
          <span class="racer-label">토끼 페이스메이커</span>
        </div>
      </div>
      <div class="sentence-display" id="sentenceDisplay"></div>
      <input class="typing-box" id="raceInput" type="text" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" placeholder="여기를 클릭하고 위 영어 문장을 그대로 따라 쳐보세요!" style="width:100%;" />
    </div>

    <!-- 모드 4: 낱말 연습 (차분한 영어 단어 따라 치기) -->
    <div class="stage-card" id="modeWords" style="display:none;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;flex-wrap:wrap;gap:6px;">
        <div class="finger-guide" id="wordFingerGuide" style="margin-bottom:0;">👆 손가락 안내</div>
        <button class="btn-mini" id="wordTtsBtn" type="button">🔊 발음 듣기</button>
      </div>
      <div class="sentence-display" id="wordDisplay" style="text-align:center;font-size:2.4rem;letter-spacing:2px;margin-bottom:6px;"></div>
      <div id="wordMeaningSub" style="text-align:center;font-size:1.05rem;font-weight:700;color:#bae6fd;margin-bottom:12px;"></div>
      <input class="typing-box" id="wordInput" type="text" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" placeholder="위 영어 단어를 그대로 따라 쳐보세요!" style="width:100%;text-align:center;" />
      <div class="next-queue" id="wordNextQueue" style="margin-top:12px;flex-wrap:wrap;"></div>
    </div>

    <!-- 모드 5: 짧은 문장 연습 (차분한 영어 문장 따라 치기) -->
    <div class="stage-card" id="modeSentences" style="display:none;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;flex-wrap:wrap;gap:6px;">
        <div class="finger-guide" id="sentFingerGuide" style="margin-bottom:0;">👆 손가락 안내</div>
        <button class="btn-mini" id="sentTtsBtn" type="button">🔊 문장 듣기</button>
      </div>
      <div class="sentence-display" id="sentPracticeDisplay" style="margin-bottom:6px;"></div>
      <div id="sentPracticeKo" style="font-size:0.98rem;font-weight:700;color:#bae6fd;margin-bottom:12px;padding-left:4px;"></div>
      <input class="typing-box" id="sentPracticeInput" type="text" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" placeholder="위 영어 문장을 차근차근 따라 쳐보세요! (대소문자·마침표 포함)" style="width:100%;" />
      <div style="margin-top:10px;background:rgba(255,255,255,0.12);border-radius:999px;height:10px;overflow:hidden;">
        <div id="sentProgressBar" style="height:100%;width:0%;background:linear-gradient(90deg,#38bdf8,#4ade80);transition:width 0.25s;"></div>
      </div>
    </div>

    <!-- 가상 QWERTY 키보드 (손가락 색깔 가이드) -->
    <div class="kb-wrap" id="kbWrap">
      <div id="kbRows"></div>
      <div class="kb-legend">
        <span><span class="kb-dot" style="background:#f472b6;"></span>왼새끼</span>
        <span><span class="kb-dot" style="background:#fb923c;"></span>왼약지</span>
        <span><span class="kb-dot" style="background:#facc15;"></span>왼중지</span>
        <span><span class="kb-dot" style="background:#4ade80;"></span>왼검지</span>
        <span><span class="kb-dot" style="background:#38bdf8;"></span>오른검지</span>
        <span><span class="kb-dot" style="background:#818cf8;"></span>오른중지</span>
        <span><span class="kb-dot" style="background:#c084fc;"></span>오른약지</span>
        <span><span class="kb-dot" style="background:#fb7185;"></span>오른새끼</span>
      </div>
    </div>
  </div>

  <!-- 결과 화면 -->
  <div class="end-card" id="endCard">
    <div style="font-size:2rem;font-weight:900;color:#fef08a;" id="endTitle">🏆 영타 연습 완료!</div>
    <div style="font-size:2.3rem;margin:6px 0;" id="endStars">⭐⭐⭐</div>
    <div class="end-grid">
      <div class="end-box"><div style="font-size:0.8rem;color:#cbd5e1;">평균 타수</div><div style="font-size:1.45rem;font-weight:900;color:#7dd3fc;" id="endCpm">0 타/분</div></div>
      <div class="end-box"><div style="font-size:0.8rem;color:#cbd5e1;">정확도</div><div style="font-size:1.45rem;font-weight:900;color:#86efac;" id="endAcc">100%</div></div>
      <div class="end-box"><div style="font-size:0.8rem;color:#cbd5e1;">최대 콤보</div><div style="font-size:1.45rem;font-weight:900;color:#fed7aa;" id="endCombo">0</div></div>
      <div class="end-box"><div style="font-size:0.8rem;color:#cbd5e1;">획득 코인</div><div style="font-size:1.45rem;font-weight:900;color:#fde047;" id="endCoins">+15 🪙</div></div>
    </div>
    <button class="save-btn" id="saveRecordBtn" type="button">🎁 코인 받고 최고 기록 저장하기!</button>
    <div id="syncMsg" style="margin-top:10px;font-size:0.88rem;color:#cbd5e1;"></div>
  </div>
</div>

<script>
(function() {{
  const CFG = {cfg_json};

  const FINGER_MAP = {{
    q:["f-lp","왼손 새끼손가락"], a:["f-lp","왼손 새끼손가락"], z:["f-lp","왼손 새끼손가락"],
    w:["f-lr","왼손 약지"], s:["f-lr","왼손 약지"], x:["f-lr","왼손 약지"],
    e:["f-lm","왼손 중지"], d:["f-lm","왼손 중지"], c:["f-lm","왼손 중지"],
    r:["f-li","왼손 검지"], f:["f-li","왼손 검지"], v:["f-li","왼손 검지"],
    t:["f-li","왼손 검지"], g:["f-li","왼손 검지"], b:["f-li","왼손 검지"],
    y:["f-ri","오른손 검지"], h:["f-ri","오른손 검지"], n:["f-ri","오른손 검지"],
    u:["f-ri","오른손 검지"], j:["f-ri","오른손 검지"], m:["f-ri","오른손 검지"],
    i:["f-rm","오른손 중지"], k:["f-rm","오른손 중지"], ",":["f-rm","오른손 중지"],
    o:["f-rr","오른손 약지"], l:["f-rr","오른손 약지"], ".":["f-rr","오른손 약지"],
    p:["f-rp","오른손 새끼손가락"], ";":["f-rp","오른손 새끼손가락"],
    " ":["","양손 엄지손가락 (스페이스바)"]
  }};

  const KEY_SETS = {{
    home: ["a","s","d","f","g","h","j","k","l"],
    top: ["q","w","e","r","t","y","u","i","o","p"],
    bottom: ["z","x","c","v","b","n","m"],
    all: "abcdefghijklmnopqrstuvwxyz".split("")
  }};

  const RAIN_WORDS = {{
    easy: ["cat","dog","sun","hat","run","big","red","cup","bed","box","fox","pig","bug","pen","map","top","fun","bus","sky","fly","ice","jam","toy","key","owl","bee","ant","cow","hen","bat"],
    normal: ["apple","happy","tiger","magic","smile","cloud","green","music","robot","pizza","water","sunny","bread","dance","light","train","river","queen","shark","plant","star","jump","book","play","cake","fish","bird","frog","moon","ship"],
    fast: ["dragon","planet","castle","rocket","rainbow","monster","dolphin","garden","crystal","adventure","diamond","penguin","compass","thunder","lantern","treasure","captain","kingdom","feather","whisper","balance","machine","journey","balloon"]
  }};

  const WORD_PRACTICE_SETS = {{
    basic: [
      {{w:"cat",ko:"고양이"}}, {{w:"dog",ko:"강아지"}}, {{w:"sun",ko:"태양"}}, {{w:"hat",ko:"모자"}},
      {{w:"run",ko:"달리다"}}, {{w:"jump",ko:"점프하다"}}, {{w:"book",ko:"책"}}, {{w:"star",ko:"별"}},
      {{w:"fish",ko:"물고기"}}, {{w:"bird",ko:"새"}}, {{w:"tree",ko:"나무"}}, {{w:"moon",ko:"달"}},
      {{w:"milk",ko:"우유"}}, {{w:"cake",ko:"케이크"}}, {{w:"blue",ko:"파란색"}}, {{w:"frog",ko:"개구리"}},
      {{w:"duck",ko:"오리"}}, {{w:"ship",ko:"배"}}, {{w:"king",ko:"왕"}}, {{w:"play",ko:"놀다"}},
      {{w:"snow",ko:"눈"}}, {{w:"rain",ko:"비"}}, {{w:"wind",ko:"바람"}}, {{w:"hand",ko:"손"}}
    ],
    elem: [
      {{w:"apple",ko:"사과"}}, {{w:"happy",ko:"행복한"}}, {{w:"tiger",ko:"호랑이"}}, {{w:"magic",ko:"마법"}},
      {{w:"smile",ko:"미소"}}, {{w:"cloud",ko:"구름"}}, {{w:"green",ko:"초록색"}}, {{w:"music",ko:"음악"}},
      {{w:"robot",ko:"로봇"}}, {{w:"pizza",ko:"피자"}}, {{w:"water",ko:"물"}}, {{w:"bread",ko:"빵"}},
      {{w:"dance",ko:"춤추다"}}, {{w:"light",ko:"빛"}}, {{w:"train",ko:"기차"}}, {{w:"river",ko:"강"}},
      {{w:"queen",ko:"여왕"}}, {{w:"shark",ko:"상어"}}, {{w:"plant",ko:"식물"}}, {{w:"school",ko:"학교"}},
      {{w:"friend",ko:"친구"}}, {{w:"planet",ko:"행성"}}, {{w:"castle",ko:"성"}}, {{w:"garden",ko:"정원"}}
    ],
    long: [
      {{w:"adventure",ko:"모험"}}, {{w:"rainbow",ko:"무지개"}}, {{w:"monster",ko:"몬스터"}}, {{w:"dolphin",ko:"돌고래"}},
      {{w:"crystal",ko:"수정"}}, {{w:"diamond",ko:"다이아몬드"}}, {{w:"penguin",ko:"펭귄"}}, {{w:"compass",ko:"나침반"}},
      {{w:"thunder",ko:"천둥"}}, {{w:"lantern",ko:"등불"}}, {{w:"treasure",ko:"보물"}}, {{w:"captain",ko:"선장"}},
      {{w:"kingdom",ko:"왕국"}}, {{w:"feather",ko:"깃털"}}, {{w:"whisper",ko:"속삭이다"}}, {{w:"balance",ko:"균형"}},
      {{w:"machine",ko:"기계"}}, {{w:"journey",ko:"여행"}}, {{w:"balloon",ko:"풍선"}}, {{w:"mountain",ko:"산"}},
      {{w:"calendar",ko:"달력"}}, {{w:"library",ko:"도서관"}}, {{w:"elephant",ko:"코끼리"}}, {{w:"butterfly",ko:"나비"}}
    ]
  }};

  const SENT_PRACTICE_SETS = {{
    easy: [
      {{en:"I like to play soccer.", ko:"나는 축구하는 것을 좋아해요."}},
      {{en:"The cat sleeps on the bed.", ko:"고양이가 침대 위에서 자요."}},
      {{en:"Look at the big blue sky.", ko:"커다란 파란 하늘을 보세요."}},
      {{en:"We eat sweet red apples.", ko:"우리는 달콤한 빨간 사과를 먹어요."}},
      {{en:"My dog can run very fast.", ko:"내 강아지는 아주 빨리 달릴 수 있어요."}},
      {{en:"She has a cute little bird.", ko:"그녀는 귀여운 작은 새를 가지고 있어요."}},
      {{en:"The sun is bright today.", ko:"오늘 태양이 아주 밝아요."}},
      {{en:"He reads a fun comic book.", ko:"그는 재미있는 만화책을 읽어요."}},
      {{en:"Let us go to the park now.", ko:"지금 공원에 가요."}},
      {{en:"A green frog sits on a leaf.", ko:"초록 개구리가 나뭇잎 위에 앉아 있어요."}},
      {{en:"I drink cold milk every morning.", ko:"나는 매일 아침 시원한 우유를 마셔요."}},
      {{en:"We love to sing happy songs.", ko:"우리는 신나는 노래 부르는 걸 좋아해요."}}
    ],
    normal: [
      {{en:"The brave knight crossed the wooden bridge.", ko:"용감한 기사가 나무 다리를 건넜어요."}},
      {{en:"A curious rabbit peeked inside the magic box.", ko:"호기심 많은 토끼가 마법 상자 안을 들여다봤어요."}},
      {{en:"My friend and I built a huge sandcastle.", ko:"친구와 나는 거대한 모래성을 쌓았어요."}},
      {{en:"Bright stars are shining in the night sky.", ko:"밝은 별들이 밤하늘에서 빛나고 있어요."}},
      {{en:"Please remember to bring your umbrella today.", ko:"오늘 우산 챙기는 것을 꼭 기억하세요."}},
      {{en:"The little robot learned how to play piano.", ko:"작은 로봇이 피아노 치는 법을 배웠어요."}},
      {{en:"We watched colorful fish swim in the river.", ko:"우리는 강에서 헤엄치는 알록달록한 물고기를 봤어요."}},
      {{en:"A gentle wind blew through the tall forest.", ko:"부드러운 바람이 키 큰 숲을 지나 불었어요."}},
      {{en:"She drew a sparkling rainbow on the paper.", ko:"그녀는 종이 위에 반짝이는 무지개를 그렸어요."}},
      {{en:"Everyone clapped loudly after the great show.", ko:"멋진 공연이 끝나고 모두가 크게 박수 쳤어요."}},
      {{en:"The captain found a secret treasure map.", ko:"선장이 비밀 보물 지도를 발견했어요."}},
      {{en:"Practice every day and you will type fast.", ko:"매일 연습하면 타자를 아주 빠르게 칠 수 있어요."}}
    ],
    long: [
      {{en:"After finishing homework, we played a fun board game together.", ko:"숙제를 끝낸 뒤에 우리는 함께 재미있는 보드게임을 했어요."}},
      {{en:"The clever fox quickly jumped over the sleeping brown dog.", ko:"영리한 여우가 잠자는 갈색 개 위를 재빨리 뛰어넘었어요."}},
      {{en:"In the quiet library, students read exciting adventure stories.", ko:"조용한 도서관에서 학생들이 흥미진진한 모험 이야기를 읽어요."}},
      {{en:"When the rain stopped, a beautiful rainbow appeared above the mountain.", ko:"비가 그치자 아름다운 무지개가 산 위로 나타났어요."}},
      {{en:"Our class decided to plant bright yellow flowers in the school garden.", ko:"우리 반은 학교 정원에 밝은 노란 꽃을 심기로 결정했어요."}},
      {{en:"The young astronaut looked out the window at the blue planet Earth.", ko:"어린 우주비행사가 창밖으로 푸른 지구 행성을 바라보았어요."}},
      {{en:"Before the concert began, the musician carefully tuned her violin.", ko:"연주회가 시작되기 전, 음악가는 조심스럽게 바이올린을 조율했어요."}},
      {{en:"A friendly dolphin leaped high out of the sparkling ocean waves.", ko:"친절한 돌고래가 반짝이는 바다 파도 위로 높이 뛰어올랐어요."}},
      {{en:"My grandmother baked warm chocolate cookies for the whole family.", ko:"할머니께서 온 가족을 위해 따뜻한 초콜릿 쿠키를 구워 주셨어요."}},
      {{en:"If you keep trying without giving up, you can achieve anything.", ko:"포기하지 않고 계속 도전하면 무엇이든 해낼 수 있어요."}}
    ]
  }};

  function speakEnglish(txt) {{
    if (!txt) return;
    try {{
      const synth = (window.parent && window.parent.speechSynthesis) || window.speechSynthesis;
      if (!synth) return;
      synth.cancel();
      const u = new SpeechSynthesisUtterance(txt);
      u.lang = "en-US";
      u.rate = 0.88;
      synth.speak(u);
    }} catch (e) {{}}
  }}

  const RACE_SENTENCES = [
    "The little dog jumps over the red box.",
    "I like to read a fun book every day.",
    "A big yellow sun shines in the blue sky.",
    "My fast robot can dance and sing songs.",
    "We see five cute frogs by the green pond.",
    "The brave knight found a shiny gold key.",
    "A happy panda eats sweet bamboo snacks.",
    "Look at the bright stars shining tonight.",
    "She made a paper boat to sail on water.",
    "Let us type fast and win the gold trophy."
  ];

  // Web Audio 효과음
  let soundOn = true;
  let audioCtx = null;
  function getCtx() {{
    if (!soundOn) return null;
    try {{
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === "suspended") audioCtx.resume();
      return audioCtx;
    }} catch (e) {{ return null; }}
  }}
  function beep(freq, dur, type="triangle", vol=0.11, delay=0) {{
    const ctx = getCtx();
    if (!ctx) return;
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.type = type;
    o.frequency.setValueAtTime(freq, ctx.currentTime + delay);
    g.gain.setValueAtTime(vol, ctx.currentTime + delay);
    g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + delay + dur);
    o.connect(g);
    g.connect(ctx.destination);
    o.start(ctx.currentTime + delay);
    o.stop(ctx.currentTime + delay + dur);
  }}
  function sfxKeyOk() {{ beep(660, 0.06, "triangle", 0.1); }}
  function sfxKeyErr() {{ beep(190, 0.12, "sawtooth", 0.11); }}
  function sfxWordPop() {{ beep(587, 0.07, "triangle", 0.12, 0); beep(880, 0.11, "triangle", 0.12, 0.06); }}
  function sfxWin() {{ [523, 659, 784, 1046].forEach((f, i) => beep(f, 0.16, "triangle", 0.14, i * 0.1)); }}

  // 공통 통계
  let startTime = null;
  let correctChars = 0;
  let totalPresses = 0;
  let combo = 0;
  let maxCombo = 0;
  let finished = false;
  let synced = false;
  let imeTimer = null;

  function showImeWarn() {{
    const el = document.getElementById("imeAlert");
    el.style.display = "block";
    clearTimeout(imeTimer);
    imeTimer = setTimeout(() => {{ el.style.display = "none"; }}, 2600);
  }}

  function calcCpm() {{
    if (!startTime || correctChars === 0) return 0;
    const mins = Math.max(0.05, (Date.now() - startTime) / 60000);
    return Math.round(correctChars / mins);
  }}
  function calcAcc() {{
    if (totalPresses === 0) return 100;
    return Math.round((correctChars / totalPresses) * 100);
  }}
  function updateHud(progressText) {{
    if (progressText) document.getElementById("hudProgress").textContent = progressText;
    document.getElementById("hudCpm").textContent = `⚡ ${{calcCpm()}} 타/분`;
    document.getElementById("hudAcc").textContent = `🎯 ${{calcAcc()}}%`;
    document.getElementById("hudCombo").textContent = `🔥 ${{combo}} 콤보`;
  }}

  // 가상 키보드 생성
  const KB_LAYOUT = [
    ["q","w","e","r","t","y","u","i","o","p"],
    ["a","s","d","f","g","h","j","k","l",";"],
    ["z","x","c","v","b","n","m",",","."],
    [" "]
  ];
  const keyEls = {{}};
  function buildKeyboard() {{
    const root = document.getElementById("kbRows");
    root.innerHTML = "";
    KB_LAYOUT.forEach(row => {{
      const rEl = document.createElement("div");
      rEl.className = "kb-row";
      row.forEach(ch => {{
        const k = document.createElement("div");
        const fInfo = FINGER_MAP[ch] || ["",""];
        k.className = "kb-key " + (ch === " " ? "space" : fInfo[0]);
        k.textContent = ch === " " ? "SPACE" : ch.toUpperCase();
        k.addEventListener("click", () => {{
          if (CFG.mode === "keys" && !finished) handleKeyModeChar(ch);
        }});
        keyEls[ch] = k;
        rEl.appendChild(k);
      }});
      root.appendChild(rEl);
    }});
  }}
  function highlightTargetKey(ch) {{
    Object.values(keyEls).forEach(el => el.classList.remove("target"));
    const low = (ch || "").toLowerCase();
    if (keyEls[low]) keyEls[low].classList.add("target");
  }}
  function flashKey(ch) {{
    const low = (ch || "").toLowerCase();
    if (keyEls[low]) {{
      keyEls[low].classList.add("pressed");
      setTimeout(() => keyEls[low].classList.remove("pressed"), 140);
    }}
  }}

  function finishGame(titleText, coinReward) {{
    if (finished) return;
    finished = true;
    if (rainLoopId) cancelAnimationFrame(rainLoopId);
    if (raceBotTimer) clearInterval(raceBotTimer);
    sfxWin();

    const cpm = calcCpm();
    const acc = calcAcc();
    const stars = (acc >= 92 && cpm >= 70) ? "⭐⭐⭐" : (acc >= 80 ? "⭐⭐" : "⭐");

    document.getElementById("playArea").style.display = "none";
    const endEl = document.getElementById("endCard");
    endEl.style.display = "block";
    document.getElementById("endTitle").textContent = titleText;
    document.getElementById("endStars").textContent = stars;
    document.getElementById("endCpm").textContent = `${{cpm}} 타/분`;
    document.getElementById("endAcc").textContent = `${{acc}}%`;
    document.getElementById("endCombo").textContent = `${{maxCombo}} 콤보`;
    document.getElementById("endCoins").textContent = `+${{coinReward}} 🪙`;

    document.getElementById("saveRecordBtn").onclick = () => {{
      if (synced) return;
      const payload = JSON.stringify({{
        uid: CFG.uid,
        mode: CFG.mode,
        sub: CFG.sub,
        cpm: cpm,
        accuracy: acc,
        max_combo: maxCombo,
        coins: coinReward
      }});
      try {{
        const pw = window.parent;
        const pd = pw.document;
        let inp = pd.querySelector('input[aria-label="TYPING_GAME_RESULT_RECEIVER"]');
        if (!inp) {{
          for (let el of pd.querySelectorAll('div[data-testid="stTextInput"] input')) {{
            if (el.getAttribute("aria-label") === "TYPING_GAME_RESULT_RECEIVER") {{
              inp = el;
              break;
            }}
          }}
        }}
        if (inp) {{
          synced = true;
          inp.focus();
          if (inp._valueTracker) inp._valueTracker.setValue(payload + "_prev");
          const setter = Object.getOwnPropertyDescriptor(pw.HTMLInputElement.prototype, "value").set;
          setter.call(inp, payload);
          inp.dispatchEvent(new pw.Event("input", {{ bubbles: true, cancelable: true }}));
          inp.dispatchEvent(new pw.Event("change", {{ bubbles: true, cancelable: true }}));
          inp.dispatchEvent(new pw.KeyboardEvent("keydown", {{ key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }}));
          document.getElementById("syncMsg").textContent = "✅ 최고 기록과 코인 보상을 저장하는 중...";
        }}
      }} catch (e) {{
        document.getElementById("syncMsg").textContent = "저장을 완료했어요!";
      }}
    }};
  }}

  // ══════════════════════════════════════════════════════════════════
  // MODE 1: 자리 연습 (30글자 라운드)
  // ══════════════════════════════════════════════════════════════════
  const KEYS_TOTAL = 30;
  let keyQueue = [];
  let keyIdx = 0;

  function initKeyMode() {{
    document.getElementById("modeKeys").style.display = "block";
    const pool = KEY_SETS[CFG.sub] || KEY_SETS.home;
    keyQueue = [];
    for (let i = 0; i < KEYS_TOTAL; i++) {{
      keyQueue.push(pool[Math.floor(Math.random() * pool.length)]);
    }}
    keyIdx = 0;
    renderKeyPrompt();
  }}

  function renderKeyPrompt() {{
    if (keyIdx >= KEYS_TOTAL) {{
      finishGame("🖐️ 자리 연습 마스터 완료!", 15);
      return;
    }}
    const target = keyQueue[keyIdx];
    const fInfo = FINGER_MAP[target] || ["", "손가락"];
    document.getElementById("fingerGuide").textContent = `👆 ${{fInfo[1]}}으로 [ ${{target.toUpperCase()}} ] 키를 눌러보세요!`;
    const bigEl = document.getElementById("targetKeyBig");
    bigEl.textContent = target.toUpperCase();
    bigEl.className = "target-key-big";

    const qWrap = document.getElementById("nextQueue");
    qWrap.innerHTML = "";
    for (let i = keyIdx + 1; i < Math.min(KEYS_TOTAL, keyIdx + 7); i++) {{
      const d = document.createElement("div");
      d.className = "q-chip";
      d.textContent = keyQueue[i].toUpperCase();
      qWrap.appendChild(d);
    }}
    highlightTargetKey(target);
    updateHud(`🖐️ ${{keyIdx}} / ${{KEYS_TOTAL}} 글자`);
  }}

  function handleKeyModeChar(ch) {{
    if (finished || keyIdx >= KEYS_TOTAL) return;
    if (!startTime) startTime = Date.now();
    const low = ch.toLowerCase();
    const target = keyQueue[keyIdx];
    totalPresses += 1;
    flashKey(low);

    const bigEl = document.getElementById("targetKeyBig");
    if (low === target) {{
      correctChars += 1;
      combo += 1;
      if (combo > maxCombo) maxCombo = combo;
      sfxKeyOk();
      bigEl.className = "target-key-big ok";
      keyIdx += 1;
      setTimeout(renderKeyPrompt, 110);
    }} else {{
      combo = 0;
      sfxKeyErr();
      bigEl.className = "target-key-big err";
      updateHud(`🖐️ ${{keyIdx}} / ${{KEYS_TOTAL}} 글자`);
    }}
  }}

  // ══════════════════════════════════════════════════════════════════
  // MODE 2: 영어 산성비 (Word Rain Arcade)
  // ══════════════════════════════════════════════════════════════════
  let rainDrops = [];
  let rainCleared = 0;
  const RAIN_GOAL = 20;
  let rainHearts = 5;
  let rainLoopId = null;
  let lastFrameTs = 0;
  let spawnTimer = 0;

  function initRainMode() {{
    document.getElementById("modeRain").style.display = "block";
    document.getElementById("hudHearts").style.display = "inline-block";
    rainDrops = [];
    rainCleared = 0;
    rainHearts = 5;
    spawnTimer = 0;
    lastFrameTs = performance.now();
    updateRainHearts();
    spawnDrop();
    updateHud(`🌧️ 0 / ${{RAIN_GOAL}} 단어`);

    const inp = document.getElementById("rainInput");
    inp.value = "";
    setTimeout(() => inp.focus(), 100);

    inp.addEventListener("input", () => {{
      if (/[ㄱ-ㅎㅏ-ㅣ가-힣]/.test(inp.value)) {{
        showImeWarn();
        inp.value = inp.value.replace(/[ㄱ-ㅎㅏ-ㅣ가-힣]/g, "");
      }}
      if (!startTime && inp.value.length > 0) startTime = Date.now();
      const val = inp.value.trim().toLowerCase();
      // 정확히 일치하는 단어가 있으면 바로 터뜨림!
      const exactIdx = rainDrops.findIndex(d => d.word === val);
      if (exactIdx !== -1) {{
        popRainDrop(exactIdx);
        inp.value = "";
        return;
      }}
      renderDropsText(val);
    }});

    inp.addEventListener("keydown", (e) => {{
      if (e.key === "Enter" || e.key === " ") {{
        e.preventDefault();
        const val = inp.value.trim().toLowerCase();
        if (!val) return;
        const idx = rainDrops.findIndex(d => d.word === val);
        if (idx !== -1) {{
          popRainDrop(idx);
        }} else {{
          totalPresses += val.length;
          combo = 0;
          sfxKeyErr();
          updateHud(`🌧️ ${{rainCleared}} / ${{RAIN_GOAL}} 단어`);
        }}
        inp.value = "";
        renderDropsText("");
      }}
    }});

    rainLoopId = requestAnimationFrame(rainTick);
  }}

  function updateRainHearts() {{
    document.getElementById("hudHearts").textContent = "❤️".repeat(Math.max(0, rainHearts)) + "🖤".repeat(Math.max(0, 5 - rainHearts));
  }}

  function spawnDrop() {{
    const pool = RAIN_WORDS[CFG.sub] || RAIN_WORDS.easy;
    const word = pool[Math.floor(Math.random() * pool.length)];
    const isGold = Math.random() < 0.14;
    const xPct = 14 + Math.random() * 72;
    const baseSpeed = CFG.sub === "fast" ? 42 : CFG.sub === "normal" ? 31 : 22;
    const el = document.createElement("div");
    el.className = "rain-drop" + (isGold ? " gold" : "");
    el.textContent = (isGold ? "⭐ " : "") + word;
    el.style.left = xPct + "%";
    el.style.top = "-32px";
    document.getElementById("rainSky").appendChild(el);
    rainDrops.push({{ word, isGold, y: -32, speed: baseSpeed + Math.random() * 10, el }});
  }}

  function renderDropsText(typed) {{
    let nextKeyHint = "";
    rainDrops.forEach(d => {{
      const prefix = d.isGold ? "⭐ " : "";
      if (typed && d.word.startsWith(typed)) {{
        d.el.innerHTML = `${{prefix}}<span class="matched">${{d.word.slice(0, typed.length)}}</span>${{d.word.slice(typed.length)}}`;
        if (!nextKeyHint && typed.length < d.word.length) nextKeyHint = d.word[typed.length];
      }} else {{
        d.el.textContent = prefix + d.word;
      }}
    }});
    if (!nextKeyHint && rainDrops.length > 0) {{
      // 가장 아래 있는 단어의 첫 글자 안내
      const lowest = rainDrops.reduce((a, b) => (a.y > b.y ? a : b));
      nextKeyHint = lowest.word[0];
    }}
    highlightTargetKey(nextKeyHint);
  }}

  function popRainDrop(idx) {{
    const d = rainDrops[idx];
    correctChars += d.word.length;
    totalPresses += d.word.length;
    combo += 1;
    if (combo > maxCombo) maxCombo = combo;
    rainCleared += 1;
    sfxWordPop();
    d.el.remove();
    rainDrops.splice(idx, 1);

    if (d.isGold) {{
      if (rainHearts < 5) {{
        rainHearts += 1;
        updateRainHearts();
      }}
    }}
    updateHud(`🌧️ ${{rainCleared}} / ${{RAIN_GOAL}} 단어`);
    if (rainCleared >= RAIN_GOAL) {{
      finishGame("🌧️ 영어 산성비 방어 대성공!", 25);
    }} else {{
      if (rainDrops.length === 0) spawnDrop();
      renderDropsText("");
    }}
  }}

  function rainTick(ts) {{
    if (finished) return;
    const dt = Math.min(0.1, (ts - lastFrameTs) / 1000);
    lastFrameTs = ts;
    spawnTimer += dt;
    const spawnGap = CFG.sub === "fast" ? 1.85 : CFG.sub === "normal" ? 2.3 : 2.85;
    if (spawnTimer >= spawnGap && rainDrops.length < 5) {{
      spawnTimer = 0;
      spawnDrop();
    }}

    const maxY = 285;
    for (let i = rainDrops.length - 1; i >= 0; i--) {{
      const d = rainDrops[i];
      d.y += d.speed * dt;
      d.el.style.top = d.y + "px";
      if (d.y >= maxY) {{
        d.el.remove();
        rainDrops.splice(i, 1);
        rainHearts -= 1;
        combo = 0;
        sfxKeyErr();
        updateRainHearts();
        if (rainHearts <= 0) {{
          finishGame("💪 아쉽다! 산성비 도전 완료!", Math.max(5, Math.floor(rainCleared / 2) * 2));
          return;
        }}
      }}
    }}
    renderDropsText(document.getElementById("rainInput").value.trim().toLowerCase());
    rainLoopId = requestAnimationFrame(rainTick);
  }}

  // ══════════════════════════════════════════════════════════════════
  // MODE 3: 문장 스피드 레이싱 (5문장)
  // ══════════════════════════════════════════════════════════════════
  let raceSentences = [];
  let raceIdx = 0;
  let botProgress = 0;
  let raceBotTimer = null;

  function initRaceMode() {{
    document.getElementById("modeRace").style.display = "block";
    const copy = [...RACE_SENTENCES];
    for (let i = copy.length - 1; i > 0; i--) {{
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }}
    raceSentences = copy.slice(0, 5);
    raceIdx = 0;
    botProgress = 0;
    renderRaceSentence("");

    const inp = document.getElementById("raceInput");
    inp.value = "";
    setTimeout(() => inp.focus(), 100);

    let prevLen = 0;
    inp.addEventListener("input", () => {{
      if (/[ㄱ-ㅎㅏ-ㅣ가-힣]/.test(inp.value)) {{
        showImeWarn();
        inp.value = inp.value.replace(/[ㄱ-ㅎㅏ-ㅣ가-힣]/g, "");
      }}
      if (!startTime && inp.value.length > 0) {{
        startTime = Date.now();
        raceBotTimer = setInterval(() => {{
          if (finished) return;
          botProgress = Math.min(92, botProgress + 0.65);
          document.getElementById("botCar").style.left = (2 + botProgress * 0.88) + "%";
        }}, 250);
      }}
      const target = raceSentences[raceIdx];
      const val = inp.value;
      if (val.length > prevLen) {{
        const addedIdx = val.length - 1;
        totalPresses += 1;
        if (addedIdx < target.length && val[addedIdx] === target[addedIdx]) {{
          correctChars += 1;
          combo += 1;
          if (combo > maxCombo) maxCombo = combo;
          sfxKeyOk();
          flashKey(val[addedIdx]);
        }} else {{
          combo = 0;
          sfxKeyErr();
        }}
      }}
      prevLen = val.length;

      if (val === target) {{
        sfxWordPop();
        raceIdx += 1;
        inp.value = "";
        prevLen = 0;
        const playerPct = Math.round((raceIdx / raceSentences.length) * 100);
        document.getElementById("playerCar").style.left = (2 + playerPct * 0.88) + "%";
        if (raceIdx >= raceSentences.length) {{
          const beatBot = botProgress < 92;
          finishGame(beatBot ? "🏆 토끼를 이기고 레이싱 우승!" : "🏁 문장 레이싱 완주 성공!", beatBot ? 30 : 20);
          return;
        }}
        renderRaceSentence("");
      }} else {{
        const partial = ((raceIdx + Math.min(1, val.length / target.length)) / raceSentences.length) * 100;
        document.getElementById("playerCar").style.left = (2 + partial * 0.88) + "%";
        renderRaceSentence(val);
      }}
    }});
  }}

  function renderRaceSentence(typed) {{
    const target = raceSentences[raceIdx];
    let html = "";
    for (let i = 0; i < target.length; i++) {{
      const ch = target[i] === " " ? "&nbsp;" : target[i];
      if (i < typed.length) {{
        if (typed[i] === target[i]) html += `<span class="ch-done">${{ch}}</span>`;
        else html += `<span class="ch-wrong">${{ch}}</span>`;
      }} else if (i === typed.length) {{
        html += `<span class="ch-cur">${{ch}}</span>`;
      }} else {{
        html += ch;
      }}
    }}
    document.getElementById("sentenceDisplay").innerHTML = html;
    const nextCh = typed.length < target.length ? target[typed.length] : "";
    highlightTargetKey(nextCh);
    updateHud(`🏎️ ${{raceIdx + 1}} / ${{raceSentences.length}} 문장`);
  }}

  // ══════════════════════════════════════════════════════════════════
  // MODE 4: 낱말 연습 (차분한 영어 단어 따라 치기 · 20단어)
  // ══════════════════════════════════════════════════════════════════
  let wordList = [];
  let wordIdx = 0;

  function initWordsMode() {{
    document.getElementById("modeWords").style.display = "block";
    let pool = [];
    if (CFG.sub === "vocabank" && Array.isArray(CFG.custom_words) && CFG.custom_words.length > 0) {{
      pool = [...CFG.custom_words];
    }} else {{
      pool = [...(WORD_PRACTICE_SETS[CFG.sub] || WORD_PRACTICE_SETS.basic)];
    }}
    for (let i = pool.length - 1; i > 0; i--) {{
      const j = Math.floor(Math.random() * (i + 1));
      [pool[i], pool[j]] = [pool[j], pool[i]];
    }}
    wordList = pool.slice(0, Math.min(20, pool.length));
    wordIdx = 0;
    renderWordPractice("");

    const inp = document.getElementById("wordInput");
    inp.value = "";
    setTimeout(() => inp.focus(), 100);

    document.getElementById("wordTtsBtn").addEventListener("click", () => {{
      if (wordList[wordIdx]) speakEnglish(wordList[wordIdx].w);
    }});

    let prevLen = 0;
    inp.addEventListener("input", () => {{
      if (/[ㄱ-ㅎㅏ-ㅣ가-힣]/.test(inp.value)) {{
        showImeWarn();
        inp.value = inp.value.replace(/[ㄱ-ㅎㅏ-ㅣ가-힣]/g, "");
      }}
      if (!startTime && inp.value.length > 0) startTime = Date.now();
      const target = wordList[wordIdx].w;
      const val = inp.value;
      if (val.length > prevLen) {{
        const addedIdx = val.length - 1;
        totalPresses += 1;
        if (addedIdx < target.length && val[addedIdx].toLowerCase() === target[addedIdx].toLowerCase()) {{
          correctChars += 1;
          combo += 1;
          if (combo > maxCombo) maxCombo = combo;
          sfxKeyOk();
          flashKey(val[addedIdx]);
        }} else {{
          combo = 0;
          sfxKeyErr();
        }}
      }}
      prevLen = val.length;

      if (val.trim().toLowerCase() === target.toLowerCase()) {{
        sfxWordPop();
        speakEnglish(target);
        wordIdx += 1;
        inp.value = "";
        prevLen = 0;
        if (wordIdx >= wordList.length) {{
          finishGame("📝 영어 낱말 연습 완료!", 20);
          return;
        }}
        renderWordPractice("");
      }} else {{
        renderWordPractice(val);
      }}
    }});
  }}

  function renderWordPractice(typed) {{
    const item = wordList[wordIdx];
    const target = item.w;
    let html = "";
    for (let i = 0; i < target.length; i++) {{
      const ch = target[i] === " " ? "&nbsp;" : target[i];
      if (i < typed.length) {{
        if (typed[i].toLowerCase() === target[i].toLowerCase()) html += `<span class="ch-done">${{ch}}</span>`;
        else html += `<span class="ch-wrong">${{ch}}</span>`;
      }} else if (i === typed.length) {{
        html += `<span class="ch-cur">${{ch}}</span>`;
      }} else {{
        html += ch;
      }}
    }}
    document.getElementById("wordDisplay").innerHTML = html;
    document.getElementById("wordMeaningSub").textContent = item.ko ? `뜻: ${{item.ko}}` : "";
    const nextCh = typed.length < target.length ? target[typed.length] : "";
    highlightTargetKey(nextCh);
    const fInfo = FINGER_MAP[nextCh.toLowerCase()] || ["", "손가락"];
    document.getElementById("wordFingerGuide").textContent = nextCh
      ? `👆 ${{fInfo[1]}}으로 [ ${{nextCh === " " ? "SPACE" : nextCh.toUpperCase()}} ] 키!`
      : "✨ 완성!";

    const qEl = document.getElementById("wordNextQueue");
    qEl.innerHTML = "";
    for (let i = wordIdx + 1; i < Math.min(wordList.length, wordIdx + 6); i++) {{
      const sp = document.createElement("span");
      sp.className = "pill";
      sp.style.fontSize = "0.82rem";
      sp.textContent = wordList[i].w;
      qEl.appendChild(sp);
    }}
    updateHud(`📝 ${{wordIdx + 1}} / ${{wordList.length}} 단어`);
  }}

  // ══════════════════════════════════════════════════════════════════
  // MODE 5: 짧은 문장 연습 (차분한 영어 문장 따라 치기 · 10문장)
  // ══════════════════════════════════════════════════════════════════
  let sentList = [];
  let sentIdx = 0;

  function initSentencesMode() {{
    document.getElementById("modeSentences").style.display = "block";
    const pool = [...(SENT_PRACTICE_SETS[CFG.sub] || SENT_PRACTICE_SETS.easy)];
    for (let i = pool.length - 1; i > 0; i--) {{
      const j = Math.floor(Math.random() * (i + 1));
      [pool[i], pool[j]] = [pool[j], pool[i]];
    }}
    sentList = pool.slice(0, Math.min(10, pool.length));
    sentIdx = 0;
    renderSentPractice("");

    const inp = document.getElementById("sentPracticeInput");
    inp.value = "";
    setTimeout(() => inp.focus(), 100);

    document.getElementById("sentTtsBtn").addEventListener("click", () => {{
      if (sentList[sentIdx]) speakEnglish(sentList[sentIdx].en);
    }});

    let prevLen = 0;
    inp.addEventListener("input", () => {{
      if (/[ㄱ-ㅎㅏ-ㅣ가-힣]/.test(inp.value)) {{
        showImeWarn();
        inp.value = inp.value.replace(/[ㄱ-ㅎㅏ-ㅣ가-힣]/g, "");
      }}
      if (!startTime && inp.value.length > 0) startTime = Date.now();
      const target = sentList[sentIdx].en;
      const val = inp.value;
      if (val.length > prevLen) {{
        const addedIdx = val.length - 1;
        totalPresses += 1;
        if (addedIdx < target.length && val[addedIdx] === target[addedIdx]) {{
          correctChars += 1;
          combo += 1;
          if (combo > maxCombo) maxCombo = combo;
          sfxKeyOk();
          flashKey(val[addedIdx]);
        }} else {{
          combo = 0;
          sfxKeyErr();
        }}
      }}
      prevLen = val.length;

      if (val === target) {{
        sfxWordPop();
        sentIdx += 1;
        inp.value = "";
        prevLen = 0;
        if (sentIdx >= sentList.length) {{
          finishGame("📖 짧은 영어 문장 연습 완료!", 25);
          return;
        }}
        renderSentPractice("");
      }} else {{
        renderSentPractice(val);
      }}
    }});
  }}

  function renderSentPractice(typed) {{
    const item = sentList[sentIdx];
    const target = item.en;
    let html = "";
    for (let i = 0; i < target.length; i++) {{
      const ch = target[i] === " " ? "&nbsp;" : target[i];
      if (i < typed.length) {{
        if (typed[i] === target[i]) html += `<span class="ch-done">${{ch}}</span>`;
        else html += `<span class="ch-wrong">${{ch}}</span>`;
      }} else if (i === typed.length) {{
        html += `<span class="ch-cur">${{ch}}</span>`;
      }} else {{
        html += ch;
      }}
    }}
    document.getElementById("sentPracticeDisplay").innerHTML = html;
    document.getElementById("sentPracticeKo").textContent = "💬 " + item.ko;
    const pct = Math.round(((sentIdx + (typed.length / Math.max(1, target.length))) / sentList.length) * 100);
    document.getElementById("sentProgressBar").style.width = pct + "%";

    const nextCh = typed.length < target.length ? target[typed.length] : "";
    highlightTargetKey(nextCh);
    const fInfo = FINGER_MAP[nextCh.toLowerCase()] || ["", "손가락"];
    const needShift = nextCh && /[A-Z]/.test(nextCh) ? " (Shift + 함께!)" : "";
    document.getElementById("sentFingerGuide").textContent = nextCh
      ? `👆 ${{fInfo[1]}}으로 [ ${{nextCh === " " ? "SPACE" : nextCh}} ]${{needShift}}`
      : "✨ 문장 완성!";
    updateHud(`📖 ${{sentIdx + 1}} / ${{sentList.length}} 문장`);
  }}

  // 글로벌 키 리스너 (자리 연습용 + 한/영 감지)
  document.addEventListener("keydown", (e) => {{
    if (finished) return;
    if (e.key === "Process" || /[ㄱ-ㅎㅏ-ㅣ가-힣]/.test(e.key)) {{
      showImeWarn();
      return;
    }}
    if (CFG.mode === "keys") {{
      if (e.key.length === 1 && /[a-zA-Z;,.]/.test(e.key)) {{
        e.preventDefault();
        handleKeyModeChar(e.key);
      }}
    }}
  }});

  document.getElementById("sfxBtn").addEventListener("click", () => {{
    soundOn = !soundOn;
    document.getElementById("sfxBtn").textContent = soundOn ? "🔊 효과음 ON" : "🔇 효과음 OFF";
  }});

  document.getElementById("restartBtn").addEventListener("click", () => {{
    location.reload();
  }});

  // 시작!
  buildKeyboard();
  if (CFG.mode === "keys") initKeyMode();
  else if (CFG.mode === "words") initWordsMode();
  else if (CFG.mode === "sentences") initSentencesMode();
  else if (CFG.mode === "rain") initRainMode();
  else initRaceMode();
}})();
</script>
</body>
</html>"""


def render_typing_game_page():
    """⌨️ 신나는 초등 영타 연습 게임 (자리 · 낱말 · 짧은 문장 · 산성비 · 레이싱)."""
    st.markdown(
        """
        <style>
        div[data-testid="stTextInput"]:has(input[aria-label="TYPING_GAME_RESULT_RECEIVER"]) {
            position: absolute !important;
            opacity: 0 !important;
            width: 1px !important;
            height: 1px !important;
            overflow: hidden !important;
            left: -9999px !important;
            margin: 0 !important;
            padding: 0 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("⌨️ 신나는 키즈 영타 연습 게임")
    st.caption("자리 연습 → 낱말 연습 → 짧은 문장 연습 → 산성비·레이싱 게임까지 단계별로 영어 타자 실력을 키워요!")

    # ── 결과 수신 브릿지 ──
    bridge_raw = st.text_input(
        "TYPING_GAME_RESULT_RECEIVER",
        value="",
        key="typing_game_result_bridge",
        label_visibility="collapsed",
    )
    if bridge_raw and bridge_raw.startswith("{"):
        try:
            obj = json.loads(bridge_raw)
            uid = obj.get("uid", "")
            if uid and uid != st.session_state.get("typing_last_saved_uid"):
                st.session_state.typing_last_saved_uid = uid
                coins = int(obj.get("coins", 15))
                mode_label_map = {
                    "keys": "자리 연습",
                    "words": "낱말 연습",
                    "sentences": "짧은 문장 연습",
                    "rain": "영어 산성비",
                    "race": "문장 레이싱",
                }
                m_lbl = mode_label_map.get(obj.get("mode", ""), "영타 연습")
                if coins > 0:
                    db.manual_add_coins(coins, f"⌨️ 영타 연습 ({m_lbl} · {obj.get('cpm', 0)}타/분)")
                rec = {
                    "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "mode": m_lbl,
                    "sub": obj.get("sub", ""),
                    "cpm": int(obj.get("cpm", 0)),
                    "accuracy": int(obj.get("accuracy", 100)),
                    "max_combo": int(obj.get("max_combo", 0)),
                    "coins": coins,
                }
                _save_typing_record(rec)
                st.session_state.typing_last_summary = rec
                st.session_state.typing_active = False
                st.rerun()
        except Exception:
            pass

    # ── 상단 최고 기록 요약 ──
    records = _load_typing_records()
    best_cpm = max((r.get("cpm", 0) for r in records), default=0)
    best_acc = max((r.get("accuracy", 0) for r in records), default=0)
    k1, k2, k3 = st.columns(3)
    with k1:
        st.metric("🏆 내 최고 타수", f"{best_cpm} 타/분")
    with k2:
        st.metric("🎯 최고 정확도", f"{best_acc}%" if records else "-")
    with k3:
        st.metric("🎮 누적 연습 횟수", f"{len(records)}회")

    last_sum = st.session_state.get("typing_last_summary")
    if last_sum and not st.session_state.get("typing_active", False):
        st.balloons()
        st.success(
            f"🎉 **{last_sum['mode']} 완료!** 평균 **{last_sum['cpm']} 타/분** · 정확도 **{last_sum['accuracy']}%** · "
            f"최대 **{last_sum['max_combo']} 콤보** → **🪙 +{last_sum['coins']} 코인** 지급 완료!"
        )
        st.session_state.typing_last_summary = None

    st.markdown("---")

    # ── 5단계 모드 & 세부 옵션 선택 바 ──
    mode_map = {
        "🖐️ 1단계 · 자리 연습 (손가락 위치)": "keys",
        "📝 2단계 · 낱말 연습 (영어 단어 따라 치기)": "words",
        "📖 3단계 · 짧은 문장 연습 (문장 따라 치기)": "sentences",
        "🌧️ 4단계 · 영어 산성비 (단어 방어 게임)": "rain",
        "🏎️ 5단계 · 문장 스피드 레이싱": "race",
    }
    col_m, col_sub, col_go = st.columns([2.2, 1.8, 1.0])
    with col_m:
        picked_mode_lbl = st.selectbox("🎮 연습 모드 선택", list(mode_map.keys()), key="typing_mode_sel")
        mode_id = mode_map[picked_mode_lbl]

    with col_sub:
        if mode_id == "keys":
            sub_map = {
                "🏠 기본 자리 (ASDF · GHJKL)": "home",
                "⬆️ 윗줄 자리 (QWERTY · UIOP)": "top",
                "⬇️ 아랫줄 자리 (ZXCVBNM)": "bottom",
                "🌈 전체 알파벳 (A~Z)": "all",
            }
            sub_val = sub_map[st.selectbox("연습 구간", list(sub_map.keys()), key="typing_keys_sub")]
        elif mode_id == "words":
            sub_map = {
                "🌱 기초 낱말 (3~4글자 · 20단어)": "basic",
                "🌿 초등 필수 낱말 (5~6글자 · 20단어)": "elem",
                "🌳 긴 낱말 챌린지 (7글자+ · 20단어)": "long",
                "📘 내 PANGO 단어장 낱말": "vocabank",
            }
            sub_val = sub_map[st.selectbox("낱말 단계", list(sub_map.keys()), key="typing_words_sub")]
        elif mode_id == "sentences":
            sub_map = {
                "🌱 쉬운 문장 (짧은 5~7단어 · 10문장)": "easy",
                "🌿 보통 문장 (초등 독해 · 10문장)": "normal",
                "🌳 긴 문장 (대문자·쉼표·마침표 · 10문장)": "long",
            }
            sub_val = sub_map[st.selectbox("문장 단계", list(sub_map.keys()), key="typing_sents_sub")]
        elif mode_id == "rain":
            sub_map = {
                "🌱 쉬움 (3~4글자 · 천천히)": "easy",
                "🌿 보통 (4~6글자 · 표준 속도)": "normal",
                "🔥 빠름 (긴 단어 · 스피드)": "fast",
            }
            sub_val = sub_map[st.selectbox("난이도", list(sub_map.keys()), key="typing_rain_sub")]
        else:
            st.selectbox("코스", ["🏁 초등 영어 문장 5줄 레이스"], key="typing_race_sub")
            sub_val = "standard"

    with col_go:
        st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
        if st.button("🚀 시작하기!", type="primary", use_container_width=True, key="typing_start_btn"):
            st.session_state.typing_active = True
            st.session_state.typing_run_mode = mode_id
            st.session_state.typing_run_sub = sub_val
            st.session_state.typing_run_uid = hashlib.md5(f"{mode_id}_{sub_val}_{datetime.now().timestamp()}".encode()).hexdigest()[:10]
            st.rerun()

    # ── 게임 아레나 렌더링 ──
    if st.session_state.get("typing_active", False):
        r_mode = st.session_state.get("typing_run_mode", mode_id)
        r_sub = st.session_state.get("typing_run_sub", sub_val)
        r_uid = st.session_state.get("typing_run_uid", "t1")
        custom_w = _collect_vocabank_typing_words() if (r_mode == "words" and r_sub == "vocabank") else None
        st.caption("💡 시작 전 **한/영 키**를 영어(ABC) 상태로 두고, 입력창을 한 번 클릭한 뒤 타이핑해 보세요!")
        html_code = _build_typing_game_html(r_mode, r_sub, r_uid, custom_words=custom_w)
        arena_h = 740 if r_mode == "rain" else 650
        components.html(html_code, height=arena_h, scrolling=True)
    else:
        st.info("👆 위에서 연습할 단계(자리 · 낱말 · 짧은 문장 · 산성비 · 레이싱)를 고르고 **🚀 시작하기!** 버튼을 눌러보세요!")

    if records:
        with st.expander(f"📈 최근 영타 연습 기록 ({len(records)}건)"):
            for r in records[:10]:
                st.markdown(
                    f"- `{r.get('date', '')}` · **{r.get('mode', '')}** · "
                    f"⚡ **{r.get('cpm', 0)} 타/분** · 🎯 정확도 **{r.get('accuracy', 0)}%** · "
                    f"🔥 최대 {r.get('max_combo', 0)}콤보 (+{r.get('coins', 0)}🪙)"
                )


# ══════════════════════════════════════════════════════════════════════
# ⌨️ 영어 단어 타자 입력 시험 모드 ('시험 보기' 연동용)
# ══════════════════════════════════════════════════════════════════════

def _build_typing_exam_html(questions, selected_date, exam_uid, hint_style):
    """VocaBank 시험 단어를 키보드로 직접 타이핑해 푸는 무지연 HTML5 시험 화면."""
    payload_json = json.dumps(
        {
            "questions": questions,
            "date": selected_date,
            "uid": exam_uid,
            "hint_style": hint_style,
        },
        ensure_ascii=False,
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 0;
    font-family: 'Pretendard', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif;
    background: #f8fafc;
    color: #0f172a;
  }}
  .exam-wrap {{
    max-width: 820px;
    margin: 0 auto;
    padding: 10px 12px;
  }}
  .top-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    background: #ffffff;
    border: 2px solid #e2e8f0;
    border-radius: 16px;
    padding: 10px 16px;
    margin-bottom: 12px;
  }}
  .stat-pill {{
    background: #eff6ff;
    color: #1d4ed8;
    border: 1px solid #bfdbfe;
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 0.88rem;
    font-weight: 800;
  }}
  .prog-track {{
    background: #e2e8f0;
    border-radius: 999px;
    height: 10px;
    overflow: hidden;
    margin-bottom: 14px;
  }}
  .prog-fill {{
    height: 100%;
    width: 0%;
    background: linear-gradient(90deg, #2563eb, #10b981);
    transition: width 0.25s;
  }}
  .ime-warn {{
    display: none;
    background: #dc2626;
    color: #fff;
    border-radius: 12px;
    padding: 8px 14px;
    font-weight: 800;
    text-align: center;
    margin-bottom: 10px;
  }}
  .q-card {{
    background: #ffffff;
    border: 2.5px solid #cbd5e1;
    border-radius: 22px;
    padding: 24px 24px 20px 24px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
  }}
  .q-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
  }}
  .q-num {{
    font-size: 0.92rem;
    font-weight: 900;
    color: #475569;
  }}
  .q-tools {{
    display: flex;
    gap: 8px;
  }}
  .tool-btn {{
    background: #f1f5f9;
    border: 1.5px solid #cbd5e1;
    color: #334155;
    border-radius: 999px;
    padding: 6px 13px;
    font-size: 0.85rem;
    font-weight: 800;
    cursor: pointer;
  }}
  .tool-btn:hover {{ background: #e2e8f0; }}
  .q-meaning {{
    text-align: center;
    font-size: 1.85rem;
    font-weight: 900;
    color: #0f172a;
    margin: 6px 0 10px 0;
  }}
  .q-example {{
    background: #f8fafc;
    border: 1.5px dashed #94a3b8;
    border-radius: 14px;
    padding: 14px 18px;
    font-size: 1.2rem;
    font-weight: 700;
    color: #1e293b;
    text-align: center;
    line-height: 1.55;
    margin-bottom: 14px;
  }}
  .hint-pill {{
    text-align: center;
    font-size: 1rem;
    font-weight: 800;
    color: #b45309;
    min-height: 24px;
    margin-bottom: 10px;
    letter-spacing: 2px;
  }}
  .input-row {{
    display: flex;
    gap: 10px;
  }}
  .ans-input {{
    flex: 1;
    font-size: 1.5rem;
    font-weight: 900;
    padding: 13px 18px;
    border-radius: 14px;
    border: 3px solid #3b82f6;
    outline: none;
    letter-spacing: 1px;
    text-align: center;
  }}
  .ans-input:focus {{
    border-color: #1d4ed8;
    box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.2);
  }}
  .submit-btn {{
    background: linear-gradient(135deg, #2563eb, #1d4ed8);
    color: #fff;
    border: none;
    border-radius: 14px;
    padding: 0 24px;
    font-size: 1.05rem;
    font-weight: 900;
    cursor: pointer;
    white-space: nowrap;
  }}
  .fb-box {{
    display: none;
    margin-top: 14px;
    border-radius: 14px;
    padding: 12px 16px;
    text-align: center;
    font-size: 1.05rem;
    font-weight: 800;
  }}
  .fb-box.ok {{
    display: block;
    background: #dcfce7;
    color: #166534;
    border: 1.5px solid #4ade80;
  }}
  .fb-box.err {{
    display: block;
    background: #fee2e2;
    color: #991b1b;
    border: 1.5px solid #f87171;
  }}
  .done-card {{
    display: none;
    text-align: center;
    background: #ffffff;
    border: 3px solid #2563eb;
    border-radius: 22px;
    padding: 28px 20px;
  }}
  .save-exam-btn {{
    background: linear-gradient(135deg, #2563eb, #16a34a);
    color: #fff;
    border: none;
    border-radius: 16px;
    padding: 14px 30px;
    font-size: 1.12rem;
    font-weight: 900;
    cursor: pointer;
    margin-top: 14px;
  }}
</style>
</head>
<body>
<div class="exam-wrap">
  <div class="top-bar">
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      <span class="stat-pill" id="exProg">문제 1 / 10</span>
      <span class="stat-pill" id="exScore" style="background:#dcfce7;color:#15803d;border-color:#86efac;">✅ 정답 0</span>
    </div>
    <div style="display:flex;gap:8px;">
      <span class="stat-pill" id="exCpm">⚡ 0 타/분</span>
    </div>
  </div>
  <div class="prog-track"><div class="prog-fill" id="progFill"></div></div>
  <div class="ime-warn" id="imeWarn">🇰🇷 → 🇺🇸 한글 키보드가 켜져 있어요! [한/영] 키를 눌러 영어로 바꿔주세요!</div>

  <div class="q-card" id="qCard">
    <div class="q-header">
      <span class="q-num" id="qNum">Q1</span>
      <div class="q-tools">
        <button class="tool-btn" id="btnSpeak" type="button">🔊 발음 듣기</button>
        <button class="tool-btn" id="btnHint" type="button">💡 첫 글자 힌트</button>
        <button class="tool-btn" id="btnPass" type="button">⏭️ 모르겠어요</button>
      </div>
    </div>
    <div class="q-meaning" id="qMeaning">뜻</div>
    <div class="q-example" id="qExample"></div>
    <div class="hint-pill" id="hintPill"></div>
    <div class="input-row">
      <input class="ans-input" id="ansInput" type="text" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" placeholder="영어 단어를 입력하고 Enter!" />
      <button class="submit-btn" id="btnSubmit" type="button">제출 ↵</button>
    </div>
    <div class="fb-box" id="fbBox"></div>
  </div>

  <div class="done-card" id="doneCard">
    <div style="font-size:2rem;font-weight:900;color:#1e3a8a;">🏁 타자 단어 시험 완료!</div>
    <div style="font-size:1.5rem;font-weight:900;color:#15803d;margin:10px 0;" id="doneScore">0 / 0</div>
    <div style="color:#475569;font-weight:700;" id="doneMeta"></div>
    <button class="save-exam-btn" id="btnSaveExam" type="button">📥 채점 결과 저장 & 코인 받기!</button>
    <div id="syncExamMsg" style="margin-top:10px;font-size:0.9rem;color:#64748b;"></div>
  </div>
</div>

<script>
(function() {{
  const DATA = {payload_json};
  const QS = DATA.questions || [];
  let idx = 0;
  let score = 0;
  let locked = false;
  let startTs = null;
  let typedChars = 0;
  let hintLen = 0;
  let details = [];
  let synced = false;
  let audioCtx = null;

  function beep(freq, dur, type="triangle", vol=0.12, delay=0) {{
    try {{
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const o = audioCtx.createOscillator();
      const g = audioCtx.createGain();
      o.type = type;
      o.frequency.setValueAtTime(freq, audioCtx.currentTime + delay);
      g.gain.setValueAtTime(vol, audioCtx.currentTime + delay);
      g.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + delay + dur);
      o.connect(g); g.connect(audioCtx.destination);
      o.start(audioCtx.currentTime + delay);
      o.stop(audioCtx.currentTime + delay + dur);
    }} catch (e) {{}}
  }}

  function speak(txt) {{
    if (!txt) return;
    try {{
      const synth = (window.parent && window.parent.speechSynthesis) || window.speechSynthesis;
      if (!synth) return;
      synth.cancel();
      const u = new SpeechSynthesisUtterance(txt);
      u.lang = "en-US";
      u.rate = 0.85;
      synth.speak(u);
    }} catch (e) {{}}
  }}

  function getCpm() {{
    if (!startTs || typedChars === 0) return 0;
    const mins = Math.max(0.05, (Date.now() - startTs) / 60000);
    return Math.round(typedChars / mins);
  }}

  function renderQ() {{
    if (idx >= QS.length) {{
      finishExam();
      return;
    }}
    locked = false;
    hintLen = 0;
    const q = QS[idx];
    document.getElementById("exProg").textContent = `문제 ${{idx + 1}} / ${{QS.length}}`;
    document.getElementById("exScore").textContent = `✅ 정답 ${{score}}`;
    document.getElementById("exCpm").textContent = `⚡ ${{getCpm()}} 타/분`;
    document.getElementById("progFill").style.width = Math.round((idx / QS.length) * 100) + "%";
    document.getElementById("qNum").textContent = `Q${{idx + 1}} · ${{q.word.length}}글자`;
    document.getElementById("hintPill").textContent = "";

    const fb = document.getElementById("fbBox");
    fb.className = "fb-box";
    fb.textContent = "";

    const mEl = document.getElementById("qMeaning");
    const exEl = document.getElementById("qExample");
    if (DATA.hint_style === "dictation") {{
      mEl.textContent = "🔊 소리를 듣고 영어 단어를 받아쓰세요!";
      exEl.style.display = "none";
      speak(q.word);
    }} else if (DATA.hint_style === "meaning_only") {{
      mEl.textContent = q.meaning || "(뜻 없음)";
      exEl.style.display = "none";
    }} else {{
      mEl.textContent = q.meaning || "";
      if (q.blanked) {{
        exEl.style.display = "block";
        exEl.textContent = q.blanked;
      }} else {{
        exEl.style.display = "none";
      }}
    }}

    const inp = document.getElementById("ansInput");
    inp.value = "";
    inp.disabled = false;
    setTimeout(() => inp.focus(), 60);
  }}

  function submitAnswer(forcePass=false) {{
    if (locked || idx >= QS.length) return;
    const inp = document.getElementById("ansInput");
    const userVal = forcePass ? "(패스)" : inp.value.trim();
    if (!forcePass && !userVal) {{
      inp.focus();
      return;
    }}
    locked = true;
    inp.disabled = true;
    const q = QS[idx];
    const ok = (!forcePass && userVal.toLowerCase() === q.word.trim().toLowerCase());
    if (ok) {{
      score += 1;
      typedChars += q.word.length;
      beep(587, 0.08, "triangle", 0.13, 0);
      beep(880, 0.14, "triangle", 0.14, 0.07);
    }} else {{
      beep(200, 0.16, "sawtooth", 0.13, 0);
    }}
    speak(q.word);

    const fb = document.getElementById("fbBox");
    fb.className = "fb-box " + (ok ? "ok" : "err");
    fb.textContent = ok
      ? `✅ 정답! "${{q.word}}" (🪙 +10 코인)`
      : `❌ 오답! 정답은 "${{q.word}}" (${{q.meaning}}) 입니다.`;

    details.push({{
      word: q.word,
      example: q.example || "",
      user_input: userVal,
      is_correct: ok
    }});

    document.getElementById("exScore").textContent = `✅ 정답 ${{score}}`;
    document.getElementById("exCpm").textContent = `⚡ ${{getCpm()}} 타/분`;

    setTimeout(() => {{
      idx += 1;
      renderQ();
    }}, ok ? 850 : 1450);
  }}

  function sendExamResult() {{
    if (synced) return;
    const payload = JSON.stringify({{
      uid: DATA.uid,
      date: DATA.date,
      score: score,
      total: QS.length,
      cpm: getCpm(),
      details: details
    }});
    try {{
      const pw = window.parent;
      const pd = pw.document;
      let inp = pd.querySelector('input[aria-label="TYPING_EXAM_RESULT_RECEIVER"]');
      if (!inp) {{
        for (let el of pd.querySelectorAll('div[data-testid="stTextInput"] input')) {{
          if (el.getAttribute("aria-label") === "TYPING_EXAM_RESULT_RECEIVER") {{
            inp = el;
            break;
          }}
        }}
      }}
      if (inp) {{
        synced = true;
        inp.focus();
        if (inp._valueTracker) inp._valueTracker.setValue(payload + "_prev");
        const setter = Object.getOwnPropertyDescriptor(pw.HTMLInputElement.prototype, "value").set;
        setter.call(inp, payload);
        inp.dispatchEvent(new pw.Event("input", {{ bubbles: true, cancelable: true }}));
        inp.dispatchEvent(new pw.Event("change", {{ bubbles: true, cancelable: true }}));
        inp.dispatchEvent(new pw.KeyboardEvent("keydown", {{ key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }}));
        document.getElementById("syncExamMsg").textContent = "✅ 시험 결과와 코인 보상을 저장하는 중...";
      }}
    }} catch (e) {{}}
  }}

  function finishExam() {{
    document.getElementById("progFill").style.width = "100%";
    document.getElementById("qCard").style.display = "none";
    const doneEl = document.getElementById("doneCard");
    doneEl.style.display = "block";
    const pct = QS.length > 0 ? Math.round((score / QS.length) * 100) : 0;
    document.getElementById("doneScore").textContent = `${{score}} / ${{QS.length}} 정답 (${{pct}}%)`;
    document.getElementById("doneMeta").textContent = `평균 타수: ⚡ ${{getCpm()}} 타/분`;
    beep(523, 0.14, "triangle", 0.14, 0);
    beep(659, 0.14, "triangle", 0.14, 0.11);
    beep(784, 0.16, "triangle", 0.15, 0.22);
    document.getElementById("btnSaveExam").addEventListener("click", sendExamResult);
    // 자동 저장도 0.7초 뒤 시도
    setTimeout(sendExamResult, 700);
  }}

  const ansInput = document.getElementById("ansInput");
  ansInput.addEventListener("input", () => {{
    if (!startTs && ansInput.value.length > 0) startTs = Date.now();
    if (/[ㄱ-ㅎㅏ-ㅣ가-힣]/.test(ansInput.value)) {{
      const w = document.getElementById("imeWarn");
      w.style.display = "block";
      setTimeout(() => {{ w.style.display = "none"; }}, 2400);
      ansInput.value = ansInput.value.replace(/[ㄱ-ㅎㅏ-ㅣ가-힣]/g, "");
    }}
  }});
  ansInput.addEventListener("keydown", (e) => {{
    if (e.key === "Enter") {{
      e.preventDefault();
      submitAnswer(false);
    }}
  }});
  document.getElementById("btnSubmit").addEventListener("click", () => submitAnswer(false));
  document.getElementById("btnPass").addEventListener("click", () => submitAnswer(true));
  document.getElementById("btnSpeak").addEventListener("click", () => {{
    if (QS[idx]) speak(QS[idx].word);
    ansInput.focus();
  }});
  document.getElementById("btnHint").addEventListener("click", () => {{
    if (!QS[idx]) return;
    const w = QS[idx].word;
    hintLen = Math.min(Math.max(1, w.length - 1), hintLen + 1);
    const revealed = w.slice(0, hintLen) + " _".repeat(Math.max(0, w.length - hintLen));
    document.getElementById("hintPill").textContent = `💡 힌트: ${{revealed}}`;
    ansInput.focus();
  }});

  renderQ();
}})();
</script>
</body>
</html>"""


def render_typing_exam_mode(selected_date, test_data):
    """'시험 보기' 화면에서 키보드 타자로 직접 영어 단어를 쳐서 시험 보는 전용 모드."""
    import random
    import utils

    st.markdown(
        """
        <style>
        div[data-testid="stTextInput"]:has(input[aria-label="TYPING_EXAM_RESULT_RECEIVER"]) {
            position: absolute !important;
            opacity: 0 !important;
            width: 1px !important;
            height: 1px !important;
            overflow: hidden !important;
            left: -9999px !important;
            margin: 0 !important;
            padding: 0 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    bridge_raw = st.text_input(
        "TYPING_EXAM_RESULT_RECEIVER",
        value="",
        key="typing_exam_result_bridge",
        label_visibility="collapsed",
    )
    if bridge_raw and bridge_raw.startswith("{"):
        try:
            obj = json.loads(bridge_raw)
            uid = obj.get("uid", "")
            if uid and uid != st.session_state.get("typing_exam_last_saved_uid"):
                st.session_state.typing_exam_last_saved_uid = uid
                details = obj.get("details", []) or []
                score = int(obj.get("score", 0))
                total = int(obj.get("total", len(details)))
                earned = 0
                for d_item in details:
                    if d_item.get("is_correct") and d_item.get("word"):
                        awarded, _ = db.add_coins(10, selected_date, d_item["word"])
                        if awarded:
                            earned += 10
                db.save_test_result(selected_date, score, total, details)
                st.session_state.typing_exam_summary = {
                    "date": selected_date,
                    "score": score,
                    "total": total,
                    "cpm": int(obj.get("cpm", 0)),
                    "earned_coins": earned,
                    "details": details,
                    "wrong_items": [x for x in details if not x.get("is_correct")],
                }
                st.rerun()
        except Exception:
            pass

    summary = st.session_state.get("typing_exam_summary")
    if summary:
        pct = round((summary["score"] / max(1, summary["total"])) * 100)
        if pct == 100:
            st.balloons()
            st.success(f"🏆 **완벽한 100점!** {summary['score']} / {summary['total']} 정답 · ⚡ {summary['cpm']} 타/분 · 🪙 +{summary['earned_coins']} 코인")
        else:
            st.info(f"🏁 **타자 시험 완료!** {summary['score']} / {summary['total']} 정답 ({pct}%) · ⚡ {summary['cpm']} 타/분 · 🪙 +{summary['earned_coins']} 코인")

        st.markdown("#### 📋 채점 결과표")
        for i, r in enumerate(summary["details"], 1):
            if r.get("is_correct"):
                st.markdown(f"- {i}. ✅ **{r['word']}** (입력: `{r['user_input']}`)")
            else:
                st.markdown(f"- {i}. ❌ **{r['word']}** (내 입력: `{r['user_input']}`) — _{r.get('example', '')}_")

        c1, c2, c3 = st.columns(3)
        with c1:
            if summary["wrong_items"]:
                if st.button(f"🔥 틀린 {len(summary['wrong_items'])}문제만 다시 시험", type="primary", use_container_width=True, key="tx_retry_wrong"):
                    wrong_set = {w["word"].lower() for w in summary["wrong_items"]}
                    retry_list = [x for x in test_data if str(x.get("word", "")).strip().lower() in wrong_set]
                    if retry_list:
                        random.shuffle(retry_list)
                        st.session_state.test_data = retry_list
                        st.session_state.typing_exam_summary = None
                        st.session_state.typing_exam_uid = hashlib.md5(f"{selected_date}_{datetime.now().timestamp()}".encode()).hexdigest()[:10]
                        st.rerun()
        with c2:
            if st.button("🔄 전체 다시 시험보기", use_container_width=True, key="tx_retry_all"):
                full_d = db.load_test_data(selected_date)
                random.shuffle(full_d)
                st.session_state.test_data = full_d
                st.session_state.typing_exam_summary = None
                st.session_state.typing_exam_uid = hashlib.md5(f"{selected_date}_{datetime.now().timestamp()}".encode()).hexdigest()[:10]
                st.rerun()
        with c3:
            if st.button("🏠 시험 메뉴로", use_container_width=True, key="tx_back_main"):
                st.session_state.typing_exam_summary = None
                st.session_state.test_started = False
                st.session_state.test_data = []
                st.rerun()
        return

    # ── 시험 진행 화면 ──
    c_h1, c_h2, c_h3 = st.columns([2.2, 2.0, 1.0])
    with c_h1:
        st.subheader(f"⌨️ {selected_date} 타자 입력 단어 시험 ({len(test_data)}문제)")
    with c_h2:
        hint_map = {
            "📖 예문 빈칸 + 뜻 보기": "both",
            "🇰🇷 한국어 뜻만 보고 치기": "meaning_only",
            "🔊 발음만 듣고 받아쓰기": "dictation",
        }
        hint_lbl = st.selectbox("출제 방식", list(hint_map.keys()), label_visibility="collapsed", key="tx_hint_style")
        hint_style = hint_map[hint_lbl]
    with c_h3:
        if st.button("⬅️ 나가기", use_container_width=True, key="tx_exit_btn"):
            st.session_state.typing_exam_summary = None
            st.session_state.test_started = False
            st.rerun()

    if "typing_exam_uid" not in st.session_state:
        st.session_state.typing_exam_uid = hashlib.md5(f"{selected_date}_{datetime.now().timestamp()}".encode()).hexdigest()[:10]

    questions = []
    for item in test_data:
        w = str(item.get("word") or "").strip()
        ex = str(item.get("example") or "").strip()
        m = str(item.get("meaning") or "").strip()
        inf = item.get("inflected_form", None)
        blanked = utils.get_blanked_sentence(ex, w, inf) if ex else ""
        questions.append({"word": w, "meaning": m, "example": ex, "blanked": blanked})

    html_out = _build_typing_exam_html(questions, selected_date, st.session_state.typing_exam_uid, hint_style)
    components.html(html_out, height=560, scrolling=True)
