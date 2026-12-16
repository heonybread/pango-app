import hashlib
import json
import os
import random
import re
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components

import config_manager
import db
import storage
import utils


CLAW_LOG_KEY = "data/claw_records.json"

PLUSH_TOYS = [
    "🧸", "🦄", "🦖", "🐼", "🦊", "🐱", "🐶", "🐧",
    "🦁", "🐸", "🐙", "🦋", "🐰", "🐨", "🐳", "🦉",
    "🚀", "👑", "🎸", "🌈", "🍩", "🤖", "🐥", "🐢",
]


def _load_claw_records():
    data = storage.load_json(CLAW_LOG_KEY, default=[])
    return data if isinstance(data, list) else []


def _save_claw_record(rec):
    records = _load_claw_records()
    records.insert(0, rec)
    records = records[:100]
    storage.save_json(CLAW_LOG_KEY, records)
    return records


def _collect_distractors():
    pool = []
    seen = set()
    for d in db.get_available_dates():
        for item in db.load_test_data(d):
            w = str(item.get("word") or "").strip()
            if w and w.lower() not in seen:
                seen.add(w.lower())
                pool.append(w)
        if len(pool) >= 80:
            break
    for bw in ["bridge", "forest", "planet", "castle", "island", "garden", "rocket", "dragon", "shadow", "puzzle"]:
        if bw not in seen:
            seen.add(bw)
            pool.append(bw)
    return pool


def _build_claw_word_pool(words_data, quiz_style):
    """날짜별 단어 목록을 인형뽑기 캡슐용 퀴즈 데이터 풀로 구성합니다."""
    local_words = [str(it.get("word") or "").strip() for it in words_data if str(it.get("word") or "").strip()]
    extra_pool = _collect_distractors()
    out = []

    for idx, item in enumerate(words_data):
        w = str(item.get("word") or "").strip()
        if not w:
            continue
        meaning = str(item.get("meaning") or "").strip()
        example = str(item.get("example") or "").strip()
        kh = item.get("kids_hint") if isinstance(item.get("kids_hint"), dict) else {}
        korean_hint = str(kh.get("korean_meaning") or "").strip()
        if korean_hint == "문장을 보고 어울리는 단어를 공부해 봐요!":
            korean_hint = ""
        emojis = str(kh.get("emojis") or "✨").strip()
        blanked = utils.get_blanked_sentence(example, w) if example else ""

        if quiz_style == "choice":
            q_type = "choice"
        elif quiz_style == "spell":
            q_type = "spell"
        else:
            q_type = "spell" if (idx % 3 == 2) else "choice"

        if q_type == "spell" and (" " in w or len(re.sub(r"[^a-zA-Z]", "", w)) < 2 or len(w) > 13):
            q_type = "choice"

        options = [w]
        cands = [x for x in local_words if x.lower() != w.lower()]
        random.shuffle(cands)
        for cw in cands:
            if cw.lower() not in {o.lower() for o in options}:
                options.append(cw)
            if len(options) >= 4:
                break
        if len(options) < 4:
            ex_cands = [x for x in extra_pool if x.lower() not in {o.lower() for o in options}]
            random.shuffle(ex_cands)
            for cw in ex_cands:
                options.append(cw)
                if len(options) >= 4:
                    break
        random.shuffle(options)

        out.append({
            "word": w,
            "meaning": meaning or korean_hint or "단어",
            "korean_hint": korean_hint if (korean_hint and korean_hint != meaning) else "",
            "emojis": emojis,
            "toy": PLUSH_TOYS[idx % len(PLUSH_TOYS)],
            "example": example,
            "blanked": blanked,
            "q_type": q_type,
            "options": options,
        })

    random.shuffle(out)
    return out


