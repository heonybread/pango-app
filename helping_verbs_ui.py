import json

import streamlit as st
import streamlit.components.v1 as components


# ═══════════════════════════════════════════════════════════════════════════
# 초등 필수 조동사 (Helping Verbs) 19개
# ═══════════════════════════════════════════════════════════════════════════
HELPING_VERBS = [
    # ── Be (5) ──
    {
        "verb": "am", "group": "Be",
        "use": "I + verb-ing (나 · ~하는 중)",
        "example": "I am reading a book.",
        "main": "reading",
        "meaning": "나는 책을 읽고 있어요.",
    },
    {
        "verb": "is", "group": "Be",
        "use": "He / She / It + verb-ing (~하는 중)",
        "example": "She is drawing a cat.",
        "main": "drawing",
        "meaning": "그녀는 고양이를 그리고 있어요.",
    },
    {
        "verb": "are", "group": "Be",
        "use": "You / We / They + verb-ing (~하는 중)",
        "example": "They are playing soccer.",
        "main": "playing",
        "meaning": "그들은 축구를 하고 있어요.",
    },
    {
        "verb": "was", "group": "Be",
        "use": "I / He / She / It (Past · ~하고 있었다)",
        "example": "He was sleeping at 9.",
        "main": "sleeping",
        "meaning": "그는 9시에 자고 있었어요.",
    },
    {
        "verb": "were", "group": "Be",
        "use": "You / We / They (Past · ~하고 있었다)",
        "example": "We were running in the park.",
        "main": "running",
        "meaning": "우리는 공원에서 달리고 있었어요.",
    },
    # ── Do (3) ──
    {
        "verb": "do", "group": "Do",
        "use": "I / You / We / They (Question · Negative)",
        "example": "Do you like apples?",
        "main": "like",
        "meaning": "너는 사과를 좋아하니?",
    },
    {
        "verb": "does", "group": "Do",
        "use": "He / She / It (Question · Negative)",
        "example": "Does he play piano?",
        "main": "play",
        "meaning": "그는 피아노를 치니?",
    },
    {
        "verb": "did", "group": "Do",
        "use": "Past Question · Negative (과거 질문·부정)",
        "example": "She did not go home.",
        "main": "go",
        "meaning": "그녀는 집에 가지 않았어요.",
    },
    # ── Have (3) ──
    {
        "verb": "have", "group": "Have",
        "use": "I / You / We / They + Past Participle (완료·경험)",
        "example": "I have eaten lunch.",
        "main": "eaten",
        "meaning": "나는 점심을 다 먹었어요.",
    },
    {
        "verb": "has", "group": "Have",
        "use": "He / She / It + Past Participle (완료·경험)",
        "example": "She has finished her homework.",
        "main": "finished",
        "meaning": "그녀는 숙제를 끝냈어요.",
    },
    {
        "verb": "had", "group": "Have",
        "use": "Past + Past Participle (그전 완료)",
        "example": "He had left before dinner.",
        "main": "left",
        "meaning": "그는 저녁 전에 이미 떠났어요.",
    },
    # ── Modal (8) ──
    {
        "verb": "can", "group": "Modal",
        "use": "Ability (할 수 있다)",
        "example": "I can swim fast.",
        "main": "swim",
        "meaning": "나는 빨리 수영할 수 있어요.",
    },
    {
        "verb": "could", "group": "Modal",
        "use": "Past ability / Polite request (할 수 있었다 · 부탁)",
        "example": "Could you help me?",
        "main": "help",
        "meaning": "저를 도와줄 수 있나요?",
    },
    {
        "verb": "will", "group": "Modal",
        "use": "Future (할 것이다)",
        "example": "We will go tomorrow.",
        "main": "go",
        "meaning": "우리는 내일 갈 거예요.",
    },
    {
        "verb": "would", "group": "Modal",
        "use": "Polite offer / Wish (~하고 싶다 · 부탁)",
        "example": "Would you like some water?",
        "main": "like",
        "meaning": "물 좀 드실래요?",
    },
    {
        "verb": "may", "group": "Modal",
        "use": "Permission (~해도 된다)",
        "example": "May I come in?",
        "main": "come",
        "meaning": "들어가도 될까요?",
    },
    {
        "verb": "might", "group": "Modal",
        "use": "Possibility (~일지도 모른다)",
        "example": "It might rain today.",
        "main": "rain",
        "meaning": "오늘 비가 올지도 몰라요.",
    },
    {
        "verb": "must", "group": "Modal",
        "use": "Strong rule (~해야 한다)",
        "example": "You must wear a helmet.",
        "main": "wear",
        "meaning": "헬멧을 꼭 써야 해요.",
    },
    {
        "verb": "should", "group": "Modal",
        "use": "Advice (~하는 게 좋다)",
        "example": "You should brush your teeth.",
        "main": "brush",
        "meaning": "양치를 하는 게 좋아요.",
    },
]

# ═══════════════════════════════════════════════════════════════════════════
# Helping Verbs 게임 문제 은행 (Fill / Spot / Fix)
# ═══════════════════════════════════════════════════════════════════════════
FILL_QUESTIONS = [
    {"group": "Be", "sentence": "I ___ reading a comic book.", "answer": "am", "choices": ["am", "is", "are", "does"], "hint": "I + verb-ing (지금 읽는 중)"},
    {"group": "Be", "sentence": "She ___ drawing a puppy.", "answer": "is", "choices": ["is", "am", "are", "do"], "hint": "She + verb-ing"},
    {"group": "Be", "sentence": "They ___ playing in the yard.", "answer": "are", "choices": ["are", "is", "am", "has"], "hint": "They + verb-ing"},
    {"group": "Be", "sentence": "He ___ sleeping at 10 last night.", "answer": "was", "choices": ["was", "were", "are", "do"], "hint": "He + Past (어젯밤)"},
    {"group": "Be", "sentence": "We ___ walking to school yesterday.", "answer": "were", "choices": ["were", "was", "is", "has"], "hint": "We + Past (어제)"},
    {"group": "Do", "sentence": "___ you like strawberries?", "answer": "Do", "choices": ["Do", "Does", "Is", "Are"], "hint": "Question with 'you'"},
    {"group": "Do", "sentence": "___ she play the violin?", "answer": "Does", "choices": ["Does", "Do", "Are", "Has"], "hint": "Question with 'she'"},
    {"group": "Do", "sentence": "He ___ not go to the park yesterday.", "answer": "did", "choices": ["did", "does", "is", "are"], "hint": "Past negative (어제)"},
    {"group": "Do", "sentence": "___ they finish the game yesterday?", "answer": "Did", "choices": ["Did", "Do", "Does", "Were"], "hint": "Past question (어제)"},
    {"group": "Have", "sentence": "I ___ eaten two apples.", "answer": "have", "choices": ["have", "has", "am", "do"], "hint": "I + Past Participle (eaten)"},
    {"group": "Have", "sentence": "She ___ seen that movie.", "answer": "has", "choices": ["has", "have", "is", "does"], "hint": "She + Past Participle (seen)"},
    {"group": "Have", "sentence": "We ___ finished our science project.", "answer": "have", "choices": ["have", "has", "are", "did"], "hint": "We + Past Participle (finished)"},
    {"group": "Modal", "sentence": "A fish ___ swim underwater.", "answer": "can", "choices": ["can", "is", "did", "has"], "hint": "Ability (할 수 있다)"},
    {"group": "Modal", "sentence": "We ___ visit Grandma tomorrow.", "answer": "will", "choices": ["will", "did", "are", "has"], "hint": "Future (내일 · 할 것이다)"},
    {"group": "Modal", "sentence": "___ I open the window?", "answer": "May", "choices": ["May", "Is", "Has", "Does"], "hint": "Permission (~해도 될까요?)"},
    {"group": "Modal", "sentence": "Take an umbrella. It ___ rain.", "answer": "might", "choices": ["might", "did", "are", "has"], "hint": "Possibility (~일지도 모른다)"},
    {"group": "Modal", "sentence": "You ___ stop at a red light.", "answer": "must", "choices": ["must", "did", "have", "are"], "hint": "Strong rule (꼭 ~해야 한다)"},
    {"group": "Modal", "sentence": "You ___ drink enough water every day.", "answer": "should", "choices": ["should", "did", "is", "has"], "hint": "Advice (~하는 게 좋다)"},
    {"group": "Modal", "sentence": "___ you pass me the pencil, please?", "answer": "Could", "choices": ["Could", "Is", "Has", "Does"], "hint": "Polite request (정중한 부탁)"},
    {"group": "Modal", "sentence": "___ you like some orange juice?", "answer": "Would", "choices": ["Would", "Is", "Has", "Did"], "hint": "Polite offer (~드실래요?)"},
]

