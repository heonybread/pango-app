import hashlib
import json
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components


TARGET_STARS = 10
QUICK_TARGET_STARS = 15
SINGLE_TARGET_STARS = 10


def _format_dans_label(dans):
    clean = sorted({int(d) for d in dans if 2 <= int(d) <= 19})
    if not clean:
        return "2~9단"
    if clean == list(range(2, 10)):
        return "쉬운 단 (2~9단)"
    if clean == list(range(10, 20)):
        return "도전 단 (10~19단)"
    if len(clean) == 1:
        return f"{clean[0]}단"
    if len(clean) >= 3 and clean == list(range(clean[0], clean[-1] + 1)):
        return f"{clean[0]}~{clean[-1]}단"
    return ", ".join(f"{d}단" for d in clean)


def _build_gugudan_html(selected_dans, game_uid, target_stars=TARGET_STARS):
    """60fps HTML5 캔버스 로켓 우주 발사 + 숫자 키패드(1~9 / 삭제·0·확인) 구구단 게임."""
    clean_dans = sorted({int(d) for d in selected_dans if 2 <= int(d) <= 19}) or list(range(2, 10))
    dans_label = _format_dans_label(clean_dans)
    cfg_json = json.dumps(
        {
            "dans": clean_dans,
            "uid": game_uid,
            "target_stars": int(target_stars),
            "dans_label": dans_label,
        },
        ensure_ascii=False,
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<style>
  * {{
    box-sizing: border-box;
    -webkit-tap-highlight-color: transparent;
    user-select: none;
  }}
  html, body {{
    margin: 0;
    padding: 0;
    font-family: 'Pretendard', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif;
    background: transparent;
    color: #0F2937;
    overflow: hidden;
  }}
  .gugu-shell {{
    max-width: 900px;
    margin: 0 auto;
    padding: 0 4px 6px 4px;
  }}

  /* ── 상단 HUD 바 ── */
  .hud-bar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    background: linear-gradient(135deg, #0F2937 0%, #15384B 60%, #242159 100%);
    border: 2px solid #0EA5B7;
    border-radius: 18px;
    padding: 10px 15px;
    margin-bottom: 12px;
    color: #F8FAFC;
    box-shadow: 0 8px 22px rgba(15, 41, 55, 0.16);
  }}
  .hud-group {{
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }}
  .hud-pill {{
    background: rgba(255, 255, 255, 0.10);
    border: 1px solid rgba(180, 236, 242, 0.35);
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 0.88rem;
    font-weight: 800;
    color: #E6F9FB;
  }}
  .hud-pill.star {{
    background: linear-gradient(135deg, rgba(255,159,46,0.28), rgba(250,204,21,0.28));
    border-color: #FACC15;
    color: #FEF08A;
  }}
  .hud-pill.combo {{
    background: rgba(124, 107, 240, 0.28);
    border-color: #C4B5FD;
    color: #EDE9FE;
  }}
  .hud-pill.life {{
    background: rgba(46, 196, 134, 0.22);
    border-color: #6EE7B7;
    color: #D1FAE5;
  }}
  .hud-pill.life.warn {{
    background: rgba(239, 68, 68, 0.30);
    border-color: #FCA5A5;
    color: #FEE2E2;
  }}
  .sfx-btn {{
    background: rgba(255, 255, 255, 0.12);
    border: 1px solid rgba(255, 255, 255, 0.3);
    color: #FFF;
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 0.84rem;
    font-weight: 800;
    cursor: pointer;
    touch-action: manipulation;
  }}
  .back-btn {{
    background: linear-gradient(135deg, #7C6BF0 0%, #9F67FF 100%);
    border: 1px solid rgba(217, 210, 255, 0.65);
    color: #FFFFFF;
    border-radius: 999px;
    padding: 5px 13px;
    font-size: 0.84rem;
    font-weight: 800;
    cursor: pointer;
    touch-action: manipulation;
    box-shadow: 0 3px 10px rgba(124, 107, 240, 0.32);
    transition: transform 0.12s ease, filter 0.12s ease;
  }}
  .back-btn:hover {{
    filter: brightness(1.08);
    color: #FFFFFF;
  }}
  .back-btn:active {{
    transform: translateY(1px);
  }}

  /* ── 메인 2열 레이아웃 (좌: 우주 로켓 캔버스 / 우: 문제 + 키패드) ── */
  .play-grid {{
    display: grid;
    grid-template-columns: 310px 1fr;
    gap: 14px;
    align-items: stretch;
  }}
  @media (max-width: 740px) {{
    .play-grid {{
      grid-template-columns: 1fr;
    }}
  }}

  /* 좌측 로켓 캔버스 카드 */
  .rocket-panel {{
    position: relative;
    background: #081526;
    border: 2.5px solid #0EA5B7;
    border-radius: 22px;
    overflow: hidden;
    box-shadow: 0 12px 28px rgba(14, 165, 183, 0.18);
    display: flex;
    flex-direction: column;
  }}
  #rocketCanvas {{
    width: 100%;
    height: 550px;
    display: block;
    touch-action: none;
  }}
  @media (max-width: 740px) {{
    #rocketCanvas {{
      height: 300px;
    }}
  }}
  .rocket-status-badge {{
    position: absolute;
    top: 12px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(15, 41, 55, 0.78);
    backdrop-filter: blur(6px);
    border: 1.5px solid rgba(180, 236, 242, 0.55);
    color: #FEF08A;
    font-weight: 900;
    font-size: 0.9rem;
    padding: 6px 14px;
    border-radius: 999px;
    white-space: nowrap;
    box-shadow: 0 4px 12px rgba(0,0,0,0.28);
    z-index: 3;
  }}

  /* 우측 문제 & 키패드 카드 */
  .control-panel {{
    background: linear-gradient(180deg, #FFFFFF 0%, #F5FCFD 100%);
    border: 2px solid #B4ECF2;
    border-radius: 22px;
    padding: 16px 18px 18px 18px;
    box-shadow: 0 10px 26px rgba(15, 41, 55, 0.08);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}

  /* 별 15개 진행 바 */
  .star-rack-wrap {{
    background: #0F2937;
    border-radius: 16px;
    padding: 10px 12px;
    margin-bottom: 12px;
    border: 1.5px solid #1E4E63;
  }}
  .star-rack-hdr {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.82rem;
    font-weight: 800;
    color: #B4ECF2;
    margin-bottom: 6px;
  }}
  .star-rack {{
    display: grid;
    grid-template-columns: repeat({int(target_stars)}, 1fr);
    gap: 4px;
    align-items: center;
    text-align: center;
  }}
  .star-slot {{
    font-size: {'1.12rem' if int(target_stars) >= 15 else '1.32rem'};
    line-height: 1;
    filter: grayscale(1) opacity(0.32);
    transform: scale(0.85);
    transition: all 0.28s cubic-bezier(0.34, 1.56, 0.64, 1);
  }}
  .star-slot.lit {{
    filter: none;
    transform: scale(1.16);
    text-shadow: 0 0 10px rgba(250, 204, 21, 0.85);
  }}

  /* 문제 표시 영역: 6 X 5 = ? */
  .problem-card {{
    background: linear-gradient(135deg, #E6F9FB 0%, #F3F0FF 100%);
    border: 2.5px solid #B4ECF2;
    border-radius: 20px;
    padding: 18px 14px 14px 14px;
    text-align: center;
    margin-bottom: 12px;
    position: relative;
  }}
  .problem-card.shake {{
    animation: cardShake 0.36s ease;
    border-color: #F87171;
    background: linear-gradient(135deg, #FEF2F2 0%, #FFF7ED 100%);
  }}
  .problem-card.pop {{
    animation: cardPop 0.32s ease;
    border-color: #2EC486;
    background: linear-gradient(135deg, #ECFDF5 0%, #E6F9FB 100%);
  }}
  @keyframes cardShake {{
    0%, 100% {{ transform: translateX(0); }}
    20% {{ transform: translateX(-8px); }}
    40% {{ transform: translateX(8px); }}
    60% {{ transform: translateX(-6px); }}
    80% {{ transform: translateX(6px); }}
  }}
  @keyframes cardPop {{
    0% {{ transform: scale(1); }}
    45% {{ transform: scale(1.03); }}
    100% {{ transform: scale(1); }}
  }}

  .equation-row {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 12px;
    font-size: 3.05rem;
    font-weight: 900;
    color: #0F2937;
    letter-spacing: -0.5px;
    line-height: 1.15;
    flex-wrap: wrap;
  }}
  @media (max-width: 480px) {{
    .equation-row {{
      font-size: 2.3rem;
      gap: 8px;
    }}
  }}
  .eq-op {{
    color: #7C6BF0;
    font-weight: 900;
  }}
  .eq-eq {{
    color: #0EA5B7;
  }}
  .ans-box {{
    min-width: 118px;
    height: 70px;
    padding: 0 16px;
    border-radius: 16px;
    background: #FFFFFF;
    border: 3px solid #0EA5B7;
    box-shadow: inset 0 3px 8px rgba(14, 165, 183, 0.12), 0 4px 12px rgba(14, 165, 183, 0.14);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: #0B8496;
    font-size: 2.8rem;
    font-weight: 900;
    transition: all 0.15s ease;
  }}
  .ans-box.placeholder {{
    color: #94A3B8;
    animation: qPulse 1.3s ease-in-out infinite;
  }}
  @keyframes qPulse {{
    0%, 100% {{ border-color: #0EA5B7; }}
    50% {{ border-color: #7C6BF0; }}
  }}
  .fb-msg {{
    min-height: 26px;
    margin-top: 10px;
    font-size: 0.98rem;
    font-weight: 800;
    color: #516B7A;
  }}
  .fb-msg.ok {{ color: #16A34A; }}
  .fb-msg.err {{ color: #DC2626; }}

  /* ── 숫자 키패드 (1/2/3, 4/5/6, 7/8/9, 삭제/0/확인) ── */
  .keypad {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
  }}
  .key-btn {{
    height: 66px;
    border-radius: 16px;
    border: 2px solid #CBE8ED;
    background: linear-gradient(180deg, #FFFFFF 0%, #F0FAFC 100%);
    color: #0F2937;
    font-size: 1.85rem;
    font-weight: 900;
    cursor: pointer;
    box-shadow: 0 5px 0 #B4DCE3, 0 6px 12px rgba(15, 41, 55, 0.08);
    transition: transform 0.08s ease, box-shadow 0.08s ease, background 0.12s ease;
    touch-action: manipulation;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: inherit;
  }}
  .key-btn:active, .key-btn.pressed {{
    transform: translateY(4px);
    box-shadow: 0 1px 0 #B4DCE3, 0 2px 4px rgba(15, 41, 55, 0.08);
    background: #E6F9FB;
  }}
  .key-btn.del {{
    background: linear-gradient(180deg, #FFF5F5 0%, #FEE2E2 100%);
    border-color: #FCA5A5;
    color: #DC2626;
    font-size: 1.25rem;
    box-shadow: 0 5px 0 #F87171, 0 6px 12px rgba(220, 38, 38, 0.12);
  }}
  .key-btn.del:active, .key-btn.del.pressed {{
    transform: translateY(4px);
    box-shadow: 0 1px 0 #F87171;
  }}
  .key-btn.ok {{
    background: linear-gradient(135deg, #0EA5B7 0%, #2EC486 100%);
    border-color: #0B8496;
    color: #FFFFFF;
    font-size: 1.32rem;
    box-shadow: 0 5px 0 #0B7A8B, 0 6px 14px rgba(14, 165, 183, 0.28);
  }}
  .key-btn.ok:active, .key-btn.ok.pressed {{
    transform: translateY(4px);
    box-shadow: 0 1px 0 #0B7A8B;
  }}

  /* ── 게임 종료 화면 (우주 도착 + 다시 외워 봐요 + 버튼 2개) ── */
  .launch-win-panel {{
    display: none;
    background: linear-gradient(135deg, #0F2937 0%, #163B54 55%, #342370 100%);
    border: 2.5px solid #FACC15;
    border-radius: 22px;
    padding: 22px 20px;
    color: #FFFFFF;
    text-align: center;
    box-shadow: 0 14px 34px rgba(124, 107, 240, 0.28);
    flex-direction: column;
    justify-content: space-between;
    gap: 14px;
  }}
  .launch-win-panel.show {{
    display: flex;
  }}
  .launch-win-panel.fail {{
    background: linear-gradient(135deg, #1E293B 0%, #3B2236 55%, #4A251B 100%);
    border-color: #FB923C;
  }}
  .win-top {{
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    width: 100%;
  }}
  .win-cinema-wrap {{
    position: relative;
    width: 100%;
    height: 162px;
    border-radius: 18px;
    overflow: hidden;
    border: 2px solid rgba(96, 219, 242, 0.55);
    background: #060b1f;
    box-shadow: inset 0 0 24px rgba(14, 165, 183, 0.28), 0 8px 22px rgba(0, 0, 0, 0.35);
  }}
  #winSpaceCanvas {{
    width: 100%;
    height: 100%;
    display: block;
  }}
  .win-stage-pill {{
    position: absolute;
    top: 8px;
    left: 10px;
    background: rgba(15, 41, 55, 0.78);
    backdrop-filter: blur(4px);
    border: 1px solid rgba(180, 236, 242, 0.5);
    color: #FEF08A;
    font-size: 0.76rem;
    font-weight: 900;
    padding: 4px 10px;
    border-radius: 999px;
    letter-spacing: -0.2px;
  }}
  .win-title {{
    font-size: 1.55rem;
    font-weight: 900;
    color: #FEF08A;
    line-height: 1.15;
  }}
  .win-stats {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    width: 100%;
    margin-top: 4px;
  }}
  .win-stat-box {{
    background: rgba(255, 255, 255, 0.11);
    border: 1px solid rgba(180, 236, 242, 0.3);
    border-radius: 13px;
    padding: 9px 6px;
  }}
  .win-stat-lbl {{
    font-size: 0.76rem;
    color: #B4ECF2;
    font-weight: 700;
  }}
  .win-stat-val {{
    font-size: 1.24rem;
    font-weight: 900;
    color: #FFFFFF;
    margin-top: 2px;
  }}

  /* 다시 외워 봐요 영역 */
  .review-box {{
    background: rgba(255, 255, 255, 0.10);
    border: 1.5px solid rgba(254, 215, 170, 0.55);
    border-radius: 16px;
    padding: 13px 14px;
    text-align: left;
  }}
  .review-title {{
    font-size: 0.95rem;
    font-weight: 900;
    color: #FED7AA;
    margin-bottom: 8px;
    display: flex;
    align-items: center;
    gap: 6px;
  }}
  .review-list {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }}
  .review-chip {{
    background: rgba(15, 41, 55, 0.75);
    border: 1.5px solid rgba(250, 204, 21, 0.55);
    border-radius: 11px;
    padding: 6px 12px;
    font-size: 0.98rem;
    font-weight: 800;
    color: #FFFFFF;
  }}
  .review-chip span {{
    color: #FEF08A;
    font-weight: 900;
  }}
  .perfect-box {{
    background: rgba(46, 196, 134, 0.18);
    border: 1.5px solid rgba(167, 243, 208, 0.55);
    border-radius: 16px;
    padding: 14px;
    font-size: 0.98rem;
    font-weight: 800;
    color: #D1FAE5;
  }}

  /* 종료 화면 버튼 2개: 다시 도전 / 다른 단 고르기 */
  .win-btn-row {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    width: 100%;
  }}
  .win-btn {{
    padding: 15px 14px;
    border-radius: 15px;
    border: none;
    font-size: 1.08rem;
    font-weight: 900;
    cursor: pointer;
    touch-action: manipulation;
    font-family: inherit;
    transition: transform 0.12s ease;
  }}
  .win-btn:active {{
    transform: translateY(2px);
  }}
  .win-btn.retry {{
    background: linear-gradient(135deg, #0EA5B7 0%, #2EC486 100%);
    color: #FFFFFF;
    box-shadow: 0 6px 16px rgba(14, 165, 183, 0.36);
  }}
  .win-btn.choose {{
    background: linear-gradient(135deg, #7C6BF0 0%, #9F8CFA 100%);
    color: #FFFFFF;
    box-shadow: 0 6px 16px rgba(124, 107, 240, 0.34);
  }}
</style>
</head>
<body>
<div class="gugu-shell">
  <div class="hud-bar">
    <div class="hud-group">
      <span class="hud-pill" id="hudDans">🚀 {dans_label}</span>
      <span class="hud-pill star" id="hudStars">⭐ 0 / {int(target_stars)}</span>
      <span class="hud-pill life" id="hudLife">🛡️ 기회 10</span>
      <span class="hud-pill combo" id="hudCombo">🔥 0 콤보</span>
    </div>
    <div class="hud-group">
      <span class="hud-pill" id="hudTimer">⏱️ 0초</span>
      <button class="sfx-btn" id="sfxToggle" type="button">🔊 효과음 ON</button>
      <button class="back-btn" id="hudBackBtn" type="button">🚪 다른 단 고르기</button>
    </div>
  </div>

  <div class="play-grid">
    <!-- 좌측: 60fps 우주 로켓 발사대 캔버스 -->
    <div class="rocket-panel">
      <div class="rocket-status-badge" id="rocketStatus">⭐ 별 {int(target_stars)}개를 모아 발사하세요!</div>
      <canvas id="rocketCanvas"></canvas>
    </div>

    <!-- 우측: 문제 + 4x3 숫자 키패드 -->
    <div class="control-panel" id="controlPanel">
      <div>
        <div class="star-rack-wrap">
          <div class="star-rack-hdr">
            <span>🌟 로켓 별 연료 게이지</span>
            <span id="rackCount">0 / {int(target_stars)} 별</span>
          </div>
          <div class="star-rack" id="starRack"></div>
        </div>

        <div class="problem-card" id="problemCard">
          <div class="equation-row">
            <span id="numA">6</span>
            <span class="eq-op">×</span>
            <span id="numB">5</span>
            <span class="eq-eq">=</span>
            <span class="ans-box placeholder" id="ansBox">?</span>
          </div>
          <div class="fb-msg" id="fbMsg">숫자 버튼으로 정답을 누르고 「확인」을 눌러요!</div>
        </div>
      </div>

      <div class="keypad" id="keypad">
        <button class="key-btn" type="button" data-key="1">1</button>
        <button class="key-btn" type="button" data-key="2">2</button>
        <button class="key-btn" type="button" data-key="3">3</button>
        <button class="key-btn" type="button" data-key="4">4</button>
        <button class="key-btn" type="button" data-key="5">5</button>
        <button class="key-btn" type="button" data-key="6">6</button>
        <button class="key-btn" type="button" data-key="7">7</button>
        <button class="key-btn" type="button" data-key="8">8</button>
        <button class="key-btn" type="button" data-key="9">9</button>
        <button class="key-btn del" type="button" data-key="del">삭제</button>
        <button class="key-btn" type="button" data-key="0">0</button>
        <button class="key-btn ok" type="button" data-key="ok">확인</button>
      </div>
    </div>

    <!-- 우측 대체: 우주 발사 성공 종료 화면 (2단 분리 시네마 + 다시 외워 봐요 + 버튼 2개) -->
    <div class="launch-win-panel" id="winPanel">
      <div class="win-top">
        <div class="win-cinema-wrap">
          <canvas id="winSpaceCanvas"></canvas>
          <div class="win-stage-pill" id="winStagePill">🚀 1단 부스터 점화!</div>
        </div>
        <div class="win-title" id="winTitle">🎉 우주로 발사 성공!!</div>
        <div class="win-stats">
          <div class="win-stat-box">
            <div class="win-stat-lbl">⭐ 모은 별</div>
            <div class="win-stat-val" id="winStars">{int(target_stars)} / {int(target_stars)}</div>
          </div>
          <div class="win-stat-box">
            <div class="win-stat-lbl">🎯 정확도</div>
            <div class="win-stat-val" id="winAcc">100%</div>
          </div>
          <div class="win-stat-box">
            <div class="win-stat-lbl">⏱️ 걸린 시간</div>
            <div class="win-stat-val" id="winTime">0초</div>
          </div>
        </div>
      </div>

      <!-- 틀린 문제: 다시 외워 봐요 -->
      <div id="reviewContainer"></div>

      <!-- 종료 화면 버튼 2개: 다시 도전 / 다른 단 고르기 -->
      <div class="win-btn-row">
        <button class="win-btn retry" id="btnRetryMission" type="button">🔄 다시 도전</button>
        <button class="win-btn choose" id="btnChooseOther" type="button">🚀 다른 단 고르기</button>
      </div>
    </div>
  </div>
</div>

<script>
(function() {{
  const CFG = {cfg_json};
  const TARGET_STARS = CFG.target_stars || 10;
  const DANS = CFG.dans && CFG.dans.length ? CFG.dans : [2,3,4,5,6,7,8,9];

  // ── 상태 변수 ──
  let stars = 0;
  let attempts = 0;
  let correctTotal = 0;
  let combo = 0;
  let maxCombo = 0;
  let typed = "";
  let locked = false;
  let launched = false;
  let soundOn = true;
  let startTime = Date.now();
  let finishTime = null;
  let wrongMap = new Map();
  let retryQueue = [];
  let bag = [];
  let currentQ = null;
  let lastKey = "";
  let wrongTriesOnCurrent = 0;
  let wrongTotal = 0;
  const MAX_TRIES_PER_Q = 3;
  const MAX_WRONG_TOTAL = 10;

  // ── Web Audio 효과음 합성기 ──
  let audioCtx = null;
  function getAudio() {{
    if (!soundOn) return null;
    try {{
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === "suspended") audioCtx.resume();
      return audioCtx;
    }} catch (e) {{ return null; }}
  }}
  function playTone(freq, dur, type="sine", vol=0.14, delay=0) {{
    const ctx = getAudio();
    if (!ctx) return;
    try {{
      const t = ctx.currentTime + delay;
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.type = type;
      o.frequency.setValueAtTime(freq, t);
      g.gain.setValueAtTime(vol, t);
      g.gain.exponentialRampToValueAtTime(0.001, t + dur);
      o.connect(g); g.connect(ctx.destination);
      o.start(t); o.stop(t + dur);
    }} catch (e) {{}}
  }}
  function sfxTap() {{ playTone(560, 0.05, "triangle", 0.08); }}
  function sfxDel() {{ playTone(320, 0.06, "sine", 0.08); }}
  function sfxStar(c) {{
    const base = 523 + Math.min(c, 8) * 35;
    playTone(base, 0.13, "triangle", 0.15, 0);
    playTone(base * 1.25, 0.15, "triangle", 0.15, 0.08);
    playTone(base * 1.5, 0.24, "sine", 0.16, 0.16);
  }}
  function sfxWrong() {{
    playTone(230, 0.14, "sawtooth", 0.10, 0);
    playTone(175, 0.22, "sawtooth", 0.10, 0.11);
  }}
  function sfxLaunch() {{
    const ctx = getAudio();
    if (ctx) {{
      try {{
        const dur = 2.4;
        const buf = ctx.createBuffer(1, ctx.sampleRate * dur, ctx.sampleRate);
        const data = buf.getChannelData(0);
        for (let i = 0; i < data.length; i++) {{
          data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (ctx.sampleRate * 1.9));
        }}
        const src = ctx.createBufferSource();
        src.buffer = buf;
        const flt = ctx.createBiquadFilter();
        flt.type = "lowpass";
        flt.frequency.setValueAtTime(220, ctx.currentTime);
        flt.frequency.exponentialRampToValueAtTime(750, ctx.currentTime + 1.8);
        const g = ctx.createGain();
        g.gain.setValueAtTime(0.22, ctx.currentTime);
        g.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + dur);
        src.connect(flt); flt.connect(g); g.connect(ctx.destination);
        src.start();
      }} catch (e) {{}}
    }}
    const fanfare = [523, 659, 784, 1046, 988, 1046, 1318];
    fanfare.forEach((f, i) => playTone(f, i === fanfare.length - 1 ? 0.5 : 0.18, "triangle", 0.16, 0.55 + i * 0.14));
  }}

  // ── 별 15개 게이지 DOM 초기화 ──
  const starRack = document.getElementById("starRack");
  for (let i = 0; i < TARGET_STARS; i++) {{
    const sp = document.createElement("span");
    sp.className = "star-slot";
    sp.id = "starSlot_" + i;
    sp.textContent = "⭐";
    starRack.appendChild(sp);
  }}

  function refreshStarRack() {{
    for (let i = 0; i < TARGET_STARS; i++) {{
      const el = document.getElementById("starSlot_" + i);
      if (el) el.classList.toggle("lit", i < stars);
    }}
    document.getElementById("rackCount").textContent = `${{stars}} / ${{TARGET_STARS}} 별`;
    document.getElementById("hudStars").textContent = `⭐ ${{stars}} / ${{TARGET_STARS}}`;
    document.getElementById("hudCombo").textContent = `🔥 ${{combo}} 콤보`;
    const leftLife = Math.max(0, MAX_WRONG_TOTAL - wrongTotal);
    const lifeEl = document.getElementById("hudLife");
    if (lifeEl) {{
      lifeEl.textContent = `🛡️ 기회 ${{leftLife}}`;
      lifeEl.classList.toggle("warn", leftLife <= 3);
    }}

    const badge = document.getElementById("rocketStatus");
    if (launchFailed) {{
      badge.textContent = "💨 푸쉬익... 로켓 발사 실패!";
    }} else if (launched) {{
      badge.textContent = "🚀 우주 도착! 미션 대성공!";
    }} else if (stars === 0) {{
      badge.textContent = `⭐ 별 ${{TARGET_STARS}}개를 모아 발사하세요!`;
    }} else if (TARGET_STARS - stars <= 3) {{
      badge.textContent = `🔥 발사 임박! 별 ${{TARGET_STARS - stars}}개 남았어요!`;
    }} else {{
      badge.textContent = `🚀 연료 충전 중! ⭐ ${{stars}} / ${{TARGET_STARS}}`;
    }}
  }}

  // ── 문제 생성기 (선택한 단의 1~9 랜덤 출제 + 오답 재출제) ──
  function shuffle(arr) {{
    for (let i = arr.length - 1; i > 0; i--) {{
      const j = Math.floor(Math.random() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }}
    return arr;
  }}

  function refillBag() {{
    const items = [];
    for (const d of DANS) {{
      for (let b = 1; b <= 9; b++) {{
        items.push({{ a: d, b: b }});
      }}
    }}
    bag = shuffle(items);
  }}

  function nextQuestion() {{
    let picked = null;
    if (retryQueue.length > 0 && Math.random() < 0.35) {{
      picked = retryQueue.shift();
    }} else {{
      if (bag.length === 0) refillBag();
      let idx = bag.findIndex(q => `${{q.a}}x${{q.b}}` !== lastKey);
      if (idx < 0) idx = 0;
      picked = bag.splice(idx, 1)[0];
    }}
    currentQ = picked;
    lastKey = `${{picked.a}}x${{picked.b}}`;
    typed = "";
    locked = false;
    wrongTriesOnCurrent = 0;

    document.getElementById("numA").textContent = picked.a;
    document.getElementById("numB").textContent = picked.b;
    renderTyped();
  }}

  function renderTyped() {{
    const box = document.getElementById("ansBox");
    if (!typed) {{
      box.textContent = "?";
      box.classList.add("placeholder");
    }} else {{
      box.textContent = typed;
      box.classList.remove("placeholder");
    }}
  }}

  function handleKey(k) {{
    if (locked || launched) return;
    if (k === "del") {{
      if (typed.length > 0) {{
        typed = typed.slice(0, -1);
        sfxDel();
        renderTyped();
      }}
      return;
    }}
    if (k === "ok") {{
      submitAnswer();
      return;
    }}
    if (/^[0-9]$/.test(k)) {{
      if (typed.length >= 3) return;
      if (typed === "0") typed = k;
      else typed += k;
      sfxTap();
      renderTyped();
    }}
  }}

  function submitAnswer() {{
    if (locked || launched || !currentQ) return;
    if (!typed) {{
      const fb = document.getElementById("fbMsg");
      fb.className = "fb-msg err";
      fb.textContent = "👆 먼저 숫자 버튼을 눌러 답을 입력해 주세요!";
      sfxDel();
      return;
    }}

    locked = true;
    attempts += 1;
    const ansVal = parseInt(typed, 10);
    const expected = currentQ.a * currentQ.b;
    const ok = (ansVal === expected);
    const card = document.getElementById("problemCard");
    const fb = document.getElementById("fbMsg");

    card.classList.remove("pop", "shake");
    void card.offsetWidth;

    if (ok) {{
      stars += 1;
      correctTotal += 1;
      combo += 1;
      if (combo > maxCombo) maxCombo = combo;
      card.classList.add("pop");
      sfxStar(combo);
      spawnFlyingStar();
      refreshStarRack();

      if (stars >= TARGET_STARS) {{
        fb.className = "fb-msg ok";
        fb.textContent = `🎉 정답! ${{currentQ.a}} × ${{currentQ.b}} = ${{expected}} · 별 ${{TARGET_STARS}}개 완성! 로켓 발사!! 🚀`;
        triggerRocketLaunch();
      }} else {{
        const cTxt = combo >= 2 ? ` · 🔥 ${{combo}}연속 콤보!` : "";
        fb.className = "fb-msg ok";
        fb.textContent = `⭐ 정답! ${{currentQ.a}} × ${{currentQ.b}} = ${{expected}}${{cTxt}}`;
        setTimeout(() => {{
          nextQuestion();
        }}, 620);
      }}
    }} else {{
      combo = 0;
      wrongTotal += 1;
      wrongTriesOnCurrent += 1;
      const wKey = `${{currentQ.a}}x${{currentQ.b}}`;
      wrongMap.set(wKey, {{ a: currentQ.a, b: currentQ.b, expected: expected }});
      card.classList.add("shake");
      sfxWrong();
      refreshStarRack();

      if (wrongTotal >= MAX_WRONG_TOTAL) {{
        fb.className = "fb-msg err";
        fb.textContent = `💨 총 ${{MAX_WRONG_TOTAL}}번 틀려서 연료가 부족해요! (정답: ${{currentQ.a}} × ${{currentQ.b}} = ${{expected}})`;
        triggerLaunchFailure();
      }} else if (wrongTriesOnCurrent < MAX_TRIES_PER_Q) {{
        const leftTries = MAX_TRIES_PER_Q - wrongTriesOnCurrent;
        fb.className = "fb-msg err";
        fb.textContent = `💡 아쉬워요! 다시 한번 도전해 봐요! (남은 기회 ${{leftTries}}번)`;
        setTimeout(() => {{
          typed = "";
          locked = false;
          renderTyped();
        }}, 420);
      }} else {{
        retryQueue.push({{ a: currentQ.a, b: currentQ.b }});
        fb.className = "fb-msg err";
        fb.textContent = `💡 정답은 ${{currentQ.a}} × ${{currentQ.b}} = ${{expected}}이에요! 다음 문제로 가요!`;
        setTimeout(() => {{
          nextQuestion();
        }}, 1600);
      }}
    }}
  }}

  function renderReviewSection() {{
    const wrap = document.getElementById("reviewContainer");
    const wrongs = Array.from(wrongMap.values());
    if (wrongs.length === 0) {{
      wrap.innerHTML = `<div class="perfect-box">🌟 틀린 문제 없이 모든 구구단을 완벽하게 맞혔어요!</div>`;
      return;
    }}
    const chips = wrongs
      .map(w => `<div class="review-chip">${{w.a}} × ${{w.b}} = <span>${{w.expected}}</span></div>`)
      .join("");
    wrap.innerHTML = `
      <div class="review-box">
        <div class="review-title">📝 다시 외워 봐요 (${{wrongs.length}}문제)</div>
        <div class="review-list">${{chips}}</div>
      </div>
    `;
  }}

  function resetMissionInPlace() {{
    stars = 0;
    attempts = 0;
    correctTotal = 0;
    combo = 0;
    maxCombo = 0;
    typed = "";
    locked = false;
    launched = false;
    launchActive = false;
    launchFailed = false;
    failProgress = 0;
    launchProgress = 0;
    stage2Separated = false;
    stage2SepFlash = 0;
    boosterY = 0;
    boosterX = 0;
    boosterRot = 0;
    winCinemaFrame = 0;
    winSepBurstDone = false;
    winAlienGreeted = false;
    winWorldScroll = 0;
    cameraY = 0;
    rocketShake = 0;
    particles = [];
    flyingStars = [];
    winParticles = [];
    wrongMap.clear();
    retryQueue = [];
    wrongTriesOnCurrent = 0;
    wrongTotal = 0;
    startTime = Date.now();
    finishTime = null;

    const wp = document.getElementById("winPanel");
    wp.classList.remove("show", "fail");
    document.getElementById("winTitle").textContent = "🎉 우주로 발사 성공!!";
    document.getElementById("controlPanel").style.display = "flex";
    document.getElementById("fbMsg").className = "fb-msg";
    document.getElementById("fbMsg").textContent = "숫자 버튼으로 정답을 누르고 「확인」을 눌러요!";
    document.getElementById("hudTimer").textContent = "⏱️ 0초";

    refillBag();
    refreshStarRack();
    nextQuestion();
  }}

  function goBackToLobby() {{
    try {{
      const pw = window.parent;
      const pd = pw.document;
      let inp = pd.querySelector('input[aria-label="GUGUDAN_NAV_RECEIVER"]');
      if (!inp) {{
        for (let el of pd.querySelectorAll('div[data-testid="stTextInput"] input')) {{
          if (el.getAttribute("aria-label") === "GUGUDAN_NAV_RECEIVER") {{
            inp = el;
            break;
          }}
        }}
      }}
      if (inp) {{
        const payload = "back_" + Date.now();
        inp.focus();
        if (inp._valueTracker) inp._valueTracker.setValue(payload + "_prev");
        const setter = Object.getOwnPropertyDescriptor(pw.HTMLInputElement.prototype, "value").set;
        setter.call(inp, payload);
        inp.dispatchEvent(new pw.Event("input", {{ bubbles: true, cancelable: true }}));
        inp.dispatchEvent(new pw.Event("change", {{ bubbles: true, cancelable: true }}));
        inp.dispatchEvent(new pw.KeyboardEvent("keydown", {{ key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }}));
      }}
    }} catch (e) {{}}
  }}

  document.getElementById("btnRetryMission").onclick = resetMissionInPlace;
  document.getElementById("btnChooseOther").onclick = goBackToLobby;
  document.getElementById("hudBackBtn").onclick = goBackToLobby;

  // 키패드 터치/클릭 이벤트 바인딩
  document.querySelectorAll(".key-btn").forEach(btn => {{
    btn.addEventListener("pointerdown", (e) => {{
      e.preventDefault();
      btn.classList.add("pressed");
      handleKey(btn.getAttribute("data-key"));
    }});
    const unpress = () => btn.classList.remove("pressed");
    btn.addEventListener("pointerup", unpress);
    btn.addEventListener("pointerleave", unpress);
    btn.addEventListener("pointercancel", unpress);
  }});

  // PC 키보드 지원
  document.addEventListener("keydown", (e) => {{
    if (launched) return;
    if (e.key >= "0" && e.key <= "9") {{
      e.preventDefault();
      handleKey(e.key);
    }} else if (e.key === "Backspace" || e.key === "Delete") {{
      e.preventDefault();
      handleKey("del");
    }} else if (e.key === "Enter") {{
      e.preventDefault();
      handleKey("ok");
    }}
  }});

  document.getElementById("sfxToggle").onclick = () => {{
    soundOn = !soundOn;
    document.getElementById("sfxToggle").textContent = soundOn ? "🔊 효과음 ON" : "🔇 효과음 OFF";
  }};

  // 타이머 갱신
  setInterval(() => {{
    if (launched) return;
    const sec = Math.max(0, Math.floor((Date.now() - startTime) / 1000));
    document.getElementById("hudTimer").textContent = `⏱️ ${{sec}}초`;
  }}, 500);

  // ══════════════════════════════════════════════════════════════════
  // 60fps HTML5 캔버스: PANGO 우주 로켓 발사 애니메이션
  // ══════════════════════════════════════════════════════════════════
  const canvas = document.getElementById("rocketCanvas");
  const ctx = canvas.getContext("2d");
  let cw = 310, ch = 550;

  function resizeCanvas() {{
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    cw = Math.max(240, rect.width || 310);
    ch = Math.max(260, rect.height || 550);
    canvas.width = Math.round(cw * dpr);
    canvas.height = Math.round(ch * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }}
  resizeCanvas();
  window.addEventListener("resize", resizeCanvas);

  const bgStars = Array.from({{ length: 95 }}, () => ({{
    x: Math.random(),
    y: Math.random(),
    r: 0.7 + Math.random() * 1.9,
    tw: Math.random() * Math.PI * 2,
    spd: 0.02 + Math.random() * 0.04,
  }}));
  const clouds = Array.from({{ length: 6 }}, (_, i) => ({{
    x: Math.random() * 1.2 - 0.1,
    y: 0.18 + i * 0.11,
    w: 56 + Math.random() * 44,
    spd: 0.00025 + Math.random() * 0.0003,
  }}));

  let particles = [];
  let flyingStars = [];
  let launchProgress = 0;
  let launchActive = false;
  let launchFailed = false;
  let failProgress = 0;
  let stage2Separated = false;
  let stage2SepFlash = 0;
  let boosterY = 0;
  let boosterX = 0;
  let boosterRot = 0;
  let cameraY = 0;
  let rocketShake = 0;
  let frame = 0;

  // 좌측 캔버스 우주 혜성
  const leftComets = Array.from({{ length: 3 }}, (_, i) => ({{
    x: Math.random() * 1.2,
    y: -0.2 - i * 0.35,
    vx: -2.2 - Math.random() * 1.5,
    vy: 2.5 + Math.random() * 1.5,
    len: 28 + Math.random() * 24,
  }}));

  // 우측 종료 모션 시네마 캔버스 (#winSpaceCanvas)
  const winCanvas = document.getElementById("winSpaceCanvas");
  const wCtx = winCanvas.getContext("2d");
  let ww = 420, wh = 162;
  let winCinemaFrame = 0;
  let winSepBurstDone = false;
  let winAlienGreeted = false;
  let winWorldScroll = 0;
  let winParticles = [];

  const winBgStars = Array.from({{ length: 85 }}, () => ({{
    x: Math.random(),
    y: Math.random(),
    r: 0.6 + Math.random() * 1.6,
    layer: Math.random() < 0.45 ? 1 : (Math.random() < 0.75 ? 2 : 3),
    tw: Math.random() * Math.PI * 2,
  }}));
  const winComets = Array.from({{ length: 3 }}, (_, i) => ({{
    x: 0.3 + i * 0.45,
    y: 0.1 + i * 0.22,
    vx: -3.2 - Math.random() * 1.8,
    vy: 1.1 + Math.random() * 0.9,
    len: 32 + Math.random() * 24,
  }}));

  function resizeWinCanvas() {{
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = winCanvas.getBoundingClientRect();
    if (rect.width > 20 && rect.height > 20) {{
      ww = rect.width;
      wh = rect.height;
      winCanvas.width = Math.round(ww * dpr);
      winCanvas.height = Math.round(wh * dpr);
      wCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }}
  }}
  window.addEventListener("resize", resizeWinCanvas);

  function sfxStageSeparate() {{
    playTone(440, 0.09, "square", 0.09, 0);
    playTone(880, 0.16, "triangle", 0.14, 0.05);
    playTone(1174, 0.22, "sine", 0.12, 0.12);
  }}

  function sfxAlienGreet() {{
    // 귀엽고 통통 튀는 외계인 인사 멜로디!
    playTone(660, 0.10, "sine", 0.12, 0);
    playTone(880, 0.10, "sine", 0.12, 0.10);
    playTone(1046, 0.14, "triangle", 0.14, 0.20);
    playTone(1318, 0.24, "sine", 0.13, 0.34);
  }}

  function sfxLaunchFail() {{
    // 푸드득 점화 시도 -> 힘 빠져서 주저앉는 코믹 효과음!
    playTone(260, 0.12, "sawtooth", 0.10, 0);
    playTone(300, 0.10, "sawtooth", 0.09, 0.14);
    playTone(240, 0.14, "triangle", 0.12, 0.28);
    playTone(195, 0.18, "triangle", 0.12, 0.44);
    playTone(150, 0.32, "sine", 0.13, 0.64);
  }}

  function spawnFlyingStar() {{
    flyingStars.push({{
      sx: cw + 12,
      sy: ch * 0.45,
      tx: cw * 0.5,
      ty: getRocketScreenY() - 10,
      t: 0,
    }});
  }}

  function spawnSparkBurst(x, y, color="#FACC15", count=18) {{
    for (let i = 0; i < count; i++) {{
      const a = (Math.PI * 2 * i) / count + Math.random() * 0.3;
      const sp = 1.6 + Math.random() * 3.4;
      particles.push({{
        x, y,
        vx: Math.cos(a) * sp,
        vy: Math.sin(a) * sp,
        r: 2 + Math.random() * 3.2,
        life: 1,
        decay: 0.024 + Math.random() * 0.018,
        color: i % 3 === 0 ? "#60DBF2" : (i % 3 === 1 ? color : "#C4B5FD"),
        kind: "spark"
      }});
    }}
  }}

  function spawnExhaust(x, y, power, ionMode=false) {{
    const cnt = Math.ceil(power * 3.5);
    for (let i = 0; i < cnt; i++) {{
      particles.push({{
        x: x + (Math.random() - 0.5) * (8 + power * 10),
        y: y + Math.random() * 6,
        vx: (Math.random() - 0.5) * (1.0 + power * 1.9),
        vy: 2.4 + Math.random() * (2.5 + power * 3.5),
        r: 4 + Math.random() * (5 + power * 6),
        life: 1,
        decay: 0.024 + Math.random() * 0.02,
        color: ionMode
          ? (Math.random() < 0.5 ? "#60DBF2" : (Math.random() < 0.75 ? "#C4B5FD" : "#FFFFFF"))
          : (Math.random() < 0.45 ? "#FEF08A" : (Math.random() < 0.7 ? "#FF9F2E" : "#E2E8F0")),
        kind: "smoke"
      }});
    }}
  }}

  function spawnGraySmoke(x, y, count=3) {{
    for (let i = 0; i < count; i++) {{
      particles.push({{
        x: x + (Math.random() - 0.5) * 18,
        y: y + (Math.random() - 0.5) * 6,
        vx: (Math.random() - 0.5) * 2.2,
        vy: -0.6 - Math.random() * 1.4,
        r: 7 + Math.random() * 9,
        life: 1,
        decay: 0.016 + Math.random() * 0.014,
        color: Math.random() < 0.55 ? "#94A3B8" : "#CBD5E1",
        kind: "smoke"
      }});
    }}
  }}

  function getRocketScreenY() {{
    const padY = ch - 78;
    if (launchFailed) {{
      // 뜨다가 56px 정도 힘겹게 올라갔다 힘 빠져서 발사대로 쿵! 떨어짐
      if (failProgress < 0.38) {{
        const p = failProgress / 0.38;
        const lift = Math.sin(p * Math.PI * 0.5) * 58;
        return padY - lift + Math.sin(frame * 0.9) * 2.5;
      }} else if (failProgress < 0.54) {{
        // 공중에서 잠깐 멈칫!
        return padY - 58 + Math.sin(frame * 0.7) * 1.5;
      }} else if (failProgress < 0.80) {{
        // 중력으로 쿵 떨어짐
        const p = (failProgress - 0.54) / 0.26;
        return padY - 58 * (1 - p * p);
      }} else if (failProgress < 0.92) {{
        // 통통 한 번 튀었다 안착
        const p = (failProgress - 0.80) / 0.12;
        return padY - Math.sin(p * Math.PI) * 10;
      }}
      return padY + 3;
    }}
    const preHover = (stars / TARGET_STARS) * 18 + (stars > 0 ? Math.sin(frame * 0.14) * 2.5 : 0);
    if (!launchActive) {{
      return padY - preHover;
    }}
    const targetSpaceY = ch * 0.52;
    const ease = 1 - Math.pow(1 - Math.min(1, launchProgress * 1.4), 3);
    const boostLift = stage2Separated ? -18 : 0;
    return padY - (padY - targetSpaceY) * ease + boostLift + Math.sin(frame * 0.09) * (launchProgress > 0.7 ? 5 : 1.5);
  }}

  function triggerLaunchFailure() {{
    launched = true;
    launchActive = false;
    launchFailed = true;
    failProgress = 0;
    finishTime = Date.now();
    sfxLaunchFail();
    refreshStarRack();

    const elapsedSec = Math.max(1, Math.round((finishTime - startTime) / 1000));
    const acc = attempts > 0 ? Math.round((correctTotal / attempts) * 100) : 0;

    setTimeout(() => {{
      document.getElementById("controlPanel").style.display = "none";
      const wp = document.getElementById("winPanel");
      wp.classList.add("show", "fail");
      document.getElementById("winTitle").textContent = "😅 우주선 발사 실패!";
      document.getElementById("winStars").textContent = `${{stars}} / ${{TARGET_STARS}}`;
      document.getElementById("winAcc").textContent = `${{acc}}%`;
      document.getElementById("winTime").textContent = `${{elapsedSec}}초`;
      renderReviewSection();
      winCinemaFrame = 0;
      winParticles = [];
      requestAnimationFrame(resizeWinCanvas);
    }}, 1350);
  }}

  function triggerRocketLaunch() {{
    launched = true;
    launchActive = true;
    launchFailed = false;
    failProgress = 0;
    stage2Separated = false;
    stage2SepFlash = 0;
    boosterY = 0;
    boosterX = 0;
    boosterRot = 0;
    finishTime = Date.now();
    sfxLaunch();
    refreshStarRack();

    const elapsedSec = Math.max(1, Math.round((finishTime - startTime) / 1000));
    const acc = attempts > 0 ? Math.round((correctTotal / attempts) * 100) : 100;

    setTimeout(() => {{
      document.getElementById("controlPanel").style.display = "none";
      const wp = document.getElementById("winPanel");
      wp.classList.remove("fail");
      wp.classList.add("show");
      document.getElementById("winTitle").textContent = "🎉 우주로 발사 성공!!";
      document.getElementById("winStars").textContent = `${{stars}} / ${{TARGET_STARS}}`;
      document.getElementById("winAcc").textContent = `${{acc}}%`;
      document.getElementById("winTime").textContent = `${{elapsedSec}}초`;
      renderReviewSection();
      winCinemaFrame = 0;
      winSepBurstDone = false;
      winAlienGreeted = false;
      winWorldScroll = 0;
      winParticles = [];
      requestAnimationFrame(resizeWinCanvas);
    }}, 1150);
  }}

  function drawStarShape(x, y, r, color, targetCtx=ctx) {{
    targetCtx.save();
    targetCtx.translate(x, y);
    targetCtx.fillStyle = color;
    targetCtx.beginPath();
    for (let i = 0; i < 5; i++) {{
      const a1 = (i * 2 * Math.PI) / 5 - Math.PI / 2;
      const a2 = a1 + Math.PI / 5;
      targetCtx.lineTo(Math.cos(a1) * r, Math.sin(a1) * r);
      targetCtx.lineTo(Math.cos(a2) * (r * 0.45), Math.sin(a2) * (r * 0.45));
    }}
    targetCtx.closePath();
    targetCtx.fill();
    targetCtx.restore();
  }}

  // 1단 부스터 (하단 동체 + 보라색 날개 + 메인 노즐)
  function drawStage1Booster(targetCtx, flamePow) {{
    if (flamePow > 0.05) {{
      const fLen = 22 + flamePow * 66 + Math.random() * 14;
      const fW = 12 + flamePow * 12;
      const gradF = targetCtx.createLinearGradient(0, 6, 0, 6 + fLen);
      gradF.addColorStop(0, "#FFFFFF");
      gradF.addColorStop(0.3, "#FEF08A");
      gradF.addColorStop(0.68, "#FF9F2E");
      gradF.addColorStop(1, "rgba(239, 68, 68, 0)");
      targetCtx.fillStyle = gradF;
      targetCtx.beginPath();
      targetCtx.moveTo(-fW, 4);
      targetCtx.quadraticCurveTo(0, 6 + fLen * 1.15, fW, 4);
      targetCtx.closePath();
      targetCtx.fill();
    }}

    // 좌우 날개 (Horn Violet)
    targetCtx.fillStyle = "#7C6BF0";
    targetCtx.beginPath();
    targetCtx.moveTo(-26, -24);
    targetCtx.quadraticCurveTo(-48, -6, -42, 10);
    targetCtx.lineTo(-22, 0);
    targetCtx.closePath();
    targetCtx.fill();

    targetCtx.beginPath();
    targetCtx.moveTo(26, -24);
    targetCtx.quadraticCurveTo(48, -6, 42, 10);
    targetCtx.lineTo(22, 0);
    targetCtx.closePath();
    targetCtx.fill();

    // 하단 노즐
    targetCtx.fillStyle = "#334155";
    targetCtx.beginPath();
    targetCtx.moveTo(-16, -2);
    targetCtx.lineTo(16, -2);
    targetCtx.lineTo(20, 8);
    targetCtx.lineTo(-20, 8);
    targetCtx.closePath();
    targetCtx.fill();

    // 1단 동체 (y = -4 .. -38)
    const bodyGrad = targetCtx.createLinearGradient(-28, 0, 28, 0);
    bodyGrad.addColorStop(0, "#CBD5E1");
    bodyGrad.addColorStop(0.35, "#FFFFFF");
    bodyGrad.addColorStop(0.75, "#E6F9FB");
    bodyGrad.addColorStop(1, "#94A3B8");
    targetCtx.fillStyle = bodyGrad;
    targetCtx.beginPath();
    targetCtx.moveTo(-26, -4);
    targetCtx.lineTo(-27, -38);
    targetCtx.lineTo(27, -38);
    targetCtx.lineTo(26, -4);
    targetCtx.closePath();
    targetCtx.fill();

    // 1단 하단 포인트 띠 & 분리 링
    targetCtx.fillStyle = "#0EA5B7";
    targetCtx.fillRect(-26, -18, 52, 8);
    targetCtx.fillStyle = "#475569";
    targetCtx.fillRect(-27, -40, 54, 4);
  }}

  // 2단 우주선 캡슐 (상단 동체 + 창문 + 노즈콘 + 분리 후 푸른 플라즈마 엔진!)
  function drawStage2Craft(targetCtx, fuelRatio, separated) {{
    // 분리 후 2단 이온 플라즈마 엔진 불꽃 점화!
    if (separated) {{
      // 소형 2단 이온 노즐
      targetCtx.fillStyle = "#1E293B";
      targetCtx.beginPath();
      targetCtx.moveTo(-11, -38);
      targetCtx.lineTo(11, -38);
      targetCtx.lineTo(14, -31);
      targetCtx.lineTo(-14, -31);
      targetCtx.closePath();
      targetCtx.fill();

      const fLen = 46 + Math.sin(frame * 0.7) * 10 + Math.random() * 8;
      const pGrad = targetCtx.createLinearGradient(0, -31, 0, -31 + fLen);
      pGrad.addColorStop(0, "#FFFFFF");
      pGrad.addColorStop(0.3, "#60DBF2");
      pGrad.addColorStop(0.7, "#7C6BF0");
      pGrad.addColorStop(1, "rgba(124, 107, 240, 0)");
      targetCtx.fillStyle = pGrad;
      targetCtx.beginPath();
      targetCtx.moveTo(-11, -31);
      targetCtx.quadraticCurveTo(0, -31 + fLen * 1.15, 11, -31);
      targetCtx.closePath();
      targetCtx.fill();

      // 2단 전개식 미니 우주 날개 (시안-민트)
      targetCtx.fillStyle = "#2EC486";
      targetCtx.beginPath();
      targetCtx.moveTo(-25, -46);
      targetCtx.lineTo(-37, -36);
      targetCtx.lineTo(-24, -38);
      targetCtx.closePath();
      targetCtx.fill();
      targetCtx.beginPath();
      targetCtx.moveTo(25, -46);
      targetCtx.lineTo(37, -36);
      targetCtx.lineTo(24, -38);
      targetCtx.closePath();
      targetCtx.fill();
    }}

    // 2단 동체 (y = -38 .. -118)
    const bodyGrad = targetCtx.createLinearGradient(-28, 0, 28, 0);
    bodyGrad.addColorStop(0, "#CBD5E1");
    bodyGrad.addColorStop(0.32, "#FFFFFF");
    bodyGrad.addColorStop(0.75, "#F1F9FB");
    bodyGrad.addColorStop(1, "#94A3B8");
    targetCtx.fillStyle = bodyGrad;
    targetCtx.beginPath();
    targetCtx.moveTo(-27, -38);
    targetCtx.quadraticCurveTo(-29, -78, 0, -118);
    targetCtx.quadraticCurveTo(29, -78, 27, -38);
    targetCtx.closePath();
    targetCtx.fill();
    targetCtx.strokeStyle = "rgba(15, 41, 55, 0.25)";
    targetCtx.lineWidth = 1.4;
    targetCtx.stroke();

    // 노즈콘 (Pango Cyan -> Mint)
    targetCtx.save();
    targetCtx.beginPath();
    targetCtx.moveTo(-27, -38);
    targetCtx.quadraticCurveTo(-29, -78, 0, -118);
    targetCtx.quadraticCurveTo(29, -78, 27, -38);
    targetCtx.closePath();
    targetCtx.clip();

    const noseGrad = targetCtx.createLinearGradient(0, -118, 0, -80);
    noseGrad.addColorStop(0, "#0EA5B7");
    noseGrad.addColorStop(1, "#2EC486");
    targetCtx.fillStyle = noseGrad;
    targetCtx.fillRect(-35, -120, 70, 40);
    targetCtx.restore();

    // 창문
    targetCtx.beginPath();
    targetCtx.arc(0, -64, 14, 0, Math.PI * 2);
    targetCtx.fillStyle = "#7C6BF0";
    targetCtx.fill();
    targetCtx.beginPath();
    targetCtx.arc(0, -64, 10.5, 0, Math.PI * 2);
    const winGrad = targetCtx.createRadialGradient(-3, -67, 2, 0, -64, 11);
    winGrad.addColorStop(0, "#E0F9FF");
    winGrad.addColorStop(0.65, "#38BDF8");
    winGrad.addColorStop(1, "#0B8496");
    targetCtx.fillStyle = winGrad;
    targetCtx.fill();

    if (stars > 0) {{
      drawStarShape(0, -64, 4.5 + fuelRatio * 2.2, "#FEF08A", targetCtx);
    }}

    // 연료 바
    targetCtx.fillStyle = "rgba(15, 41, 55, 0.22)";
    targetCtx.fillRect(-10, -45, 20, 5);
    targetCtx.fillStyle = fuelRatio >= 1 ? "#FACC15" : "#2EC486";
    targetCtx.fillRect(-10, -45, 20 * Math.min(1, fuelRatio), 5);
  }}

  function drawRocket(cx, baseY, fuelRatio) {{
    const shakeX = rocketShake > 0 ? (Math.random() - 0.5) * rocketShake : 0;
    const shakeY = rocketShake > 0 ? (Math.random() - 0.5) * rocketShake : 0;

    // 발사 실패: 뜨다 말고 갸우뚱 기울어져 주저앉는 연출!
    if (launchFailed) {{
      let tilt = 0;
      if (failProgress < 0.38) {{
        tilt = Math.sin(frame * 0.55) * 0.14;
      }} else if (failProgress < 0.80) {{
        const p = (failProgress - 0.38) / 0.42;
        tilt = -0.20 * p;
      }} else {{
        tilt = -0.20;
      }}
      // 0..0.38 구간만 깜빡이는 약한 불꽃, 그 이후엔 꺼짐!
      const sputterFlame = (failProgress < 0.38 && frame % 4 < 2) ? 0.48 : 0;
      ctx.save();
      ctx.translate(cx + shakeX, baseY + shakeY);
      ctx.rotate(tilt);
      drawStage1Booster(ctx, sputterFlame);
      drawStage2Craft(ctx, fuelRatio, false);
      ctx.restore();

      if (failProgress >= 0.38) {{
        ctx.save();
        ctx.fillStyle = "#FEF08A";
        ctx.font = "900 14px Pretendard, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(failProgress < 0.80 ? "💨 푸쉬익...!" : "😅 연료 부족! 다시 도전해요!", cx, baseY - 128);
        ctx.restore();
      }}
      return;
    }}

    // 1단 부스터 (분리되었으면 회전하며 아래로 떨어짐!)
    if (!stage2Separated) {{
      ctx.save();
      ctx.translate(cx + shakeX, baseY + shakeY);
      const flamePow = launchActive ? (1.15 + Math.sin(frame * 0.6) * 0.2) : (fuelRatio * 0.85);
      drawStage1Booster(ctx, flamePow);
      ctx.restore();
    }} else if (baseY + boosterY < ch + 140) {{
      ctx.save();
      ctx.translate(cx + boosterX, baseY + boosterY);
      ctx.rotate(boosterRot);
      drawStage1Booster(ctx, Math.max(0, 0.45 - boosterY / 160));
      ctx.restore();
    }}

    // 2단 우주선 본체
    ctx.save();
    ctx.translate(cx + shakeX, baseY + shakeY);
    drawStage2Craft(ctx, fuelRatio, stage2Separated);
    ctx.restore();

    // 2단 분리 플래시 이펙트
    if (stage2SepFlash > 0) {{
      ctx.save();
      ctx.globalAlpha = stage2SepFlash;
      ctx.strokeStyle = "#60DBF2";
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.arc(cx, baseY - 38, (1 - stage2SepFlash) * 54 + 12, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillStyle = "#FEF08A";
      ctx.font = "900 15px Pretendard, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("⚡ 2단 분리!", cx, baseY - 128);
      ctx.restore();
    }}
  }}

  // ══════════════════════════════════════════════════════════════════
  // 귀여운 외계인 친구 그리기 (우주 행성 엔딩 피날레!)
  // ══════════════════════════════════════════════════════════════════
  function drawFriendlyAlien(targetCtx, x, y, f) {{
    const bounce = Math.abs(Math.sin(f * 0.11)) * 5;
    const wave = Math.sin(f * 0.24) * 0.55;
    const antBob = Math.sin(f * 0.16) * 3;

    targetCtx.save();
    targetCtx.translate(x, y - bounce);

    // 그림자
    targetCtx.fillStyle = "rgba(0, 0, 0, 0.25)";
    targetCtx.beginPath();
    targetCtx.ellipse(0, 22 + bounce, 14, 4, 0, 0, Math.PI * 2);
    targetCtx.fill();

    // 통통 튀는 더듬이 2개
    targetCtx.strokeStyle = "#84E196";
    targetCtx.lineWidth = 2.6;
    targetCtx.beginPath();
    targetCtx.moveTo(-7, -14);
    targetCtx.quadraticCurveTo(-13, -24, -15 + antBob, -28);
    targetCtx.stroke();
    targetCtx.beginPath();
    targetCtx.moveTo(7, -14);
    targetCtx.quadraticCurveTo(13, -24, 15 - antBob, -28);
    targetCtx.stroke();

    // 반짝이는 더듬이 끝 구슬
    targetCtx.fillStyle = "#FEF08A";
    targetCtx.beginPath(); targetCtx.arc(-15 + antBob, -28, 3.6, 0, Math.PI * 2); targetCtx.fill();
    targetCtx.fillStyle = "#60DBF2";
    targetCtx.beginPath(); targetCtx.arc(15 - antBob, -28, 3.6, 0, Math.PI * 2); targetCtx.fill();

    // 흔드는 왼팔 / 오른팔
    targetCtx.strokeStyle = "#5AD88E";
    targetCtx.lineWidth = 4.5;
    targetCtx.lineCap = "round";
    // 왼팔 (우주선 쪽으로 신나게 흔들기!)
    targetCtx.save();
    targetCtx.translate(-11, 5);
    targetCtx.rotate(-0.85 + wave);
    targetCtx.beginPath(); targetCtx.moveTo(0, 0); targetCtx.lineTo(-13, -6); targetCtx.stroke();
    targetCtx.restore();
    // 오른팔
    targetCtx.save();
    targetCtx.translate(11, 5);
    targetCtx.rotate(0.85 - wave * 0.7);
    targetCtx.beginPath(); targetCtx.moveTo(0, 0); targetCtx.lineTo(13, -6); targetCtx.stroke();
    targetCtx.restore();

    // 다리 2개
    targetCtx.strokeStyle = "#34B878";
    targetCtx.lineWidth = 4.5;
    targetCtx.beginPath(); targetCtx.moveTo(-5, 14); targetCtx.lineTo(-6, 21); targetCtx.stroke();
    targetCtx.beginPath(); targetCtx.moveTo(5, 14); targetCtx.lineTo(6, 21); targetCtx.stroke();

    // 귀여운 우주복 몸통
    const suitGrad = targetCtx.createLinearGradient(-12, 0, 12, 16);
    suitGrad.addColorStop(0, "#7C6BF0");
    suitGrad.addColorStop(1, "#0EA5B7");
    targetCtx.fillStyle = suitGrad;
    targetCtx.beginPath();
    targetCtx.ellipse(0, 9, 11, 9, 0, 0, Math.PI * 2);
    targetCtx.fill();
    // 우주복 가슴 별 배지
    drawStarShape(0, 9, 4, "#FEF08A", targetCtx);

    // 동글동글 민트-라임 머리
    const headGrad = targetCtx.createRadialGradient(-4, -9, 2, 0, -4, 16);
    headGrad.addColorStop(0, "#D9F99D");
    headGrad.addColorStop(0.55, "#6EE7B7");
    headGrad.addColorStop(1, "#10B981");
    targetCtx.fillStyle = headGrad;
    targetCtx.beginPath();
    targetCtx.ellipse(0, -5, 15, 12.5, 0, 0, Math.PI * 2);
    targetCtx.fill();

    // 크고 반짝이는 눈 2개
    targetCtx.fillStyle = "#0A1A21";
    targetCtx.beginPath(); targetCtx.ellipse(-5.5, -6, 3.3, 4.1, 0, 0, Math.PI * 2); targetCtx.fill();
    targetCtx.beginPath(); targetCtx.ellipse(5.5, -6, 3.3, 4.1, 0, 0, Math.PI * 2); targetCtx.fill();
    targetCtx.fillStyle = "#FFFFFF";
    targetCtx.beginPath(); targetCtx.arc(-6.4, -7.5, 1.3, 0, Math.PI * 2); targetCtx.fill();
    targetCtx.beginPath(); targetCtx.arc(4.6, -7.5, 1.3, 0, Math.PI * 2); targetCtx.fill();

    // 분홍 볼터치
    targetCtx.fillStyle = "rgba(251, 113, 133, 0.45)";
    targetCtx.beginPath(); targetCtx.arc(-9.5, -2.5, 2.5, 0, Math.PI * 2); targetCtx.fill();
    targetCtx.beginPath(); targetCtx.arc(9.5, -2.5, 2.5, 0, Math.PI * 2); targetCtx.fill();

    // 활짝 웃는 입
    targetCtx.strokeStyle = "#064E3B";
    targetCtx.lineWidth = 2;
    targetCtx.beginPath();
    targetCtx.arc(0, -3.5, 4.5, 0.2, Math.PI - 0.2);
    targetCtx.stroke();

    targetCtx.restore();
  }}

  // ══════════════════════════════════════════════════════════════════
  // 우측 종료 화면 시네마 (실패 시): 로켓이 뜨다가 푸쉬익! 주저앉는 모션
  // ══════════════════════════════════════════════════════════════════
  function renderFailCinema() {{
    winCinemaFrame += 1;
    const p = Math.min(1, winCinemaFrame / 150);

    // 노을빛 흐린 하늘 배경
    const bg = wCtx.createLinearGradient(0, 0, 0, wh);
    bg.addColorStop(0, "#1E293B");
    bg.addColorStop(0.55, "#475569");
    bg.addColorStop(1, "#94A3B8");
    wCtx.fillStyle = bg;
    wCtx.fillRect(0, 0, ww, wh);

    // 느리게 흐르는 회색 구름
    wCtx.fillStyle = "rgba(226, 232, 240, 0.25)";
    for (let i = 0; i < 3; i++) {{
      const cx = ((ww * (0.2 + i * 0.35) + winCinemaFrame * 0.15) % (ww + 80)) - 40;
      const cy = 28 + i * 16;
      wCtx.beginPath();
      wCtx.arc(cx, cy, 18, 0, Math.PI * 2);
      wCtx.arc(cx + 16, cy - 4, 22, 0, Math.PI * 2);
      wCtx.arc(cx + 34, cy, 16, 0, Math.PI * 2);
      wCtx.fill();
    }}

    // 지상 언덕 & 발사대
    const gY = wh - 24;
    wCtx.fillStyle = "#14B8A6";
    wCtx.beginPath();
    wCtx.moveTo(0, gY + 6);
    wCtx.quadraticCurveTo(ww * 0.5, gY - 12, ww, gY + 6);
    wCtx.lineTo(ww, wh + 10);
    wCtx.lineTo(0, wh + 10);
    wCtx.closePath();
    wCtx.fill();

    wCtx.fillStyle = "#334155";
    wCtx.fillRect(ww * 0.5 - 52, gY - 2, 104, 12);
    wCtx.fillStyle = "#FACC15";
    for (let i = 0; i < 4; i++) {{
      wCtx.fillRect(ww * 0.5 - 42 + i * 24, gY + 6, 12, 3);
    }}

    // 로켓 뜨다 마는 궤적!
    let lift = 0, tilt = 0, sputter = 0;
    if (p < 0.36) {{
      const k = p / 0.36;
      lift = Math.sin(k * Math.PI * 0.5) * 44;
      tilt = Math.sin(winCinemaFrame * 0.65) * 0.13;
      sputter = (winCinemaFrame % 4 < 2) ? 0.5 : 0;
    }} else if (p < 0.50) {{
      lift = 44;
      tilt = -0.10;
      sputter = 0;
    }} else if (p < 0.78) {{
      const k = (p - 0.50) / 0.28;
      lift = 44 * (1 - k * k);
      tilt = -0.10 - 0.12 * k;
      sputter = 0;
    }} else if (p < 0.90) {{
      const k = (p - 0.78) / 0.12;
      lift = Math.sin(k * Math.PI) * 8;
      tilt = -0.22;
      sputter = 0;
    }} else {{
      lift = 0;
      tilt = -0.22;
      sputter = 0;
    }}

    const rx = ww * 0.5;
    const ry = gY - 4 - lift;

    // 회색 연기 뭉게뭉게!
    if ((p < 0.55 && winCinemaFrame % 3 === 0) || (p >= 0.78 && winCinemaFrame % 12 === 0)) {{
      winParticles.push({{
        x: rx + (Math.random() - 0.5) * 20,
        y: ry + 2,
        vx: (Math.random() - 0.5) * 1.6,
        vy: -0.7 - Math.random() * 1.1,
        r: 6 + Math.random() * 7,
        life: 1,
        decay: 0.02,
        color: Math.random() < 0.5 ? "#CBD5E1" : "#94A3B8",
      }});
    }}
    for (let i = winParticles.length - 1; i >= 0; i--) {{
      const pt = winParticles[i];
      pt.x += pt.vx; pt.y += pt.vy; pt.life -= pt.decay;
      if (pt.life <= 0) {{ winParticles.splice(i, 1); continue; }}
      wCtx.save();
      wCtx.globalAlpha = Math.max(0, pt.life * 0.8);
      wCtx.fillStyle = pt.color;
      wCtx.beginPath();
      wCtx.arc(pt.x, pt.y, pt.r * (1.3 - pt.life * 0.4), 0, Math.PI * 2);
      wCtx.fill();
      wCtx.restore();
    }}

    // 로켓 그리기
    wCtx.save();
    wCtx.translate(rx, ry);
    wCtx.rotate(tilt);
    wCtx.scale(0.68, 0.68);
    drawStage1Booster(wCtx, sputter);
    drawStage2Craft(wCtx, stars / TARGET_STARS, false);
    wCtx.restore();

    // 땀방울 & 말풍선
    if (p >= 0.40) {{
      const bubbleY = ry - 68 + Math.sin(winCinemaFrame * 0.1) * 3;
      wCtx.save();
      wCtx.fillStyle = "rgba(255, 255, 255, 0.94)";
      wCtx.strokeStyle = "#FB923C";
      wCtx.lineWidth = 2;
      wCtx.beginPath();
      wCtx.roundRect(rx + 26, bubbleY - 14, 118, 26, 11);
      wCtx.fill();
      wCtx.stroke();
      wCtx.fillStyle = "#9A3412";
      wCtx.font = "900 12px Pretendard, sans-serif";
      wCtx.textAlign = "center";
      wCtx.textBaseline = "middle";
      wCtx.fillText(p < 0.78 ? "푸쉬익... 💨" : "연료가 모자라요! 💧", rx + 85, bubbleY - 1);
      wCtx.restore();
    }}

    const pillEl = document.getElementById("winStagePill");
    if (pillEl) {{
      pillEl.textContent = p < 0.45 ? "💨 푸드득... 엔진 힘 부족!" : "😅 로켓이 뜨다 말았어요!";
    }}
  }}

  // ══════════════════════════════════════════════════════════════════
  // 우측 종료 화면 시네마: 1단 추진 -> ⚡ 2단 분리 -> 심우주 -> 👽 외계인 만남 엔딩!
  // ══════════════════════════════════════════════════════════════════
  function renderWinCinema() {{
    const panel = document.getElementById("winPanel");
    if (!panel || !panel.classList.contains("show")) return;
    if (winCanvas.width === 0) resizeWinCanvas();
    if (launchFailed) {{
      renderFailCinema();
      return;
    }}

    winCinemaFrame += 1;
    // 타임라인 (60fps):
    //   0 .. 135 : 1단 부스터 추진 비행
    // 135 .. 270 : ⚡ 2단 로켓 분리 + 심우주 가속 비행
    // 270 .. 380 : 🪐 외계 행성 등장 & 2단 우주선 부드럽게 착륙!
    // 380+       : 👽 외계인 친구와 만남 엔딩! (반짝이며 계속 유지)
    const F_SEP = 135;
    const F_LAND_START = 270;
    const F_MEET = 380;

    const isSep = winCinemaFrame >= F_SEP;
    const isLanding = winCinemaFrame >= F_LAND_START;
    const isMeet = winCinemaFrame >= F_MEET;
    const sepT = isSep ? Math.min(1, (winCinemaFrame - F_SEP) / 140) : 0;
    const landT = isLanding ? Math.min(1, (winCinemaFrame - F_LAND_START) / (F_MEET - F_LAND_START)) : 0;
    const meetF = isMeet ? (winCinemaFrame - F_MEET) : 0;

    // 1. 깊은 우주 다색 성운 배경
    const bg = wCtx.createLinearGradient(0, 0, ww, wh);
    bg.addColorStop(0, "#070B24");
    bg.addColorStop(0.45, "#191548");
    bg.addColorStop(0.8, "#0F2942");
    bg.addColorStop(1, "#09182E");
    wCtx.fillStyle = bg;
    wCtx.fillRect(0, 0, ww, wh);

    // 일렁이는 오로라 & 성운 구름
    wCtx.save();
    const nebShift = Math.sin(winCinemaFrame * 0.018) * 28;
    const n1 = wCtx.createRadialGradient(ww * 0.25 + nebShift, wh * 0.3, 8, ww * 0.25 + nebShift, wh * 0.3, 125);
    n1.addColorStop(0, "rgba(124, 107, 240, 0.38)");
    n1.addColorStop(1, "transparent");
    wCtx.fillStyle = n1;
    wCtx.fillRect(0, 0, ww, wh);

    const n2 = wCtx.createRadialGradient(ww * 0.76 - nebShift, wh * 0.65, 8, ww * 0.76 - nebShift, wh * 0.65, 130);
    n2.addColorStop(0, "rgba(14, 165, 183, 0.34)");
    n2.addColorStop(1, "transparent");
    wCtx.fillStyle = n2;
    wCtx.fillRect(0, 0, ww, wh);

    const n3 = wCtx.createRadialGradient(ww * 0.52, wh * 0.18, 5, ww * 0.52, wh * 0.18, 95);
    n3.addColorStop(0, "rgba(255, 159, 46, 0.18)");
    n3.addColorStop(1, "transparent");
    wCtx.fillStyle = n3;
    wCtx.fillRect(0, 0, ww, wh);
    wCtx.restore();

    // 2. 다층 시차 별빛 (착륙 완료 시 잔잔하게 반짝임!)
    const speedBoost = isMeet ? 0.06 : (isLanding ? (1 - landT) * 1.8 + 0.08 : (isSep ? 2.2 : 1.0));
    winWorldScroll += speedBoost * 0.85;
    winBgStars.forEach(s => {{
      s.tw += 0.05;
      s.x -= 0.0012 * s.layer * speedBoost;
      if (s.x < -0.02) {{ s.x = 1.02; s.y = Math.random(); }}
      const a = 0.45 + 0.55 * Math.sin(s.tw);
      wCtx.fillStyle = s.layer === 3 ? `rgba(186, 242, 248, ${{a.toFixed(2)}})` : `rgba(255, 255, 240, ${{a.toFixed(2)}})`;
      wCtx.beginPath();
      wCtx.arc(s.x * ww, s.y * wh, s.r, 0, Math.PI * 2);
      wCtx.fill();
    }});

    // 3. 다양한 우주 행성 · 달 · 혜성 파노라마
    const wrapX = (base, span) => {{
      let x = (base - winWorldScroll) % span;
      if (x < -70) x += span;
      return x;
    }};

    // 3-1) 고리 달린 황금 토성
    const satX = isLanding ? (ww * 0.18) : wrapX(ww * 0.85, ww + 260);
    const satY = wh * 0.25;
    wCtx.save();
    wCtx.globalAlpha = isLanding ? Math.min(1, landT * 1.4) : 1;
    wCtx.strokeStyle = "rgba(254, 240, 138, 0.78)";
    wCtx.lineWidth = 3.2;
    wCtx.beginPath();
    wCtx.ellipse(satX, satY, 30, 8, -0.25, 0, Math.PI * 2);
    wCtx.stroke();
    const sGrad = wCtx.createRadialGradient(satX - 4, satY - 4, 2, satX, satY, 15);
    sGrad.addColorStop(0, "#FEF08A");
    sGrad.addColorStop(1, "#F59E0B");
    wCtx.fillStyle = sGrad;
    wCtx.beginPath();
    wCtx.arc(satX, satY, 14, 0, Math.PI * 2);
    wCtx.fill();
    wCtx.restore();

    if (!isLanding) {{
      // 3-2) 붉은 줄무늬 화성
      const marsX = wrapX(ww * 0.42, ww + 320);
      const marsY = wh * 0.78;
      const mGrad = wCtx.createRadialGradient(marsX - 5, marsY - 5, 2, marsX, marsY, 18);
      mGrad.addColorStop(0, "#FDBA74");
      mGrad.addColorStop(0.6, "#FB7185");
      mGrad.addColorStop(1, "#BE123C");
      wCtx.fillStyle = mGrad;
      wCtx.beginPath();
      wCtx.arc(marsX, marsY, 16, 0, Math.PI * 2);
      wCtx.fill();

      // 3-3) 청록색 얼음 행성
      const nepX = wrapX(ww * 1.18, ww + 340);
      const nepY = wh * 0.24;
      const nGrad = wCtx.createRadialGradient(nepX - 4, nepY - 4, 2, nepX, nepY, 14);
      nGrad.addColorStop(0, "#A5F3FC");
      nGrad.addColorStop(0.65, "#0EA5B7");
      nGrad.addColorStop(1, "#1D4ED8");
      wCtx.fillStyle = nGrad;
      wCtx.beginPath();
      wCtx.arc(nepX, nepY, 13, 0, Math.PI * 2);
      wCtx.fill();
    }}

    // 3-4) 귀여운 보름달 (착륙 시 우측 상단 하늘에서 환하게 비춤!)
    const moonX = isLanding ? (ww * 0.87) : wrapX(ww * 0.14, ww + 280);
    const moonY = wh * 0.23;
    wCtx.fillStyle = "#FEF9C3";
    wCtx.beginPath();
    wCtx.arc(moonX, moonY, 13, 0, Math.PI * 2);
    wCtx.fill();
    wCtx.fillStyle = "rgba(180, 165, 110, 0.4)";
    wCtx.beginPath(); wCtx.arc(moonX - 4, moonY - 3, 3, 0, Math.PI * 2); wCtx.fill();
    wCtx.beginPath(); wCtx.arc(moonX + 4, moonY + 3, 2.2, 0, Math.PI * 2); wCtx.fill();

    // 4. 떨어지는 별똥별 / 혜성
    winComets.forEach(c => {{
      c.x += c.vx / ww;
      c.y += c.vy / wh;
      if (c.x < -0.15 || c.y > 1.15) {{
        c.x = 0.65 + Math.random() * 0.55;
        c.y = -0.05 + Math.random() * 0.35;
      }}
      const cx0 = c.x * ww, cy0 = c.y * wh;
      const g = wCtx.createLinearGradient(cx0, cy0, cx0 - c.vx * 8, cy0 - c.vy * 8);
      g.addColorStop(0, "rgba(254, 240, 138, 0.95)");
      g.addColorStop(0.5, "rgba(96, 219, 242, 0.45)");
      g.addColorStop(1, "rgba(124, 107, 240, 0)");
      wCtx.strokeStyle = g;
      wCtx.lineWidth = 2.2;
      wCtx.beginPath();
      wCtx.moveTo(cx0, cy0);
      wCtx.lineTo(cx0 - c.vx * 8, cy0 - c.vy * 8);
      wCtx.stroke();
    }});

    // 5. 신비한 외계 행성 지면 등장 (Act 3 & 4!)
    const landEase = 1 - Math.pow(1 - landT, 3);
    const planetTopY = wh + 40 - landEase * 76; // 최종 y = wh - 36
    if (isLanding) {{
      // 보라-민트 외계 행성 언덕
      const pGrad = wCtx.createLinearGradient(0, planetTopY - 10, 0, wh + 10);
      pGrad.addColorStop(0, "#7C6BF0");
      pGrad.addColorStop(0.45, "#4C1D95");
      pGrad.addColorStop(1, "#1E1B4B");
      wCtx.fillStyle = pGrad;
      wCtx.beginPath();
      wCtx.moveTo(-10, wh + 10);
      wCtx.lineTo(-10, planetTopY + 14);
      wCtx.quadraticCurveTo(ww * 0.5, planetTopY - 18, ww + 10, planetTopY + 14);
      wCtx.lineTo(ww + 10, wh + 10);
      wCtx.closePath();
      wCtx.fill();

      // 행성 표면 빛나는 분화구 & 크리스탈
      wCtx.fillStyle = "rgba(96, 219, 242, 0.35)";
      wCtx.beginPath(); wCtx.ellipse(ww * 0.20, planetTopY + 18, 18, 5, 0, 0, Math.PI * 2); wCtx.fill();
      wCtx.beginPath(); wCtx.ellipse(ww * 0.80, planetTopY + 16, 15, 4.5, 0, 0, Math.PI * 2); wCtx.fill();

      // 빛나는 우주 크리스탈 (좌측 끝)
      wCtx.fillStyle = "#60DBF2";
      wCtx.beginPath();
      wCtx.moveTo(ww * 0.10, planetTopY + 12);
      wCtx.lineTo(ww * 0.12, planetTopY - 6);
      wCtx.lineTo(ww * 0.14, planetTopY + 12);
      wCtx.closePath();
      wCtx.fill();
      wCtx.fillStyle = "#A7F3D0";
      wCtx.beginPath();
      wCtx.moveTo(ww * 0.135, planetTopY + 14);
      wCtx.lineTo(ww * 0.15, planetTopY + 1);
      wCtx.lineTo(ww * 0.165, planetTopY + 14);
      wCtx.closePath();
      wCtx.fill();

      // 행성 우측에 착륙해 있는 외계인 꼬마 UFO!
      const ufoX = ww * 0.84;
      const ufoY = planetTopY + 1;
      wCtx.save();
      wCtx.translate(ufoX, ufoY);
      wCtx.fillStyle = "#60DBF2";
      wCtx.beginPath(); wCtx.arc(0, -5, 9, Math.PI, 0); wCtx.fill();
      wCtx.fillStyle = "#C4B5FD";
      wCtx.beginPath(); wCtx.ellipse(0, -1, 19, 6, 0, 0, Math.PI * 2); wCtx.fill();
      for (let li = -1; li <= 1; li++) {{
        wCtx.fillStyle = (Math.floor(winCinemaFrame / 10) + li) % 2 === 0 ? "#FEF08A" : "#2EC486";
        wCtx.beginPath(); wCtx.arc(li * 8, 0, 2.2, 0, Math.PI * 2); wCtx.fill();
      }}
      wCtx.restore();
    }}

    // 상단 상태 배지 업데이트
    const pillEl = document.getElementById("winStagePill");
    if (pillEl) {{
      if (!isSep) pillEl.textContent = "🚀 1단 부스터 추진 중!";
      else if (!isLanding) pillEl.textContent = "⚡ 2단 로켓 분리! 이온 엔진 점화!";
      else if (!isMeet) pillEl.textContent = "🪐 신비한 외계 행성에 착륙 중!";
      else pillEl.textContent = "👽 외계인 친구를 만났어요!!";
    }}

    // 6. 우주선 위치 & 각도 계산 (비행 -> 2단 분리 -> 행성 착륙!)
    let craftX, craftY, craftRot;
    const scale = 0.58;
    if (!isSep) {{
      const p1 = winCinemaFrame / F_SEP;
      craftX = ww * 0.18 + p1 * ww * 0.28;
      craftY = wh * 0.54 + Math.sin(winCinemaFrame * 0.08) * 5;
      craftRot = Math.PI / 2 - 0.08;
    }} else if (!isLanding) {{
      craftX = ww * 0.46 + Math.min(ww * 0.14, sepT * ww * 0.20);
      craftY = wh * 0.52 + Math.sin(winCinemaFrame * 0.08) * 5;
      craftRot = Math.PI / 2 - 0.08;
    }} else {{
      // 좌측 행성 언덕 (ww * 0.34, planetTopY - 12) 위로 멋지게 세워 착륙!
      const startX = ww * 0.60;
      const endX = ww * 0.34;
      const startY = wh * 0.50;
      const endY = (wh - 36) - 18;
      craftX = startX + (endX - startX) * landEase;
      craftY = startY + (endY - startY) * landEase - Math.sin(landT * Math.PI) * 14;
      craftRot = (Math.PI / 2 - 0.08) * (1 - landEase);
    }}

    // 분리 순간 스파크 생성
    if (isSep && !winSepBurstDone) {{
      winSepBurstDone = true;
      for (let i = 0; i < 20; i++) {{
        const a = (Math.PI * 2 * i) / 20;
        const sp = 1.4 + Math.random() * 2.8;
        winParticles.push({{
          x: craftX - 18,
          y: craftY,
          vx: Math.cos(a) * sp,
          vy: Math.sin(a) * sp,
          r: 2 + Math.random() * 2.8,
          life: 1,
          decay: 0.028,
          color: i % 2 === 0 ? "#60DBF2" : "#FEF08A",
        }});
      }}
    }}

    // 외계인 만남 순간 인사 효과음 + 축하 반짝이!
    if (isMeet && !winAlienGreeted) {{
      winAlienGreeted = true;
      sfxAlienGreet();
      for (let i = 0; i < 24; i++) {{
        const a = (Math.PI * 2 * i) / 24;
        const sp = 1.2 + Math.random() * 2.6;
        winParticles.push({{
          x: ww * 0.52,
          y: wh * 0.45,
          vx: Math.cos(a) * sp,
          vy: Math.sin(a) * sp,
          r: 2.2 + Math.random() * 2.6,
          life: 1,
          decay: 0.02,
          color: i % 3 === 0 ? "#FEF08A" : (i % 3 === 1 ? "#6EE7B7" : "#60DBF2"),
        }});
      }}
    }}

    // 비행/착륙 중 엔진 파티클 (착륙 완료 후엔 꺼짐!)
    if (!isMeet && winCinemaFrame % 2 === 0) {{
      if (isLanding) {{
        winParticles.push({{
          x: craftX + (Math.random() - 0.5) * 8,
          y: craftY + 24,
          vx: (Math.random() - 0.5) * 1.4,
          vy: 1.6 + Math.random() * 1.4,
          r: 3 + Math.random() * 3.5,
          life: 1,
          decay: 0.05,
          color: "#60DBF2",
        }});
      }} else {{
        winParticles.push({{
          x: craftX - (isSep ? 22 : 42),
          y: craftY + (Math.random() - 0.5) * 6,
          vx: -2.6 - Math.random() * 2.2,
          vy: (Math.random() - 0.5) * 0.9,
          r: 3 + Math.random() * 4,
          life: 1,
          decay: 0.04,
          color: isSep ? (Math.random() < 0.5 ? "#60DBF2" : "#C4B5FD") : (Math.random() < 0.5 ? "#FEF08A" : "#FF9F2E"),
        }});
      }}
    }}

    // 엔딩 후 반짝이는 축하 하트/별빛 파티클
    if (isMeet && winCinemaFrame % 24 === 0) {{
      winParticles.push({{
        x: ww * (0.44 + Math.random() * 0.22),
        y: wh * 0.62,
        vx: (Math.random() - 0.5) * 0.6,
        vy: -0.9 - Math.random() * 0.7,
        r: 3.2,
        life: 1,
        decay: 0.015,
        color: Math.random() < 0.5 ? "#FEF08A" : "#F472B6",
      }});
    }}

    for (let i = winParticles.length - 1; i >= 0; i--) {{
      const p = winParticles[i];
      p.x += p.vx;
      p.y += p.vy;
      p.life -= p.decay;
      if (p.life <= 0) {{ winParticles.splice(i, 1); continue; }}
      wCtx.save();
      wCtx.globalAlpha = Math.max(0, p.life);
      wCtx.fillStyle = p.color;
      wCtx.beginPath();
      wCtx.arc(p.x, p.y, p.r * p.life, 0, Math.PI * 2);
      wCtx.fill();
      wCtx.restore();
    }}

    // 1단 부스터 (분리 전: 붙어서 비행 / 분리 후: 뒤로 회전하며 사라짐)
    if (!isSep) {{
      wCtx.save();
      wCtx.translate(craftX, craftY);
      wCtx.rotate(craftRot);
      wCtx.scale(scale, scale);
      wCtx.translate(0, 56);
      drawStage1Booster(wCtx, 1.0);
      wCtx.restore();
    }} else if (sepT < 0.88) {{
      const bx = craftX - 18 - sepT * 175;
      const by = craftY + sepT * sepT * 75;
      wCtx.save();
      wCtx.globalAlpha = Math.max(0, 1 - sepT * 1.15);
      wCtx.translate(bx, by);
      wCtx.rotate(Math.PI / 2 - 0.08 - sepT * 2.8);
      wCtx.scale(scale, scale);
      wCtx.translate(0, 56);
      drawStage1Booster(wCtx, Math.max(0, 0.5 - sepT * 1.8));
      wCtx.restore();
    }}

    // 2단 우주선 본체 (착륙 시 착륙 다리 전개 + 엔진 정지!)
    wCtx.save();
    wCtx.translate(craftX, craftY);
    wCtx.rotate(craftRot);
    wCtx.scale(scale, scale);
    if (isLanding) {{
      // 착륙 다리 2개
      wCtx.strokeStyle = "#CBD5E1";
      wCtx.lineWidth = 4;
      wCtx.beginPath(); wCtx.moveTo(-20, 16); wCtx.lineTo(-34, 34); wCtx.stroke();
      wCtx.beginPath(); wCtx.moveTo(20, 16); wCtx.lineTo(34, 34); wCtx.stroke();
    }}
    wCtx.translate(0, 56);
    drawStage2Craft(wCtx, 1.0, isSep && !isMeet);
    wCtx.restore();

    // 분리 충격파 링 & 텍스트 플래시
    if (isSep && sepT < 0.25) {{
      const fa = 1 - sepT / 0.25;
      wCtx.save();
      wCtx.globalAlpha = fa;
      wCtx.strokeStyle = "#60DBF2";
      wCtx.lineWidth = 3;
      wCtx.beginPath();
      wCtx.arc(craftX - 16, craftY, 10 + (1 - fa) * 38, 0, Math.PI * 2);
      wCtx.stroke();
      wCtx.fillStyle = "#FEF08A";
      wCtx.font = "900 13px Pretendard, sans-serif";
      wCtx.textAlign = "center";
      wCtx.fillText("⚡ 2단 분리!", craftX, craftY - 34);
      wCtx.restore();
    }}

    // 7. 대망의 엔딩: 귀여운 외계인 친구 등장 & 인사 말풍선!!
    if (isLanding && landT > 0.35) {{
      const popT = Math.min(1, (landT - 0.35) / 0.65);
      const easePop = 1 - Math.pow(1 - popT, 3);
      const alienTargetX = ww * 0.62;
      const alienX = ww * 0.82 - (ww * 0.82 - alienTargetX) * easePop;
      const alienY = planetTopY - 12;
      drawFriendlyAlien(wCtx, alienX, alienY, winCinemaFrame);

      if (isMeet) {{
        // 외계인 말풍선!
        const msg = Math.floor(meetF / 120) % 2 === 0
          ? "안녕! 구구단 천재! 👋"
          : "우주에 온 걸 환영해! ⭐";
        const bx = alienX;
        const by = alienY - 52;
        const bw = 152, bh = 28;
        wCtx.save();
        wCtx.fillStyle = "rgba(255, 255, 255, 0.96)";
        wCtx.strokeStyle = "#6EE7B7";
        wCtx.lineWidth = 2;
        wCtx.beginPath();
        wCtx.roundRect(bx - bw / 2, by - bh / 2, bw, bh, 12);
        wCtx.fill();
        wCtx.stroke();
        // 말풍선 꼬리
        wCtx.beginPath();
        wCtx.moveTo(bx - 5, by + bh / 2 - 1);
        wCtx.lineTo(bx, by + bh / 2 + 7);
        wCtx.lineTo(bx + 6, by + bh / 2 - 1);
        wCtx.closePath();
        wCtx.fill();

        wCtx.fillStyle = "#0F2937";
        wCtx.font = "900 12px Pretendard, sans-serif";
        wCtx.textAlign = "center";
        wCtx.textBaseline = "middle";
        wCtx.fillText(msg, bx, by + 0.5);
        wCtx.restore();
      }}
    }}
  }}

  function lerpColor(a, b, t) {{
    const p = Math.max(0, Math.min(1, t));
    const r = Math.round(a[0] + (b[0] - a[0]) * p);
    const g = Math.round(a[1] + (b[1] - a[1]) * p);
    const bl = Math.round(a[2] + (b[2] - a[2]) * p);
    return `rgb(${{r}},${{g}},${{bl}})`;
  }}

  function tick() {{
    frame += 1;
    const fuelRatio = Math.min(1, stars / TARGET_STARS);

    if (launchFailed) {{
      failProgress = Math.min(1, failProgress + 0.0085);
      rocketShake = failProgress < 0.42 ? 5.0 : (failProgress < 0.80 ? 1.5 : 0);
    }} else if (launchActive) {{
      launchProgress = Math.min(1, launchProgress + 0.0085);
      cameraY = launchProgress * 950;
      rocketShake = launchProgress < 0.35 ? 4.5 : (launchProgress < 0.7 ? 1.8 : 0.4);

      // 발사 도중 2단 분리 트리거!
      if (!stage2Separated && launchProgress >= 0.44) {{
        stage2Separated = true;
        stage2SepFlash = 1.0;
        sfxStageSeparate();
        spawnSparkBurst(cw * 0.5, getRocketScreenY() - 38, "#60DBF2", 24);
      }}
      if (stage2Separated) {{
        boosterY += 2.6 + boosterY * 0.02;
        boosterX -= 0.45;
        boosterRot -= 0.032;
        if (stage2SepFlash > 0) stage2SepFlash = Math.max(0, stage2SepFlash - 0.02);
      }}

      if (launchProgress > 0.72 && frame % 26 === 0) {{
        const fx = 45 + Math.random() * (cw - 90);
        const fy = 60 + Math.random() * (ch * 0.45);
        spawnSparkBurst(fx, fy, "#FEF08A", 22);
      }}
    }} else {{
      rocketShake = fuelRatio > 0.65 ? (fuelRatio - 0.55) * 4.5 : 0;
    }}

    const spaceMix = Math.min(1, fuelRatio * 0.35 + launchProgress * 0.9);
    const topCol = lerpColor([14, 116, 144], [8, 12, 34], spaceMix);
    const midCol = lerpColor([56, 189, 248], [26, 20, 74], spaceMix);
    const botCol = lerpColor([186, 242, 248], [15, 41, 68], spaceMix);

    const skyGrad = ctx.createLinearGradient(0, 0, 0, ch);
    skyGrad.addColorStop(0, topCol);
    skyGrad.addColorStop(0.55, midCol);
    skyGrad.addColorStop(1, botCol);
    ctx.fillStyle = skyGrad;
    ctx.fillRect(0, 0, cw, ch);

    if (spaceMix > 0.25) {{
      ctx.save();
      ctx.globalAlpha = (spaceMix - 0.25) * 0.48;
      const neb1 = ctx.createRadialGradient(cw * 0.22, ch * 0.26, 10, cw * 0.22, ch * 0.26, 145);
      neb1.addColorStop(0, "#7C6BF0");
      neb1.addColorStop(1, "transparent");
      ctx.fillStyle = neb1;
      ctx.fillRect(0, 0, cw, ch);

      const neb2 = ctx.createRadialGradient(cw * 0.8, ch * 0.52, 10, cw * 0.8, ch * 0.52, 135);
      neb2.addColorStop(0, "#0EA5B7");
      neb2.addColorStop(1, "transparent");
      ctx.fillStyle = neb2;
      ctx.fillRect(0, 0, cw, ch);

      const neb3 = ctx.createRadialGradient(cw * 0.5, ch * 0.14, 8, cw * 0.5, ch * 0.14, 110);
      neb3.addColorStop(0, "rgba(255, 159, 46, 0.55)");
      neb3.addColorStop(1, "transparent");
      ctx.fillStyle = neb3;
      ctx.fillRect(0, 0, cw, ch);
      ctx.restore();
    }}

    const starVis = Math.min(1, 0.25 + spaceMix * 0.95);
    bgStars.forEach(s => {{
      s.tw += s.spd;
      if (launchFailed) {{
      failProgress = Math.min(1, failProgress + 0.0085);
      rocketShake = failProgress < 0.42 ? 5.0 : (failProgress < 0.80 ? 1.5 : 0);
    }} else if (launchActive) {{
        s.y += 0.008 + launchProgress * (stage2Separated ? 0.018 : 0.012);
        if (s.y > 1.05) {{ s.y = -0.05; s.x = Math.random(); }}
      }}
      const alpha = starVis * (0.45 + 0.55 * Math.sin(s.tw));
      ctx.fillStyle = `rgba(255, 255, 240, ${{alpha.toFixed(2)}})`;
      ctx.beginPath();
      ctx.arc(s.x * cw, s.y * ch, s.r, 0, Math.PI * 2);
      ctx.fill();
    }});

    // 좌측 캔버스 심우주 천체 (토성 + 달 + 화성 + 혜성 + 지구)
    if (launchProgress > 0.26) {{
      const pAlpha = Math.min(1, (launchProgress - 0.26) * 2.2);
      ctx.save();
      ctx.globalAlpha = pAlpha;

      const sx = cw * 0.22;
      const sy = ch * 0.21 + (1 - launchProgress) * 90;
      ctx.strokeStyle = "rgba(254, 240, 138, 0.72)";
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.ellipse(sx, sy, 36, 10, -0.28, 0, Math.PI * 2);
      ctx.stroke();
      const satGrad = ctx.createRadialGradient(sx - 6, sy - 6, 3, sx, sy, 20);
      satGrad.addColorStop(0, "#FDE68A");
      satGrad.addColorStop(1, "#F59E0B");
      ctx.fillStyle = satGrad;
      ctx.beginPath();
      ctx.arc(sx, sy, 18, 0, Math.PI * 2);
      ctx.fill();

      const mx = cw * 0.80;
      const my = ch * 0.18 + (1 - launchProgress) * 110;
      ctx.fillStyle = "#FEF9C3";
      ctx.beginPath();
      ctx.arc(mx, my, 20, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "rgba(180, 170, 120, 0.35)";
      ctx.beginPath(); ctx.arc(mx - 6, my - 4, 4.5, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.arc(mx + 6, my + 5, 3.2, 0, Math.PI * 2); ctx.fill();

      // 붉은 화성 (우측 중단)
      if (launchProgress > 0.45) {{
        const rx2 = cw * 0.83;
        const ry2 = ch * 0.62 + (1 - launchProgress) * 70;
        const mG = ctx.createRadialGradient(rx2 - 4, ry2 - 4, 2, rx2, ry2, 15);
        mG.addColorStop(0, "#FDBA74");
        mG.addColorStop(1, "#E11D48");
        ctx.fillStyle = mG;
        ctx.beginPath();
        ctx.arc(rx2, ry2, 13, 0, Math.PI * 2);
        ctx.fill();
      }}

      // 혜성 별똥별
      leftComets.forEach(c => {{
        c.x += c.vx / cw;
        c.y += c.vy / ch;
        if (c.x < -0.2 || c.y > 1.2) {{
          c.x = 0.5 + Math.random() * 0.7;
          c.y = -0.1 - Math.random() * 0.2;
        }}
        const cx0 = c.x * cw, cy0 = c.y * ch;
        const cg = ctx.createLinearGradient(cx0, cy0, cx0 - c.vx * 10, cy0 - c.vy * 10);
        cg.addColorStop(0, "rgba(254, 240, 138, 0.9)");
        cg.addColorStop(1, "rgba(96, 219, 242, 0)");
        ctx.strokeStyle = cg;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(cx0, cy0);
        ctx.lineTo(cx0 - c.vx * 10, cy0 - c.vy * 10);
        ctx.stroke();
      }});

      if (launchProgress > 0.55) {{
        const ey = ch + 95 - (launchProgress - 0.55) * 80;
        const eGrad = ctx.createRadialGradient(cw * 0.5, ey - 20, 15, cw * 0.5, ey, 140);
        eGrad.addColorStop(0, "#60DBF2");
        eGrad.addColorStop(0.55, "#0EA5B7");
        eGrad.addColorStop(1, "#0B4F6C");
        ctx.fillStyle = eGrad;
        ctx.beginPath();
        ctx.arc(cw * 0.5, ey + 45, 135, 0, Math.PI * 2);
        ctx.fill();
      }}
      ctx.restore();
    }}

    const cloudOffset = cameraY * 0.9;
    if (cloudOffset < ch + 180) {{
      ctx.save();
      ctx.fillStyle = "rgba(255, 255, 255, 0.72)";
      clouds.forEach(c => {{
        c.x += c.spd;
        if (c.x > 1.25) c.x = -0.25;
        const x = c.x * cw;
        const y = c.y * ch + cloudOffset;
        ctx.beginPath();
        ctx.arc(x, y, c.w * 0.28, 0, Math.PI * 2);
        ctx.arc(x + c.w * 0.24, y - 6, c.w * 0.32, 0, Math.PI * 2);
        ctx.arc(x + c.w * 0.5, y, c.w * 0.26, 0, Math.PI * 2);
        ctx.fill();
      }});
      ctx.restore();
    }}

    const groundY = ch - 72 + cameraY;
    if (groundY < ch + 140) {{
      const hillGrad = ctx.createLinearGradient(0, groundY - 12, 0, groundY + 90);
      hillGrad.addColorStop(0, "#2EC486");
      hillGrad.addColorStop(1, "#0D9488");
      ctx.fillStyle = hillGrad;
      ctx.beginPath();
      ctx.moveTo(0, groundY + 14);
      ctx.quadraticCurveTo(cw * 0.25, groundY - 18, cw * 0.55, groundY + 6);
      ctx.quadraticCurveTo(cw * 0.82, groundY - 14, cw, groundY + 10);
      ctx.lineTo(cw, groundY + 120);
      ctx.lineTo(0, groundY + 120);
      ctx.closePath();
      ctx.fill();

      ctx.fillStyle = "#334155";
      ctx.fillRect(cw * 0.5 - 64, groundY, 128, 16);
      ctx.fillStyle = "#FACC15";
      for (let i = 0; i < 5; i++) {{
        ctx.fillRect(cw * 0.5 - 56 + i * 24, groundY + 12, 12, 4);
      }}

      ctx.strokeStyle = "#94A3B8";
      ctx.lineWidth = 3;
      const tx = cw * 0.5 - 52;
      ctx.strokeRect(tx, groundY - 110, 14, 110);
      for (let y = groundY - 100; y < groundY; y += 22) {{
        ctx.beginPath();
        ctx.moveTo(tx, y);
        ctx.lineTo(tx + 14, y + 22);
        ctx.stroke();
      }}
      ctx.strokeStyle = "#CBD5E1";
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(tx + 14, groundY - 64);
      if (launchFailed) {{
      failProgress = Math.min(1, failProgress + 0.0085);
      rocketShake = failProgress < 0.42 ? 5.0 : (failProgress < 0.80 ? 1.5 : 0);
    }} else if (launchActive) {{
        ctx.lineTo(tx + 24, groundY - 90);
      }} else {{
        ctx.lineTo(tx + 34, groundY - 64);
      }}
      ctx.stroke();
    }}

    const rx = cw * 0.5;
    const ry = getRocketScreenY();
    if (launchFailed) {{
      if ((failProgress < 0.55 && frame % 3 === 0) || (failProgress >= 0.78 && frame % 12 === 0)) {{
        spawnGraySmoke(rx, ry + 6, failProgress < 0.55 ? 3 : 1);
      }}
    }} else if (launchActive && frame % 2 === 0) {{
      if (stage2Separated) {{
        spawnExhaust(rx, ry - 26, 0.95, true);
      }} else {{
        spawnExhaust(rx, ry + 10, 1.3, false);
      }}
    }} else if (fuelRatio > 0.2 && frame % 4 === 0) {{
      spawnExhaust(rx, ry + 10, fuelRatio * 0.55, false);
    }}

    for (let i = particles.length - 1; i >= 0; i--) {{
      const p = particles[i];
      p.x += p.vx;
      p.y += p.vy;
      p.life -= p.decay;
      if (p.life <= 0) {{
        particles.splice(i, 1);
        continue;
      }}
      ctx.save();
      ctx.globalAlpha = Math.max(0, p.life);
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r * (p.kind === "smoke" ? (1.4 - p.life * 0.5) : p.life), 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }}

    drawRocket(rx, ry, fuelRatio);

    for (let i = flyingStars.length - 1; i >= 0; i--) {{
      const fs = flyingStars[i];
      fs.t += 0.055;
      const t = Math.min(1, fs.t);
      const ease = 1 - Math.pow(1 - t, 3);
      const x = fs.sx + (fs.tx - fs.sx) * ease;
      const y = fs.sy + (fs.ty - fs.sy) * ease - Math.sin(t * Math.PI) * 58;
      drawStarShape(x, y, 13 * (1 - t * 0.3), "#FEF08A");
      if (fs.t >= 1) {{
        spawnSparkBurst(fs.tx, fs.ty, "#FACC15", 16);
        flyingStars.splice(i, 1);
      }}
    }}

    const barX = 14, barY = 56, barH = Math.min(240, ch - 130);
    ctx.fillStyle = "rgba(15, 41, 55, 0.58)";
    ctx.beginPath();
    ctx.roundRect(barX, barY, 14, barH, 8);
    ctx.fill();
    const fillH = Math.round(barH * fuelRatio);
    if (fillH > 0) {{
      const fGrad = ctx.createLinearGradient(0, barY + barH, 0, barY);
      fGrad.addColorStop(0, "#0EA5B7");
      fGrad.addColorStop(0.5, "#2EC486");
      fGrad.addColorStop(1, "#FACC15");
      ctx.fillStyle = fGrad;
      ctx.beginPath();
      ctx.roundRect(barX + 2, barY + barH - fillH + 2, 10, Math.max(4, fillH - 4), 6);
      ctx.fill();
    }}

    renderWinCinema();
    requestAnimationFrame(tick);
  }}

  function syncFrameHeight() {{
    try {{
      const shell = document.querySelector(".gugu-shell");
      if (!shell) return;
      const h = Math.ceil(shell.getBoundingClientRect().height + 16);
      if (window.frameElement && h > 200) {{
        window.frameElement.style.height = h + "px";
        window.frameElement.setAttribute("height", String(h));
        window.frameElement.setAttribute("scrolling", "no");
      }}
    }} catch (e) {{}}
  }}
  if (typeof ResizeObserver !== "undefined") {{
    const _ro = new ResizeObserver(() => syncFrameHeight());
    const _sh = document.querySelector(".gugu-shell");
    if (_sh) _ro.observe(_sh);
  }}
  if (typeof MutationObserver !== "undefined") {{
    const _mo = new MutationObserver(() => requestAnimationFrame(syncFrameHeight));
    const _sh = document.querySelector(".gugu-shell");
    if (_sh) _mo.observe(_sh, {{ childList: true, subtree: true, attributes: true }});
  }}
  window.addEventListener("resize", syncFrameHeight);

  refillBag();
  refreshStarRack();
  nextQuestion();
  syncFrameHeight();
  setTimeout(syncFrameHeight, 120);
  setTimeout(syncFrameHeight, 400);
  requestAnimationFrame(tick);
}})();
</script>
</body>
</html>"""


def _launch_gugudan(dans, target_stars=SINGLE_TARGET_STARS):
    """선택한 단 목록과 문제 수로 구구단 게임을 즉시 실행합니다."""
    st.session_state.gugudan_selected_dans = list(dans)
    st.session_state.gugudan_target_stars = int(target_stars)
    st.session_state.gugudan_uid = hashlib.md5(f"{dans}_{target_stars}_{datetime.now().timestamp()}".encode()).hexdigest()[:10]
    st.session_state.gugudan_active = True
    st.rerun()


@st.dialog("📖 2~9단 전체 구구단 표", width="large")
def _show_gugudan_table_modal():
    """2단~9단 구구단을 한눈에 보고 외울 수 있는 팝업 화면."""
    dan_palettes = [
        ("#0EA5B7", "#E6F9FB", "#B4ECF2"),  # 2단
        ("#2EC486", "#ECFDF5", "#A7F3D0"),  # 3단
        ("#7C6BF0", "#F3F0FF", "#D9D2FF"),  # 4단
        ("#FF9F2E", "#FFF7ED", "#FED7AA"),  # 5단
        ("#0EA5B7", "#E6F9FB", "#B4ECF2"),  # 6단
        ("#2EC486", "#ECFDF5", "#A7F3D0"),  # 7단
        ("#7C6BF0", "#F3F0FF", "#D9D2FF"),  # 8단
        ("#FF9F2E", "#FFF7ED", "#FED7AA"),  # 9단
    ]
    cards_html = []
    for idx, d in enumerate(range(2, 10)):
        accent, soft_bg, border_c = dan_palettes[idx]
        rows = "".join(
            f"<div style='display:flex;justify-content:space-between;padding:3px 6px;border-radius:7px;"
            f"background:{'rgba(255,255,255,0.85)' if b % 2 == 1 else 'transparent'};font-size:0.98rem;'>"
            f"<span style='color:#334155;font-weight:700;'>{d} × {b} =</span>"
            f"<span style='color:{accent};font-weight:900;'>{d * b}</span>"
            f"</div>"
            for b in range(1, 10)
        )
        cards_html.append(
            f"<div style='background:{soft_bg};border:2px solid {border_c};border-radius:16px;padding:12px 12px 10px 12px;'>"
            f"<div style='text-align:center;background:{accent};color:#FFFFFF;font-weight:900;font-size:1.05rem;"
            f"border-radius:10px;padding:5px 0;margin-bottom:8px;letter-spacing:0.3px;'>{d}단</div>"
            f"{rows}"
            f"</div>"
        )

    st.markdown(
        f"""
        <style>
        .gugu-table-grid {{
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 12px;
            margin-bottom: 10px;
        }}
        @media (max-width: 760px) {{
            .gugu-table-grid {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }}
        }}
        </style>
        <div class="gugu-table-grid">{''.join(cards_html)}</div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("✅ 닫기", type="primary", use_container_width=True, key="gugu_table_close_btn"):
        st.rerun()


def render_gugudan_game_page():
    """🚀 PANGO 구구단 우주 탐험대 (빠르게 시작 / 한 단만 골라서 즉시 실행)."""
    st.markdown(
        """
        <style>
        div[data-testid="stElementContainer"]:has(input[aria-label="GUGUDAN_NAV_RECEIVER"]),
        div[data-testid="stTextInput"]:has(input[aria-label="GUGUDAN_NAV_RECEIVER"]) {
            position: absolute !important;
            opacity: 0 !important;
            width: 1px !important;
            height: 1px !important;
            overflow: hidden !important;
            left: -9999px !important;
            margin: 0 !important;
            padding: 0 !important;
            height: 0 !important;
        }
        /* 쉬운 단 (2~9단) 컬러: Pango Cyan-Mint */
        .st-key-gugu_quick_easy div.stButton > button,
        .st-key-gugu_quick_easy div.stButton > button[kind="secondary"] {
            background: linear-gradient(135deg, #0EA5B7 0%, #2EC486 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            height: 62px !important;
            font-size: 1.12rem !important;
            font-weight: 900 !important;
            box-shadow: 0 6px 16px rgba(14, 165, 183, 0.28) !important;
        }
        .st-key-gugu_quick_easy div.stButton > button *,
        .st-key-gugu_quick_easy div.stButton > button:hover,
        .st-key-gugu_quick_easy div.stButton > button[kind="secondary"]:hover,
        .st-key-gugu_quick_easy div.stButton > button:hover *,
        .st-key-gugu_quick_easy div.stButton > button[kind="secondary"]:hover * {
            color: #FFFFFF !important;
        }
        .st-key-gugu_quick_easy div.stButton > button:hover,
        .st-key-gugu_quick_easy div.stButton > button[kind="secondary"]:hover {
            background: linear-gradient(135deg, #0B8496 0%, #22B076 100%) !important;
            transform: translateY(-2px) !important;
        }
        /* 도전 단 (10~19단) 컬러: Horn Violet */
        .st-key-gugu_quick_hard div.stButton > button,
        .st-key-gugu_quick_hard div.stButton > button[kind="secondary"] {
            background: linear-gradient(135deg, #7C6BF0 0%, #9F67FF 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            height: 62px !important;
            font-size: 1.12rem !important;
            font-weight: 900 !important;
            box-shadow: 0 6px 16px rgba(124, 107, 240, 0.28) !important;
        }
        .st-key-gugu_quick_hard div.stButton > button *,
        .st-key-gugu_quick_hard div.stButton > button:hover,
        .st-key-gugu_quick_hard div.stButton > button[kind="secondary"]:hover,
        .st-key-gugu_quick_hard div.stButton > button:hover *,
        .st-key-gugu_quick_hard div.stButton > button[kind="secondary"]:hover * {
            color: #FFFFFF !important;
        }
        .st-key-gugu_quick_hard div.stButton > button:hover,
        .st-key-gugu_quick_hard div.stButton > button[kind="secondary"]:hover {
            background: linear-gradient(135deg, #6855E0 0%, #8B4FF5 100%) !important;
            transform: translateY(-2px) !important;
        }
        /* 한 단만 골라서 — 2단~9단 (시안-민트 계열) */
        .st-key-gugu_easy_grid div.stButton > button,
        .st-key-gugu_easy_grid div.stButton > button[kind="secondary"] {
            background: linear-gradient(180deg, #FFFFFF 0%, #E6F9FB 100%) !important;
            color: #0B8496 !important;
            border: 2px solid #8CE0EC !important;
            height: 54px !important;
            font-size: 1.06rem !important;
            font-weight: 900 !important;
            box-shadow: 0 3px 10px rgba(14, 165, 183, 0.10) !important;
        }
        .st-key-gugu_easy_grid div.stButton > button:hover,
        .st-key-gugu_easy_grid div.stButton > button[kind="secondary"]:hover {
            background: linear-gradient(135deg, #0EA5B7 0%, #2EC486 100%) !important;
            color: #FFFFFF !important;
            border-color: #0EA5B7 !important;
        }
        .st-key-gugu_easy_grid div.stButton > button:hover *,
        .st-key-gugu_easy_grid div.stButton > button[kind="secondary"]:hover * {
            color: #FFFFFF !important;
        }
        /* 한 단만 골라서 — 10단~19단 (바이올렛-퍼플 계열) */
        .st-key-gugu_hard_grid div.stButton > button,
        .st-key-gugu_hard_grid div.stButton > button[kind="secondary"] {
            background: linear-gradient(180deg, #FFFFFF 0%, #F3F0FF 100%) !important;
            color: #5E4CD8 !important;
            border: 2px solid #C8BEFF !important;
            height: 54px !important;
            font-size: 1.06rem !important;
            font-weight: 900 !important;
            box-shadow: 0 3px 10px rgba(124, 107, 240, 0.10) !important;
        }
        .st-key-gugu_hard_grid div.stButton > button:hover,
        .st-key-gugu_hard_grid div.stButton > button[kind="secondary"]:hover {
            background: linear-gradient(135deg, #7C6BF0 0%, #9F67FF 100%) !important;
            color: #FFFFFF !important;
            border-color: #7C6BF0 !important;
        }
        .st-key-gugu_hard_grid div.stButton > button:hover *,
        .st-key-gugu_hard_grid div.stButton > button[kind="secondary"]:hover * {
            color: #FFFFFF !important;
        }
        /* 전체 구구단 표 보기 버튼 */
        .st-key-gugu_table_btn_wrap div.stButton > button,
        .st-key-gugu_table_btn_wrap div.stButton > button[kind="secondary"] {
            background: linear-gradient(135deg, #FFF7ED 0%, #FFEDD5 100%) !important;
            color: #C25E00 !important;
            border: 2px solid #FDBA74 !important;
            height: 52px !important;
            font-size: 1.02rem !important;
            font-weight: 900 !important;
        }
        .st-key-gugu_table_btn_wrap div.stButton > button:hover,
        .st-key-gugu_table_btn_wrap div.stButton > button[kind="secondary"]:hover {
            background: linear-gradient(135deg, #FF9F2E 0%, #F97316 100%) !important;
            color: #FFFFFF !important;
            border-color: #F97316 !important;
        }
        .st-key-gugu_table_btn_wrap div.stButton > button:hover *,
        .st-key-gugu_table_btn_wrap div.stButton > button[kind="secondary"]:hover * {
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("🚀 PANGO 구구단 우주 탐험대")

    # ── 종료 화면 / HUD '다른 단 고르기' 네비게이션 브릿지 ──
    nav_raw = st.text_input(
        "GUGUDAN_NAV_RECEIVER",
        value="",
        key="gugudan_nav_bridge",
        label_visibility="collapsed",
    )
    if nav_raw and nav_raw.startswith("back_") and nav_raw != st.session_state.get("gugudan_last_nav"):
        st.session_state.gugudan_last_nav = nav_raw
        st.session_state.gugudan_active = False
        st.rerun()

    # ── 본 게임 화면 ──
    if st.session_state.get("gugudan_active", False):
        sel_dans = st.session_state.get("gugudan_selected_dans") or list(range(2, 10))
        uid = st.session_state.get("gugudan_uid", "g1")
        target_stars = int(st.session_state.get("gugudan_target_stars", TARGET_STARS))

        html_code = _build_gugudan_html(sel_dans, uid, target_stars=target_stars)
        components.html(html_code, height=700, scrolling=False)
        return

    # ── 선택 화면 (로비): 누르면 즉시 게임 시작! ──
    st.markdown("### ⚡ 빠르게 시작")
    q_col1, q_col2 = st.columns(2)
    with q_col1:
        with st.container(key="gugu_quick_easy"):
            if st.button("🌱 쉬운 단 (2~9단)", use_container_width=True, key="gugu_start_easy"):
                _launch_gugudan(list(range(2, 10)), target_stars=QUICK_TARGET_STARS)
    with q_col2:
        with st.container(key="gugu_quick_hard"):
            if st.button("🔥 도전 단 (10~19단)", use_container_width=True, key="gugu_start_hard"):
                _launch_gugudan(list(range(10, 20)), target_stars=QUICK_TARGET_STARS)

    st.markdown("<div style='margin-top: 18px;'></div>", unsafe_allow_html=True)
    st.markdown("### 🎯 한 단만 골라서")

    st.markdown(
        "<div style='font-size:0.9rem;font-weight:800;color:#0B8496;margin:4px 0 8px 2px;'>🌱 2단 ~ 9단</div>",
        unsafe_allow_html=True,
    )
    with st.container(key="gugu_easy_grid"):
        for row_start in (2, 6):
            cols = st.columns(4)
            for idx, d in enumerate(range(row_start, row_start + 4)):
                with cols[idx]:
                    if st.button(f"{d}단", key=f"gugu_single_{d}", use_container_width=True):
                        _launch_gugudan([d], target_stars=SINGLE_TARGET_STARS)

    st.markdown(
        "<div style='font-size:0.9rem;font-weight:800;color:#5E4CD8;margin:14px 0 8px 2px;'>🔥 10단 ~ 19단</div>",
        unsafe_allow_html=True,
    )
    with st.container(key="gugu_hard_grid"):
        for row_start in (10, 15):
            cols = st.columns(5)
            for idx, d in enumerate(range(row_start, row_start + 5)):
                with cols[idx]:
                    if st.button(f"{d}단", key=f"gugu_single_{d}", use_container_width=True):
                        _launch_gugudan([d], target_stars=SINGLE_TARGET_STARS)

    # ── 제일 하단: 2~9단 전체 구구단 표 팝업 버튼 ──
    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)
    with st.container(key="gugu_table_btn_wrap"):
        if st.button("📖 2~9단 전체 구구단 표 보기 (외우기)", use_container_width=True, key="gugu_open_table_btn"):
            _show_gugudan_table_modal()