def _build_claw_machine_html(word_pool, target_date, game_uid, best_record, already_claimed=False):
    """60fps HTML5 캔버스 인형뽑기 + 인터랙티브 조이스틱 + 500원 챌린지 퀴즈 모달."""
    cfg_json = json.dumps(
        {
            "words": word_pool,
            "date": target_date,
            "uid": game_uid,
            "best": best_record,
            "already_claimed": bool(already_claimed),
        },
        ensure_ascii=False,
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<style>
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; user-select: none; }}
  body {{
    margin: 0;
    padding: 0;
    font-family: 'Pretendard', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif;
    background: #0f172a;
    color: #f8fafc;
    overflow-x: hidden;
  }}
  .arcade-shell {{
    max-width: 780px;
    margin: 0 auto;
    padding: 10px;
  }}

  /* ── 아케이드 네온 헤더 ── */
  .cabinet-top {{
    background: linear-gradient(135deg, #ec4899 0%, #8b5cf6 50%, #3b82f6 100%);
    border: 3px solid #fde047;
    border-radius: 22px 22px 10px 10px;
    padding: 10px 16px;
    text-align: center;
    box-shadow: 0 6px 20px rgba(236, 72, 153, 0.35);
    position: relative;
  }}
  .marquee-title {{
    font-size: 1.25rem;
    font-weight: 900;
    letter-spacing: 0.8px;
    color: #fef9c3;
    text-shadow: 0 2px 6px rgba(0,0,0,0.45);
  }}
  .hud-strip {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 8px;
  }}
  .hud-chip {{
    background: rgba(15, 23, 42, 0.78);
    border: 1.5px solid rgba(255,255,255,0.3);
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 0.88rem;
    font-weight: 900;
    color: #fff;
  }}
  .hud-chip.money {{
    border-color: #facc15;
    color: #fef08a;
    font-size: 0.96rem;
  }}
  .hud-chip.score {{
    border-color: #4ade80;
    color: #bbf7d0;
  }}
  .sfx-btn {{
    background: rgba(15, 23, 42, 0.78);
    border: 1.5px solid rgba(255,255,255,0.35);
    color: #fff;
    border-radius: 999px;
    padding: 4px 11px;
    font-size: 0.82rem;
    font-weight: 800;
    cursor: pointer;
  }}

  /* ── 유리 뽑기통 (Canvas) ── */
  .glass-frame {{
    position: relative;
    background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
    border-left: 6px solid #f472b6;
    border-right: 6px solid #38bdf8;
    padding: 8px;
  }}
  #clawCanvas {{
    display: block;
    width: 100%;
    height: auto;
    border-radius: 14px;
    background: linear-gradient(180deg, #e0f2fe 0%, #bae6fd 55%, #f5d0fe 100%);
    border: 3px solid #94a3b8;
    box-shadow: inset 0 0 24px rgba(15, 23, 42, 0.22);
    touch-action: none;
  }}
  .status-banner {{
    position: absolute;
    top: 16px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(15, 23, 42, 0.86);
    color: #fef08a;
    border: 2px solid #facc15;
    border-radius: 999px;
    padding: 5px 16px;
    font-size: 0.9rem;
    font-weight: 900;
    white-space: nowrap;
    pointer-events: none;
    box-shadow: 0 4px 12px rgba(0,0,0,0.35);
  }}

  /* ── 조이스틱 & 뽑기 조작 패널 (컨트롤 데크) ── */
  .control-deck {{
    background: linear-gradient(180deg, #334155 0%, #1e293b 100%);
    border: 4px solid #64748b;
    border-top: 4px solid #94a3b8;
    border-radius: 10px 10px 24px 24px;
    padding: 14px 16px;
    display: grid;
    grid-template-columns: 1.35fr 1fr 1.15fr;
    align-items: center;
    gap: 10px;
    box-shadow: 0 10px 26px rgba(0,0,0,0.45);
  }}

  /* 왼쪽: 4방향 패드 + 360° 3D 조이스틱 */
  .joy-zone {{
    display: grid;
    grid-template-columns: 38px 108px 38px;
    grid-template-rows: 34px 102px 34px;
    align-items: center;
    justify-items: center;
    gap: 5px;
    touch-action: none;
    justify-content: center;
  }}
  .dir-btn {{
    width: 38px;
    height: 36px;
    border-radius: 11px;
    background: linear-gradient(180deg, #475569, #334155);
    border: 2px solid #94a3b8;
    border-bottom: 4px solid #0f172a;
    color: #f8fafc;
    font-size: 1rem;
    font-weight: 900;
    cursor: pointer;
    touch-action: none;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .dir-btn.wide {{
    width: 64px;
    height: 32px;
  }}
  .dir-btn:active, .dir-btn.active {{
    transform: translateY(2px);
    background: #38bdf8;
    color: #0f172a;
  }}
  /* 3D 입체 아케이드 조이스틱 (산와 레버 스타일 · 4방향 360도 틸트) */
  .joystick-base {{
    width: 108px;
    height: 102px;
    border-radius: 22px;
    background: linear-gradient(155deg, #64748b 0%, #334155 48%, #0f172a 100%);
    border: 2.5px solid #94a3b8;
    border-bottom: 6px solid #020617;
    box-shadow:
      inset 0 2px 3px rgba(255,255,255,0.4),
      0 8px 18px rgba(0,0,0,0.55);
    position: relative;
    display: flex;
    align-items: flex-end;
    justify-content: center;
    padding-bottom: 14px;
    touch-action: none;
    cursor: grab;
    overflow: visible;
  }}
  .joystick-base:active {{ cursor: grabbing; }}
  .js-screw {{
    position: absolute;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: radial-gradient(circle at 35% 35%, #e2e8f0, #475569 70%, #0f172a);
    box-shadow: 0 1px 2px rgba(0,0,0,0.7);
  }}
  .js-tl {{ top: 7px; left: 7px; }}
  .js-tr {{ top: 7px; right: 7px; }}
  .js-bl {{ bottom: 7px; left: 7px; }}
  .js-br {{ bottom: 7px; right: 7px; }}
  .joy-led {{
    position: absolute;
    font-size: 0.65rem;
    font-weight: 900;
    color: #475569;
    text-shadow: none;
    transition: all 0.1s;
    pointer-events: none;
  }}
  .joy-led-l {{ left: 6px; top: 50%; transform: translateY(-50%); }}
  .joy-led-r {{ right: 6px; top: 50%; transform: translateY(-50%); }}
  .joy-led-u {{ top: 4px; left: 50%; transform: translateX(-50%); }}
  .joy-led-d {{ bottom: 3px; left: 50%; transform: translateX(-50%); }}
  .joy-led.lit {{
    color: #38bdf8;
    text-shadow: 0 0 10px #38bdf8, 0 0 18px #0ea5e9;
  }}
  /* 움푹 패인 원형 고무 먼지커버 (원근감 타원형) */
  .joy-collar {{
    width: 68px;
    height: 44px;
    border-radius: 50%;
    background: linear-gradient(180deg, #020617 0%, #1e293b 55%, #475569 100%);
    border: 2.5px solid #94a3b8;
    box-shadow:
      inset 0 8px 14px rgba(0,0,0,0.9),
      0 3px 6px rgba(0,0,0,0.6);
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .joy-dust {{
    width: 48px;
    height: 28px;
    border-radius: 50%;
    background: repeating-radial-gradient(circle at 50% 50%, #0f172a 0px, #0f172a 4px, #1e293b 5px, #020617 7px);
    border: 1.5px solid #334155;
    box-shadow: inset 0 4px 10px rgba(0,0,0,0.95);
    position: relative;
  }}
  .joy-cast-shadow {{
    position: absolute;
    bottom: 20px;
    left: 50%;
    width: 44px;
    height: 16px;
    margin-left: -22px;
    border-radius: 50%;
    background: radial-gradient(ellipse, rgba(0,0,0,0.68) 0%, rgba(0,0,0,0) 75%);
    pointer-events: none;
    transition: transform 0.08s ease-out;
    z-index: 2;
  }}
  /* 축 + 볼탑이 일체로 기울어지는 3D 피벗 레버 */
  .joy-pivot {{
    position: absolute;
    bottom: 33px;
    left: 50%;
    width: 52px;
    height: 76px;
    margin-left: -26px;
    transform-origin: 50% 100%;
    transition: transform 0.08s ease-out;
    pointer-events: none;
    z-index: 5;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: flex-end;
  }}
  .joy-pivot.spring-back {{
    transition: transform 0.28s cubic-bezier(0.22, 1.55, 0.36, 1);
  }}
  .joystick-knob {{
    width: 50px;
    height: 50px;
    border-radius: 50%;
    background: radial-gradient(
      circle at 32% 26%,
      #fecaca 0%,
      #fb7185 14%,
      #ef4444 38%,
      #b91c1c 74%,
      #450a0a 100%
    );
    box-shadow:
      inset -6px -8px 14px rgba(69, 10, 10, 0.78),
      inset 4px 5px 10px rgba(255, 255, 255, 0.35),
      0 10px 18px rgba(0, 0, 0, 0.55);
    position: relative;
    z-index: 4;
    margin-bottom: -8px;
  }}
  /* 사탕 같은 곡면 광택 하이라이트 */
  .joystick-knob::before {{
    content: "";
    position: absolute;
    top: 7px;
    left: 10px;
    width: 17px;
    height: 11px;
    border-radius: 50%;
    background: linear-gradient(180deg, rgba(255,255,255,0.92), rgba(255,255,255,0.12));
    transform: rotate(-28deg);
  }}
  /* 아케이드 데크 하단 반사광(림라이트) */
  .joystick-knob::after {{
    content: "";
    position: absolute;
    bottom: 5px;
    right: 9px;
    width: 16px;
    height: 6px;
    border-radius: 50%;
    background: rgba(125, 211, 252, 0.38);
    transform: rotate(-22deg);
    filter: blur(1px);
  }}
  /* 크롬 금속 기둥 */
  .joystick-stick {{
    width: 13px;
    height: 36px;
    border-radius: 4px 4px 6px 6px;
    background: linear-gradient(
      90deg,
      #334155 0%,
      #cbd5e1 26%,
      #ffffff 45%,
      #94a3b8 70%,
      #1e293b 100%
    );
    box-shadow:
      inset 0 6px 6px rgba(0,0,0,0.45),
      2px 4px 8px rgba(0,0,0,0.5);
    position: relative;
    z-index: 3;
  }}

  /* 중앙: 실제 아케이드 100원 동전 투입구 + 드래그 동전 지갑 */
  .coin-zone {{
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    touch-action: none;
  }}
  .coin-slot-plate {{
    width: 148px;
    background: linear-gradient(145deg, #cbd5e1 0%, #94a3b8 45%, #64748b 100%);
    border: 3px solid #475569;
    border-radius: 14px;
    padding: 8px 10px 9px 10px;
    box-shadow: inset 0 2px 4px rgba(255,255,255,0.6), 0 6px 14px rgba(0,0,0,0.45);
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    transition: transform 0.14s, box-shadow 0.18s, border-color 0.18s;
  }}
  .coin-slot-plate.waiting {{
    border-color: #facc15;
    box-shadow: inset 0 2px 4px rgba(255,255,255,0.6), 0 0 20px rgba(250, 204, 21, 0.65);
  }}
  .coin-slot-plate.drop-hover {{
    transform: scale(1.08);
    border-color: #4ade80;
    box-shadow: 0 0 28px rgba(74, 222, 128, 0.95);
  }}
  .coin-slot-plate.active-play {{
    border-color: #38bdf8;
    box-shadow: inset 0 2px 4px rgba(255,255,255,0.4), 0 0 12px rgba(56, 189, 248, 0.4);
  }}
  .slot-rivet {{
    position: absolute;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #334155;
    box-shadow: inset 1px 1px 1px rgba(255,255,255,0.5);
  }}
  .r-tl {{ top: 5px; left: 5px; }}
  .r-tr {{ top: 5px; right: 5px; }}
  .r-bl {{ bottom: 5px; left: 5px; }}
  .r-br {{ bottom: 5px; right: 5px; }}
  .slot-top-row {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    width: 100%;
  }}
  .coin-led {{
    background: linear-gradient(180deg, #ef4444, #991b1b);
    color: #fef9c3;
    border: 1.5px solid #fca5a5;
    border-radius: 6px;
    padding: 2px 7px;
    font-size: 0.72rem;
    font-weight: 900;
    letter-spacing: 0.3px;
    box-shadow: 0 0 8px rgba(239, 68, 68, 0.7);
  }}
  .coin-led.ready {{
    background: linear-gradient(180deg, #22c55e, #15803d);
    border-color: #86efac;
    box-shadow: 0 0 10px rgba(74, 222, 128, 0.85);
  }}
  .coin-slit-housing {{
    width: 34px;
    height: 46px;
    background: linear-gradient(180deg, #475569, #1e293b);
    border: 2px solid #e2e8f0;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: inset 0 3px 8px rgba(0,0,0,0.75);
    position: relative;
  }}
  .coin-slit {{
    width: 8px;
    height: 32px;
    background: #020617;
    border-radius: 4px;
    border: 1px solid #64748b;
    box-shadow: inset 0 0 6px #000;
    transition: width 0.15s, box-shadow 0.15s;
  }}
  .coin-slot-plate.waiting .coin-slit {{
    box-shadow: inset 0 0 6px #000, 0 0 10px rgba(250, 204, 21, 0.9);
  }}
  .coin-slot-plate.drop-hover .coin-slit {{
    width: 11px;
    box-shadow: inset 0 0 6px #000, 0 0 14px rgba(74, 222, 128, 1);
  }}
  .slot-hint-txt {{
    font-size: 0.72rem;
    font-weight: 900;
    color: #0f172a;
    text-align: center;
    line-height: 1.15;
  }}

  /* 드래그 가능한 100원 동전 지갑 */
  .coin-wallet-tray {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 5px;
    background: rgba(15, 23, 42, 0.65);
    border: 1.5px solid #475569;
    border-radius: 999px;
    padding: 5px 10px;
    min-height: 46px;
    min-width: 160px;
    touch-action: none;
  }}
  .coin-100 {{
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: radial-gradient(circle at 32% 28%, #fef9c3 0%, #facc15 48%, #ca8a04 88%, #854d0e 100%);
    border: 2.5px dashed #fef08a;
    box-shadow: 0 3px 8px rgba(0,0,0,0.45), inset 0 1px 2px rgba(255,255,255,0.8);
    color: #422006;
    font-size: 0.7rem;
    font-weight: 900;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    line-height: 0.95;
    cursor: grab;
    touch-action: none;
    transition: transform 0.12s, opacity 0.12s;
  }}
  .coin-100:hover {{
    transform: translateY(-3px) scale(1.08);
  }}
  .coin-100.disabled-coin {{
    opacity: 0.45;
    cursor: not-allowed;
    filter: grayscale(0.4);
  }}
  .coin-100.dragging-src {{
    opacity: 0.2;
  }}
  .coin-100.bounce-in {{
    animation: coinReturnPop 0.55s cubic-bezier(0.22, 1.4, 0.36, 1);
  }}
  @keyframes coinReturnPop {{
    0% {{ transform: translateY(-32px) scale(0.5); opacity: 0; }}
    60% {{ transform: translateY(4px) scale(1.2); opacity: 1; }}
    100% {{ transform: translateY(0) scale(1); opacity: 1; }}
  }}
  .drag-coin-ghost {{
    position: fixed;
    width: 46px;
    height: 46px;
    border-radius: 50%;
    background: radial-gradient(circle at 32% 28%, #fef9c3 0%, #facc15 48%, #ca8a04 88%, #854d0e 100%);
    border: 3px dashed #fef08a;
    box-shadow: 0 12px 24px rgba(0,0,0,0.55), 0 0 18px rgba(250, 204, 21, 0.8);
    color: #422006;
    font-size: 0.85rem;
    font-weight: 900;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    line-height: 0.95;
    pointer-events: none;
    z-index: 9999;
    transform: translate(-50%, -50%);
  }}
  .drag-coin-ghost.slotting {{
    transition: left 0.16s ease, top 0.26s ease-in, transform 0.26s ease-in, opacity 0.26s ease-in;
    transform: translate(-50%, -50%) scaleX(0.16) scaleY(0.88) translateY(-10px) !important;
    opacity: 0 !important;
  }}
  .slot-fx-spark {{
    position: fixed;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    pointer-events: none;
    z-index: 9998;
    transition: transform 0.42s ease-out, opacity 0.42s ease-out;
  }}
  .slot-fx-float {{
    position: fixed;
    font-size: 1.05rem;
    font-weight: 900;
    color: #fde047;
    text-shadow: 0 2px 4px rgba(0,0,0,0.85);
    pointer-events: none;
    z-index: 9999;
    transform: translate(-50%, -50%);
    animation: slotFloatUp 0.85s ease-out forwards;
  }}
  @keyframes slotFloatUp {{
    0% {{ opacity: 1; transform: translate(-50%, -50%) scale(0.85); }}
    30% {{ opacity: 1; transform: translate(-50%, -95%) scale(1.15); }}
    100% {{ opacity: 0; transform: translate(-50%, -180%) scale(1); }}
  }}

  /* 오른쪽: 대형 빨간 뽑기 버튼 */
  .grab-zone {{
    text-align: center;
  }}
  .grab-btn {{
    width: 100%;
    max-width: 170px;
    height: 76px;
    border-radius: 22px;
    background: radial-gradient(circle at 35% 25%, #fb7185, #e11d48 65%, #9f1239 100%);
    color: #fff;
    border: 3px solid #fecdd3;
    border-bottom: 7px solid #881337;
    font-size: 1.25rem;
    font-weight: 900;
    cursor: pointer;
    box-shadow: 0 8px 20px rgba(225, 29, 72, 0.45);
    transition: all 0.1s;
    touch-action: none;
  }}
  .grab-btn:active:not(:disabled) {{
    transform: translateY(4px);
    border-bottom-width: 2px;
  }}
  .grab-btn:disabled {{
    background: #475569;
    border-color: #64748b;
    border-bottom-color: #1e293b;
    color: #94a3b8;
    box-shadow: none;
    cursor: not-allowed;
  }}

  /* ── 뽑은 인형 진열장 ── */
  .shelf-bar {{
    margin-top: 10px;
    background: #1e293b;
    border: 2px solid #334155;
    border-radius: 16px;
    padding: 8px 14px;
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    min-height: 46px;
  }}
  .shelf-label {{
    font-size: 0.84rem;
    font-weight: 800;
    color: #94a3b8;
    margin-right: 4px;
  }}
  .toy-pill {{
    background: #0f172a;
    border: 1.5px solid #475569;
    border-radius: 999px;
    padding: 3px 10px;
    font-size: 0.84rem;
    font-weight: 800;
    color: #fde68a;
  }}

  /* ── 캡슐 개봉 퀴즈 모달 ── */
  .modal-backdrop {{
    display: none;
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.84);
    z-index: 50;
    align-items: center;
    justify-content: center;
    padding: 12px;
  }}
  .modal-backdrop.open {{ display: flex; }}
  .quiz-card {{
    width: 100%;
    max-width: 560px;
    background: #ffffff;
    color: #0f172a;
    border: 4px solid #facc15;
    border-radius: 24px;
    padding: 20px 22px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.6);
    animation: popIn 0.25s cubic-bezier(0.22, 1, 0.36, 1);
  }}
  @keyframes popIn {{
    0% {{ transform: scale(0.8); opacity: 0; }}
    100% {{ transform: scale(1); opacity: 1; }}
  }}
  .quiz-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
  }}
  .toy-reveal {{
    text-align: center;
    margin-bottom: 10px;
  }}
  .toy-big {{
    font-size: 3.4rem;
    line-height: 1.1;
  }}
  .q-meaning {{
    font-size: 1.65rem;
    font-weight: 900;
    color: #0f172a;
    margin-top: 4px;
  }}
  .q-sub {{
    font-size: 0.9rem;
    color: #475569;
  }}
  .q-ex {{
    background: #f8fafc;
    border: 1.5px dashed #cbd5e1;
    border-radius: 12px;
    padding: 9px 12px;
    font-size: 0.96rem;
    font-weight: 700;
    color: #334155;
    text-align: center;
    margin: 10px 0 12px 0;
  }}
  .tts-pill {{
    background: #e0f2fe;
    color: #0369a1;
    border: 1.5px solid #7dd3fc;
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 0.84rem;
    font-weight: 800;
    cursor: pointer;
  }}
  .choices-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }}
  .choice-btn {{
    background: #f8fafc;
    color: #0f172a;
    border: 2.5px solid #94a3b8;
    border-bottom: 5px solid #64748b;
    border-radius: 15px;
    padding: 14px 8px;
    font-size: 1.2rem;
    font-weight: 900;
    cursor: pointer;
    word-break: break-word;
  }}
  .choice-btn.ok {{ background: #dcfce7; border-color: #16a34a; color: #14532d; }}
  .choice-btn.err {{ background: #fee2e2; border-color: #dc2626; color: #7f1d1d; }}

  .spell-slots {{
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 6px;
    margin-bottom: 10px;
  }}
  .spell-slot {{
    width: 40px;
    height: 44px;
    border-radius: 10px;
    border: 2.5px dashed #94a3b8;
    background: #f8fafc;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.35rem;
    font-weight: 900;
    cursor: pointer;
  }}
  .spell-slot.filled {{ border-style: solid; border-color: #4f46e5; background: #eef2ff; color: #312e81; }}
  .spell-slot.hinted {{ border-style: solid; border-color: #d97706; background: #fef3c7; color: #92400e; }}
  .spell-tiles {{
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 7px;
    margin-bottom: 10px;
  }}
  .letter-tile {{
    width: 44px;
    height: 44px;
    border-radius: 12px;
    background: linear-gradient(135deg, #6366f1, #4f46e5);
    border: none;
    border-bottom: 4px solid #312e81;
    color: #fff;
    font-size: 1.3rem;
    font-weight: 900;
    cursor: pointer;
  }}
  .letter-tile.used {{ opacity: 0.22; pointer-events: none; }}
  .spell-acts {{
    display: flex;
    justify-content: center;
    gap: 8px;
    flex-wrap: wrap;
  }}
  .s-btn {{
    border: none;
    border-radius: 12px;
    padding: 9px 15px;
    font-size: 0.9rem;
    font-weight: 800;
    cursor: pointer;
  }}
  .quiz-fb {{
    display: none;
    margin-top: 12px;
    border-radius: 12px;
    padding: 10px 12px;
    font-size: 0.95rem;
    font-weight: 900;
    text-align: center;
  }}
  .quiz-fb.ok {{ display: block; background: #dcfce7; color: #166534; border: 1.5px solid #4ade80; }}
  .quiz-fb.err {{ display: block; background: #fee2e2; color: #991b1b; border: 1.5px solid #f87171; }}

  /* ── 500원 종료 화면 ── */
  .gameover-card {{
    display: none;
    text-align: center;
    background: linear-gradient(135deg, #1e1b4b, #312e81);
    border: 3px solid #facc15;
    border-radius: 24px;
    padding: 26px 20px;
    margin-top: 10px;
  }}
  .save-claw-btn {{
    background: linear-gradient(135deg, #f59e0b, #eab308);
    color: #1c1917;
    border: none;
    border-bottom: 4px solid #a16207;
    border-radius: 16px;
    padding: 14px 28px;
    font-size: 1.12rem;
    font-weight: 900;
    cursor: pointer;
    margin-top: 14px;
  }}
  @media (max-width: 560px) {{
    .control-deck {{ grid-template-columns: 1fr; gap: 12px; }}
    .grab-btn {{ max-width: 100%; height: 62px; }}
  }}
</style>
</head>
<body>
<div class="arcade-shell">
  <div class="cabinet-top">
    <div class="marquee-title">✨ SEAN'S 영단어 인형뽑기 (500원 챌린지) ✨</div>
    <div class="hud-strip">
      <span class="hud-chip money" id="hudMoney">💰 남은 돈: 500원</span>
      <span class="hud-chip score" id="hudSolved">🧸 성공: 0문제</span>
      <span class="hud-chip" id="hudStreak">🔥 0연속</span>
      <span class="hud-chip" id="hudBest">🏆 최고: {best_record}문제</span>
      <button class="sfx-btn" id="sfxToggle" type="button">🔊 효과음 ON</button>
    </div>
  </div>

  <div id="machineWrap">
    <div class="glass-frame">
      <div class="status-banner" id="statusBanner">🪙 100원을 넣어 인형뽑기를 시작하세요!</div>
      <canvas id="clawCanvas" width="720" height="410"></canvas>
    </div>

    <!-- 컨트롤 데크: 4방향 3D 조이스틱 + 100원 투입구 + 빨간 뽑기 버튼 -->
    <div class="control-deck">
      <div class="joy-zone">
        <div></div>
        <button class="dir-btn wide" id="btnUp" type="button">▲ 뒤로</button>
        <div></div>
        <button class="dir-btn" id="btnLeft" type="button">◀</button>
        <div class="joystick-base" id="joyBase" title="상하좌우 360° 드래그해 집게를 움직이세요!">
          <span class="js-screw js-tl"></span><span class="js-screw js-tr"></span>
          <span class="js-screw js-bl"></span><span class="js-screw js-br"></span>
          <span class="joy-led joy-led-u" id="joyLedU">▲</span>
          <span class="joy-led joy-led-d" id="joyLedD">▼</span>
          <span class="joy-led joy-led-l" id="joyLedL">◀</span>
          <span class="joy-led joy-led-r" id="joyLedR">▶</span>
          <div class="joy-cast-shadow" id="joyShadow"></div>
          <div class="joy-collar">
            <div class="joy-dust"></div>
          </div>
          <div class="joy-pivot" id="joyPivot">
            <div class="joystick-knob" id="joyKnob"></div>
            <div class="joystick-stick" id="joyStick"></div>
          </div>
        </div>
        <button class="dir-btn" id="btnRight" type="button">▶</button>
        <div></div>
        <button class="dir-btn wide" id="btnDown" type="button">▼ 앞으로</button>
        <div></div>
      </div>

      <div class="coin-zone">
        <div class="coin-slot-plate waiting" id="coinSlotPlate">
          <span class="slot-rivet r-tl"></span><span class="slot-rivet r-tr"></span>
          <span class="slot-rivet r-bl"></span><span class="slot-rivet r-br"></span>
          <div class="slot-top-row">
            <span class="coin-led" id="coinLed">100원</span>
            <div class="coin-slit-housing" id="coinSlitHousing">
              <div class="coin-slit"></div>
            </div>
          </div>
          <div class="slot-hint-txt" id="slotHintTxt">⬆️ 동전을 끌어다 쏙!</div>
        </div>
        <div class="coin-wallet-tray" id="coinWalletTray"></div>
      </div>

      <div class="grab-zone">
        <button class="grab-btn" id="btnGrab" type="button" disabled>🔴 뽑기!<br><span style="font-size:0.78rem;">(SPACE)</span></button>
      </div>
    </div>

    <div class="shelf-bar" id="toyShelf">
      <span class="shelf-label">🏆 뽑은 인형 진열장:</span>
      <span style="font-size:0.84rem;color:#64748b;" id="shelfEmpty">캡슐을 뽑고 문제를 맞히면 인형이 여기에 모여요!</span>
    </div>
  </div>

  <!-- 500원 소진 종료 화면 -->
  <div class="gameover-card" id="gameOverCard">
    <div style="font-size:2rem;font-weight:900;color:#fef08a;" id="goTitle">🏁 500원 인형뽑기 챌린지 종료!</div>
    <div style="font-size:1.65rem;font-weight:900;color:#4ade80;margin:10px 0;" id="goScore">총 0문제 성공!</div>
    <div style="font-size:2rem;margin:8px 0;" id="goToys">🧸</div>
    <div style="color:#cbd5e1;font-weight:700;" id="goMeta"></div>
    <button class="save-claw-btn" id="btnClaimClaw" type="button">🎁 코인 보상 받고 최고 기록 저장하기!</button>
    <div id="clawSyncMsg" style="margin-top:10px;font-size:0.88rem;color:#cbd5e1;"></div>
  </div>
</div>

<!-- 캡슐 개봉 퀴즈 모달 -->
<div class="modal-backdrop" id="quizModal">
  <div class="quiz-card">
    <div class="quiz-top">
      <span style="font-size:0.86rem;font-weight:900;color:#4338ca;background:#eef2ff;padding:4px 12px;border-radius:999px;" id="quizBadge">🥚 캡슐 개봉! 맞히면 100원 환불!</span>
      <button class="tts-pill" id="quizTtsBtn" type="button">🔊 발음 듣기</button>
    </div>
    <div class="toy-reveal">
      <div class="toy-big" id="quizToy">🧸</div>
      <div class="q-meaning" id="quizMeaning">뜻</div>
      <div class="q-sub" id="quizSub"></div>
    </div>
    <div class="q-ex" id="quizEx" style="display:none;"></div>

    <div class="choices-grid" id="quizChoices"></div>

    <div id="quizSpell" style="display:none;">
      <div class="spell-slots" id="qSpellSlots"></div>
      <div class="spell-tiles" id="qSpellTiles"></div>
      <div class="spell-acts">
        <button class="s-btn" style="background:#e2e8f0;color:#334155;" id="qSpellClear" type="button">⌫ 지우기</button>
        <button class="s-btn" style="background:#fef3c7;color:#92400e;border:1.5px solid #f59e0b;" id="qSpellHint" type="button">💡 글자 힌트</button>
        <button class="s-btn" style="background:linear-gradient(135deg,#2563eb,#16a34a);color:#fff;padding:9px 22px;" id="qSpellSubmit" type="button">✅ 정답 확인!</button>
      </div>
    </div>

    <div class="quiz-fb" id="quizFb"></div>
  </div>
</div>

<script>
(function() {{
  const CFG = {cfg_json};
  const WORD_POOL = CFG.words || [];
  const canvas = document.getElementById("clawCanvas");
  const ctx = canvas.getContext("2d");

  const W = canvas.width;
  const H = canvas.height;

  // ── 2.5D 1점 투시(3/4 뷰) 좌표 투영 엔진 ──
  // nx: 0(왼쪽) ~ 1(오른쪽)
  // nz: 0(뒤쪽 벽) ~ 1(앞쪽 유리)
  // h : 0(바닥) ~ 1(천장 레일)
  const BACK_L = 86, BACK_R = 634, BACK_TOP = 30, BACK_BOT = 252;
  const FRONT_L = 22, FRONT_R = 698, FRONT_TOP = 72, FRONT_BOT = 392;
  const CHUTE_NX = 0.12, CHUTE_NZ = 0.78;

  function project(nx, h, nz) {{
    const lx = BACK_L + (FRONT_L - BACK_L) * nz;
    const rx = BACK_R + (FRONT_R - BACK_R) * nz;
    const ty = BACK_TOP + (FRONT_TOP - BACK_TOP) * nz;
    const by = BACK_BOT + (FRONT_BOT - BACK_BOT) * nz;
    return {{
      x: lx + (rx - lx) * nx,
      y: by - (by - ty) * h,
      s: 0.78 + 0.30 * nz
    }};
  }}

  // 게임 상태
  let money = 500;
  let solvedCount = 0;
  let streak = 0;
  let maxStreak = 0;
  let totalAttempts = 0;
  let collectedToys = [];
  let details = [];
  let soundOn = true;
  let synced = false;
  let wordCursor = 0;

  // 머신 상태: 'need_coin' | 'aiming' | 'dropping' | 'grabbing' | 'lifting' | 'carrying' | 'releasing' | 'quiz' | 'gameover'
  let state = "need_coin";
  let clawX = 0.56;  // nx (0.08..0.93)
  let clawZ = 0.48;  // nz (0.12..0.88)
  let clawH = 0.84;  // h (0.14..0.84)
  let clawOpen = 0.28; // 0(닫힘) ~ 1(열림)
  let moveX = 0; // -1..+1
  let moveZ = 0; // -1(뒤)..+1(앞)
  let grabbedCap = null;
  let grabTimer = 0;
  let capsules = [];
  let sparkles = [];

  // 캡슐 색상 팔레트 [밝은 하이라이트, 메인색, 어두운 그림자]
  const CAP_COLORS = [
    ["#fda4af", "#e11d48", "#881337"],
    ["#93c5fd", "#2563eb", "#1e3a8a"],
    ["#6ee7b7", "#059669", "#064e3b"],
    ["#fef08a", "#eab308", "#854d0e"],
    ["#d8b4fe", "#9333ea", "#581c87"],
    ["#f9a8d4", "#db2777", "#831843"],
    ["#67e8f9", "#0891b2", "#164e63"],
  ];

  // 효과음 합성기
  let audioCtx = null;
  function getAudio() {{
    if (!soundOn) return null;
    try {{
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === "suspended") audioCtx.resume();
      return audioCtx;
    }} catch (e) {{ return null; }}
  }}
  function beep(freq, dur, type="triangle", vol=0.12, delay=0) {{
    const ac = getAudio();
    if (!ac) return;
    const o = ac.createOscillator();
    const g = ac.createGain();
    o.type = type;
    o.frequency.setValueAtTime(freq, ac.currentTime + delay);
    g.gain.setValueAtTime(vol, ac.currentTime + delay);
    g.gain.exponentialRampToValueAtTime(0.001, ac.currentTime + delay + dur);
    o.connect(g); g.connect(ac.destination);
    o.start(ac.currentTime + delay);
    o.stop(ac.currentTime + delay + dur);
  }}
  function sfxCoin() {{
    // 실제 동전 투입구 찰랑 + 딸그락 2단 금속 효과음
    beep(1397, 0.06, "sine", 0.14, 0);
    beep(1760, 0.09, "sine", 0.15, 0.055);
    beep(2093, 0.14, "triangle", 0.12, 0.12);
  }}
  function sfxCoinReturn() {{
    beep(1046, 0.06, "sine", 0.12, 0);
    beep(1568, 0.08, "sine", 0.14, 0.07);
    beep(1319, 0.12, "sine", 0.13, 0.14);
  }}
  function sfxGrab() {{ beep(320, 0.1, "square", 0.1, 0); beep(240, 0.12, "square", 0.1, 0.09); }}
  function sfxPop() {{ beep(523, 0.08, "triangle", 0.14, 0); beep(784, 0.14, "triangle", 0.14, 0.07); }}
  function sfxWin() {{ [523, 659, 784, 1046].forEach((f, i) => beep(f, 0.14, "triangle", 0.14, i * 0.08)); }}
  function sfxWrong() {{ beep(220, 0.14, "sawtooth", 0.13, 0); beep(165, 0.22, "sawtooth", 0.13, 0.12); }}

  function speakWord(txt) {{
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

  function nextWordObj() {{
    if (WORD_POOL.length === 0) return null;
    if (wordCursor >= WORD_POOL.length) {{
      wordCursor = 0;
      for (let i = WORD_POOL.length - 1; i > 0; i--) {{
        const j = Math.floor(Math.random() * (i + 1));
        [WORD_POOL[i], WORD_POOL[j]] = [WORD_POOL[j], WORD_POOL[i]];
      }}
    }}
    return WORD_POOL[wordCursor++];
  }}

  function refillCapsules() {{
    capsules = [];
    const total = WORD_POOL.length;
    if (total === 0) return;

    // 단어 수에 맞춰 2~4개 깊이 열에 정확히 WORD_POOL.length개 캡슐을 예쁘게 분산 배치
    const rowZs = total <= 8 ? [0.22, 0.72]
      : total <= 22 ? [0.16, 0.48, 0.80]
      : [0.14, 0.38, 0.62, 0.84];

    // 각 열의 사용 가능 가로 폭(앞쪽 열은 왼쪽 출구 박스를 피함)에 비례해 캡슐 개수 배분
    const rowMeta = rowZs.map((nz) => {{
      const minX = (nz > 0.50) ? 0.32 : 0.11;
      const maxX = 0.92;
      return {{ nz, minX, maxX, span: maxX - minX, count: 0 }};
    }});
    const totalSpan = rowMeta.reduce((acc, r) => acc + r.span, 0);
    let assigned = 0;
    rowMeta.forEach((rm, idx) => {{
      if (idx === rowMeta.length - 1) {{
        rm.count = Math.max(0, total - assigned);
      }} else {{
        rm.count = Math.max(1, Math.round((rm.span / totalSpan) * total));
        if (assigned + rm.count > total) rm.count = Math.max(0, total - assigned);
        assigned += rm.count;
      }}
    }});

    const capRadius = total <= 12 ? 30 : (total <= 20 ? 26 : 23);
    let wIdx = 0;
    rowMeta.forEach((rm, rIdx) => {{
      for (let i = 0; i < rm.count; i++) {{
        if (wIdx >= total) break;
        const wObj = WORD_POOL[wIdx++];
        const frac = (rm.count === 1) ? 0.5 : (i / (rm.count - 1));
        const jitterX = (Math.random() * 0.028 - 0.014);
        const jitterZ = (Math.random() * 0.044 - 0.022);
        const nx = Math.max(rm.minX, Math.min(rm.maxX, rm.minX + rm.span * frac + jitterX));
        const nz = Math.max(0.11, Math.min(0.88, rm.nz + jitterZ));
        const col = CAP_COLORS[(wIdx - 1) % CAP_COLORS.length];
        capsules.push({{
          id: `cap_${{rIdx}}_${{i}}`,
          nx, nz, h: 0.09,
          baseNx: nx, baseNz: nz, baseH: 0.09,
          r: capRadius,
          colHi: col[0], colMid: col[1], colDark: col[2],
          wordObj: wObj,
          rot: (Math.random() * 0.42 - 0.21),
          alive: true
        }});
      }}
    }});
  }}

  function spawnSparkles(x, y, color="#fde047") {{
    for (let i = 0; i < 16; i++) {{
      const ang = (Math.PI * 2 / 16) * i + Math.random() * 0.3;
      const spd = 2 + Math.random() * 4;
      sparkles.push({{
        x, y,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd,
        life: 1.0,
        color
      }});
    }}
  }}

  function spawnSlotSparkles(cx, cy, labelText="-100원 ✨ PLAY!") {{
    const colors = ["#fde047", "#fb923c", "#4ade80", "#38bdf8", "#ffffff"];
    for (let i = 0; i < 14; i++) {{
      const dot = document.createElement("div");
      dot.className = "slot-fx-spark";
      dot.style.left = cx + "px";
      dot.style.top = cy + "px";
      dot.style.background = colors[i % colors.length];
      document.body.appendChild(dot);
      const ang = (Math.PI * 2 / 14) * i + Math.random() * 0.3;
      const dist = 28 + Math.random() * 30;
      requestAnimationFrame(() => {{
        dot.style.transform = `translate(${{Math.cos(ang) * dist}}px, ${{Math.sin(ang) * dist}}px) scale(0.2)`;
        dot.style.opacity = "0";
      }});
      setTimeout(() => dot.remove(), 450);
    }}
    const fl = document.createElement("div");
    fl.className = "slot-fx-float";
    fl.style.left = cx + "px";
    fl.style.top = (cy - 12) + "px";
    fl.textContent = labelText;
    document.body.appendChild(fl);
    setTimeout(() => fl.remove(), 880);
  }}

  let lastRefundAnim = false;

  function renderCoinWallet() {{
    const tray = document.getElementById("coinWalletTray");
    tray.innerHTML = "";
    const coinCnt = Math.floor(money / 100);
    if (coinCnt <= 0) {{
      const sp = document.createElement("span");
      sp.style.fontSize = "0.84rem";
      sp.style.fontWeight = "800";
      sp.style.color = "#94a3b8";
      sp.textContent = "💸 남은 동전 0원";
      tray.appendChild(sp);
      return;
    }}
    const canDrag = (state === "need_coin");
    for (let i = 0; i < coinCnt; i++) {{
      const c = document.createElement("div");
      c.className = "coin-100" + (canDrag ? "" : " disabled-coin") + ((lastRefundAnim && i === coinCnt - 1) ? " bounce-in" : "");
      c.innerHTML = "<span>100</span><span style='font-size:0.55rem;'>원</span>";
      c.addEventListener("pointerdown", (e) => startCoinDrag(e, c));
      tray.appendChild(c);
    }}
    lastRefundAnim = false;
  }}

  function updateHud(bannerText) {{
    document.getElementById("hudMoney").textContent = `💰 남은 돈: ${{money}}원`;
    document.getElementById("hudSolved").textContent = `🧸 성공: ${{solvedCount}} / ${{WORD_POOL.length}}`;
    document.getElementById("hudStreak").textContent = `🔥 ${{streak}}연속`;
    const bestNow = Math.max(CFG.best || 0, solvedCount);
    document.getElementById("hudBest").textContent = `🏆 최고: ${{bestNow}}문제`;

    const plate = document.getElementById("coinSlotPlate");
    const led = document.getElementById("coinLed");
    const hintTxt = document.getElementById("slotHintTxt");
    const grabBtn = document.getElementById("btnGrab");

    if (state === "need_coin") {{
      plate.className = "coin-slot-plate" + (money >= 100 ? " waiting" : "");
      led.className = "coin-led";
      led.textContent = "100원";
      hintTxt.textContent = money >= 100 ? "⬆️ 동전을 끌어다 쏙!" : "💸 동전 소진";
      grabBtn.disabled = true;
    }} else if (state === "aiming") {{
      plate.className = "coin-slot-plate active-play";
      led.className = "coin-led ready";
      led.textContent = "READY";
      hintTxt.textContent = "✅ 100원 투입됨!";
      grabBtn.disabled = false;
    }} else {{
      plate.className = "coin-slot-plate active-play";
      led.className = "coin-led ready";
      led.textContent = "PLAY";
      hintTxt.textContent = "🎮 뽑기 작동 중";
      grabBtn.disabled = true;
    }}

    renderCoinWallet();

    if (bannerText) {{
      document.getElementById("statusBanner").textContent = bannerText;
    }}
  }}

  function addToyToShelf(wordObj) {{
    const emptyEl = document.getElementById("shelfEmpty");
    if (emptyEl) emptyEl.remove();
    const pill = document.createElement("span");
    pill.className = "toy-pill";
    pill.textContent = `${{wordObj.toy}} ${{wordObj.word}}`;
    document.getElementById("toyShelf").appendChild(pill);
  }}

  // ── 100원 동전 투입 애니메이션 + 처리 ──
  let coinInserting = false;
  function commitCoinInsert(ghostEl) {{
    if (state !== "need_coin" || money < 100 || coinInserting) {{
      if (ghostEl) ghostEl.remove();
      return;
    }}
    coinInserting = true;
    const slitRect = document.getElementById("coinSlitHousing").getBoundingClientRect();
    const sx = slitRect.left + slitRect.width / 2;
    const sy = slitRect.top + slitRect.height / 2;

    if (!ghostEl) {{
      ghostEl = document.createElement("div");
      ghostEl.className = "drag-coin-ghost";
      ghostEl.innerHTML = "<span>100</span><span style='font-size:0.62rem;'>원</span>";
      ghostEl.style.left = sx + "px";
      ghostEl.style.top = (sy + 48) + "px";
      document.body.appendChild(ghostEl);
    }}

    sfxCoin();
    requestAnimationFrame(() => {{
      ghostEl.style.left = sx + "px";
      ghostEl.style.top = sy + "px";
      ghostEl.classList.add("slotting");
    }});
    spawnSlotSparkles(sx, sy, "-100원 ✨ PLAY!");

    setTimeout(() => {{
      ghostEl.remove();
      coinInserting = false;
      money -= 100;
      state = "aiming";
      clawOpen = 0.8;
      updateHud("🕹️ 조이스틱으로 위치를 맞추고 🔴 뽑기! 버튼을 누르세요!");
    }}, 260);
  }}

  function insertCoin() {{
    commitCoinInsert(null);
  }}

  // ── 100원 동전 드래그 앤 드롭 (터치·마우스 모두 지원) ──
  function isOverCoinSlot(x, y) {{
    const r = document.getElementById("coinSlotPlate").getBoundingClientRect();
    const pad = 32;
    return (x >= r.left - pad && x <= r.right + pad && y >= r.top - pad && y <= r.bottom + pad);
  }}

  function startCoinDrag(e, srcCoinEl) {{
    if (state !== "need_coin" || money < 100 || coinInserting) return;
    e.preventDefault();
    srcCoinEl.classList.add("dragging-src");

    const ghost = document.createElement("div");
    ghost.className = "drag-coin-ghost";
    ghost.innerHTML = "<span>100</span><span style='font-size:0.62rem;'>원</span>";
    ghost.style.left = e.clientX + "px";
    ghost.style.top = e.clientY + "px";
    document.body.appendChild(ghost);

    const plate = document.getElementById("coinSlotPlate");
    let movedDist = 0;
    const startX = e.clientX;
    const startY = e.clientY;

    function onMove(ev) {{
      ev.preventDefault();
      movedDist = Math.max(movedDist, Math.hypot(ev.clientX - startX, ev.clientY - startY));
      ghost.style.left = ev.clientX + "px";
      ghost.style.top = ev.clientY + "px";
      if (isOverCoinSlot(ev.clientX, ev.clientY)) {{
        plate.classList.add("drop-hover");
      }} else {{
        plate.classList.remove("drop-hover");
      }}
    }}

    function onUp(ev) {{
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
      plate.classList.remove("drop-hover");
      srcCoinEl.classList.remove("dragging-src");

      if (isOverCoinSlot(ev.clientX, ev.clientY)) {{
        commitCoinInsert(ghost);
      }} else {{
        ghost.remove();
        if (movedDist < 8) {{
          document.getElementById("statusBanner").textContent = "👆 100원 동전을 위의 동전 구멍에 쏙 끌어다 넣어주세요!";
        }}
      }}
    }}

    window.addEventListener("pointermove", onMove, {{ passive: false }});
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
  }}

  // ── 뽑기(하강) 시작 ──
  function triggerGrab() {{
    if (state !== "aiming") return;
    state = "dropping";
    moveX = 0;
    moveZ = 0;
    clawOpen = 1.0;
    beep(420, 0.12, "triangle", 0.1);
    updateHud("⬇️ 집게가 내려가는 중...");
  }}

  function findTargetCapsuleUnderClaw() {{
    let best = null;
    let bestDist = 999;
    for (const c of capsules) {{
      if (!c.alive) continue;
      const dx = (c.nx - clawX) * 1.05;
      const dz = (c.nz - clawZ) * 0.78;
      const dist = Math.hypot(dx, dz);
      if (dist < 0.115 && dist < bestDist) {{
        bestDist = dist;
        best = c;
      }}
    }}
    return best;
  }}

  // ── 2.5D 물리 & 애니메이션 루프 ──
  function tick() {{
    // 1) 4방향(상하좌우) 조이스틱 이동 (부드럽고 정밀한 감도)
    if (state === "aiming" && (moveX !== 0 || moveZ !== 0)) {{
      clawX = Math.max(0.09, Math.min(0.93, clawX + moveX * 0.0038));
      clawZ = Math.max(0.11, Math.min(0.89, clawZ + moveZ * 0.0048));
    }}

    // 2) 집게 상태 머신 (h: 0.84 천장 -> 0.16 바닥)
    if (state === "dropping") {{
      clawH -= 0.019;
      if (clawH <= 0.21) {{
        const hit = findTargetCapsuleUnderClaw();
        if (hit) {{
          grabbedCap = hit;
          state = "grabbing";
          grabTimer = 18;
          sfxGrab();
          updateHud("🧲 찰칵! 캡슐을 꽉 잡았어요!");
        }} else if (clawH <= 0.14) {{
          state = "lifting";
          grabbedCap = null;
          clawOpen = 0.22;
          updateHud("😅 빈 곳을 잡았어요! 다시 조준해 보세요 (돈 유지!)");
        }}
      }}
    }} else if (state === "grabbing") {{
      clawOpen = Math.max(0.16, clawOpen - 0.08);
      grabTimer -= 1;
      if (grabbedCap) {{
        grabbedCap.nx += (clawX - grabbedCap.nx) * 0.28;
        grabbedCap.nz += (clawZ - grabbedCap.nz) * 0.28;
        grabbedCap.h = Math.max(0.09, clawH - 0.12);
      }}
      if (grabTimer <= 0) {{
        state = "lifting";
        updateHud("⬆️ 영차영차! 캡슐을 들어올리는 중...");
      }}
    }} else if (state === "lifting") {{
      clawH += 0.017;
      if (grabbedCap) {{
        grabbedCap.nx = clawX + Math.sin(clawH * 28) * 0.005;
        grabbedCap.nz = clawZ;
        grabbedCap.h = Math.max(0.09, clawH - 0.13);
      }}
      if (clawH >= 0.84) {{
        clawH = 0.84;
        if (grabbedCap) {{
          state = "carrying";
          updateHud("📦 앞쪽 출구로 캡슐을 옮기는 중...");
        }} else {{
          state = "aiming";
          clawOpen = 0.82;
          updateHud("🕹️ 상하좌우 조이스틱으로 캡슐 위 과녁을 맞춰 🔴 뽑기!");
        }}
      }}
    }} else if (state === "carrying") {{
      const dx = CHUTE_NX - clawX;
      const dz = CHUTE_NZ - clawZ;
      const dist = Math.hypot(dx, dz);
      const step = 0.013;
      if (dist <= step) {{
        clawX = CHUTE_NX;
        clawZ = CHUTE_NZ;
        clawOpen = 1.0;
        state = "releasing";
        sfxPop();
        updateHud("📦 톡! 캡슐이 출구로 떨어집니다!");
      }} else {{
        clawX += (dx / dist) * step;
        clawZ += (dz / dist) * step;
      }}
      if (grabbedCap) {{
        grabbedCap.nx = clawX;
        grabbedCap.nz = clawZ;
        grabbedCap.h = clawH - 0.13;
      }}
    }} else if (state === "releasing") {{
      if (grabbedCap) {{
        grabbedCap.h -= 0.042;
        grabbedCap.rot += 0.18;
        if (grabbedCap.h <= 0.06) {{
          const pt = project(grabbedCap.nx, 0.10, grabbedCap.nz);
          spawnSparkles(pt.x, pt.y, "#fde047");
          const cap = grabbedCap;
          grabbedCap = null;
          state = "quiz";
          openQuizModal(cap);
        }}
      }}
    }}

    // 파티클 업데이트
    for (let i = sparkles.length - 1; i >= 0; i--) {{
      const p = sparkles[i];
      p.x += p.vx;
      p.y += p.vy;
      p.vy += 0.12;
      p.life -= 0.03;
      if (p.life <= 0) sparkles.splice(i, 1);
    }}

    drawScene();
    requestAnimationFrame(tick);
  }}

  // ── 사실적인 3D 가챠 캡슐 렌더링 ──
  function drawCapsule(c, isTargeted=false) {{
    const p = project(c.nx, c.h, c.nz);
    const pf = project(c.nx, 0.0, c.nz);
    const R = c.r * p.s;

    // 1) 바닥 접지 그림자 (들려 올라갈수록 작고 연해짐)
    const liftFactor = Math.max(0.32, 1 - (c.h - 0.09) * 0.9);
    ctx.save();
    ctx.beginPath();
    ctx.ellipse(pf.x, pf.y + 4 * pf.s, R * 0.92 * liftFactor, R * 0.36 * liftFactor, 0, 0, Math.PI * 2);
    ctx.fillStyle = `rgba(15, 23, 42, ${{0.28 * liftFactor}})`;
    ctx.fill();

    // 조준 중인 캡슐 강조 황금 링
    if (isTargeted && state === "aiming") {{
      ctx.beginPath();
      ctx.ellipse(pf.x, pf.y + 4 * pf.s, R * 1.18, R * 0.48, 0, 0, Math.PI * 2);
      ctx.strokeStyle = "#facc15";
      ctx.lineWidth = 3;
      ctx.stroke();
    }}
    ctx.restore();

    ctx.save();
    ctx.translate(p.x, p.y);
    ctx.rotate(c.rot);

    // 2) 아래쪽 투명 아크릴 반구 (유리 재질 + 내부 인형 비침)
    ctx.save();
    ctx.beginPath();
    ctx.arc(0, 0, R, 0, Math.PI * 2);
    ctx.clip();

    const glassGrad = ctx.createRadialGradient(-R * 0.25, R * 0.25, R * 0.1, 0, 0, R);
    glassGrad.addColorStop(0, "rgba(255, 255, 255, 0.96)");
    glassGrad.addColorStop(0.62, "rgba(226, 232, 240, 0.84)");
    glassGrad.addColorStop(1, "rgba(100, 116, 139, 0.72)");
    ctx.fillStyle = glassGrad;
    ctx.fillRect(-R, 0, R * 2, R);

    // 캡슐 안쪽 귀여운 인형 (살짝 아래 반구 안에 들어앉은 느낌)
    ctx.font = `${{Math.round(R * 0.92)}}px sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(c.wordObj.toy, 0, R * 0.28);

    // 투명 돔 전면 유리 반사막
    const sheenBot = ctx.createLinearGradient(-R, 0, R, R);
    sheenBot.addColorStop(0, "rgba(255,255,255,0.34)");
    sheenBot.addColorStop(0.5, "rgba(255,255,255,0.04)");
    sheenBot.addColorStop(1, "rgba(148,163,184,0.22)");
    ctx.fillStyle = sheenBot;
    ctx.fillRect(-R, 0, R * 2, R);

    // 3) 위쪽 유광 컬러 반구 (3단계 3D 구체 음영)
    const topGrad = ctx.createRadialGradient(-R * 0.34, -R * 0.42, R * 0.08, 0, -R * 0.08, R * 1.05);
    topGrad.addColorStop(0, c.colHi);
    topGrad.addColorStop(0.45, c.colMid);
    topGrad.addColorStop(1, c.colDark);
    ctx.fillStyle = topGrad;
    ctx.fillRect(-R, -R, R * 2, R + 2);

    // 4) 가챠 캡슐 중앙 결합 홈(림 + 그림자선 + 좌우 걸쇠)
    ctx.fillStyle = "rgba(15, 23, 42, 0.28)";
    ctx.fillRect(-R, 1.5, R * 2, 2.5);
    ctx.fillStyle = "rgba(255, 255, 255, 0.9)";
    ctx.fillRect(-R, -1.5, R * 2, 3.2);

    ctx.restore();

    // 5) 구체 외곽 림 & 3D 곡면 광택 하이라이트
    ctx.beginPath();
    ctx.arc(0, 0, R, 0, Math.PI * 2);
    ctx.lineWidth = 1.8 * p.s;
    ctx.strokeStyle = "rgba(15, 23, 42, 0.32)";
    ctx.stroke();

    // 강한 곡면 창문 하이라이트 (좌상단)
    ctx.beginPath();
    ctx.ellipse(-R * 0.35, -R * 0.44, R * 0.28, R * 0.14, -0.52, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(255, 255, 255, 0.78)";
    ctx.fill();

    // 보조 반짝임 점
    ctx.beginPath();
    ctx.arc(-R * 0.56, -R * 0.20, R * 0.07, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(255, 255, 255, 0.65)";
    ctx.fill();

    // 아래 반구 림 반사광
    ctx.beginPath();
    ctx.arc(0, 0, R * 0.86, 0.28 * Math.PI, 0.72 * Math.PI);
    ctx.strokeStyle = "rgba(255, 255, 255, 0.48)";
    ctx.lineWidth = 2.2 * p.s;
    ctx.lineCap = "round";
    ctx.stroke();

    ctx.restore();
  }}

  // ── 사실적인 3발 크롬 기계 집게 (뒤발톱 + 앞발톱 2단계 분리 렌더링) ──
  function drawClawBackProng(pHead) {{
    const s = pHead.s;
    const x = pHead.x;
    const y = pHead.y;
    const openPx = (6 + clawOpen * 8) * s;
    // 캡슐 뒤로 감싸는 3번째 중앙 뒷발톱
    ctx.save();
    ctx.strokeStyle = "#475569";
    ctx.lineWidth = 5 * s;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(x, y + 8 * s);
    ctx.quadraticCurveTo(x, y + 26 * s, x, y + 40 * s - openPx * 0.25);
    ctx.stroke();
    ctx.fillStyle = "#991b1b";
    ctx.beginPath();
    ctx.arc(x, y + 40 * s - openPx * 0.25, 3.8 * s, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }}

  function drawClawFront(pTop, pHead) {{
    const s = pHead.s;
    const x = pHead.x;
    const y = pHead.y;

    // 1) 꼬임 강철 케이블
    const cableGrad = ctx.createLinearGradient(x - 3 * s, 0, x + 3 * s, 0);
    cableGrad.addColorStop(0, "#1e293b");
    cableGrad.addColorStop(0.5, "#e2e8f0");
    cableGrad.addColorStop(1, "#334155");
    ctx.strokeStyle = cableGrad;
    ctx.lineWidth = 4.2 * s;
    ctx.beginPath();
    ctx.moveTo(pTop.x, pTop.y + 8 * s);
    ctx.lineTo(x, y - 14 * s);
    ctx.stroke();

    // 2) 관절형 좌·우 크롬 강철 발톱 (상단 링크 + 리벳 관절 + 하단 고무팁)
    const spread = (16 + clawOpen * 22) * s;
    const tipIn = (8 + clawOpen * 15) * s;
    const elbowY = y + 24 * s;
    const tipY = y + 46 * s;

    [-1, 1].forEach((side) => {{
      const sx = x + side * 8 * s;
      const ex = x + side * spread;
      const tx = x + side * tipIn;

      // 그림자 외곽선
      ctx.strokeStyle = "rgba(15, 23, 42, 0.45)";
      ctx.lineWidth = 8.5 * s;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.beginPath();
      ctx.moveTo(sx, y + 5 * s);
      ctx.lineTo(ex, elbowY);
      ctx.quadraticCurveTo(ex + side * 2 * s, elbowY + 13 * s, tx, tipY);
      ctx.stroke();

      // 크롬 강철 본체
      const armGrad = ctx.createLinearGradient(sx, y, ex, tipY);
      armGrad.addColorStop(0, "#f8fafc");
      armGrad.addColorStop(0.45, "#94a3b8");
      armGrad.addColorStop(1, "#475569");
      ctx.strokeStyle = armGrad;
      ctx.lineWidth = 5.4 * s;
      ctx.beginPath();
      ctx.moveTo(sx, y + 5 * s);
      ctx.lineTo(ex, elbowY);
      ctx.quadraticCurveTo(ex + side * 2 * s, elbowY + 13 * s, tx, tipY);
      ctx.stroke();

      // 금속 팔꿈치 리벳 볼트
      ctx.fillStyle = "#e2e8f0";
      ctx.beginPath();
      ctx.arc(ex, elbowY, 3.6 * s, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#334155";
      ctx.lineWidth = 1.2 * s;
      ctx.stroke();

      // 발톱 끝 빨간 미끄럼방지 고무 패드
      ctx.fillStyle = "#e11d48";
      ctx.beginPath();
      ctx.arc(tx, tipY, 4.4 * s, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#fecdd3";
      ctx.beginPath();
      ctx.arc(tx - side * 1.2 * s, tipY - 1.2 * s, 1.5 * s, 0, Math.PI * 2);
      ctx.fill();
    }});

    // 3) 3D 원통형 크롬·레드 집게 모터 하우징
    const hw = 18 * s;
    const hh = 22 * s;
    const bodyGrad = ctx.createLinearGradient(x - hw, y, x + hw, y);
    bodyGrad.addColorStop(0, "#475569");
    bodyGrad.addColorStop(0.32, "#f1f5f9");
    bodyGrad.addColorStop(0.65, "#94a3b8");
    bodyGrad.addColorStop(1, "#1e293b");
    ctx.fillStyle = bodyGrad;
    ctx.beginPath();
    ctx.roundRect(x - hw * 0.65, y - hh * 0.72, hw * 1.3, hh * 0.65, 5 * s);
    ctx.fill();

    // 빨간 하부 캡 + 상태 LED
    const capGrad = ctx.createLinearGradient(x - hw, y, x + hw, y);
    capGrad.addColorStop(0, "#881337");
    capGrad.addColorStop(0.35, "#fb7185");
    capGrad.addColorStop(0.7, "#e11d48");
    capGrad.addColorStop(1, "#4c0519");
    ctx.fillStyle = capGrad;
    ctx.beginPath();
    ctx.roundRect(x - hw, y - 3 * s, hw * 2, 13 * s, 6 * s);
    ctx.fill();

    // LED 표시등 (조준=노랑, 잡는중=빨강, 성공보유=초록)
    ctx.fillStyle = grabbedCap ? "#4ade80" : (state === "aiming" ? "#fde047" : "#fb7185");
    ctx.beginPath();
    ctx.arc(x, y + 3.5 * s, 3.6 * s, 0, Math.PI * 2);
    ctx.fill();
  }}

  function drawScene() {{
    ctx.clearRect(0, 0, W, H);

    // ── 1) 2.5D 원근감 인형뽑기 유리 캐비닛 내부 ──
    // 뒷벽
    const backGrad = ctx.createLinearGradient(0, BACK_TOP, 0, BACK_BOT);
    backGrad.addColorStop(0, "#dbeafe");
    backGrad.addColorStop(0.6, "#ede9fe");
    backGrad.addColorStop(1, "#fce7f3");
    ctx.fillStyle = backGrad;
    ctx.fillRect(BACK_L, BACK_TOP, BACK_R - BACK_L, BACK_BOT - BACK_TOP);

    // 뒷벽 파스텔 아케이드 세로 스트라이프
    ctx.fillStyle = "rgba(255,255,255,0.34)";
    for (let sx = BACK_L + 22; sx < BACK_R - 10; sx += 44) {{
      ctx.fillRect(sx, BACK_TOP, 22, BACK_BOT - BACK_TOP);
    }}

    // 왼쪽·오른쪽 측면 원근 벽
    const sideGradL = ctx.createLinearGradient(FRONT_L, 0, BACK_L, 0);
    sideGradL.addColorStop(0, "#bfdbfe");
    sideGradL.addColorStop(1, "#e0e7ff");
    ctx.fillStyle = sideGradL;
    ctx.beginPath();
    ctx.moveTo(FRONT_L, FRONT_TOP); ctx.lineTo(BACK_L, BACK_TOP);
    ctx.lineTo(BACK_L, BACK_BOT); ctx.lineTo(FRONT_L, FRONT_BOT);
    ctx.closePath(); ctx.fill();

    const sideGradR = ctx.createLinearGradient(FRONT_R, 0, BACK_R, 0);
    sideGradR.addColorStop(0, "#fbcfe8");
    sideGradR.addColorStop(1, "#e0e7ff");
    ctx.fillStyle = sideGradR;
    ctx.beginPath();
    ctx.moveTo(FRONT_R, FRONT_TOP); ctx.lineTo(BACK_R, BACK_TOP);
    ctx.lineTo(BACK_R, BACK_BOT); ctx.lineTo(FRONT_R, FRONT_BOT);
    ctx.closePath(); ctx.fill();

    // 천장 원근면
    ctx.fillStyle = "#1e293b";
    ctx.beginPath();
    ctx.moveTo(FRONT_L, FRONT_TOP); ctx.lineTo(BACK_L, BACK_TOP);
    ctx.lineTo(BACK_R, BACK_TOP); ctx.lineTo(FRONT_R, FRONT_TOP);
    ctx.closePath(); ctx.fill();

    // 바닥 원근면 (깊이감 격자 포함!)
    const floorGrad = ctx.createLinearGradient(0, BACK_BOT, 0, FRONT_BOT);
    floorGrad.addColorStop(0, "#cbd5e1");
    floorGrad.addColorStop(0.55, "#e2e8f0");
    floorGrad.addColorStop(1, "#f1f5f9");
    ctx.fillStyle = floorGrad;
    ctx.beginPath();
    ctx.moveTo(BACK_L, BACK_BOT); ctx.lineTo(BACK_R, BACK_BOT);
    ctx.lineTo(FRONT_R, FRONT_BOT); ctx.lineTo(FRONT_L, FRONT_BOT);
    ctx.closePath(); ctx.fill();

    // 바닥 원근 격자선 (앞·뒤 깊이감을 직관적으로 보여줌)
    ctx.strokeStyle = "rgba(100, 116, 139, 0.22)";
    ctx.lineWidth = 1.2;
    for (let z = 0.2; z <= 0.85; z += 0.2) {{
      const p1 = project(0, 0, z), p2 = project(1, 0, z);
      ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke();
    }}
    for (let x = 0.2; x <= 0.85; x += 0.2) {{
      const p1 = project(x, 0, 0), p2 = project(x, 0, 1);
      ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke();
    }}

    // 내부 모서리 프레임 선
    ctx.strokeStyle = "rgba(71, 85, 105, 0.45)";
    ctx.lineWidth = 2;
    ctx.strokeRect(BACK_L, BACK_TOP, BACK_R - BACK_L, BACK_BOT - BACK_TOP);

    // ── 2) 앞쪽 왼쪽 3D 투명 아크릴 출구(DROP CHUTE) 박스 ──
    const cBL = project(0.01, 0, 0.56), cBR = project(0.24, 0, 0.56);
    const cFL = project(0.01, 0, 0.99), cFR = project(0.24, 0, 0.99);
    const cBLt = project(0.01, 0.26, 0.56), cBRt = project(0.24, 0.26, 0.56);
    const cFLt = project(0.01, 0.26, 0.99), cFRt = project(0.24, 0.26, 0.99);

    // 어두운 출구 구멍 바닥
    ctx.fillStyle = "rgba(15, 23, 42, 0.72)";
    ctx.beginPath();
    ctx.moveTo(cBL.x, cBL.y); ctx.lineTo(cBR.x, cBR.y);
    ctx.lineTo(cFR.x, cFR.y); ctx.lineTo(cFL.x, cFL.y);
    ctx.closePath(); ctx.fill();

    // 출구 뒤/우측 유리 칸막이
    ctx.fillStyle = "rgba(56, 189, 248, 0.22)";
    ctx.beginPath();
    ctx.moveTo(cBR.x, cBR.y); ctx.lineTo(cFR.x, cFR.y);
    ctx.lineTo(cFRt.x, cFRt.y); ctx.lineTo(cBRt.x, cBRt.y);
    ctx.closePath(); ctx.fill();

    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(cBLt.x, cBLt.y); ctx.lineTo(cBRt.x, cBRt.y);
    ctx.lineTo(cFRt.x, cFRt.y); ctx.lineTo(cFLt.x, cFLt.y);
    ctx.stroke();

    const chuteCenter = project(CHUTE_NX, 0.04, CHUTE_NZ);
    ctx.fillStyle = "#fef08a";
    ctx.font = "bold 13px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("📦 출구", chuteCenter.x, chuteCenter.y - 2);

    // ── 3) 천장 X-Z 양방향 크레인 레일 & 이동형 크로스빔 ──
    // 좌·우 앞뒤(Z) 가이드 레일
    ctx.strokeStyle = "#64748b";
    ctx.lineWidth = 6;
    const rL0 = project(0.03, 0.99, 0.04), rL1 = project(0.03, 0.99, 0.96);
    const rR0 = project(0.97, 0.99, 0.04), rR1 = project(0.97, 0.99, 0.96);
    ctx.beginPath(); ctx.moveTo(rL0.x, rL0.y); ctx.lineTo(rL1.x, rL1.y); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(rR0.x, rR0.y); ctx.lineTo(rR1.x, rR1.y); ctx.stroke();

    // clawZ 위치에 따라 앞뒤로 움직이는 가로 금속 크로스빔!
    const beamL = project(0.02, 0.98, clawZ);
    const beamR = project(0.98, 0.98, clawZ);
    ctx.strokeStyle = "#94a3b8";
    ctx.lineWidth = 8 * beamL.s;
    ctx.beginPath(); ctx.moveTo(beamL.x, beamL.y); ctx.lineTo(beamR.x, beamR.y); ctx.stroke();
    ctx.strokeStyle = "#e2e8f0";
    ctx.lineWidth = 2.5 * beamL.s;
    ctx.beginPath(); ctx.moveTo(beamL.x, beamL.y - 2 * beamL.s); ctx.lineTo(beamR.x, beamR.y - 2 * beamL.s); ctx.stroke();

    // 크로스빔 위 레드·크롬 트롤리
    const pTop = project(clawX, 0.98, clawZ);
    const pHead = project(clawX, clawH, clawZ);
    const pFloorAim = project(clawX, 0.0, clawZ);
    const tw = 24 * pTop.s;
    ctx.fillStyle = "#e11d48";
    ctx.beginPath();
    ctx.roundRect(pTop.x - tw, pTop.y - 8 * pTop.s, tw * 2, 16 * pTop.s, 5);
    ctx.fill();
    ctx.fillStyle = "#fecdd3";
    ctx.fillRect(pTop.x - tw * 0.65, pTop.y - 4 * pTop.s, tw * 1.3, 4 * pTop.s);

    // ── 4) 바닥 3D 조준 과녁 + 수직 레이저 가이드 (상하좌우 깊이 조준을 초등학생도 한눈에!) ──
    const targetedCap = (state === "aiming") ? findTargetCapsuleUnderClaw() : null;
    if (state === "aiming") {{
      // 바닥 과녁 링
      ctx.save();
      ctx.beginPath();
      ctx.ellipse(pFloorAim.x, pFloorAim.y, 26 * pFloorAim.s, 11 * pFloorAim.s, 0, 0, Math.PI * 2);
      ctx.strokeStyle = targetedCap ? "#16a34a" : "rgba(239, 68, 68, 0.8)";
      ctx.lineWidth = 2.6;
      ctx.stroke();
      ctx.beginPath();
      ctx.ellipse(pFloorAim.x, pFloorAim.y, 6 * pFloorAim.s, 3 * pFloorAim.s, 0, 0, Math.PI * 2);
      ctx.fillStyle = targetedCap ? "#22c55e" : "#ef4444";
      ctx.fill();

      // 수직 조준 점선
      ctx.setLineDash([5, 5]);
      ctx.strokeStyle = targetedCap ? "rgba(34, 197, 94, 0.72)" : "rgba(239, 68, 68, 0.55)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(pHead.x, pHead.y + 38 * pHead.s);
      ctx.lineTo(pFloorAim.x, pFloorAim.y);
      ctx.stroke();
      ctx.restore();
    }}

    // ── 5) 깊이(nz) 순서 정렬 렌더링 (Painter's Algorithm: 뒤 -> 집게 -> 앞) ──
    const aliveCaps = capsules.filter(c => c.alive && c !== grabbedCap).sort((a, b) => a.nz - b.nz);
    for (const c of aliveCaps) {{
      if (c.nz < clawZ) drawCapsule(c, c === targetedCap);
    }}

    // 집게 뒷발톱 -> 잡힌 캡슐 -> 집게 앞발톱 & 모터
    drawClawBackProng(pHead);
    if (grabbedCap) drawCapsule(grabbedCap, false);
    drawClawFront(pTop, pHead);

    // 집게보다 앞쪽에 있는 캡슐들 (진짜 3D 겹침 표현!)
    for (const c of aliveCaps) {{
      if (c.nz >= clawZ) drawCapsule(c, c === targetedCap);
    }}

    // ── 6) 전면 쇼케이스 유리 은은한 대각선 반사광 ──
    ctx.save();
    ctx.fillStyle = "rgba(255, 255, 255, 0.08)";
    ctx.beginPath();
    ctx.moveTo(45, 0); ctx.lineTo(135, 0); ctx.lineTo(40, H); ctx.lineTo(-20, H);
    ctx.closePath(); ctx.fill();
    ctx.beginPath();
    ctx.moveTo(160, 0); ctx.lineTo(190, 0); ctx.lineTo(95, H); ctx.lineTo(65, H);
    ctx.closePath(); ctx.fill();
    ctx.restore();

    // 7) 반짝이 파티클
    for (const p of sparkles) {{
      ctx.globalAlpha = Math.max(0, p.life);
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(p.x, p.y, 4, 0, Math.PI * 2);
      ctx.fill();
    }}
    ctx.globalAlpha = 1;
  }}

  // ══════════════════════════════════════════════════════════════════
  // 캡슐 퀴즈 모달 로직
  // ══════════════════════════════════════════════════════════════════
  let activeCap = null;
  let quizLocked = false;
  let spSlots = [];
  let spPool = [];

  function openQuizModal(cap) {{
    activeCap = cap;
    quizLocked = false;
    const wObj = cap.wordObj;
    totalAttempts += 1;

    document.getElementById("quizToy").textContent = wObj.toy;
    const mEl = document.getElementById("quizMeaning");
    const subEl = document.getElementById("quizSub");
    const exEl = document.getElementById("quizEx");
    // 퀴즈 중에는 한글 뜻을 숨기고 빈칸 예문만 크게 표시 (예문이 없는 단어일 때만 뜻 폴백)
    if (wObj.blanked) {{
      mEl.style.display = "none";
      subEl.style.display = "none";
      exEl.style.display = "block";
      exEl.style.fontSize = "1.22rem";
      exEl.style.padding = "14px 16px";
      exEl.textContent = "📖 " + wObj.blanked;
    }} else {{
      mEl.style.display = "block";
      mEl.textContent = wObj.meaning;
      subEl.style.display = "none";
      exEl.style.display = "none";
    }}

    const fb = document.getElementById("quizFb");
    fb.className = "quiz-fb";
    fb.textContent = "";

    const chArea = document.getElementById("quizChoices");
    const spArea = document.getElementById("quizSpell");

    if (wObj.q_type === "spell") {{
      document.getElementById("quizBadge").textContent = "✨ 스펠링 캡슐! 맞히면 100원 환불!";
      chArea.style.display = "none";
      spArea.style.display = "block";
      initModalSpell(wObj.word);
    }} else {{
      document.getElementById("quizBadge").textContent = "🥚 캡슐 개봉! 맞히면 100원 환불!";
      spArea.style.display = "none";
      chArea.style.display = "grid";
      chArea.innerHTML = "";
      wObj.options.forEach(opt => {{
        const b = document.createElement("button");
        b.type = "button";
        b.className = "choice-btn";
        b.textContent = opt;
        b.onclick = () => {{
          if (quizLocked) return;
          const ok = opt.trim().toLowerCase() === wObj.word.trim().toLowerCase();
          document.querySelectorAll("#quizChoices .choice-btn").forEach(el => {{
            if (el.textContent.trim().toLowerCase() === wObj.word.trim().toLowerCase()) el.classList.add("ok");
          }});
          if (!ok) b.classList.add("err");
          resolveQuiz(ok, opt);
        }};
        chArea.appendChild(b);
      }});
    }}

    document.getElementById("quizModal").classList.add("open");
  }}

  function renderModalSpell() {{
    const sEl = document.getElementById("qSpellSlots");
    const tEl = document.getElementById("qSpellTiles");
    sEl.innerHTML = "";
    tEl.innerHTML = "";

    spSlots.forEach((slotObj, i) => {{
      const d = document.createElement("div");
      d.className = "spell-slot" + (slotObj ? (slotObj.hinted ? " hinted" : " filled") : "");
      d.textContent = slotObj ? slotObj.ch : "";
      d.onclick = () => {{
        if (quizLocked || !slotObj || slotObj.hinted) return;
        const p = spPool.find(x => x.id === slotObj.id);
        if (p) p.used = false;
        spSlots[i] = null;
        renderModalSpell();
      }};
      sEl.appendChild(d);
    }});

    spPool.forEach(p => {{
      const b = document.createElement("button");
      b.type = "button";
      b.className = "letter-tile" + (p.used ? " used" : "");
      b.textContent = p.ch;
      b.onclick = () => {{
        if (quizLocked || p.used) return;
        const ei = spSlots.findIndex(x => x === null);
        if (ei === -1) return;
        beep(560, 0.05, "triangle", 0.1);
        p.used = true;
        spSlots[ei] = {{ id: p.id, ch: p.ch, hinted: false }};
        renderModalSpell();
      }};
      tEl.appendChild(b);
    }});
  }}

  function initModalSpell(word) {{
    const chars = word.split("");
    spSlots = chars.map(() => null);
    spPool = chars.map((ch, i) => ({{ id: i, ch, used: false }}));
    for (let i = spPool.length - 1; i > 0; i--) {{
      const j = Math.floor(Math.random() * (i + 1));
      [spPool[i], spPool[j]] = [spPool[j], spPool[i]];
    }}
    renderModalSpell();
  }}

  document.getElementById("qSpellClear").onclick = () => {{
    if (quizLocked) return;
    spSlots.forEach((s, i) => {{
      if (s && !s.hinted) {{
        const p = spPool.find(x => x.id === s.id);
        if (p) p.used = false;
        spSlots[i] = null;
      }}
    }});
    renderModalSpell();
  }};

  document.getElementById("qSpellHint").onclick = () => {{
    if (quizLocked || !activeCap) return;
    const word = activeCap.wordObj.word;
    const ei = spSlots.findIndex(x => x === null);
    if (ei === -1) return;
    const targetCh = word[ei];
    let mp = spPool.find(p => !p.used && p.ch.toLowerCase() === targetCh.toLowerCase());
    if (!mp) {{
      const wi = spSlots.findIndex((s, i) => s && !s.hinted && s.ch.toLowerCase() === targetCh.toLowerCase() && i !== ei);
      if (wi !== -1) {{
        mp = spPool.find(p => p.id === spSlots[wi].id);
        spSlots[wi] = null;
      }}
    }}
    if (mp) {{
      mp.used = true;
      spSlots[ei] = {{ id: mp.id, ch: mp.ch, hinted: true }};
      renderModalSpell();
    }}
  }};

  document.getElementById("qSpellSubmit").onclick = () => {{
    if (quizLocked || !activeCap) return;
    const word = activeCap.wordObj.word;
    const ans = spSlots.map(s => s ? s.ch : "").join("");
    if (ans.length < word.length) {{
      const fb = document.getElementById("quizFb");
      fb.className = "quiz-fb err";
      fb.textContent = "빈칸에 모든 알파벳을 채운 뒤 확인을 눌러주세요!";
      return;
    }}
    resolveQuiz(ans.toLowerCase() === word.toLowerCase(), ans);
  }};

  document.getElementById("quizTtsBtn").onclick = () => {{
    if (activeCap) speakWord(activeCap.wordObj.word);
  }};

  function resolveQuiz(isCorrect, userInput) {{
    quizLocked = true;
    const wObj = activeCap.wordObj;
    const fb = document.getElementById("quizFb");
    speakWord(wObj.word);

    details.push({{
      word: wObj.word,
      example: wObj.example || "",
      user_input: userInput,
      is_correct: isCorrect
    }});

    if (isCorrect) {{
      // 정답 -> 100원 환불! 돈이 줄어들지 않음!
      money += 100;
      solvedCount += 1;
      streak += 1;
      if (streak > maxStreak) maxStreak = streak;
      collectedToys.push(wObj.toy);
      activeCap.alive = false;
      addToyToShelf(wObj);
      sfxWin();
      fb.className = "quiz-fb ok";
      fb.textContent = `🎉 정답! "${{wObj.word}}" · 💰 100원 돌려받았어요! (남은 돈 ${{money}}원)`;
    }} else {{
      // 오답 -> 투입한 100원 소모! 캡슐은 통 안 원래 자리로 복귀
      streak = 0;
      activeCap.nx = activeCap.baseNx;
      activeCap.nz = activeCap.baseNz;
      activeCap.h = activeCap.baseH;
      activeCap.rot = 0;
      sfxWrong();
      fb.className = "quiz-fb err";
      fb.textContent = `😢 아쉽다! 정답은 "${{wObj.word}}" (${{wObj.meaning}}) · 💸 100원 소모! (남은 돈 ${{money}}원)`;
    }}

    updateHud();

    setTimeout(() => {{
      document.getElementById("quizModal").classList.remove("open");
      activeCap = null;
      clawX = 0.56;
      clawZ = 0.48;
      clawH = 0.84;
      clawOpen = 0.28;

      // 모든 단어 캡슐을 다 맞췄으면 즉시 축하 & 올클리어!
      const aliveCnt = capsules.filter(c => c.alive).length;
      if (aliveCnt === 0) {{
        showGameOver(true);
      }} else if (money < 100) {{
        showGameOver(false);
      }} else {{
        state = "need_coin";
        if (isCorrect) {{
          lastRefundAnim = true;
          sfxCoinReturn();
          const sr = document.getElementById("coinSlitHousing").getBoundingClientRect();
          spawnSlotSparkles(sr.left + sr.width / 2, sr.top + sr.height / 2, "+100원 환불! 🪙");
        }}
        updateHud(isCorrect
          ? `🎉 100원 환불! 남은 캡슐 ${{aliveCnt}}개 · 🪙 동전을 넣어 계속 도전하세요!`
          : `🪙 남은 돈 ${{money}}원 · 남은 캡슐 ${{aliveCnt}}개! 동전을 넣어 도전하세요!`);
      }}
    }}, isCorrect ? 1250 : 1750);
  }}

  let didAllClear = false;

  function showGameOver(allCleared) {{
    state = "gameover";
    didAllClear = !!allCleared;
    document.getElementById("machineWrap").style.display = "none";
    const card = document.getElementById("gameOverCard");
    card.style.display = "block";
    sfxWin();

    if (allCleared) {{
      document.getElementById("goTitle").textContent = "🎉 축하합니다! 모든 단어 캡슐 올클리어!";
      document.getElementById("goScore").textContent = `전체 ${{solvedCount}} / ${{WORD_POOL.length}}문제 완벽 성공!`;
      document.getElementById("goToys").textContent = collectedToys.length > 0 ? collectedToys.join(" ") : "🏆";
      if (CFG.already_claimed) {{
        document.getElementById("goMeta").textContent =
          `남은 금액 💰 ${{money}}원 · 최대 ${{maxStreak}}연속 성공 (✅ ${{CFG.date}} 단어장의 게임 코인은 이미 수령 완료! 연습 기록만 저장돼요)`;
        document.getElementById("btnClaimClaw").textContent = "📝 올클리어 기록 저장하고 돌아가기";
      }} else {{
        document.getElementById("goMeta").textContent =
          `남은 금액 💰 ${{money}}원 → 🪙 +${{money}} 코인이 내 코인에 쌓여요! (최대 ${{maxStreak}}연속 성공 · 등록 단위 1회 지급)`;
        document.getElementById("btnClaimClaw").textContent = `🎁 축하 코인 (+${{money}}🪙) 받고 저장하기!`;
      }}
    }} else {{
      document.getElementById("goTitle").textContent = "🏁 500원 챌린지 종료!";
      document.getElementById("goScore").textContent = `${{solvedCount}} / ${{WORD_POOL.length}}문제 성공!`;
      document.getElementById("goToys").textContent = collectedToys.length > 0 ? collectedToys.join(" ") : "🥚";
      document.getElementById("goMeta").textContent = CFG.already_claimed
        ? `남은 금액 0원 · 총 도전 ${{totalAttempts}}회 · 최대 ${{maxStreak}}연속 성공 (✅ ${{CFG.date}} 게임 코인 이미 수령 완료 · 연습 모드)`
        : `남은 금액 0원 · 총 도전 ${{totalAttempts}}회 · 최대 ${{maxStreak}}연속 성공 (모든 캡슐을 다 맞추면 남은 금액이 코인으로 쌓여요!)`;
      document.getElementById("btnClaimClaw").textContent = "📝 결과 저장하고 돌아가기";
    }}

    document.getElementById("btnClaimClaw").onclick = sendClawResult;
  }}

  function sendClawResult() {{
    if (synced) return;
    const payload = JSON.stringify({{
      uid: CFG.uid,
      date: CFG.date,
      solved: solvedCount,
      total_words: WORD_POOL.length,
      attempts: totalAttempts,
      max_streak: maxStreak,
      remaining_money: money,
      all_cleared: didAllClear,
      toys: collectedToys,
      details: details
    }});
    try {{
      const pw = window.parent;
      const pd = pw.document;
      let inp = pd.querySelector('input[aria-label="KIDS_CLAW_RESULT_RECEIVER"]');
      if (!inp) {{
        for (let el of pd.querySelectorAll('div[data-testid="stTextInput"] input')) {{
          if (el.getAttribute("aria-label") === "KIDS_CLAW_RESULT_RECEIVER") {{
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
        document.getElementById("clawSyncMsg").textContent = "✅ 최고 기록과 코인 보상을 저장하는 중...";
      }}
    }} catch (e) {{}}
  }}

  // ══════════════════════════════════════════════════════════════════
  // 4방향(상하좌우 360°) 3D 조이스틱 드래그 + 방향 버튼 + 키보드 컨트롤
  // ══════════════════════════════════════════════════════════════════
  const joyBase = document.getElementById("joyBase");
  const joyPivot = document.getElementById("joyPivot");
  const joyShadow = document.getElementById("joyShadow");
  const joyLedL = document.getElementById("joyLedL");
  const joyLedR = document.getElementById("joyLedR");
  const joyLedU = document.getElementById("joyLedU");
  const joyLedD = document.getElementById("joyLedD");
  let joyDragging = false;

  function setJoystickVisual(dx, dy=0, spring=false) {{
    const cx = Math.max(-26, Math.min(26, dx));
    const cy = Math.max(-22, Math.min(22, dy));
    const degZ = cx * 1.15;
    const shiftY = cy * 0.42;
    const scaleY = 1 + cy * 0.008;
    joyPivot.classList.toggle("spring-back", spring);
    joyPivot.style.transform = `translateY(${{shiftY}}px) rotate(${{degZ}}deg) scale(${{scaleY}})`;
    joyShadow.style.transform = `translate(${{cx * 0.72}}px, ${{cy * 0.35}}px) scaleX(${{1 + Math.abs(cx) * 0.015}})`;

    joyLedL.classList.toggle("lit", cx < -6);
    joyLedR.classList.toggle("lit", cx > 6);
    joyLedU.classList.toggle("lit", cy < -6);
    joyLedD.classList.toggle("lit", cy > 6);

    // 아날로그 비례 감도: 살짝 기울이면 아주 미세 이동, 끝까지 꺾으면 일정 속도로 이동
    moveX = (Math.abs(cx) > 5) ? (cx / 26) : 0;
    moveZ = (Math.abs(cy) > 5) ? (cy / 22) : 0;
  }}

  function handleJoyPointer(clientX, clientY) {{
    const rect = joyBase.getBoundingClientRect();
    const centerX = rect.left + rect.width / 2;
    const centerY = rect.top + rect.height / 2;
    setJoystickVisual(clientX - centerX, clientY - centerY, false);
  }}

  joyBase.addEventListener("pointerdown", (e) => {{
    joyDragging = true;
    joyBase.setPointerCapture(e.pointerId);
    handleJoyPointer(e.clientX, e.clientY);
  }});
  joyBase.addEventListener("pointermove", (e) => {{
    if (!joyDragging) return;
    handleJoyPointer(e.clientX, e.clientY);
  }});
  function endJoy() {{
    joyDragging = false;
    setJoystickVisual(0, 0, true);
  }}
  joyBase.addEventListener("pointerup", endJoy);
  joyBase.addEventListener("pointercancel", endJoy);

  function bindDirBtn(btn, dirX, dirZ) {{
    const down = (e) => {{
      e.preventDefault();
      btn.classList.add("active");
      setJoystickVisual(dirX * 24, dirZ * 20, false);
    }};
    const up = (e) => {{
      e.preventDefault();
      btn.classList.remove("active");
      setJoystickVisual(0, 0, true);
    }};
    btn.addEventListener("pointerdown", down);
    btn.addEventListener("pointerup", up);
    btn.addEventListener("pointerleave", up);
    btn.addEventListener("pointercancel", up);
  }}
  bindDirBtn(document.getElementById("btnLeft"), -1, 0);
  bindDirBtn(document.getElementById("btnRight"), 1, 0);
  bindDirBtn(document.getElementById("btnUp"), 0, -1);
  bindDirBtn(document.getElementById("btnDown"), 0, 1);

  document.getElementById("btnGrab").onclick = triggerGrab;
  document.getElementById("sfxToggle").onclick = () => {{
    soundOn = !soundOn;
    document.getElementById("sfxToggle").textContent = soundOn ? "🔊 효과음 ON" : "🔇 효과음 OFF";
  }};

  const heldKeys = new Set();
  function syncKeyboardJoy() {{
    const kx = (heldKeys.has("ArrowRight") ? 1 : 0) - (heldKeys.has("ArrowLeft") ? 1 : 0);
    const kz = (heldKeys.has("ArrowDown") ? 1 : 0) - (heldKeys.has("ArrowUp") ? 1 : 0);
    setJoystickVisual(kx * 24, kz * 20, (kx === 0 && kz === 0));
  }}
  document.addEventListener("keydown", (e) => {{
    if (state === "aiming") {{
      if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) {{
        e.preventDefault();
        heldKeys.add(e.key);
        syncKeyboardJoy();
      }} else if (e.key === " " || e.key === "Enter") {{
        e.preventDefault();
        triggerGrab();
      }}
    }} else if (state === "need_coin" && (e.key === " " || e.key === "Enter")) {{
      e.preventDefault();
      insertCoin();
    }}
  }});
  document.addEventListener("keyup", (e) => {{
    if (heldKeys.has(e.key)) {{
      heldKeys.delete(e.key);
      syncKeyboardJoy();
    }}
  }});

  // 초기화 및 루프 시작
  refillCapsules();
  updateHud("🪙 아래 100원 동전을 구멍에 끌어다 넣어주세요!");
  requestAnimationFrame(tick);
}})();
</script>
</body>
</html>"""


def render_claw_machine_page(get_default_date_index_fn=None):
    """🧸 영단어 인형뽑기 (500원 챌린지) 로비 · 게임 · 보상 결과 화면."""
    st.markdown(
        """
        <style>
        div[data-testid="stTextInput"]:has(input[aria-label="KIDS_CLAW_RESULT_RECEIVER"]) {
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

    available_dates = db.get_available_dates()
    if not available_dates:
        st.info("학습 데이터가 없습니다. '데이터 추가' 메뉴에서 날짜별 단어 데이터를 먼저 등록해 주세요.")
        return

    # ── 숨겨진 결과 수신 브릿지 ──
    bridge_raw = st.text_input(
        "KIDS_CLAW_RESULT_RECEIVER",
        value="",
        key="kids_claw_result_bridge",
        label_visibility="collapsed",
    )
    if bridge_raw and bridge_raw.startswith("{"):
        try:
            obj = json.loads(bridge_raw)
            uid = obj.get("uid", "")
            if uid and uid != st.session_state.get("kids_claw_last_saved_uid"):
                st.session_state.kids_claw_last_saved_uid = uid
                target_d = obj.get("date", "")
                details = obj.get("details", []) or []
                solved = int(obj.get("solved", 0))
                total_words = int(obj.get("total_words", solved))
                remaining_money = int(obj.get("remaining_money", 0))
                all_cleared = bool(obj.get("all_cleared", False))

                # 모든 캡슐을 다 맞췄을 때 남은 금액만큼 코인 적립 (단어 등록 단위당 1회 한정)
                earned_coins = 0
                already_claimed = db.has_claimed_date_game_coins(target_d)
                if all_cleared and remaining_money > 0:
                    claimed, _ = db.claim_date_game_coins(
                        remaining_money,
                        target_d,
                        f"🧸 인형뽑기 올클리어 보상 ({target_d} · 남은 금액 {remaining_money}원)",
                    )
                    if claimed:
                        earned_coins = remaining_money
                        already_claimed = False
                    else:
                        already_claimed = True

                wrong_items = [x for x in details if not x.get("is_correct")]
                if wrong_items:
                    db.save_test_result(target_d, solved, max(1, len(details)), details)

                rec = {
                    "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "word_date": target_d,
                    "solved": solved,
                    "total_words": total_words,
                    "attempts": int(obj.get("attempts", len(details))),
                    "max_streak": int(obj.get("max_streak", 0)),
                    "remaining_money": remaining_money,
                    "all_cleared": all_cleared,
                    "toys": obj.get("toys", []),
                    "earned_coins": earned_coins,
                    "already_claimed": already_claimed,
                }
                _save_claw_record(rec)
                st.session_state.kids_claw_summary = dict(rec, details=details, wrong_items=wrong_items)
                st.session_state.kids_claw_active = False
                st.rerun()
        except Exception:
            pass

    records = _load_claw_records()
    best_solved = max((r.get("solved", 0) for r in records), default=0)

    # ── CASE 1: 챌린지 완료 보상 화면 ──
    summary = st.session_state.get("kids_claw_summary")
    if summary and not st.session_state.get("kids_claw_active", False):
        tot_w = summary.get("total_words", summary["solved"])
        if summary.get("all_cleared"):
            st.balloons()
            if summary.get("earned_coins", 0) > 0:
                st.success(
                    f"🎉 **축하합니다! {tot_w}개 단어 캡슐을 모두 다 맞췄어요!**  \n"
                    f"남은 금액 **💰 {summary.get('remaining_money', 0)}원**이 그대로 코인에 쌓였습니다 (**🪙 +{summary['earned_coins']} 코인** 적립 완료 · 등록 단위 1회 한정)!"
                )
            elif summary.get("already_claimed"):
                st.success(
                    f"🎉 **축하합니다! {tot_w}개 단어 캡슐을 모두 다 맞췄어요!**  \n"
                    f"남은 금액 **💰 {summary.get('remaining_money', 0)}원** 기록 달성! "
                    f"(✅ **{summary['word_date']}** 단어장의 게임 코인은 이미 수령 완료하여 추가 코인은 지급되지 않습니다 · 단어 등록 단위 1회 한정)"
                )
            else:
                st.success(f"🎉 **축하합니다! {tot_w}개 단어 캡슐을 모두 다 맞췄어요!**")
        else:
            if summary.get("already_claimed"):
                st.warning(
                    f"🏁 **500원 챌린지 종료!** 총 **{summary['solved']} / {tot_w}문제** 성공 · "
                    f"(✅ **{summary['word_date']}** 단어장은 이미 게임 코인을 수령하여 연습 모드로 기록되었어요)"
                )
            else:
                st.warning(
                    f"🏁 **500원 챌린지 종료!** 총 **{summary['solved']} / {tot_w}문제** 성공 · "
                    "다음엔 모든 캡슐을 다 뽑고 남은 금액을 코인으로 받아보세요!"
                )
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("🧸 뽑기 성공", f"{summary['solved']} / {tot_w}")
        with c2:
            st.metric("💰 남은 금액", f"{summary.get('remaining_money', 0)}원")
        with c3:
            coin_label = f"+{summary['earned_coins']} 코인" if summary["earned_coins"] > 0 else ("수령 완료 (0)" if summary.get("already_claimed") else "+0 코인")
            st.metric("🪙 적립된 코인", coin_label)

        if summary.get("toys"):
            st.markdown(f"#### 🎁 이번에 뽑은 인형들 ({len(summary['toys'])}개)")
            st.markdown(f"<div style='font-size:2rem;letter-spacing:6px;'>{''.join(summary['toys'])}</div>", unsafe_allow_html=True)

        if summary.get("wrong_items"):
            st.info(f"📝 틀린 단어 **{len(summary['wrong_items'])}개**가 오답 노트에 자동 저장되었어요!")

        with st.expander("📋 이번 500원 챌린지 단어 기록 보기"):
            for i, r in enumerate(summary.get("details", []), 1):
                ic = "✅" if r.get("is_correct") else "❌"
                st.markdown(f"- {i}. {ic} **{r.get('word')}** (내 답: `{r.get('user_input')}`)")

        b1, b2 = st.columns(2)
        with b1:
            if st.button("🪙 500원으로 다시 도전하기!", type="primary", use_container_width=True, key="claw_replay_btn"):
                raw_d = db.load_test_data(summary["word_date"])
                if raw_d:
                    st.session_state.kids_claw_data = raw_d
                    st.session_state.kids_claw_date = summary["word_date"]
                    st.session_state.kids_claw_uid = hashlib.md5(f"{datetime.now().timestamp()}".encode()).hexdigest()[:10]
                    st.session_state.kids_claw_summary = None
                    st.session_state.kids_claw_active = True
                    st.rerun()
        with b2:
            if st.button("🏠 인형뽑기 로비로", use_container_width=True, key="claw_lobby_btn"):
                st.session_state.kids_claw_summary = None
                st.session_state.kids_claw_active = False
                st.rerun()
        return

    # ── CASE 2: 인형뽑기 진행 중 ──
    if st.session_state.get("kids_claw_active", False):
        claw_data = st.session_state.get("kids_claw_data", [])
        target_d = st.session_state.get("kids_claw_date", available_dates[0])
        quiz_style = st.session_state.get("kids_claw_style", "choice")
        uid = st.session_state.get("kids_claw_uid", "c1")
        date_already_claimed = db.has_claimed_date_game_coins(target_d)

        c_t1, c_t2 = st.columns([4.2, 1.3])
        with c_t1:
            reward_hint = "✅ 코인 수령 완료(연습 모드)" if date_already_claimed else "🪙 올클리어 시 남은 금액 코인 적립(1회 한정)"
            st.caption(f"📅 **{target_d}** 단어장 · 💰 **500원 시작 / 1판 100원** · 정답 시 **100원 환불** · {reward_hint}")
        with c_t2:
            if st.button("🚪 뽑기 나가기", use_container_width=True, key="claw_exit_btn"):
                st.session_state.kids_claw_active = False
                st.rerun()

        word_pool = _build_claw_word_pool(claw_data, quiz_style)
        html_code = _build_claw_machine_html(word_pool, target_d, uid, best_solved, already_claimed=date_already_claimed)
        components.html(html_code, height=820, scrolling=True)
        return

    # ── CASE 3: 인형뽑기 로비 ──
    st.markdown(
        """
        <div style="background:linear-gradient(135deg,#E6F9FB 0%,#F3F0FF 100%);border:2px solid #B4ECF2;border-radius:18px;padding:15px 18px;margin-bottom:14px;box-shadow:0 4px 14px rgba(14,165,183,0.09);">
            <div style="font-size:1.1rem;font-weight:900;color:#0B8496;">🧸 500원 영단어 인형뽑기 규칙</div>
            <div style="font-size:0.92rem;color:#0F2937;margin-top:4px;line-height:1.55;">
                • 선택한 날짜의 <b>단어 수만큼 캡슐</b>이 뽑기통에 담겨요! 시작 자금은 <b>💰 500원</b> (1판 100원)<br>
                • 캡슐 속 빈칸 예문을 <b>맞히면 100원 환불(돈 유지!)</b> · <b>틀리면 100원 소모!</b><br>
                • <b>모든 캡슐을 다 맞추면 축하 메시지와 함께 남은 금액만큼 코인(🪙)에 쌓여요!</b><br>
                • <b>게임 코인 보상은 단어 등록 단위(날짜)당 1회만 가능</b>해요 (수령 후에도 연습·기록 도전 가능!)
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    k1, k2 = st.columns(2)
    with k1:
        st.metric("🏆 500원 역대 최고 기록", f"{best_solved}문제")
    with k2:
        st.metric("🎮 누적 도전 횟수", f"{len(records)}회")

    def _fmt_d(d):
        scope = db.get_test_metadata(d).get("scope", "")
        cnt = len(db.load_test_data(d))
        coin_tag = "✅ 코인 수령완료" if db.has_claimed_date_game_coins(d) else "🪙 코인 가능"
        return f"📅 {d} ({scope} · {cnt}단어 · {coin_tag})" if scope else f"📅 {d} ({cnt}단어 · {coin_tag})"

    default_idx = get_default_date_index_fn(available_dates) if callable(get_default_date_index_fn) else 0
    sel_date = st.selectbox(
        "📅 캡슐에 담을 단어장 날짜 선택",
        available_dates,
        format_func=_fmt_d,
        index=default_idx,
        key="claw_date_select",
    )

    if db.has_claimed_date_game_coins(sel_date):
        st.info(f"✅ **{sel_date}** 단어장의 게임 코인은 이미 수령 완료했어요! (단어 등록 단위당 1회 한정 · 연습 및 최고 기록 도전은 계속 가능해요)")
    else:
        st.success(f"🪙 **{sel_date}** 단어장은 게임 코인 수령 가능! 모든 캡슐을 다 맞추면 남은 금액만큼 코인이 쌓여요 (등록 단위당 1회 한정)")

    style_map = {
        "🛡️ 4지선다 캡슐 퀴즈 (빠르고 신나게)": "choice",
        "🎲 랜덤 믹스 (4지선다 + 스펠링 조립)": "mix",
        "✨ 스펠링 조립 퀴즈 (철자 암기 특화)": "spell",
    }
    picked_style = st.radio("🥚 캡슐 문제 방식", list(style_map.keys()), horizontal=True, key="claw_style_radio")
    quiz_style = style_map[picked_style]

    if st.button("🧸 500원 가지고 인형뽑기 시작! 🪙", type="primary", use_container_width=True, key="claw_launch_btn"):
        raw_data = db.load_test_data(sel_date)
        if not raw_data:
            st.error("해당 날짜에 단어 데이터가 없습니다.")
        else:
            api_key = config_manager.get_gemini_api_key()
            needs_update = any(
                not str(item.get("meaning", "")).strip()
                or not str(item.get("kids_hint", {}).get("korean_meaning", "")).strip()
                for item in raw_data
            )
            if needs_update:
                with st.spinner("⏳ 단어의 뜻과 이모지 힌트를 저비용 모드로 채우는 중..."):
                    raw_data = utils.fetch_word_details_with_gemini(raw_data, api_key)
                    db.save_test_data(sel_date, raw_data)

            st.session_state.kids_claw_date = sel_date
            st.session_state.kids_claw_data = raw_data
            st.session_state.kids_claw_style = quiz_style
            st.session_state.kids_claw_uid = hashlib.md5(f"{sel_date}_{datetime.now().timestamp()}".encode()).hexdigest()[:10]
            st.session_state.kids_claw_summary = None
            st.session_state.kids_claw_active = True
            st.rerun()

    if records:
        with st.expander(f"🏅 최근 500원 챌린지 기록 ({len(records)}건)"):
            for r in records[:10]:
                toys_str = "".join(r.get("toys", [])[:12])
                st.markdown(
                    f"- `{r.get('date', '')}` ({r.get('word_date', '')}) · "
                    f"🧸 **{r.get('solved', 0)}문제 성공** (최대 {r.get('max_streak', 0)}연속) {toys_str}"
                )