SPOT_QUESTIONS = [
    {"group": "Be", "words": ["I", "am", "eating", "breakfast."], "answerIdx": 1, "mainWord": "eating"},
    {"group": "Be", "words": ["The", "cat", "is", "jumping", "high."], "answerIdx": 2, "mainWord": "jumping"},
    {"group": "Be", "words": ["My", "friends", "are", "singing", "together."], "answerIdx": 2, "mainWord": "singing"},
    {"group": "Be", "words": ["He", "was", "reading", "a", "story."], "answerIdx": 1, "mainWord": "reading"},
    {"group": "Be", "words": ["We", "were", "building", "a", "castle."], "answerIdx": 1, "mainWord": "building"},
    {"group": "Do", "words": ["Do", "you", "want", "some", "milk?"], "answerIdx": 0, "mainWord": "want"},
    {"group": "Do", "words": ["Does", "your", "dog", "bark", "loudly?"], "answerIdx": 0, "mainWord": "bark"},
    {"group": "Do", "words": ["They", "did", "not", "watch", "TV."], "answerIdx": 1, "mainWord": "watch"},
    {"group": "Have", "words": ["I", "have", "written", "a", "letter."], "answerIdx": 1, "mainWord": "written"},
    {"group": "Have", "words": ["She", "has", "drawn", "a", "rainbow."], "answerIdx": 1, "mainWord": "drawn"},
    {"group": "Have", "words": ["He", "had", "finished", "his", "lunch."], "answerIdx": 1, "mainWord": "finished"},
    {"group": "Modal", "words": ["Birds", "can", "fly", "in", "the", "sky."], "answerIdx": 1, "mainWord": "fly"},
    {"group": "Modal", "words": ["We", "will", "play", "chess", "later."], "answerIdx": 1, "mainWord": "play"},
    {"group": "Modal", "words": ["May", "I", "use", "your", "eraser?"], "answerIdx": 0, "mainWord": "use"},
    {"group": "Modal", "words": ["It", "might", "snow", "tonight."], "answerIdx": 1, "mainWord": "snow"},
    {"group": "Modal", "words": ["You", "must", "listen", "carefully."], "answerIdx": 1, "mainWord": "listen"},
    {"group": "Modal", "words": ["You", "should", "wash", "your", "hands."], "answerIdx": 1, "mainWord": "wash"},
    {"group": "Modal", "words": ["Could", "you", "close", "the", "door?"], "answerIdx": 0, "mainWord": "close"},
]

FIX_QUESTIONS = [
    {"group": "Modal", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "He can swim fast.", "wrong": "He can swims fast.", "rule": "Modal + Base Form (can + swim)"},
    {"group": "Modal", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "She will go to school.", "wrong": "She will goes to school.", "rule": "Modal + Base Form (will + go)"},
    {"group": "Modal", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "You must wear a seat belt.", "wrong": "You must wearing a seat belt.", "rule": "Modal + Base Form (must + wear)"},
    {"group": "Modal", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "He should eat vegetables.", "wrong": "He should eats vegetables.", "rule": "Modal + Base Form (should + eat)"},
    {"group": "Do", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "Did you go home early?", "wrong": "Did you went home early?", "rule": "Did + Base Form (did + go)"},
    {"group": "Do", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "She did not eat pizza.", "wrong": "She did not ate pizza.", "rule": "did not + Base Form (did not + eat)"},
    {"group": "Do", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "Does he like apples?", "wrong": "Does he likes apples?", "rule": "Does + Base Form (does + like)"},
    {"group": "Be", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "She is running fast.", "wrong": "She are running fast.", "rule": "She + is"},
    {"group": "Be", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "They are playing games.", "wrong": "They is playing games.", "rule": "They + are"},
    {"group": "Be", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "I am reading a book.", "wrong": "I is reading a book.", "rule": "I + am"},
    {"group": "Have", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "He has finished his work.", "wrong": "He have finished his work.", "rule": "He + has"},
    {"group": "Have", "prompt": "Choose the correct sentence. (맞는 문장 고르기)", "answer": "We have seen a rainbow.", "wrong": "We has seen a rainbow.", "rule": "We + have"},
]


