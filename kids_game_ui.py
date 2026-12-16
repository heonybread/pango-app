import hashlib
import json
import random
import re
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components

import claw_game_ui
import config_manager
import db
import utils


# ─── 몬스터 스테이지 설정 ──────────────────────────────────────────────
MONSTER_ROSTER = [
    {
        "name": "초원 슬라임",
        "emoji": "🟢",
        "art": "👾",
        "title": "말랑말랑 단어 도둑",
        "bg": "linear-gradient(135deg, #064e3b 0%, #0f766e 50%, #115e59 100%)",
        "accent": "#34d399",
        "is_boss": False,
    },
    {
        "name": "불꽃 고블린",
        "emoji": "🔥",
        "art": "👹",
        "title": "장난꾸러기 불꽃 악동",
        "bg": "linear-gradient(135deg, #7c2d12 0%, #b91c1c 50%, #991b1b 100%)",
        "accent": "#fb923c",
        "is_boss": False,
    },
    {
        "name": "얼음 골렘",
        "emoji": "❄️",
        "art": "🧊",
        "title": "차가운 스펠링 수호자",
        "bg": "linear-gradient(135deg, #1e3a8a 0%, #0369a1 50%, #1d4ed8 100%)",
        "accent": "#38bdf8",
        "is_boss": False,
    },
    {
        "name": "어둠의 단어 대마왕",
        "emoji": "👑",
        "art": "🐉",
        "title": "FINAL BOSS · 전설의 드래곤",
        "bg": "linear-gradient(135deg, #3b0764 0%, #581c87 45%, #1e1b4b 100%)",
        "accent": "#f472b6",
        "is_boss": True,
    },
]

HERO_OPTIONS = {
    "knight": {
        "label": "⚔️ 황금 기사",
        "name": "황금 기사",
        "emoji": "🛡️",
        "avatar": "🧑‍✈️",
        "weapon": "⚔️",
        "ult_name": "드래곤 슬래시!",
        "ult_emoji": "⚔️💥",
        "desc": "빛나는 황금 검으로 몬스터를 베어요",
    },
    "wizard": {
        "label": "🧙‍♀️ 별빛 마법사",
        "name": "별빛 마법사",
        "emoji": "✨",
        "avatar": "🧙",
        "weapon": "🔥",
        "ult_name": "슈퍼 메테오!",
        "ult_emoji": "☄️🔥",
        "desc": "강력한 별빛 번개와 불꽃 마법을 써요",
    },
    "archer": {
        "label": "🏹 숲의 궁수",
        "name": "숲의 궁수",
        "emoji": "🎯",
        "avatar": "🧝",
        "weapon": "🏹",
        "ult_name": "무지개 화살 폭풍!",
        "ult_emoji": "🏹🌈",
        "desc": "백발백중 무지개 화살을 빠르게 쏴요",
    },
}


def _collect_distractor_pool(exclude_date=None):
    """4지선다 오답 보기용 영어 단어 풀을 기존 VocaBank 단어장에서 수집합니다."""
    pool = []
    seen = set()
    for d in db.get_available_dates():
        for item in db.load_test_data(d):
            w = str(item.get("word") or "").strip()
            m = str(item.get("meaning") or "").strip()
            if w and w.lower() not in seen:
                seen.add(w.lower())
                pool.append({"word": w, "meaning": m})
        if len(pool) >= 80:
            break

    # 단어장 데이터가 아주 적을 때를 대비한 초등 기본 보강 단어
    backup = [
        {"word": "bridge", "meaning": "다리"},
        {"word": "forest", "meaning": "숲"},
        {"word": "planet", "meaning": "행성"},
        {"word": "castle", "meaning": "성"},
        {"word": "island", "meaning": "섬"},
        {"word": "garden", "meaning": "정원"},
        {"word": "rocket", "meaning": "로켓"},
        {"word": "dragon", "meaning": "용"},
        {"word": "shadow", "meaning": "그림자"},
        {"word": "puzzle", "meaning": "퍼즐"},
    ]
    for b in backup:
        if b["word"].lower() not in seen:
            seen.add(b["word"].lower())
            pool.append(b)
    return pool


def _build_battle_questions(words_data, battle_style):
    """
    단어 목록을 몬스터 배틀용 스테이지·문제 JSON으로 구성합니다.
    battle_style: 'mix' | 'choice' | 'spell'
    """
    n = len(words_data)
    if n == 0:
        return [], []

    # 단어 수에 따라 스테이지 개수 자동 조정 (최소 1 보스전, 최대 4 스테이지)
    if n <= 4:
        stages = [dict(MONSTER_ROSTER[3])]
    elif n <= 8:
        stages = [dict(MONSTER_ROSTER[0]), dict(MONSTER_ROSTER[3])]
    elif n <= 13:
        stages = [dict(MONSTER_ROSTER[0]), dict(MONSTER_ROSTER[1]), dict(MONSTER_ROSTER[3])]
    else:
        stages = [dict(m) for m in MONSTER_ROSTER]

    num_stages = len(stages)
    base_sz = n // num_stages
    rem = n % num_stages
    stage_counts = [base_sz + (1 if i < rem else 0) for i in range(num_stages)]

    # 마지막 보스 스테이지는 최소 3문제 이상 배정 가능하면 유지
    for i, stg in enumerate(stages):
        stg["id"] = i
        stg["max_hp"] = stage_counts[i] * 25

    distractor_pool = _collect_distractor_pool()
    # 현재 날짜 단어를 우선 오답 보기로 섞으면 학습 효과가 훨씬 좋음
    local_words = [
        {"word": str(it.get("word") or "").strip(), "meaning": str(it.get("meaning") or "").strip()}
        for it in words_data
        if str(it.get("word") or "").strip()
    ]

    questions = []
    cursor = 0
    for s_idx, cnt in enumerate(stage_counts):
        is_boss_stage = stages[s_idx]["is_boss"]
        for _ in range(cnt):
            item = words_data[cursor]
            cursor += 1
            word = str(item.get("word") or "").strip()
            meaning = str(item.get("meaning") or "").strip()
            example = str(item.get("example") or "").strip()
            kh = item.get("kids_hint") if isinstance(item.get("kids_hint"), dict) else {}
            korean_hint = str(kh.get("korean_meaning") or "").strip()
            if korean_hint == "문장을 보고 어울리는 단어를 공부해 봐요!":
                korean_hint = ""
            emojis = str(kh.get("emojis") or "✨").strip()
            blanked = utils.get_blanked_sentence(example, word) if example else ""

            # 문제 유형 결정
            if battle_style == "choice":
                q_type = "choice"
            elif battle_style == "spell":
                q_type = "spell"
            else:
                # 믹스 모드: 보스전은 철자 마법 조립, 일반 몬스터는 4지선다 (단, 공백 포함 구문은 4지선다 유지)
                q_type = "spell" if (is_boss_stage and " " not in word and len(word) <= 13) else "choice"

            # 공백/특수문자 포함 긴 숙어는 spell 대신 choice가 훨씬 쾌적함
            if q_type == "spell" and (len(re.sub(r"[^a-zA-Z]", "", word)) < 2 or " " in word):
                q_type = "choice"

            # 4지선다 보기 생성
            options = [word]
            cand_src = [x["word"] for x in local_words if x["word"].lower() != word.lower()]
            random.shuffle(cand_src)
            for cw in cand_src:
                if cw.lower() not in {o.lower() for o in options}:
                    options.append(cw)
                if len(options) >= 4:
                    break
            if len(options) < 4:
                extra = [x["word"] for x in distractor_pool if x["word"].lower() not in {o.lower() for o in options}]
                random.shuffle(extra)
                for cw in extra:
                    options.append(cw)
                    if len(options) >= 4:
                        break
            random.shuffle(options)

            questions.append({
                "stage_idx": s_idx,
                "q_type": q_type,
                "word": word,
                "meaning": meaning or korean_hint or "단어",
                "korean_hint": korean_hint if (korean_hint and korean_hint != meaning) else "",
                "emojis": emojis,
                "example": example,
                "blanked_example": blanked,
                "options": options,
            })

    return stages, questions