def _render_helping_verbs_guide():
    """Helping Verbs (조동사) Study Guide — Topic 2/3과 통일된 카드 스타일 (막대 도식 없음)."""
    st.markdown(
        """<style>
.hv-hero {
    background: linear-gradient(135deg, #E6F9FB 0%, #F3F0FF 55%, #FFF7ED 100%);
    border: 2px solid #B4ECF2;
    border-radius: 20px;
    padding: 16px 20px;
    margin-bottom: 14px;
}
.hv-hero-title {
    font-size: 1.3rem;
    font-weight: 900;
    color: #0F2937;
    margin-bottom: 5px;
}
.hv-hero-desc {
    font-size: 0.98rem;
    line-height: 1.55;
    color: #334155;
    font-weight: 600;
}
.hv-hl {
    background: #FEF08A;
    padding: 1px 6px;
    border-radius: 7px;
    font-weight: 900;
    color: #0F2937;
}
.hv-sec {
    font-size: 1.04rem;
    font-weight: 900;
    color: #0F2937;
    margin: 4px 0 8px 2px;
}
.hv-ex-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 14px;
}
.hv-ex {
    background: #FFFFFF;
    border: 2px solid #DCECEF;
    border-radius: 14px;
    padding: 10px 14px;
    font-size: 0.95rem;
    font-weight: 700;
    color: #0F2937;
    box-shadow: 0 3px 10px rgba(15, 41, 55, 0.04);
}
.hv-tag-h {
    background: #EDE9FE;
    color: #5B21B6;
    padding: 1px 7px;
    border-radius: 6px;
    font-weight: 900;
}
.hv-tag-m {
    background: #E6F9FB;
    color: #0B8496;
    padding: 1px 7px;
    border-radius: 6px;
    font-weight: 900;
}
.hv-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 14px;
}
.hv-card {
    border-radius: 16px;
    padding: 13px 13px;
    border: 2px solid #E2E8F0;
    background: #FFFFFF;
}
.hv-card.be { border-color: #86EFAC; background: #F0FDF4; }
.hv-card.do { border-color: #93C5FD; background: #EFF6FF; }
.hv-card.have { border-color: #FDBA74; background: #FFF7ED; }
.hv-card.modal { border-color: #C4B5FD; background: #F5F3FF; }
.hv-card-title {
    font-size: 1.02rem;
    font-weight: 900;
    color: #0F2937;
    margin-bottom: 3px;
}
.hv-card-sub {
    font-size: 0.82rem;
    color: #475569;
    font-weight: 600;
    margin-bottom: 8px;
    line-height: 1.35;
}
.hv-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
}
.hv-chip {
    background: #FFFFFF;
    border: 1.5px solid rgba(15, 41, 55, 0.14);
    border-radius: 8px;
    padding: 3px 9px;
    font-size: 0.88rem;
    font-weight: 800;
    color: #0F2937;
}
.hv-rule {
    background: #FFFBEB;
    border: 2px solid #FDE68A;
    border-radius: 16px;
    padding: 12px 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
}
.hv-rule-title {
    font-size: 0.93rem;
    font-weight: 900;
    color: #92400E;
}
.hv-rule-row {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
    font-size: 0.88rem;
    font-weight: 800;
}
.hv-ok { background: #DCFCE7; color: #15803D; padding: 3px 10px; border-radius: 8px; }
.hv-no { background: #FEE2E2; color: #DC2626; padding: 3px 10px; border-radius: 8px; text-decoration: line-through; }
@media (max-width: 820px) {
    .hv-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 560px) {
    .hv-ex-grid { grid-template-columns: 1fr; }
}
</style>
<div class="hv-hero">
  <div class="hv-hero-title">Helping Verbs <span style="font-size:0.92rem;color:#516B7A;font-weight:700;">(조동사)</span></div>
  <div class="hv-hero-desc">
    A <span class="hv-hl">Helping Verb</span> comes before a <b>Main Verb</b> to show time, ability, or meaning.<br>
    <span style="font-size:0.88rem;color:#64748B;font-weight:600;">본동사 앞에서 시간 · 능력 · 의미를 도와주는 동사를 조동사라고 해요.</span>
  </div>
</div>
<div class="hv-sec">Examples <span style="font-size:0.86rem;color:#64748B;font-weight:700;">(예문)</span></div>
<div class="hv-ex-grid">
  <div class="hv-ex">She <span class="hv-tag-h">is</span> <span class="hv-tag-m">reading</span> a book. <span style="color:#64748B;font-size:0.82rem;">(읽고 있어요)</span></div>
  <div class="hv-ex">I <span class="hv-tag-h">can</span> <span class="hv-tag-m">swim</span> fast. <span style="color:#64748B;font-size:0.82rem;">(수영할 수 있어요)</span></div>
  <div class="hv-ex">We <span class="hv-tag-h">will</span> <span class="hv-tag-m">go</span> tomorrow. <span style="color:#64748B;font-size:0.82rem;">(내일 갈 거예요)</span></div>
  <div class="hv-ex">He <span class="hv-tag-h">has</span> <span class="hv-tag-m">eaten</span> lunch. <span style="color:#64748B;font-size:0.82rem;">(점심을 다 먹었어요)</span></div>
</div>
<div class="hv-sec">4 Groups <span style="font-size:0.86rem;color:#64748B;font-weight:700;">(조동사 4가지 종류)</span></div>
<div class="hv-grid">
  <div class="hv-card be">
    <div class="hv-card-title">1. Be</div>
    <div class="hv-card-sub">Action in progress (진행)</div>
    <div class="hv-chips">
      <span class="hv-chip">am</span><span class="hv-chip">is</span><span class="hv-chip">are</span>
      <span class="hv-chip">was</span><span class="hv-chip">were</span>
    </div>
  </div>
  <div class="hv-card do">
    <div class="hv-card-title">2. Do</div>
    <div class="hv-card-sub">Questions &amp; negatives (질문·부정)</div>
    <div class="hv-chips">
      <span class="hv-chip">do</span><span class="hv-chip">does</span><span class="hv-chip">did</span>
    </div>
  </div>
  <div class="hv-card have">
    <div class="hv-card-title">3. Have</div>
    <div class="hv-card-sub">Finished · Experience (완료·경험)</div>
    <div class="hv-chips">
      <span class="hv-chip">have</span><span class="hv-chip">has</span><span class="hv-chip">had</span>
    </div>
  </div>
  <div class="hv-card modal">
    <div class="hv-card-title">4. Modal</div>
    <div class="hv-card-sub">Ability · Future · Rule (능력·미래·의무)</div>
    <div class="hv-chips">
      <span class="hv-chip">can</span><span class="hv-chip">could</span><span class="hv-chip">will</span><span class="hv-chip">would</span>
      <span class="hv-chip">may</span><span class="hv-chip">might</span><span class="hv-chip">must</span><span class="hv-chip">should</span>
    </div>
  </div>
</div>
<div class="hv-rule">
  <div class="hv-rule-title">Key Rule (핵심 규칙): Modal / Do + Base Form <span style="font-weight:700;color:#78350F;">(동사 원형)</span></div>
  <div class="hv-rule-row">
    <span class="hv-ok">He can swim.</span>
    <span class="hv-no">He can swims.</span>
    <span class="hv-ok">She did not go.</span>
    <span class="hv-no">She did not went.</span>
  </div>
</div>""",
        unsafe_allow_html=True,
    )


def _build_helping_verb_list_html():
    """Essential 19 Helping Verbs list — English-first, no emojis in meaning/example, Listen button."""
    verbs_json = json.dumps(HELPING_VERBS, ensure_ascii=False).replace("</script>", "<\\/script>")
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no" />
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
*{{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent}}
html,body{{background:transparent;overflow:hidden;font-family:'Pretendard','Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:#0F2937}}
#wrap{{padding:4px 2px 12px}}
.toolbar{{
  display:flex;flex-wrap:wrap;align-items:center;gap:8px;
  background:#FFFFFF;border:2px solid #D4EEF2;border-radius:18px;padding:12px 14px;margin-bottom:12px;
  box-shadow:0 4px 12px rgba(14,165,183,0.06);
}}
.filters{{display:flex;flex-wrap:wrap;gap:6px;flex:1}}
.fbtn{{
  border:2px solid #D4EEF2;background:#F8FDFF;color:#334155;font-family:inherit;
  font-weight:800;font-size:13.5px;padding:7px 12px;border-radius:12px;cursor:pointer;transition:all .15s;
}}
.fbtn.active{{background:linear-gradient(135deg,#0EA5B7 0%,#2EC486 100%);color:#FFFFFF;border-color:#0EA5B7}}
.search-in{{
  height:36px;border:2px solid #CBD5E1;border-radius:11px;padding:0 11px;font-family:inherit;
  font-size:14px;font-weight:700;width:165px;outline:none;background:#FFFFFF;
}}
.search-in:focus{{border-color:#0EA5B7}}

.tbl-wrap{{
  background:#FFFFFF;border:2px solid #D4EEF2;border-radius:20px;overflow:hidden;
  box-shadow:0 6px 18px rgba(15,41,55,0.05);
}}
table{{width:100%;border-collapse:collapse;table-layout:fixed}}
thead th{{
  background:linear-gradient(135deg,#0F2937 0%,#163B54 100%);color:#FFFFFF;
  font-size:13.5px;font-weight:900;padding:12px 8px;text-align:center;
}}
thead th.col-v{{width:16%}}
thead th.col-g{{width:12%}}
thead th.col-u{{text-align:left;padding-left:12px;width:27%}}
thead th.col-e{{text-align:left;padding-left:12px;width:35%}}
thead th.col-s{{width:10%}}
tbody tr{{border-bottom:1.5px dashed #E2F1F4;transition:background .12s}}
tbody tr:last-child{{border-bottom:none}}
tbody tr:hover{{background:#F4FBFD}}
tbody td{{padding:11px 6px;text-align:center;vertical-align:middle}}
tbody td.col-u, tbody td.col-e{{text-align:left;padding-left:12px}}

.v-pill{{
  display:inline-block;min-width:68px;padding:6px 11px;border-radius:11px;
  font-size:16px;font-weight:900;background:#EDE9FE;color:#5B21B6;
}}
.g-tag{{display:inline-block;font-size:12px;font-weight:900;padding:4px 9px;border-radius:999px}}
.g-Be{{background:#DCFCE7;color:#15803D}}
.g-Do{{background:#DBEAFE;color:#1D4ED8}}
.g-Have{{background:#FFEDD5;color:#C2410C}}
.g-Modal{{background:#EDE9FE;color:#6D28D9}}
.u-txt{{font-weight:700;font-size:13.5px;color:#334155;line-height:1.35}}
.ex-en{{font-weight:800;font-size:14.5px;color:#0F2937;line-height:1.3}}
.ex-ko{{font-size:12px;color:#64748B;font-weight:600;margin-top:2px}}
.hl-hv{{background:#EDE9FE;color:#5B21B6;padding:1px 5px;border-radius:5px;font-weight:900}}
.hl-mv{{background:#E6F9FB;color:#0B8496;padding:1px 5px;border-radius:5px;font-weight:900}}
.spk-btn{{
  width:38px;height:38px;border-radius:12px;border:2px solid #B4ECF2;background:#F0FAFC;
  font-size:17px;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;
}}
.spk-btn:hover{{background:#0EA5B7;color:#FFFFFF;border-color:#0EA5B7}}
.empty-msg{{padding:28px;text-align:center;color:#64748B;font-weight:700;font-size:15px}}

@media (max-width:680px){{
  thead th{{font-size:12px;padding:10px 4px}}
  .v-pill{{min-width:54px;padding:5px 7px;font-size:14px}}
  .search-in{{width:100%}}
}}
</style>
</head>
<body>
<div id="wrap">
  <div class="toolbar">
    <div class="filters" id="filters">
      <button class="fbtn active" data-g="ALL" type="button">All (19)</button>
      <button class="fbtn" data-g="Be" type="button">Be (5)</button>
      <button class="fbtn" data-g="Do" type="button">Do (3)</button>
      <button class="fbtn" data-g="Have" type="button">Have (3)</button>
      <button class="fbtn" data-g="Modal" type="button">Modal (8)</button>
    </div>
    <input class="search-in" id="q" placeholder="🔍 Search verb / 뜻" />
  </div>

  <div class="tbl-wrap">
    <table>
      <thead>
        <tr>
          <th class="col-v">Helping Verb<br><span style="font-weight:600;font-size:11px;opacity:.85">(조동사)</span></th>
          <th class="col-g">Group<br><span style="font-weight:600;font-size:11px;opacity:.85">(종류)</span></th>
          <th class="col-u">Use<br><span style="font-weight:600;font-size:11px;opacity:.85">(쓰임)</span></th>
          <th class="col-e">Example &amp; Meaning<br><span style="font-weight:600;font-size:11px;opacity:.85">(예문 · 뜻)</span></th>
          <th class="col-s">Audio<br><span style="font-weight:600;font-size:11px;opacity:.85">(발음)</span></th>
        </tr>
      </thead>
      <tbody id="tbody"></tbody>
    </table>
  </div>
</div>

<script>
(function(){{
  const VERBS = {verbs_json};
  let curG = "ALL";

  function syncH(){{
    try{{
      const el = document.getElementById("wrap");
      if(!el || !window.frameElement) return;
      const h = Math.ceil(el.getBoundingClientRect().height + 10);
      if(h > 120){{
        window.frameElement.style.height = h + "px";
        window.frameElement.setAttribute("height", String(h));
        window.frameElement.setAttribute("scrolling", "no");
      }}
    }}catch(e){{}}
  }}

  function speakExample(v){{
    try{{
      if(!("speechSynthesis" in window)) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(v.verb + ". " + v.example);
      u.lang = "en-US";
      u.rate = 0.85;
      window.speechSynthesis.speak(u);
    }}catch(e){{}}
  }}

  function highlightEx(v){{
    let s = v.example;
    const hvRe = new RegExp("\\\\b(" + v.verb + ")\\\\b", "i");
    s = s.replace(hvRe, '<span class="hl-hv">$1</span>');
    if(v.main){{
      const mvRe = new RegExp("\\\\b(" + v.main + ")\\\\b", "i");
      s = s.replace(mvRe, '<span class="hl-mv">$1</span>');
    }}
    return s;
  }}

  function render(){{
    const q = (document.getElementById("q").value || "").trim().toLowerCase();
    const rows = VERBS.filter(v => {{
      if(curG !== "ALL" && v.group !== curG) return false;
      if(!q) return true;
      return v.verb.includes(q) || v.use.toLowerCase().includes(q) || v.example.toLowerCase().includes(q) || v.meaning.includes(q);
    }});

    const tb = document.getElementById("tbody");
    if(!rows.length){{
      tb.innerHTML = '<tr><td colspan="5" class="empty-msg">No matching verbs (검색 결과 없음)</td></tr>';
      syncH();
      return;
    }}

    tb.innerHTML = rows.map(v => `<tr>
      <td><span class="v-pill">${{v.verb}}</span></td>
      <td><span class="g-tag g-${{v.group}}">${{v.group}}</span></td>
      <td class="col-u"><div class="u-txt">${{v.use}}</div></td>
      <td class="col-e">
        <div class="ex-en">${{highlightEx(v)}}</div>
        <div class="ex-ko">${{v.meaning}}</div>
      </td>
      <td><button type="button" class="spk-btn" data-spk="${{v.verb}}" title="Listen">🔊</button></td>
    </tr>`).join("");
    requestAnimationFrame(syncH);
  }}

  document.getElementById("filters").addEventListener("click", e => {{
    const b = e.target.closest("[data-g]");
    if(!b) return;
    curG = b.dataset.g;
    document.querySelectorAll(".fbtn").forEach(x => x.classList.toggle("active", x === b));
    render();
  }});
  document.getElementById("q").oninput = render;
  document.getElementById("tbody").addEventListener("click", e => {{
    const b = e.target.closest("[data-spk]");
    if(!b) return;
    const v = VERBS.find(x => x.verb === b.dataset.spk);
    if(v) speakExample(v);
  }});

  if(typeof ResizeObserver !== "undefined"){{
    new ResizeObserver(syncH).observe(document.getElementById("wrap"));
  }}
  window.addEventListener("resize", syncH);
  render();
  setTimeout(syncH, 120);
  setTimeout(syncH, 400);
}})();
</script>
</body>
</html>"""


def _build_helping_verb_game_html():
    """Helping Verbs Game — 10 questions fixed, Listen-only audio, 3 modes (Fill / Spot / Fix)."""
    fill_json = json.dumps(FILL_QUESTIONS, ensure_ascii=False).replace("</script>", "<\\/script>")
    spot_json = json.dumps(SPOT_QUESTIONS, ensure_ascii=False).replace("</script>", "<\\/script>")
    fix_json = json.dumps(FIX_QUESTIONS, ensure_ascii=False).replace("</script>", "<\\/script>")

    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no" />
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
*{{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent;user-select:none}}
html,body{{background:transparent;overflow:hidden;font-family:'Pretendard','Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:#0F2937}}
#shell{{max-width:920px;margin:0 auto;padding:4px 2px 14px}}

.lobby-card{{
  background:linear-gradient(135deg,#FFFFFF 0%,#F0FAFC 60%,#F5F3FF 100%);
  border:2px solid #B4ECF2;border-radius:24px;padding:22px 20px;
  box-shadow:0 8px 24px rgba(14,165,183,0.10);
}}
.lobby-title{{font-size:1.35rem;font-weight:900;color:#0F2937;margin-bottom:4px}}
.sec-lbl{{font-size:.88rem;font-weight:900;color:#0B8496;margin:14px 0 8px}}
.mode-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}
.mode-btn{{
  background:#FFFFFF;border:2.5px solid #D4EEF2;border-radius:18px;padding:15px 12px;
  text-align:left;cursor:pointer;transition:all .16s;font-family:inherit;
}}
.mode-btn:hover{{border-color:#0EA5B7;transform:translateY(-2px)}}
.mode-btn.sel{{
  background:linear-gradient(135deg,#0EA5B7 0%,#2EC486 100%);
  border-color:#0EA5B7;color:#FFFFFF;box-shadow:0 8px 18px rgba(14,165,183,0.28);
}}
.mode-btn .mi{{font-size:24px;margin-bottom:6px;display:block}}
.mode-btn .mt{{font-size:1rem;font-weight:900;display:block;margin-bottom:4px}}
.mode-btn .md{{font-size:.82rem;font-weight:600;opacity:.9;line-height:1.35;display:block}}
.mode-btn.sel .md{{color:#F0FDFA}}

.chip-row{{display:flex;flex-wrap:wrap;gap:8px}}
.opt-chip{{
  background:#FFFFFF;border:2px solid #CBD5E1;border-radius:12px;padding:8px 14px;
  font-family:inherit;font-size:.9rem;font-weight:800;color:#334155;cursor:pointer;transition:all .14s;
}}
.opt-chip.sel{{background:#7C6BF0;color:#FFFFFF;border-color:#7C6BF0;box-shadow:0 4px 12px rgba(124,107,240,.25)}}

.start-btn{{
  margin-top:18px;width:100%;height:56px;border:0;border-radius:16px;
  background:linear-gradient(135deg,#0EA5B7 0%,#2EC486 100%);color:#FFFFFF;
  font-family:inherit;font-size:1.15rem;font-weight:900;cursor:pointer;
  box-shadow:0 8px 20px rgba(14,165,183,0.30);transition:transform .12s,filter .15s;
}}
.start-btn:hover{{filter:brightness(1.05);transform:translateY(-1px)}}

.hud{{
  display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;
  background:linear-gradient(135deg,#0F2937 0%,#163B54 60%,#2D2468 100%);
  border:2px solid #0EA5B7;border-radius:18px;padding:10px 14px;color:#FFFFFF;margin-bottom:12px;
}}
.hud-g{{display:flex;align-items:center;gap:8px;flex-wrap:wrap}}
.hud-pill{{
  background:rgba(255,255,255,0.12);border:1px solid rgba(180,236,242,0.35);
  border-radius:11px;padding:5px 11px;font-size:.88rem;font-weight:800;
}}
.hud-pill b{{color:#FEF08A;font-weight:900}}
.hud-btn{{
  background:rgba(255,255,255,0.14);border:1.5px solid rgba(255,255,255,0.35);color:#FFFFFF;
  border-radius:11px;padding:5px 11px;font-family:inherit;font-size:.84rem;font-weight:800;cursor:pointer;
}}
.hud-btn:hover{{background:rgba(255,255,255,0.24)}}

.prog-bar{{height:12px;background:#E2F1F4;border-radius:999px;overflow:hidden;margin-bottom:12px;border:1.5px solid #B4ECF2}}
.prog-fill{{height:100%;width:0%;background:linear-gradient(90deg,#0EA5B7 0%,#2EC486 55%,#FACC15 100%);transition:width .3s ease}}

.q-card{{
  background:#FFFFFF;border:2.5px solid #B4ECF2;border-radius:24px;padding:24px 20px;
  box-shadow:0 10px 26px rgba(15,41,55,0.07);text-align:center;
}}
.q-meta{{display:flex;align-items:center;justify-content:center;gap:10px;flex-wrap:wrap;margin-bottom:14px}}
.q-tag{{font-size:.8rem;font-weight:900;padding:4px 11px;border-radius:999px;background:#EDE9FE;color:#5B21B6}}
.q-spk{{
  border:2px solid #B4ECF2;background:#F0FAFC;color:#0B8496;border-radius:12px;
  padding:6px 13px;font-family:inherit;font-size:.88rem;font-weight:800;cursor:pointer;
}}
.q-spk:hover{{background:#0EA5B7;color:#FFFFFF;border-color:#0EA5B7}}

.q-sentence{{
  font-size:1.65rem;font-weight:900;color:#0F2937;line-height:1.45;
  margin:10px 0 12px;letter-spacing:-.2px;
}}
.q-blank{{
  display:inline-block;min-width:84px;padding:2px 14px;border-radius:12px;
  border:3px dashed #7C6BF0;background:#F5F3FF;color:#7C6BF0;margin:0 4px;
}}
.q-blank.ok{{border-style:solid;border-color:#2EC486;background:#ECFDF5;color:#047857}}
.q-hint{{
  display:inline-block;font-size:.94rem;color:#516B7A;font-weight:700;
  background:#F8FAFC;border-radius:11px;padding:7px 13px;margin-bottom:14px;
}}
.fb-msg{{min-height:28px;font-size:1rem;font-weight:900;margin-bottom:12px}}
.fb-ok{{color:#059669}}
.fb-bad{{color:#E11D48}}
.fb-info{{color:#5B21B6}}

.choices{{display:grid;grid-template-columns:repeat(2,1fr);gap:11px;max-width:620px;margin:0 auto}}
.choices.one-col{{grid-template-columns:1fr;max-width:560px}}
.c-btn{{
  min-height:60px;padding:12px 16px;border-radius:16px;border:2.5px solid #B4ECF2;
  background:linear-gradient(180deg,#FFFFFF 0%,#F0FAFC 100%);
  font-family:inherit;font-size:1.25rem;font-weight:900;color:#0F2937;cursor:pointer;
  box-shadow:0 4px 0 #BCE7EE;transition:transform .1s,background .15s;
}}
.c-btn:hover:not(:disabled){{background:linear-gradient(135deg,#0EA5B7 0%,#2EC486 100%);color:#FFFFFF;border-color:#0EA5B7}}
.c-btn:active:not(:disabled){{transform:translateY(3px);box-shadow:0 1px 0 #0B8496}}
.c-btn.correct{{background:#2EC486 !important;color:#FFFFFF !important;border-color:#10B981 !important;box-shadow:0 4px 0 #059669 !important}}
.c-btn.wrong{{background:#FEE2E2 !important;color:#DC2626 !important;border-color:#FCA5A5 !important;opacity:.65}}

/* Spot the Helping Verb word chips */
.word-row{{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;margin:14px 0 8px}}
.w-chip{{
  padding:13px 20px;border-radius:16px;border:2.5px solid #C8BEFF;
  background:linear-gradient(180deg,#FFFFFF 0%,#F5F3FF 100%);color:#0F2937;
  font-family:inherit;font-size:1.32rem;font-weight:900;cursor:pointer;
  box-shadow:0 4px 0 #C8BEFF;transition:all .12s;
}}
.w-chip:hover:not(:disabled){{background:#7C6BF0;color:#FFFFFF;border-color:#7C6BF0}}
.w-chip.correct{{background:#2EC486 !important;color:#FFFFFF !important;border-color:#10B981 !important;box-shadow:0 4px 0 #059669 !important}}
.w-chip.wrong{{background:#FEE2E2 !important;color:#DC2626 !important;border-color:#FCA5A5 !important;opacity:.6}}

.result-card{{
  background:linear-gradient(135deg,#0F2937 0%,#163B54 55%,#342370 100%);
  border:3px solid #FACC15;border-radius:24px;padding:26px 22px;color:#FFFFFF;text-align:center;
}}
.res-emo{{font-size:50px;margin-bottom:6px}}
.res-title{{font-size:1.55rem;font-weight:900;color:#FEF08A;margin-bottom:14px}}
.res-stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;max-width:520px;margin:0 auto 18px}}
.res-box{{background:rgba(255,255,255,0.11);border:1.5px solid rgba(180,236,242,0.35);border-radius:15px;padding:12px 8px}}
.res-lbl{{font-size:.8rem;color:#B4ECF2;font-weight:700}}
.res-val{{font-size:1.35rem;font-weight:900;color:#FFFFFF;margin-top:3px}}
.review-box{{
  background:rgba(255,255,255,0.10);border:1.5px solid rgba(254,215,170,0.55);
  border-radius:18px;padding:14px 16px;text-align:left;margin-bottom:18px;
}}
.review-hd{{font-size:1rem;font-weight:900;color:#FED7AA;margin-bottom:10px}}
.rev-item{{
  display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;
  background:rgba(15,41,55,0.72);border:1.5px solid rgba(250,204,21,0.45);
  border-radius:13px;padding:9px 12px;margin-bottom:8px;font-weight:800;
}}
.rev-item:last-child{{margin-bottom:0}}
.rev-forms{{color:#FEF08A;font-size:1.02rem;font-weight:900}}
.res-btns{{display:grid;grid-template-columns:1fr 1fr;gap:10px;max-width:480px;margin:0 auto}}
.res-btn{{height:52px;border-radius:15px;border:0;font-family:inherit;font-size:1.05rem;font-weight:900;cursor:pointer}}
.res-btn.retry{{background:linear-gradient(135deg,#0EA5B7 0%,#2EC486 100%);color:#FFFFFF}}
.res-btn.lobby{{background:rgba(255,255,255,0.16);color:#FFFFFF;border:2px solid rgba(255,255,255,0.4)}}

.confetti{{position:fixed;inset:0;pointer-events:none;z-index:50;overflow:hidden}}
.confetti i{{position:absolute;top:-20px;width:11px;height:17px;border-radius:3px;animation:cfall 1.8s ease-in forwards}}
@keyframes cfall{{to{{transform:translateY(110vh) rotate(540deg)}}}}

@media (max-width:680px){{
  .mode-grid,.choices,.res-btns{{grid-template-columns:1fr}}
  .q-sentence{{font-size:1.35rem}}
}}
</style>
</head>
<body>
<div id="shell"></div>

<script>
(function(){{
  const FILL_BANK = {fill_json};
  const SPOT_BANK = {spot_json};
  const FIX_BANK = {fix_json};
  const shell = document.getElementById("shell");

  const TOTAL_Q = 10;
  let screen = "lobby"; // lobby | play | result
  let mode = "fill";    // fill | spot | fix
  let grp = "ALL";      // ALL | Be | Do | Have | Modal
  let soundOn = true;

  let deck = [];
  let idx = 0;
  let score = 0;
  let combo = 0;
  let maxCombo = 0;
  let attempts = 0;
  let locked = false;
  let missed = [];

  let audioCtx = null;
  function tone(freq, dur, type="sine", gain=0.12, delay=0){{
    if(!soundOn) return;
    try{{
      if(!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const t = audioCtx.currentTime + delay;
      const o = audioCtx.createOscillator();
      const g = audioCtx.createGain();
      o.type = type; o.frequency.setValueAtTime(freq, t);
      g.gain.setValueAtTime(gain, t);
      g.gain.exponentialRampToValueAtTime(0.001, t + dur);
      o.connect(g); g.connect(audioCtx.destination);
      o.start(t); o.stop(t + dur);
    }}catch(e){{}}
  }}
  function sfxOk(){{ tone(523.25, .11, "triangle", .14, 0); tone(659.25, .12, "triangle", .14, .09); tone(783.99, .18, "triangle", .14, .18); }}
  function sfxBad(){{ tone(240, .14, "sawtooth", .08, 0); tone(190, .20, "sawtooth", .08, .12); }}
  function sfxWin(){{ [523,659,784,1046].forEach((f,i)=>tone(f,.18,"triangle",.15,i*.11)); }}

  function speakText(txt){{
    try{{
      if(!("speechSynthesis" in window)) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(txt);
      u.lang = "en-US";
      u.rate = 0.86;
      window.speechSynthesis.speak(u);
    }}catch(e){{}}
  }}

  function shuffle(arr){{
    const a = arr.slice();
    for(let i = a.length - 1; i > 0; i--){{
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }}
    return a;
  }}

  function syncH(){{
    try{{
      if(!window.frameElement) return;
      const h = Math.ceil(shell.getBoundingClientRect().height + 16);
      if(h > 200){{
        window.frameElement.style.height = h + "px";
        window.frameElement.setAttribute("height", String(h));
        window.frameElement.setAttribute("scrolling", "no");
      }}
    }}catch(e){{}}
  }}

  function popConfetti(){{
    const c = document.createElement("div");
    c.className = "confetti";
    const cols = ["#0EA5B7","#7C6BF0","#2EC486","#FF9F2E","#FACC15"];
    for(let i = 0; i < 55; i++){{
      const el = document.createElement("i");
      el.style.left = (Math.random() * 100) + "vw";
      el.style.background = cols[i % cols.length];
      el.style.animationDelay = (Math.random() * .5) + "s";
      el.style.animationDuration = (1.3 + Math.random() * .9) + "s";
      c.appendChild(el);
    }}
    document.body.appendChild(c);
    setTimeout(()=>c.remove(), 3000);
  }}

  function startGame(){{
    const bank = mode === "fill" ? FILL_BANK : (mode === "spot" ? SPOT_BANK : FIX_BANK);
    let pool = grp === "ALL" ? bank : bank.filter(x => x.group === grp);
    if(!pool.length) pool = bank;

    const picked = [];
    while(picked.length < TOTAL_Q){{
      for(const item of shuffle(pool)){{
        if(picked.length >= TOTAL_Q) break;
        if(mode === "fill"){{
          picked.push({{ ...item, choices: shuffle(item.choices) }});
        }}else if(mode === "fix"){{
          picked.push({{ ...item, options: shuffle([item.answer, item.wrong]) }});
        }}else{{
          picked.push({{ ...item }});
        }}
      }}
    }}
    deck = picked;
    idx = 0; score = 0; combo = 0; maxCombo = 0; missed = [];
    screen = "play";
    loadQuestion();
  }}

  function loadQuestion(){{
    attempts = 0;
    locked = false;
    render();
  }}

  function recordMiss(sentence, note){{
    if(!missed.some(x => x.sentence === sentence)){{
      missed.push({{ sentence, note }});
    }}
  }}

  function advanceNext(){{
    idx++;
    if(idx >= deck.length){{
      screen = "result";
      render();
      sfxWin();
      if(score >= Math.ceil(deck.length * 0.7)) popConfetti();
    }}else{{
      loadQuestion();
    }}
  }}

  function renderLobby(){{
    shell.innerHTML = `
      <div class="lobby-card">
        <div class="lobby-title">🎮 Helping Verbs Game <span style="font-size:0.9rem;color:#516B7A;font-weight:700;">(조동사 게임)</span></div>

        <div class="sec-lbl">1. Game Mode (게임 방법)</div>
        <div class="mode-grid">
          <button type="button" class="mode-btn${{mode==='fill'?' sel':''}}" data-mode="fill">
            <span class="mi">⚡</span>
            <span class="mt">Fill in the Blank</span>
            <span class="md">Pick the right helping verb (빈칸 채우기)</span>
          </button>
          <button type="button" class="mode-btn${{mode==='spot'?' sel':''}}" data-mode="spot">
            <span class="mi">🔍</span>
            <span class="mt">Spot the Helping Verb</span>
            <span class="md">Tap the helping verb in the sentence (조동사 찾기)</span>
          </button>
          <button type="button" class="mode-btn${{mode==='fix'?' sel':''}}" data-mode="fix">
            <span class="mi">✅</span>
            <span class="mt">Correct Sentence</span>
            <span class="md">Choose the grammatically right sentence (맞는 문장 고르기)</span>
          </button>
        </div>

        <div class="sec-lbl">2. Group (조동사 종류)</div>
        <div class="chip-row">
          <button type="button" class="opt-chip${{grp==='ALL'?' sel':''}}" data-g="ALL">All</button>
          <button type="button" class="opt-chip${{grp==='Be'?' sel':''}}" data-g="Be">Be</button>
          <button type="button" class="opt-chip${{grp==='Do'?' sel':''}}" data-g="Do">Do</button>
          <button type="button" class="opt-chip${{grp==='Have'?' sel':''}}" data-g="Have">Have</button>
          <button type="button" class="opt-chip${{grp==='Modal'?' sel':''}}" data-g="Modal">Modal</button>
        </div>

        <button type="button" class="start-btn" id="startBtn">Start Game</button>
      </div>
    `;
    shell.querySelectorAll("[data-mode]").forEach(b => b.onclick = ()=>{{ mode = b.dataset.mode; render(); }});
    shell.querySelectorAll("[data-g]").forEach(b => b.onclick = ()=>{{ grp = b.dataset.g; render(); }});
    document.getElementById("startBtn").onclick = startGame;
  }}

  function renderPlay(){{
    const q = deck[idx];
    const pct = Math.round((idx / deck.length) * 100);
    let bodyHtml = "";

    if(mode === "fill"){{
      const parts = q.sentence.split("___");
      bodyHtml = `
        <div class="q-sentence">${{parts[0]}}<span class="q-blank" id="blankBox">?</span>${{parts[1] || ""}}</div>
        <div class="q-hint">${{q.hint}}</div>
        <div class="fb-msg" id="fbMsg"></div>
        <div class="choices">${{q.choices.map(c => `<button type="button" class="c-btn" data-ch="${{c}}">${{c}}</button>`).join("")}}</div>
      `;
    }}else if(mode === "spot"){{
      bodyHtml = `
        <div class="q-hint">Tap the <b>Helping Verb</b> in this sentence. (조동사를 눌러 보세요)</div>
        <div class="word-row">${{q.words.map((w, wi) => `<button type="button" class="w-chip" data-wi="${{wi}}">${{w}}</button>`).join("")}}</div>
        <div class="fb-msg" id="fbMsg" style="margin-top:12px"></div>
      `;
    }}else{{
      bodyHtml = `
        <div class="q-hint">${{q.prompt}}</div>
        <div class="fb-msg" id="fbMsg"></div>
        <div class="choices one-col">${{q.options.map(o => `<button type="button" class="c-btn" data-opt="${{o}}">${{o}}</button>`).join("")}}</div>
      `;
    }}

    shell.innerHTML = `
      <div class="hud">
        <div class="hud-g">
          <span class="hud-pill">Q <b>${{idx + 1}}</b> / ${{deck.length}}</span>
          <span class="hud-pill">⭐ Score <b>${{score}}</b></span>
          ${{combo >= 2 ? `<span class="hud-pill">🔥 <b>${{combo}} Streak!</b></span>` : ""}}
        </div>
        <div class="hud-g">
          <button type="button" class="hud-btn" id="togSfx">${{soundOn ? "🔊 SFX ON" : "🔇 SFX OFF"}}</button>
          <button type="button" class="hud-btn" id="goLobby">🎯 Mode</button>
        </div>
      </div>
      <div class="prog-bar"><div class="prog-fill" style="width:${{pct}}%"></div></div>

      <div class="q-card">
        <div class="q-meta">
          <span class="q-tag">${{q.group}}</span>
          <button type="button" class="q-spk" id="qSpk">🔊 Listen</button>
        </div>
        ${{bodyHtml}}
      </div>
    `;

    document.getElementById("togSfx").onclick = ()=>{{ soundOn = !soundOn; render(); }};
    document.getElementById("goLobby").onclick = ()=>{{ screen = "lobby"; render(); }};
    document.getElementById("qSpk").onclick = ()=>{{
      if(mode === "fill"){{
        const spoken = locked ? q.sentence.replace("___", q.answer) : q.sentence.replace("___", "blank");
        speakText(spoken);
      }}else if(mode === "spot"){{
        speakText(q.words.join(" "));
      }}else{{
        speakText(locked ? q.answer : q.options.join(". or. "));
      }}
    }};

    if(mode === "fill"){{
      const fullSent = q.sentence.replace("___", q.answer);
      shell.querySelectorAll("[data-ch]").forEach(btn => {{
        btn.onclick = ()=>{{
          if(locked) return;
          const pick = btn.dataset.ch;
          const fb = document.getElementById("fbMsg");
          const blank = document.getElementById("blankBox");
          if(pick === q.answer){{
            locked = true;
            btn.classList.add("correct");
            blank.textContent = q.answer;
            blank.classList.add("ok");
            if(attempts === 0){{ score++; combo++; if(combo > maxCombo) maxCombo = combo; }} else {{ combo = 0; }}
            sfxOk();
            fb.className = "fb-msg fb-ok";
            fb.textContent = `🎉 Correct! ${{fullSent}}`;
            setTimeout(advanceNext, 1300);
          }}else{{
            attempts++;
            btn.classList.add("wrong");
            btn.disabled = true;
            combo = 0;
            recordMiss(fullSent, q.hint);
            sfxBad();
            if(attempts >= 2){{
              locked = true;
              blank.textContent = q.answer;
              blank.classList.add("ok");
              shell.querySelectorAll("[data-ch]").forEach(x => {{ x.disabled = true; if(x.dataset.ch === q.answer) x.classList.add("correct"); }});
              fb.className = "fb-msg fb-info";
              fb.textContent = `💡 Answer: "${{q.answer}}" (${{fullSent}})`;
              setTimeout(advanceNext, 1900);
            }}else{{
              fb.className = "fb-msg fb-bad";
              fb.textContent = "Try again! One more chance 💪 (한 번 더 골라 봐요)";
            }}
          }}
        }};
      }});
    }}else if(mode === "spot"){{
      const fullSent = q.words.join(" ");
      const ansWord = q.words[q.answerIdx];
      shell.querySelectorAll("[data-wi]").forEach(btn => {{
        btn.onclick = ()=>{{
          if(locked) return;
          const wi = +btn.dataset.wi;
          const fb = document.getElementById("fbMsg");
          if(wi === q.answerIdx){{
            locked = true;
            btn.classList.add("correct");
            if(attempts === 0){{ score++; combo++; if(combo > maxCombo) maxCombo = combo; }} else {{ combo = 0; }}
            sfxOk();
            fb.className = "fb-msg fb-ok";
            fb.textContent = `🎉 Correct! "${{ansWord}}" helps "${{q.mainWord}}"`;
            setTimeout(advanceNext, 1300);
          }}else{{
            attempts++;
            btn.classList.add("wrong");
            btn.disabled = true;
            combo = 0;
            recordMiss(fullSent, `Helping Verb: ${{ansWord}}`);
            sfxBad();
            if(attempts >= 2){{
              locked = true;
              shell.querySelectorAll("[data-wi]").forEach(x => {{ x.disabled = true; if(+x.dataset.wi === q.answerIdx) x.classList.add("correct"); }});
              fb.className = "fb-msg fb-info";
              fb.textContent = `💡 Helping Verb: "${{ansWord}}" (Main Verb: "${{q.mainWord}}")`;
              setTimeout(advanceNext, 1900);
            }}else{{
              fb.className = "fb-msg fb-bad";
              fb.textContent = "Try again! Look right before the main verb (본동사 앞을 찾아보세요)";
            }}
          }}
        }};
      }});
    }}else{{
      shell.querySelectorAll("[data-opt]").forEach(btn => {{
        btn.onclick = ()=>{{
          if(locked) return;
          const pick = btn.dataset.opt;
          const fb = document.getElementById("fbMsg");
          locked = true;
          shell.querySelectorAll("[data-opt]").forEach(x => {{
            x.disabled = true;
            if(x.dataset.opt === q.answer) x.classList.add("correct");
          }});
          if(pick === q.answer){{
            score++; combo++; if(combo > maxCombo) maxCombo = combo;
            sfxOk();
            fb.className = "fb-msg fb-ok";
            fb.textContent = `🎉 Correct! (${{q.rule}})`;
            setTimeout(advanceNext, 1350);
          }}else{{
            btn.classList.add("wrong");
            combo = 0;
            recordMiss(q.answer, q.rule);
            sfxBad();
            fb.className = "fb-msg fb-info";
            fb.textContent = `💡 ${{q.rule}} ➔ ${{q.answer}}`;
            setTimeout(advanceNext, 2000);
          }}
        }};
      }});
    }}
  }}

  function renderResult(){{
    const acc = Math.round((score / deck.length) * 100);
    const title = acc === 100 ? "🏆 Perfect! Helping Verbs Master!" : (acc >= 70 ? "🎉 Great Job!" : "💪 Good Effort! Keep Practicing!");
    const revHtml = missed.length
      ? `<div class="review-box">
          <div class="review-hd">📝 Review (${{missed.length}}) · 다시 확인해 봐요</div>
          ${{missed.map((m, mi) => `<div class="rev-item">
            <span class="rev-forms">${{m.sentence}}</span>
            <span style="color:#CBD5E1;font-size:.86rem">${{m.note}}</span>
            <button type="button" class="hud-btn" data-revspk="${{mi}}">🔊 Listen</button>
          </div>`).join("")}}
        </div>`
      : `<div class="review-box" style="text-align:center;border-color:rgba(167,243,208,.6);color:#A7F3D0;font-weight:900">✨ No mistakes! Perfect score! (틀린 문제가 없어요!)</div>`;

    shell.innerHTML = `
      <div class="result-card">
        <div class="res-emo">${{acc === 100 ? "👑" : (acc >= 70 ? "🌟" : "🚀")}}</div>
        <div class="res-title">${{title}}</div>
        <div class="res-stats">
          <div class="res-box"><div class="res-lbl">Score (정답)</div><div class="res-val">${{score}} / ${{deck.length}}</div></div>
          <div class="res-box"><div class="res-lbl">Accuracy (정확도)</div><div class="res-val">${{acc}}%</div></div>
          <div class="res-box"><div class="res-lbl">Best Streak (연속)</div><div class="res-val">${{maxCombo}}</div></div>
        </div>
        ${{revHtml}}
        <div class="res-btns">
          <button type="button" class="res-btn retry" id="retryBtn">🔄 Play Again</button>
          <button type="button" class="res-btn lobby" id="backLobbyBtn">🎯 Change Mode</button>
        </div>
      </div>
    `;
    shell.querySelectorAll("[data-revspk]").forEach(b => {{
      b.onclick = ()=>{{
        const m = missed[+b.dataset.revspk];
        if(m) speakText(m.sentence);
      }};
    }});
    document.getElementById("retryBtn").onclick = startGame;
    document.getElementById("backLobbyBtn").onclick = ()=>{{ screen = "lobby"; render(); }};
  }}

  function render(){{
    if(screen === "lobby") renderLobby();
    else if(screen === "play") renderPlay();
    else renderResult();
    requestAnimationFrame(syncH);
  }}

  if(typeof ResizeObserver !== "undefined"){{
    new ResizeObserver(syncH).observe(shell);
  }}
  window.addEventListener("resize", syncH);
  render();
  setTimeout(syncH, 120);
}})();
</script>
</body>
</html>"""


def render_helping_verbs_topic():
    """Topic 1: Helping Verbs (조동사) — Study Guide / Verb List / Verb Game."""
    sub_tab = st.radio(
        "Helping Verbs Study Step",
        ["📖 Study Guide (개념)", "📋 Verb List (19)", "🎮 Verb Game (게임)"],
        horizontal=True,
        label_visibility="collapsed",
        key="el_helping_subtab",
    )

    if sub_tab == "📖 Study Guide (개념)":
        _render_helping_verbs_guide()
    elif sub_tab == "📋 Verb List (19)":
        components.html(_build_helping_verb_list_html(), height=820, scrolling=False)
    else:
        components.html(_build_helping_verb_game_html(), height=600, scrolling=False)