def _build_battle_html(stages, questions, hero_cfg, target_date, game_uid, already_claimed=False):
    """60fps 터치 친화 HTML5 RPG 단어 몬스터 배틀 HTML을 생성합니다."""
    stages_json = json.dumps(stages, ensure_ascii=False)
    questions_json = json.dumps(questions, ensure_ascii=False)
    hero_json = json.dumps(hero_cfg, ensure_ascii=False)
    date_json = json.dumps(target_date, ensure_ascii=False)
    uid_json = json.dumps(game_uid, ensure_ascii=False)
    claimed_json = "true" if already_claimed else "false"

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<style>
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
  body {{
    margin: 0;
    padding: 0;
    font-family: 'Pretendard', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif;
    background: #0f172a;
    color: #f8fafc;
    overflow-x: hidden;
    user-select: none;
  }}
  .arena-wrap {{
    max-width: 860px;
    margin: 0 auto;
    padding: 12px;
  }}
  /* ── 상단 HUD ── */
  .hud-bar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    background: rgba(15, 23, 42, 0.92);
    border: 2px solid #334155;
    border-radius: 16px;
    padding: 10px 14px;
    margin-bottom: 10px;
  }}
  .hud-left, .hud-right {{
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }}
  .hud-pill {{
    background: #1e293b;
    border: 1px solid #475569;
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 0.88rem;
    font-weight: 800;
    color: #e2e8f0;
  }}
  .hud-hearts {{
    font-size: 1.15rem;
    letter-spacing: 2px;
  }}
  .hud-coin {{
    background: linear-gradient(135deg, #854d0e, #ca8a04);
    border-color: #facc15;
    color: #fef9c3;
  }}
  .sound-btn {{
    background: #1e293b;
    border: 1px solid #475569;
    color: #f8fafc;
    border-radius: 999px;
    padding: 5px 11px;
    font-size: 0.88rem;
    font-weight: 700;
    cursor: pointer;
  }}

  /* ── 배틀 스테이지 ── */
  .battle-stage {{
    position: relative;
    border-radius: 22px;
    padding: 18px 20px 16px 20px;
    border: 3px solid rgba(255,255,255,0.18);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
    overflow: hidden;
    transition: background 0.5s ease;
    margin-bottom: 12px;
  }}
  .stage-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
  }}
  .stage-badge {{
    background: rgba(0,0,0,0.45);
    border: 1px solid rgba(255,255,255,0.25);
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.85rem;
    font-weight: 800;
    letter-spacing: 0.3px;
  }}
  .boss-tag {{
    background: linear-gradient(135deg, #be123c, #f43f5e);
    color: #fff;
    animation: pulseBoss 1.2s infinite;
  }}
  @keyframes pulseBoss {{
    0%, 100% {{ transform: scale(1); }}
    50% {{ transform: scale(1.06); }}
  }}
  .combo-badge {{
    background: linear-gradient(135deg, #ea580c, #facc15);
    color: #1c1917;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.9rem;
    font-weight: 900;
    opacity: 0;
    transform: scale(0.8);
    transition: all 0.2s ease;
  }}
  .combo-badge.show {{
    opacity: 1;
    transform: scale(1);
  }}

  .fighters-row {{
    display: grid;
    grid-template-columns: 1fr 0.4fr 1.2fr;
    align-items: center;
    gap: 8px;
    min-height: 150px;
    position: relative;
  }}
  .fighter-box {{
    text-align: center;
    position: relative;
  }}
  .hero-sprite {{
    font-size: 4.1rem;
    line-height: 1.1;
    display: inline-block;
    filter: drop-shadow(0 6px 12px rgba(0,0,0,0.4));
    animation: heroIdle 1.8s ease-in-out infinite;
  }}
  .monster-sprite {{
    font-size: 4.9rem;
    line-height: 1.05;
    display: inline-block;
    filter: drop-shadow(0 8px 16px rgba(0,0,0,0.5));
    animation: monsterFloat 2.1s ease-in-out infinite;
  }}
  .monster-sprite.boss {{
    font-size: 5.7rem;
  }}
  @keyframes heroIdle {{
    0%, 100% {{ transform: translateY(0); }}
    50% {{ transform: translateY(-5px); }}
  }}
  @keyframes monsterFloat {{
    0%, 100% {{ transform: translateY(0) scale(1); }}
    50% {{ transform: translateY(-8px) scale(1.03); }}
  }}
  .fighter-name {{
    font-size: 0.95rem;
    font-weight: 800;
    margin-top: 4px;
    text-shadow: 0 2px 4px rgba(0,0,0,0.6);
  }}
  .fighter-sub {{
    font-size: 0.78rem;
    color: rgba(255,255,255,0.8);
  }}
  .vs-fx {{
    text-align: center;
    font-size: 1.8rem;
    font-weight: 900;
    color: rgba(255,255,255,0.65);
  }}

  /* HP & 필살기 바 */
  .bar-wrap {{
    background: rgba(0,0,0,0.48);
    border: 1.5px solid rgba(255,255,255,0.25);
    border-radius: 999px;
    height: 18px;
    overflow: hidden;
    margin-top: 6px;
    position: relative;
  }}
  .hp-fill {{
    height: 100%;
    background: linear-gradient(90deg, #ef4444, #f97316);
    transition: width 0.35s cubic-bezier(0.22, 1, 0.36, 1);
    border-radius: 999px;
  }}
  .hp-text {{
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.75rem;
    font-weight: 900;
    color: #fff;
    text-shadow: 0 1px 2px #000;
  }}
  .ult-row {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin-top: 10px;
    background: rgba(0,0,0,0.32);
    border-radius: 14px;
    padding: 8px 12px;
  }}
  .ult-bar-outer {{
    flex: 1;
    height: 14px;
    background: rgba(255,255,255,0.15);
    border-radius: 999px;
    overflow: hidden;
  }}
  .ult-bar-fill {{
    height: 100%;
    width: 0%;
    background: linear-gradient(90deg, #38bdf8, #a855f7, #facc15);
    transition: width 0.3s ease;
  }}
  .ult-btn {{
    background: #334155;
    color: #94a3b8;
    border: none;
    border-radius: 999px;
    padding: 7px 14px;
    font-size: 0.86rem;
    font-weight: 900;
    cursor: not-allowed;
    white-space: nowrap;
    transition: all 0.2s;
  }}
  .ult-btn.ready {{
    background: linear-gradient(135deg, #f59e0b, #ef4444);
    color: #fff;
    cursor: pointer;
    box-shadow: 0 0 18px rgba(251, 191, 36, 0.75);
    animation: pulseBoss 0.9s infinite;
  }}

  /* 공격/피격 애니메이션 */
  .shake {{ animation: shakeAnim 0.4s ease; }}
  @keyframes shakeAnim {{
    0%, 100% {{ transform: translateX(0); }}
    20% {{ transform: translateX(-10px); }}
    40% {{ transform: translateX(10px); }}
    60% {{ transform: translateX(-6px); }}
    80% {{ transform: translateX(6px); }}
  }}
  .hero-attack {{ animation: heroDash 0.35s ease; }}
  @keyframes heroDash {{
    0% {{ transform: translateX(0); }}
    45% {{ transform: translateX(48px) scale(1.15); }}
    100% {{ transform: translateX(0); }}
  }}
  .monster-hit {{ animation: monHit 0.38s ease; }}
  @keyframes monHit {{
    0% {{ filter: brightness(1); transform: scale(1); }}
    30% {{ filter: brightness(2.6) saturate(0.2); transform: translateX(14px) scale(0.9); }}
    100% {{ filter: brightness(1); transform: scale(1); }}
  }}
  .dmg-float {{
    position: absolute;
    top: 24px;
    right: 18%;
    font-size: 1.9rem;
    font-weight: 900;
    color: #fde047;
    text-shadow: 0 3px 0 #991b1b, 0 0 12px rgba(0,0,0,0.7);
    pointer-events: none;
    animation: floatUp 0.95s ease-out forwards;
    z-index: 20;
  }}
  .dmg-float.crit {{
    font-size: 2.35rem;
    color: #fb7185;
  }}
  .dmg-float.miss {{
    left: 16%;
    right: auto;
    color: #f87171;
  }}
  @keyframes floatUp {{
    0% {{ opacity: 1; transform: translateY(0) scale(0.8); }}
    25% {{ opacity: 1; transform: translateY(-16px) scale(1.15); }}
    100% {{ opacity: 0; transform: translateY(-58px) scale(0.95); }}
  }}

  /* ── 문제 카드 & 조작 영역 ── */
  .question-panel {{
    background: #ffffff;
    color: #0f172a;
    border-radius: 22px;
    padding: 18px 20px;
    border: 3px solid #cbd5e1;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.35);
  }}
  .q-top-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
  }}
  .q-mode-pill {{
    background: #eef2ff;
    color: #3730a3;
    padding: 4px 12px;
    border-radius: 999px;
    font-size: 0.82rem;
    font-weight: 800;
  }}
  .tts-btn {{
    background: #e0f2fe;
    color: #0369a1;
    border: 1.5px solid #7dd3fc;
    border-radius: 999px;
    padding: 6px 14px;
    font-size: 0.88rem;
    font-weight: 800;
    cursor: pointer;
  }}
  .tts-btn:active {{ transform: scale(0.96); }}

  .meaning-box {{
    text-align: center;
    margin: 6px 0 12px 0;
  }}
  .meaning-emojis {{
    font-size: 1.7rem;
    margin-bottom: 2px;
  }}
  .meaning-main {{
    font-size: 1.75rem;
    font-weight: 900;
    color: #0f172a;
    line-height: 1.25;
  }}
  .meaning-sub {{
    font-size: 0.92rem;
    color: #475569;
    margin-top: 3px;
  }}
  .example-strip {{
    background: #f8fafc;
    border: 1.5px dashed #cbd5e1;
    border-radius: 12px;
    padding: 9px 14px;
    font-size: 0.98rem;
    font-weight: 600;
    color: #334155;
    text-align: center;
    margin-bottom: 14px;
  }}

  /* 4지선다 버튼 */
  .choices-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }}
  .choice-btn {{
    background: linear-gradient(180deg, #ffffff 0%, #f1f5f9 100%);
    color: #0f172a;
    border: 2.5px solid #94a3b8;
    border-bottom: 5px solid #64748b;
    border-radius: 16px;
    padding: 15px 10px;
    font-size: 1.28rem;
    font-weight: 900;
    cursor: pointer;
    transition: all 0.12s;
    word-break: break-word;
  }}
  .choice-btn:active {{
    transform: translateY(3px);
    border-bottom-width: 2px;
  }}
  .choice-btn.correct {{
    background: linear-gradient(180deg, #dcfce7, #86efac);
    border-color: #16a34a;
    color: #14532d;
  }}
  .choice-btn.wrong {{
    background: linear-gradient(180deg, #fee2e2, #fca5a5);
    border-color: #dc2626;
    color: #7f1d1d;
  }}

  /* 철자 마법 조립 */
  .spell-slots {{
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 7px;
    margin-bottom: 12px;
    min-height: 54px;
  }}
  .spell-slot {{
    width: 44px;
    height: 48px;
    border-radius: 12px;
    border: 2.5px dashed #94a3b8;
    background: #f8fafc;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.45rem;
    font-weight: 900;
    color: #1e293b;
    cursor: pointer;
  }}
  .spell-slot.filled {{
    border-style: solid;
    border-color: #4f46e5;
    background: #eef2ff;
    color: #312e81;
  }}
  .spell-slot.hinted {{
    border-style: solid;
    border-color: #d97706;
    background: #fef3c7;
    color: #92400e;
  }}
  .spell-tiles {{
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8px;
    margin-bottom: 12px;
  }}
  .letter-tile {{
    width: 48px;
    height: 48px;
    border-radius: 13px;
    background: linear-gradient(135deg, #6366f1, #4f46e5);
    border: none;
    border-bottom: 4px solid #312e81;
    color: #fff;
    font-size: 1.4rem;
    font-weight: 900;
    cursor: pointer;
    transition: transform 0.1s;
  }}
  .letter-tile:active {{ transform: scale(0.92); }}
  .letter-tile.used {{
    opacity: 0.22;
    pointer-events: none;
  }}
  .spell-actions {{
    display: flex;
    justify-content: center;
    gap: 8px;
    flex-wrap: wrap;
  }}
  .act-btn {{
    border: none;
    border-radius: 12px;
    padding: 10px 16px;
    font-size: 0.94rem;
    font-weight: 800;
    cursor: pointer;
  }}
  .act-clear {{ background: #e2e8f0; color: #334155; }}
  .act-hint {{ background: #fef3c7; color: #92400e; border: 1.5px solid #f59e0b; }}
  .act-attack {{
    background: linear-gradient(135deg, #ef4444, #f97316);
    color: #fff;
    padding: 10px 24px;
    font-size: 1.02rem;
    box-shadow: 0 4px 12px rgba(239, 68, 68, 0.35);
  }}

  /* 피드백 토스트 바 */
  .feedback-banner {{
    margin-top: 12px;
    border-radius: 14px;
    padding: 10px 14px;
    font-size: 0.96rem;
    font-weight: 800;
    text-align: center;
    display: none;
  }}
  .feedback-banner.ok {{
    display: block;
    background: #dcfce7;
    color: #166534;
    border: 1.5px solid #4ade80;
  }}
  .feedback-banner.err {{
    display: block;
    background: #fee2e2;
    color: #991b1b;
    border: 1.5px solid #f87171;
  }}

  /* 종료 화면 */
  .end-screen {{
    display: none;
    text-align: center;
    background: linear-gradient(135deg, #1e1b4b 0%, #312e81 60%, #0f172a 100%);
    border: 3px solid #facc15;
    border-radius: 24px;
    padding: 28px 20px;
    box-shadow: 0 14px 36px rgba(0,0,0,0.5);
  }}
  .end-title {{
    font-size: 2rem;
    font-weight: 900;
    color: #fef08a;
    margin-bottom: 8px;
  }}
  .end-stars {{
    font-size: 2.6rem;
    margin: 6px 0 12px 0;
  }}
  .end-stats {{
    display: flex;
    justify-content: center;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 18px;
  }}
  .end-stat-box {{
    background: rgba(255,255,255,0.1);
    border: 1px solid rgba(255,255,255,0.2);
    border-radius: 14px;
    padding: 10px 18px;
    min-width: 110px;
  }}
  .claim-btn {{
    background: linear-gradient(135deg, #f59e0b, #eab308);
    color: #1c1917;
    border: none;
    border-bottom: 4px solid #a16207;
    border-radius: 16px;
    padding: 14px 28px;
    font-size: 1.15rem;
    font-weight: 900;
    cursor: pointer;
    box-shadow: 0 8px 20px rgba(234, 179, 8, 0.4);
  }}
  @media (max-width: 520px) {{
    .hero-sprite {{ font-size: 3.3rem; }}
    .monster-sprite {{ font-size: 4rem; }}
    .meaning-main {{ font-size: 1.45rem; }}
    .choice-btn {{ font-size: 1.1rem; padding: 13px 8px; }}
  }}
</style>
</head>
<body>
<div class="arena-wrap">
  <!-- 상단 HUD -->
  <div class="hud-bar">
    <div class="hud-left">
      <span class="hud-hearts" id="hudHearts">❤️❤️❤️❤️❤️</span>
      <span class="hud-pill" id="hudProgress">1 / 10</span>
    </div>
    <div class="hud-right">
      <span class="hud-pill hud-coin" id="hudCoins">🪙 +0</span>
      <button class="sound-btn" id="soundToggleBtn" type="button">🔊 효과음 ON</button>
    </div>
  </div>

  <!-- 메인 배틀 영역 -->
  <div id="battleContainer">
    <div class="battle-stage" id="battleStage">
      <div class="stage-header">
        <span class="stage-badge" id="stageBadge">STAGE 1</span>
        <span class="combo-badge" id="comboBadge">🔥 2 COMBO!</span>
      </div>

      <div class="fighters-row" id="fightersRow">
        <div class="fighter-box">
          <div class="hero-sprite" id="heroSprite">🧑‍✈️</div>
          <div class="fighter-name" id="heroName">황금 기사</div>
          <div class="fighter-sub" id="heroSub">준비 완료!</div>
        </div>
        <div class="vs-fx" id="vsFx">⚔️</div>
        <div class="fighter-box">
          <div class="monster-sprite" id="monsterSprite">👾</div>
          <div class="fighter-name" id="monsterName">초원 슬라임</div>
          <div class="fighter-sub" id="monsterSub">말랑말랑 단어 도둑</div>
          <div class="bar-wrap">
            <div class="hp-fill" id="monsterHpFill" style="width:100%;"></div>
            <div class="hp-text" id="monsterHpText">HP 100 / 100</div>
          </div>
        </div>
      </div>

      <div class="ult-row">
        <span style="font-size:0.84rem;font-weight:900;white-space:nowrap;">⚡ 필살기</span>
        <div class="ult-bar-outer"><div class="ult-bar-fill" id="ultFill"></div></div>
        <button class="ult-btn" id="ultBtn" type="button" disabled>⚡ 3콤보 모으기</button>
      </div>
    </div>

    <!-- 문제 패널 -->
    <div class="question-panel" id="questionPanel">
      <div class="q-top-row">
        <span class="q-mode-pill" id="qModePill">🛡️ 4지선다 공격</span>
        <button class="tts-btn" id="ttsBtn" type="button">🔊 발음 듣기</button>
      </div>

      <div class="meaning-box">
        <div class="meaning-emojis" id="qEmojis">✨</div>
        <div class="meaning-main" id="qMeaning">뜻</div>
        <div class="meaning-sub" id="qSubMeaning"></div>
      </div>

      <div class="example-strip" id="qExample" style="display:none;"></div>

      <div id="choiceArea" class="choices-grid"></div>

      <div id="spellArea" style="display:none;">
        <div class="spell-slots" id="spellSlots"></div>
        <div class="spell-tiles" id="spellTiles"></div>
        <div class="spell-actions">
          <button class="act-btn act-clear" id="btnSpellClear" type="button">⌫ 지우기</button>
          <button class="act-btn act-hint" id="btnSpellHint" type="button">💡 글자 힌트</button>
          <button class="act-btn act-attack" id="btnSpellAttack" type="button">⚔️ 마법 공격!</button>
        </div>
      </div>

      <div class="feedback-banner" id="feedbackBanner"></div>
    </div>
  </div>

  <!-- 게임 종료 화면 -->
  <div class="end-screen" id="endScreen">
    <div class="end-title" id="endTitle">🏆 보스 격파 대성공!</div>
    <div class="end-stars" id="endStars">⭐⭐⭐</div>
    <div class="end-stats">
      <div class="end-stat-box">
        <div style="font-size:0.8rem;color:#cbd5e1;">정답 수</div>
        <div style="font-size:1.45rem;font-weight:900;color:#4ade80;" id="endScore">0 / 0</div>
      </div>
      <div class="end-stat-box">
        <div style="font-size:0.8rem;color:#cbd5e1;">최대 콤보</div>
        <div style="font-size:1.45rem;font-weight:900;color:#fb923c;" id="endCombo">0</div>
      </div>
      <div class="end-stat-box">
        <div style="font-size:0.8rem;color:#cbd5e1;">예상 코인</div>
        <div style="font-size:1.45rem;font-weight:900;color:#fde047;" id="endCoins">+0</div>
      </div>
    </div>
    <button class="claim-btn" id="claimBtn" type="button">🎁 코인 보상 받고 결과 저장하기!</button>
    <div id="syncStatus" style="margin-top:10px;font-size:0.88rem;color:#cbd5e1;"></div>
  </div>
</div>

<script>
(function() {{
  const STAGES = {stages_json};
  const QUESTIONS = {questions_json};
  const HERO = {hero_json};
  const TARGET_DATE = {date_json};
  const GAME_UID = {uid_json};
  const ALREADY_CLAIMED = {claimed_json};

  let qIdx = 0;
  let hearts = 5;
  const maxHearts = 5;
  let combo = 0;
  let maxCombo = 0;
  let ultCharge = 0; // 0..3
  let score = 0;
  let soundOn = true;
  let locked = false;
  let stageHp = STAGES.map(s => s.max_hp);
  let results = [];
  let synced = false;

  // 철자 조립 상태
  let spellWord = "";
  let spellSlots = [];
  let spellPool = [];
  let spellHintCount = 0;

  // Web Audio 효과음 합성기 (외부 파일 없이 0지연 재생)
  let audioCtx = null;
  function getCtx() {{
    if (!soundOn) return null;
    try {{
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === "suspended") audioCtx.resume();
      return audioCtx;
    }} catch (e) {{ return null; }}
  }}
  function playTone(freq, dur, type="sine", vol=0.14, delay=0) {{
    const ctx = getCtx();
    if (!ctx) return;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, ctx.currentTime + delay);
    gain.gain.setValueAtTime(vol, ctx.currentTime + delay);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + delay + dur);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(ctx.currentTime + delay);
    osc.stop(ctx.currentTime + delay + dur);
  }}
  function sfxPop() {{ playTone(540, 0.07, "triangle", 0.12); }}
  function sfxHit() {{
    playTone(523, 0.08, "square", 0.11, 0);
    playTone(659, 0.09, "square", 0.11, 0.06);
    playTone(784, 0.14, "triangle", 0.14, 0.12);
  }}
  function sfxCrit() {{
    playTone(523, 0.08, "sawtooth", 0.12, 0);
    playTone(659, 0.08, "sawtooth", 0.12, 0.06);
    playTone(784, 0.08, "sawtooth", 0.12, 0.12);
    playTone(1046, 0.22, "triangle", 0.16, 0.18);
  }}
  function sfxHurt() {{
    playTone(210, 0.14, "sawtooth", 0.14, 0);
    playTone(150, 0.2, "sawtooth", 0.14, 0.1);
  }}
  function sfxVictory() {{
    [523, 659, 784, 1046].forEach((f, i) => playTone(f, 0.16, "triangle", 0.15, i * 0.11));
  }}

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

  function spawnFloatText(text, cls="") {{
    const stage = document.getElementById("battleStage");
    const el = document.createElement("div");
    el.className = "dmg-float " + cls;
    el.textContent = text;
    stage.appendChild(el);
    setTimeout(() => el.remove(), 950);
  }}

  function updateHud() {{
    const fullH = "❤️".repeat(Math.max(0, hearts));
    const emptyH = "🖤".repeat(Math.max(0, maxHearts - hearts));
    document.getElementById("hudHearts").textContent = fullH + emptyH;
    document.getElementById("hudProgress").textContent = `${{Math.min(qIdx + 1, QUESTIONS.length)}} / ${{QUESTIONS.length}} 단어`;
    document.getElementById("hudCoins").textContent = ALREADY_CLAIMED ? "🪙 수령완료(연습)" : `🪙 +${{score * 10}}`;

    const comboEl = document.getElementById("comboBadge");
    if (combo >= 2) {{
      comboEl.textContent = `🔥 ${{combo}} COMBO!`;
      comboEl.classList.add("show");
    }} else {{
      comboEl.classList.remove("show");
    }}

    const pct = Math.min(100, Math.round((ultCharge / 3) * 100));
    document.getElementById("ultFill").style.width = pct + "%";
    const ultBtn = document.getElementById("ultBtn");
    if (ultCharge >= 3 && !locked) {{
      ultBtn.disabled = false;
      ultBtn.classList.add("ready");
      ultBtn.textContent = `${{HERO.ult_emoji}} ${{HERO.ult_name}}`;
    }} else {{
      ultBtn.disabled = true;
      ultBtn.classList.remove("ready");
      ultBtn.textContent = `⚡ 필살기 (${{ultCharge}}/3)`;
    }}
  }}

  function renderStage(sIdx) {{
    const stg = STAGES[sIdx];
    const stageEl = document.getElementById("battleStage");
    stageEl.style.background = stg.bg;

    const badge = document.getElementById("stageBadge");
    badge.textContent = stg.is_boss ? `👑 FINAL BOSS · ${{stg.name}}` : `STAGE ${{sIdx + 1}}/${{STAGES.length}} · ${{stg.emoji}} ${{stg.name}}`;
    badge.className = "stage-badge" + (stg.is_boss ? " boss-tag" : "");

    document.getElementById("heroSprite").textContent = HERO.avatar;
    document.getElementById("heroName").textContent = HERO.name;
    document.getElementById("vsFx").textContent = HERO.weapon;

    const mSprite = document.getElementById("monsterSprite");
    mSprite.textContent = stg.art;
    mSprite.className = "monster-sprite" + (stg.is_boss ? " boss" : "");
    document.getElementById("monsterName").textContent = stg.name;
    document.getElementById("monsterSub").textContent = stg.title;

    const curHp = Math.max(0, stageHp[sIdx]);
    const hpPct = Math.round((curHp / stg.max_hp) * 100);
    document.getElementById("monsterHpFill").style.width = hpPct + "%";
    document.getElementById("monsterHpText").textContent = `HP ${{curHp}} / ${{stg.max_hp}}`;
  }}

  function renderSpellUI() {{
    const slotsEl = document.getElementById("spellSlots");
    const tilesEl = document.getElementById("spellTiles");
    slotsEl.innerHTML = "";
    tilesEl.innerHTML = "";

    spellSlots.forEach((slotObj, i) => {{
      const d = document.createElement("div");
      d.className = "spell-slot" + (slotObj ? (slotObj.hinted ? " hinted" : " filled") : "");
      d.textContent = slotObj ? slotObj.ch : "";
      d.addEventListener("click", () => {{
        if (locked || !slotObj || slotObj.hinted) return;
        sfxPop();
        const poolItem = spellPool.find(p => p.id === slotObj.id);
        if (poolItem) poolItem.used = false;
        spellSlots[i] = null;
        renderSpellUI();
      }});
      slotsEl.appendChild(d);
    }});

    spellPool.forEach((p) => {{
      const b = document.createElement("button");
      b.type = "button";
      b.className = "letter-tile" + (p.used ? " used" : "");
      b.textContent = p.ch;
      b.addEventListener("click", () => {{
        if (locked || p.used) return;
        const emptyIdx = spellSlots.findIndex(x => x === null);
        if (emptyIdx === -1) return;
        sfxPop();
        p.used = true;
        spellSlots[emptyIdx] = {{ id: p.id, ch: p.ch, hinted: false }};
        renderSpellUI();
      }});
      tilesEl.appendChild(b);
    }});
  }}

  function setupSpellQuestion(word) {{
    spellWord = word;
    spellHintCount = 0;
    const chars = word.split("");
    spellSlots = chars.map(() => null);
    spellPool = chars.map((ch, idx) => ({{ id: idx, ch, used: false }}));
    for (let i = spellPool.length - 1; i > 0; i--) {{
      const j = Math.floor(Math.random() * (i + 1));
      [spellPool[i], spellPool[j]] = [spellPool[j], spellPool[i]];
    }}
    renderSpellUI();
  }}

  function renderQuestion() {{
    if (qIdx >= QUESTIONS.length || hearts <= 0) {{
      finishBattle();
      return;
    }}
    locked = false;
    const q = QUESTIONS[qIdx];
    renderStage(q.stage_idx);
    updateHud();

    const fb = document.getElementById("feedbackBanner");
    fb.className = "feedback-banner";
    fb.textContent = "";

    document.getElementById("qEmojis").textContent = q.emojis || "✨";
    document.getElementById("qMeaning").textContent = q.meaning;
    document.getElementById("qSubMeaning").textContent = q.korean_hint || "";

    const exEl = document.getElementById("qExample");
    if (q.blanked_example) {{
      exEl.style.display = "block";
      exEl.textContent = "📖 " + q.blanked_example;
    }} else {{
      exEl.style.display = "none";
    }}

    const modePill = document.getElementById("qModePill");
    const choiceArea = document.getElementById("choiceArea");
    const spellArea = document.getElementById("spellArea");

    if (q.q_type === "spell") {{
      modePill.textContent = "✨ 철자 마법 조립 공격";
      choiceArea.style.display = "none";
      spellArea.style.display = "block";
      setupSpellQuestion(q.word);
    }} else {{
      modePill.textContent = "🛡️ 4지선다 스피드 공격";
      spellArea.style.display = "none";
      choiceArea.style.display = "grid";
      choiceArea.innerHTML = "";
      q.options.forEach((opt) => {{
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "choice-btn";
        btn.textContent = opt;
        btn.addEventListener("click", () => handleChoiceAnswer(opt, btn));
        choiceArea.appendChild(btn);
      }});
    }}
  }}

  function applyCorrect(q, userInput, isUlt=false) {{
    locked = true;
    score += 1;
    combo += 1;
    if (combo > maxCombo) maxCombo = combo;
    if (isUlt) {{
      ultCharge = 0;
    }} else {{
      ultCharge = Math.min(3, ultCharge + 1);
    }}

    const sIdx = q.stage_idx;
    stageHp[sIdx] = Math.max(0, stageHp[sIdx] - 25);

    const heroEl = document.getElementById("heroSprite");
    const monEl = document.getElementById("monsterSprite");
    heroEl.classList.remove("hero-attack");
    monEl.classList.remove("monster-hit");
    void heroEl.offsetWidth;
    heroEl.classList.add("hero-attack");
    monEl.classList.add("monster-hit");

    if (isUlt) {{
      sfxCrit();
      spawnFloatText(`${{HERO.ult_emoji}} CRITICAL!`, "crit");
      document.getElementById("heroSub").textContent = HERO.ult_name;
    }} else if (combo >= 3) {{
      sfxCrit();
      spawnFloatText(`🔥 -25 (${{combo}}콤보!)`, "crit");
      document.getElementById("heroSub").textContent = "연속 콤보 폭발!";
    }} else {{
      sfxHit();
      spawnFloatText("⚔️ -25!");
      document.getElementById("heroSub").textContent = "명중!";
    }}

    renderStage(sIdx);
    updateHud();
    speakWord(q.word);

    const fb = document.getElementById("feedbackBanner");
    fb.className = "feedback-banner ok";
    const clearedStage = (stageHp[sIdx] <= 0);
    if (clearedStage && sIdx < STAGES.length - 1) {{
      if (hearts < maxHearts) hearts += 1;
      fb.textContent = `🎉 정답: ${{q.word}}! ${{STAGES[sIdx].name}} 처치 완료! (하트 회복 ❤️)`;
    }} else {{
      fb.textContent = `✅ 정답! ${{q.word}} (${{q.meaning}}) · 🪙 +10 코인!`;
    }}

    results.push({{
      word: q.word,
      example: q.example || "",
      user_input: userInput,
      is_correct: true
    }});

    setTimeout(() => {{
      qIdx += 1;
      renderQuestion();
    }}, clearedStage ? 1250 : 900);
  }}

  function applyWrong(q, userInput) {{
    locked = true;
    combo = 0;
    hearts = Math.max(0, hearts - 1);
    sfxHurt();

    const stageEl = document.getElementById("battleStage");
    stageEl.classList.remove("shake");
    void stageEl.offsetWidth;
    stageEl.classList.add("shake");
    spawnFloatText("💥 -1 ❤️", "miss");
    document.getElementById("heroSub").textContent = "으악! 반격당했어!";

    updateHud();
    speakWord(q.word);

    const fb = document.getElementById("feedbackBanner");
    fb.className = "feedback-banner err";
    fb.textContent = `❌ 아쉽다! 정답은 "${{q.word}}" (${{q.meaning}}) 이에요!`;

    results.push({{
      word: q.word,
      example: q.example || "",
      user_input: userInput,
      is_correct: false
    }});

    setTimeout(() => {{
      qIdx += 1;
      renderQuestion();
    }}, 1500);
  }}

  function handleChoiceAnswer(chosen, btnEl) {{
    if (locked) return;
    const q = QUESTIONS[qIdx];
    const isOk = chosen.trim().toLowerCase() === q.word.trim().toLowerCase();
    const allBtns = document.querySelectorAll(".choice-btn");
    allBtns.forEach(b => {{
      if (b.textContent.trim().toLowerCase() === q.word.trim().toLowerCase()) {{
        b.classList.add("correct");
      }}
    }});
    if (isOk) {{
      applyCorrect(q, chosen, false);
    }} else {{
      btnEl.classList.add("wrong");
      applyWrong(q, chosen);
    }}
  }}

  // 철자 공격 버튼
  document.getElementById("btnSpellAttack").addEventListener("click", () => {{
    if (locked) return;
    const assembled = spellSlots.map(s => s ? s.ch : "").join("");
    if (assembled.length < spellWord.length) {{
      const fb = document.getElementById("feedbackBanner");
      fb.className = "feedback-banner err";
      fb.textContent = "빈칸에 모든 알파벳을 채운 뒤 공격 버튼을 눌러주세요!";
      return;
    }}
    const q = QUESTIONS[qIdx];
    if (assembled.toLowerCase() === q.word.toLowerCase()) {{
      applyCorrect(q, assembled, false);
    }} else {{
      applyWrong(q, assembled);
    }}
  }});

  document.getElementById("btnSpellClear").addEventListener("click", () => {{
    if (locked) return;
    sfxPop();
    spellSlots.forEach((s, i) => {{
      if (s && !s.hinted) {{
        const p = spellPool.find(x => x.id === s.id);
        if (p) p.used = false;
        spellSlots[i] = null;
      }}
    }});
    renderSpellUI();
  }});

  document.getElementById("btnSpellHint").addEventListener("click", () => {{
    if (locked) return;
    const emptyIdx = spellSlots.findIndex(x => x === null);
    if (emptyIdx === -1) return;
    const targetCh = spellWord[emptyIdx];
    let matchPool = spellPool.find(p => !p.used && p.ch.toLowerCase() === targetCh.toLowerCase());
    if (!matchPool) {{
      // 이미 다른 자리에 잘못 들어간 글자 회수
      const wrongIdx = spellSlots.findIndex((s, i) => s && !s.hinted && s.ch.toLowerCase() === targetCh.toLowerCase() && i !== emptyIdx);
      if (wrongIdx !== -1) {{
        matchPool = spellPool.find(p => p.id === spellSlots[wrongIdx].id);
        spellSlots[wrongIdx] = null;
      }}
    }}
    if (matchPool) {{
      sfxPop();
      matchPool.used = true;
      spellSlots[emptyIdx] = {{ id: matchPool.id, ch: matchPool.ch, hinted: true }};
      spellHintCount += 1;
      renderSpellUI();
    }}
  }});

  // 필살기 버튼
  document.getElementById("ultBtn").addEventListener("click", () => {{
    if (locked || ultCharge < 3) return;
    const q = QUESTIONS[qIdx];
    applyCorrect(q, q.word, true);
  }});

  // 발음 듣기 버튼
  document.getElementById("ttsBtn").addEventListener("click", () => {{
    const q = QUESTIONS[qIdx];
    if (q) speakWord(q.word);
  }});

  // 효과음 토글
  document.getElementById("soundToggleBtn").addEventListener("click", () => {{
    soundOn = !soundOn;
    document.getElementById("soundToggleBtn").textContent = soundOn ? "🔊 효과음 ON" : "🔇 효과음 OFF";
  }});

  // PC 키보드 지원 (철자 조립 모드)
  document.addEventListener("keydown", (e) => {{
    if (locked) return;
    const q = QUESTIONS[qIdx];
    if (!q || q.q_type !== "spell") return;
    if (e.key === "Backspace") {{
      for (let i = spellSlots.length - 1; i >= 0; i--) {{
        if (spellSlots[i] && !spellSlots[i].hinted) {{
          const p = spellPool.find(x => x.id === spellSlots[i].id);
          if (p) p.used = false;
          spellSlots[i] = null;
          renderSpellUI();
          break;
        }}
      }}
    }} else if (e.key === "Enter") {{
      document.getElementById("btnSpellAttack").click();
    }} else if (e.key.length === 1 && /[a-zA-Z'-]/.test(e.key)) {{
      const p = spellPool.find(x => !x.used && x.ch.toLowerCase() === e.key.toLowerCase());
      const emptyIdx = spellSlots.findIndex(x => x === null);
      if (p && emptyIdx !== -1) {{
        sfxPop();
        p.used = true;
        spellSlots[emptyIdx] = {{ id: p.id, ch: p.ch, hinted: false }};
        renderSpellUI();
      }}
    }}
  }});

  function sendResultToStreamlit() {{
    if (synced) return;
    const victory = (hearts > 0 && qIdx >= QUESTIONS.length);
    const payload = JSON.stringify({{
      uid: GAME_UID,
      date: TARGET_DATE,
      score: score,
      total: QUESTIONS.length,
      max_combo: maxCombo,
      victory: victory,
      details: results
    }});
    try {{
      const pw = window.parent;
      const pd = pw.document;
      let input = pd.querySelector('input[aria-label="KIDS_BATTLE_RESULT_RECEIVER"]');
      if (!input) {{
        const allInputs = pd.querySelectorAll('div[data-testid="stTextInput"] input');
        for (let inp of allInputs) {{
          if (inp.getAttribute("aria-label") === "KIDS_BATTLE_RESULT_RECEIVER") {{
            input = inp;
            break;
          }}
        }}
      }}
      if (input) {{
        synced = true;
        input.focus();
        if (input._valueTracker) input._valueTracker.setValue(payload + "_prev");
        const nativeSetter = Object.getOwnPropertyDescriptor(pw.HTMLInputElement.prototype, "value").set;
        nativeSetter.call(input, payload);
        input.dispatchEvent(new pw.Event("input", {{ bubbles: true, cancelable: true }}));
        input.dispatchEvent(new pw.Event("change", {{ bubbles: true, cancelable: true }}));
        input.dispatchEvent(new pw.KeyboardEvent("keydown", {{ key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }}));
        document.getElementById("syncStatus").textContent = "✅ 코인 보상과 학습 기록을 저장하는 중...";
      }}
    }} catch (e) {{
      document.getElementById("syncStatus").textContent = "아래의 '결과 확인'을 눌러주세요.";
    }}
  }}

  function finishBattle() {{
    document.getElementById("battleContainer").style.display = "none";
    const endEl = document.getElementById("endScreen");
    endEl.style.display = "block";
    const victory = (hearts > 0 && qIdx >= QUESTIONS.length);
    if (victory) sfxVictory();

    const pct = QUESTIONS.length > 0 ? Math.round((score / QUESTIONS.length) * 100) : 0;
    const stars = pct >= 90 ? "⭐⭐⭐" : pct >= 60 ? "⭐⭐" : "⭐";
    const bonusCoin = victory ? 20 : 0;

    document.getElementById("endTitle").textContent = victory
      ? "🏆 어둠의 단어 대마왕 격파!"
      : "💪 아쉽지만 멋진 도전이었어요!";
    document.getElementById("endStars").textContent = stars;
    document.getElementById("endScore").textContent = `${{score}} / ${{QUESTIONS.length}}`;
    document.getElementById("endCombo").textContent = `${{maxCombo}} 콤보`;
    if (ALREADY_CLAIMED) {{
      document.getElementById("endCoins").textContent = "0 🪙 (이미 수령)";
      document.getElementById("claimBtn").textContent = "📝 배틀 결과 저장하고 돌아가기";
    }} else {{
      document.getElementById("endCoins").textContent = `+${{score * 10 + bonusCoin}} 🪙`;
    }}

    document.getElementById("claimBtn").addEventListener("click", () => {{
      sendResultToStreamlit();
    }});
  }}

  renderQuestion();
}})();
</script>
</body>
</html>"""


def render_kids_game_page(get_default_date_index_fn=None):
    """👾 신나는 키즈 단어 몬스터 배틀 (RPG 보스전 + 콤보 필살기) 메인 화면."""
    # 숨겨진 JS -> Streamlit 브릿지 입력창 CSS 숨김
    st.markdown(
        """
        <style>
        div[data-testid="stTextInput"]:has(input[aria-label="KIDS_BATTLE_RESULT_RECEIVER"]) {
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

    st.title("🎮 PANGO 키즈 게임")

    if "kids_game_kind" not in st.session_state:
        st.session_state.kids_game_kind = "claw"

    # 진행 중인 게임이 없을 때만 상단 2종 게임 전환 버튼 표시
    if not st.session_state.get("kids_claw_active") and not st.session_state.get("kids_battle_active"):
        g_col1, g_col2 = st.columns(2)
        with g_col1:
            if st.button(
                "🧸 영단어 인형뽑기 (500원 챌린지)",
                key="kids_switch_claw",
                type="primary" if st.session_state.kids_game_kind == "claw" else "secondary",
                use_container_width=True,
            ):
                st.session_state.kids_game_kind = "claw"
                st.session_state.kids_battle_summary = None
                st.rerun()
        with g_col2:
            if st.button(
                "👾 단어 몬스터 배틀 (RPG 보스전)",
                key="kids_switch_battle",
                type="primary" if st.session_state.kids_game_kind == "battle" else "secondary",
                use_container_width=True,
            ):
                st.session_state.kids_game_kind = "battle"
                st.session_state.kids_claw_summary = None
                st.rerun()
        st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)

    if st.session_state.kids_game_kind == "claw":
        claw_game_ui.render_claw_machine_page(get_default_date_index_fn=get_default_date_index_fn)
        return

    st.caption("단어를 맞춰 몬스터와 대왕 보스를 물리치자! 연속 정답으로 ⚡ **필살기**를 날리고 🪙 **코인**을 모아보세요!")

    available_dates = db.get_available_dates()
    if not available_dates:
        st.info("학습 데이터가 없습니다. '데이터 추가' 메뉴에서 날짜별 단어 데이터를 먼저 등록해 주세요.")
        return

    # ── 숨겨진 결과 수신 브릿지 체크 ──
    bridge_raw = st.text_input(
        "KIDS_BATTLE_RESULT_RECEIVER",
        value="",
        key="kids_battle_result_bridge",
        label_visibility="collapsed",
    )
    if bridge_raw and bridge_raw.startswith("{"):
        try:
            res_obj = json.loads(bridge_raw)
            uid = res_obj.get("uid", "")
            if uid and uid != st.session_state.get("kids_battle_last_saved_uid"):
                st.session_state.kids_battle_last_saved_uid = uid
                target_d = res_obj.get("date", "")
                details = res_obj.get("details", []) or []
                score_val = int(res_obj.get("score", 0))
                is_victory = bool(res_obj.get("victory", False))
                already_claimed_before = db.has_claimed_date_game_coins(target_d)

                # 게임 코인은 단어 등록 단위(날짜)당 1회만 지급
                new_word_coins = score_val * 10
                boss_bonus = 20 if is_victory else 0
                potential_coins = new_word_coins + boss_bonus
                earned_coins = 0
                already_claimed = already_claimed_before

                if not already_claimed_before and potential_coins > 0:
                    bonus_txt = " + 보스 격파 보너스" if boss_bonus > 0 else ""
                    claimed, _ = db.claim_date_game_coins(
                        potential_coins,
                        target_d,
                        f"👾 몬스터 배틀 보상 ({target_d} · 정답 {score_val}개{bonus_txt})",
                    )
                    if claimed:
                        earned_coins = potential_coins
                        already_claimed = False
                    else:
                        already_claimed = True
                if earned_coins == 0:
                    new_word_coins = 0
                    boss_bonus = 0

                wrong_items = [x for x in details if not x.get("is_correct")]
                if wrong_items:
                    db.save_test_result(
                        target_d,
                        score_val,
                        int(res_obj.get("total", len(details))),
                        details,
                    )
                st.session_state.kids_battle_summary = {
                    "date": target_d,
                    "score": score_val,
                    "total": int(res_obj.get("total", len(details))),
                    "max_combo": int(res_obj.get("max_combo", 0)),
                    "victory": is_victory,
                    "earned_coins": earned_coins,
                    "new_word_coins": new_word_coins,
                    "boss_bonus": boss_bonus,
                    "already_claimed": already_claimed,
                    "details": details,
                    "wrong_items": wrong_items,
                }
                st.session_state.kids_battle_active = False
                st.rerun()
        except Exception:
            pass

    # ── CASE 1: 배틀 완료 보상 결과 화면 ──
    summary = st.session_state.get("kids_battle_summary")
    if summary and not st.session_state.get("kids_battle_active", False):
        if summary["victory"]:
            st.balloons()
            st.success(f"🏆 **보스 격파 대성공!** 총 **{summary['score']} / {summary['total']}** 정답 · 최대 **{summary['max_combo']} 콤보!**")
        else:
            st.warning(f"💪 **멋진 도전이었어요!** 총 **{summary['score']} / {summary['total']}** 정답 · 최대 **{summary['max_combo']} 콤보!**")

        m1, m2, m3 = st.columns(3)
        with m1:
            st.metric("🎯 정답 수", f"{summary['score']} / {summary['total']}")
        with m2:
            st.metric("🔥 최대 콤보", f"{summary['max_combo']} 콤보")
        with m3:
            coin_txt = f"+{summary['earned_coins']} 코인" if summary["earned_coins"] > 0 else ("수령 완료 (0)" if summary.get("already_claimed") else "+0 코인")
            st.metric("🪙 획득 코인", coin_txt)

        if summary.get("already_claimed"):
            st.info(f"✅ **{summary['date']}** 단어장의 게임 코인은 이미 수령 완료하여 추가 코인은 지급되지 않았어요. (게임 코인은 단어 등록 단위당 1회 한정)")
        elif summary["earned_coins"] > 0:
            if summary["boss_bonus"] > 0:
                st.info(f"🎁 정답 코인 **+{summary['new_word_coins']}** + 보스 격파 보너스 **+{summary['boss_bonus']}** 코인이 지급되었어요! (단어 등록 단위당 1회 한정)")
            else:
                st.info(f"🎁 **{summary['date']}** 게임 코인 **+{summary['earned_coins']} 코인**이 지급되었어요! (단어 등록 단위당 1회 한정)")
        if summary["wrong_items"]:
            st.info(f"📝 틀린 단어 **{len(summary['wrong_items'])}개**가 오답 노트에 자동 저장되었어요!")

        st.markdown("#### 📋 이번 배틀 단어 기록")
        for r in summary["details"]:
            icon = "✅" if r.get("is_correct") else "❌"
            ex_txt = f" — _{r.get('example')}_" if r.get("example") else ""
            st.markdown(f"- {icon} **{r.get('word')}**{ex_txt}")

        c1, c2, c3 = st.columns(3)
        with c1:
            if summary["wrong_items"]:
                if st.button(f"🔥 틀린 {len(summary['wrong_items'])}단어만 복수전!", type="primary", use_container_width=True, key="kb_retry_wrong"):
                    wrong_words_set = {w["word"].lower() for w in summary["wrong_items"]}
                    full_words = db.load_test_data(summary["date"])
                    retry_data = [it for it in full_words if str(it.get("word", "")).strip().lower() in wrong_words_set]
                    if retry_data:
                        random.shuffle(retry_data)
                        st.session_state.kids_battle_data = retry_data
                        st.session_state.kids_battle_uid = hashlib.md5(f"{datetime.now().timestamp()}".encode()).hexdigest()[:10]
                        st.session_state.kids_battle_summary = None
                        st.session_state.kids_battle_active = True
                        st.rerun()
        with c2:
            if st.button("🔄 같은 날짜 다시 도전!", use_container_width=True, key="kb_replay_same"):
                full_words = db.load_test_data(summary["date"])
                if full_words:
                    random.shuffle(full_words)
                    st.session_state.kids_battle_data = full_words
                    st.session_state.kids_battle_uid = hashlib.md5(f"{datetime.now().timestamp()}".encode()).hexdigest()[:10]
                    st.session_state.kids_battle_summary = None
                    st.session_state.kids_battle_active = True
                    st.rerun()
        with c3:
            if st.button("🏠 로비로 돌아가기", use_container_width=True, key="kb_back_lobby"):
                st.session_state.kids_battle_summary = None
                st.session_state.kids_battle_active = False
                st.rerun()
        return

    # ── CASE 2: 배틀 진행 중 (60fps HTML5 아레나) ──
    if st.session_state.get("kids_battle_active", False):
        battle_data = st.session_state.get("kids_battle_data", [])
        target_date = st.session_state.get("kids_battle_date", available_dates[0])
        battle_style = st.session_state.get("kids_battle_style", "mix")
        hero_key = st.session_state.get("kids_battle_hero", "knight")
        game_uid = st.session_state.get("kids_battle_uid", "run1")
        date_already_claimed = db.has_claimed_date_game_coins(target_date)

        c_top1, c_top2 = st.columns([4.2, 1.3])
        with c_top1:
            reward_hint = "✅ 코인 수령 완료(연습 모드)" if date_already_claimed else "🪙 단어 등록 단위당 1회 게임 코인 지급"
            st.caption(f"📅 **{target_date}** 단어장 · 총 **{len(battle_data)}단어** · {reward_hint}")
        with c_top2:
            if st.button("🚪 배틀 나가기", use_container_width=True, key="kb_exit_arena"):
                st.session_state.kids_battle_active = False
                st.rerun()

        stages, questions = _build_battle_questions(battle_data, battle_style)
        hero_cfg = HERO_OPTIONS.get(hero_key, HERO_OPTIONS["knight"])
        arena_html = _build_battle_html(stages, questions, hero_cfg, target_date, game_uid, already_claimed=date_already_claimed)
        components.html(arena_html, height=770, scrolling=True)
        return

    # ── CASE 3: 게임 로비 (날짜 · 난이도 · 캐릭터 선택) ──
    def _format_date_kids(d):
        scope = db.get_test_metadata(d).get("scope", "")
        cnt = len(db.load_test_data(d))
        coin_tag = "✅ 코인 수령완료" if db.has_claimed_date_game_coins(d) else "🪙 코인 가능"
        return f"📅 {d} ({scope} · {cnt}단어 · {coin_tag})" if scope else f"📅 {d} ({cnt}단어 · {coin_tag})"

    default_idx = get_default_date_index_fn(available_dates) if callable(get_default_date_index_fn) else 0
    sel_date = st.selectbox(
        "📅 배틀할 단어장 날짜 선택",
        available_dates,
        format_func=_format_date_kids,
        index=default_idx,
        key="kids_date_select",
    )

    if db.has_claimed_date_game_coins(sel_date):
        st.info(f"✅ **{sel_date}** 단어장의 게임 코인은 이미 수령 완료했어요! (단어 등록 단위당 1회 한정 · 연습 플레이는 계속 가능해요)")
    else:
        st.success(f"🪙 **{sel_date}** 단어장은 게임 코인 수령 가능! (인형뽑기·몬스터 배틀 통틀어 단어 등록 단위당 1회 한정)")

    col_style, col_hero = st.columns([1.2, 1.0])
    with col_style:
        style_map = {
            "🔥 믹스 보스 챌린지 (일반 4지선다 + 보스 철자 조립)": "mix",
            "🛡️ 4지선다 스피드 배틀 (초등 입문·빠른 사냥)": "choice",
            "✨ 철자 마법 조립 배틀 (스펠링 완벽 암기)": "spell",
        }
        picked_style_label = st.radio(
            "⚔️ 배틀 방식 선택",
            list(style_map.keys()),
            key="kids_battle_style_radio",
        )
        battle_style = style_map[picked_style_label]

    with col_hero:
        hero_labels = {v["label"]: k for k, v in HERO_OPTIONS.items()}
        picked_hero_label = st.radio(
            "🦸 내 용사 캐릭터 선택",
            list(hero_labels.keys()),
            key="kids_battle_hero_radio",
        )
        hero_key = hero_labels[picked_hero_label]
        st.caption(f"✨ {HERO_OPTIONS[hero_key]['desc']}")

    if st.button("⚔️ 몬스터 배틀 출격! 🚀", type="primary", use_container_width=True, key="kb_launch_btn"):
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

            shuffled = list(raw_data)
            random.shuffle(shuffled)
            st.session_state.kids_battle_date = sel_date
            st.session_state.kids_battle_data = shuffled
            st.session_state.kids_battle_style = battle_style
            st.session_state.kids_battle_hero = hero_key
            st.session_state.kids_battle_uid = hashlib.md5(f"{sel_date}_{datetime.now().timestamp()}".encode()).hexdigest()[:10]
            st.session_state.kids_battle_summary = None
            st.session_state.kids_battle_active = True
            st.rerun()

    # 빠른 숏컷 버튼 그룹
    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)
    col_sc1, col_sc2, col_sc3 = st.columns(3)
    with col_sc1:
        if st.button("➕ 이 날짜에 단어 추가하기", use_container_width=True, key=f"shortcut_add_game_{sel_date}"):
            st.session_state.menu_selection = "데이터 추가"
            st.session_state.test_started = False
            st.rerun()
    with col_sc2:
        if st.button("📖 이 날짜 단어 공부하기", use_container_width=True, key=f"shortcut_study_game_{sel_date}"):
            st.session_state.menu_selection = "단어 공부"
            st.session_state.test_started = False
            raw_data = db.load_test_data(sel_date)
            if raw_data:
                st.session_state.kids_study_data = raw_data
                st.session_state.kids_study_index = 0
                st.session_state.kids_study_started = True
                st.session_state.kids_study_date_val = sel_date
                st.session_state.kids_studied_bonus_words = []
                st.rerun()
            else:
                st.error("해당 날짜에 데이터가 없습니다.")
    with col_sc3:
        if st.button("🎓 이 날짜 시험 보기", use_container_width=True, key=f"shortcut_test_game_{sel_date}"):
            st.session_state.menu_selection = "시험 보기"
            st.session_state.selected_test_date_str = sel_date
            st.session_state.test_started = False
            st.session_state.answer_revealed = False
            st.session_state.hint_requested = False
            st.rerun()
