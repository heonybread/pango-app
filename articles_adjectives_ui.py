import json

import streamlit as st
import streamlit.components.v1 as components


# ═══════════════════════════════════════════════════════════════════════════
# Articles (a, an, the) & Special Adjectives (this, that, these, those)
# ═══════════════════════════════════════════════════════════════════════════
ARTICLE_ADJ_ITEMS = [
    # ── Articles (3) ──
    {
        "word": "a", "group": "Article",
        "use": "Singular + Consonant sound (단수 · 자음 소리 앞)",
        "example": "I see a dog in the yard.",
        "noun": "dog",
        "meaning": "마당에 개 한 마리가 보여요.",
    },
    {
        "word": "an", "group": "Article",
        "use": "Singular + Vowel sound: a, e, i, o, u (단수 · 모음 소리 앞)",
        "example": "She ate an apple for lunch.",
        "noun": "apple",
        "meaning": "그녀는 점심으로 사과 하나를 먹었어요.",
    },
    {
        "word": "the", "group": "Article",
        "use": "Specific noun — Singular or Plural (특정한 명사 · 단수/복수)",
        "example": "Look at the sun in the sky.",
        "noun": "sun",
        "meaning": "하늘에 있는 태양을 보세요.",
    },
    # ── Special Adjectives (4) ──
    {
        "word": "this", "group": "Special Adjective",
        "use": "Singular (1) · Near (가까운 1개)",
        "example": "This book is very fun.",
        "noun": "book",
        "meaning": "이 책은 아주 재미있어요.",
    },
    {
        "word": "that", "group": "Special Adjective",
        "use": "Singular (1) · Far (멀리 있는 1개)",
        "example": "That bird is flying high.",
        "noun": "bird",
        "meaning": "저 새는 높이 날고 있어요.",
    },
    {
        "word": "these", "group": "Special Adjective",
        "use": "Plural (2+) · Near (가까운 여러 개)",
        "example": "These cookies taste sweet.",
        "noun": "cookies",
        "meaning": "이 쿠키들은 달콤해요.",
    },
    {
        "word": "those", "group": "Special Adjective",
        "use": "Plural (2+) · Far (멀리 있는 여러 개)",
        "example": "Those stars look bright.",
        "noun": "stars",
        "meaning": "저 별들은 밝게 빛나요.",
    },
]

# ═══════════════════════════════════════════════════════════════════════════
# Practice Game Question Banks (Articles / Special Adjectives / Mixed)
# ═══════════════════════════════════════════════════════════════════════════
ARTICLE_QUESTIONS = [
    {"cat": "Article", "sentence": "I have ___ red backpack.", "answer": "a", "choices": ["a", "an", "the"], "hint": "'red' starts with a consonant sound (자음 소리)"},
    {"cat": "Article", "sentence": "He ate ___ orange after school.", "answer": "an", "choices": ["a", "an", "the"], "hint": "'orange' starts with a vowel sound (모음 소리)"},
    {"cat": "Article", "sentence": "She saw ___ elephant at the zoo.", "answer": "an", "choices": ["a", "an", "the"], "hint": "'elephant' starts with a vowel sound (모음 소리)"},
    {"cat": "Article", "sentence": "Take ___ umbrella. It is raining!", "answer": "an", "choices": ["a", "an", "the"], "hint": "'umbrella' starts with a vowel sound (모음 소리)"},
    {"cat": "Article", "sentence": "My mom baked ___ cake for me.", "answer": "a", "choices": ["a", "an", "the"], "hint": "'cake' starts with a consonant sound (자음 소리)"},
    {"cat": "Article", "sentence": "___ moon is bright tonight.", "answer": "The", "choices": ["A", "An", "The"], "hint": "There is only one moon (특정한 하나)"},
    {"cat": "Article", "sentence": "Please close ___ door behind you.", "answer": "the", "choices": ["a", "an", "the"], "hint": "A specific door we both know (특정한 문)"},
    {"cat": "Article", "sentence": "We built ___ igloo out of snow.", "answer": "an", "choices": ["a", "an", "the"], "hint": "'igloo' starts with a vowel sound (모음 소리)"},
    {"cat": "Article", "sentence": "I read ___ funny story yesterday.", "answer": "a", "choices": ["a", "an", "the"], "hint": "'funny' starts with a consonant sound (자음 소리)"},
    {"cat": "Article", "sentence": "An owl is ___ bird that flies at night.", "answer": "a", "choices": ["a", "an", "the"], "hint": "'bird' starts with a consonant sound (자음 소리)"},
    {"cat": "Article", "sentence": "He found ___ octopus in the picture.", "answer": "an", "choices": ["a", "an", "the"], "hint": "'octopus' starts with a vowel sound (모음 소리)"},
    {"cat": "Article", "sentence": "___ sun rises in the morning.", "answer": "The", "choices": ["A", "An", "The"], "hint": "There is only one sun (특정한 하나)"},
    {"cat": "Article", "sentence": "I need ___ eraser for my pencil.", "answer": "an", "choices": ["a", "an", "the"], "hint": "'eraser' starts with a vowel sound (모음 소리)"},
    {"cat": "Article", "sentence": "She drew ___ unicorn on her paper.", "answer": "a", "choices": ["a", "an", "the"], "hint": "'unicorn' starts with a 'yoo' consonant sound (자음 소리)"},
    {"cat": "Article", "sentence": "We waited for ___ hour.", "answer": "an", "choices": ["a", "an", "the"], "hint": "Silent 'h' — 'hour' starts with a vowel sound (모음 소리)"},
]

SPECIAL_ADJ_QUESTIONS = [
    {"cat": "Special Adjective", "sentence": "___ pencil in my hand is sharp.", "answer": "This", "choices": ["This", "That", "These", "Those"], "hint": "Singular (1) · Near (가까운 1개)"},
    {"cat": "Special Adjective", "sentence": "___ mountain far away is huge.", "answer": "That", "choices": ["This", "That", "These", "Those"], "hint": "Singular (1) · Far (멀리 있는 1개)"},
    {"cat": "Special Adjective", "sentence": "___ apples right here are sweet.", "answer": "These", "choices": ["This", "That", "These", "Those"], "hint": "Plural (2+) · Near (가까운 여러 개)"},
    {"cat": "Special Adjective", "sentence": "___ clouds up in the sky look soft.", "answer": "Those", "choices": ["This", "That", "These", "Those"], "hint": "Plural (2+) · Far (멀리 있는 여러 개)"},
    {"cat": "Special Adjective", "sentence": "I like ___ shoes I am wearing.", "answer": "these", "choices": ["this", "that", "these", "those"], "hint": "Plural (2+) · Near (가까운 여러 개)"},
    {"cat": "Special Adjective", "sentence": "Can you see ___ airplane way up there?", "answer": "that", "choices": ["this", "that", "these", "those"], "hint": "Singular (1) · Far (멀리 있는 1개)"},
    {"cat": "Special Adjective", "sentence": "___ puppy next to me is sleepy.", "answer": "This", "choices": ["This", "That", "These", "Those"], "hint": "Singular (1) · Near (가까운 1개)"},
    {"cat": "Special Adjective", "sentence": "___ trees across the river are tall.", "answer": "Those", "choices": ["This", "That", "These", "Those"], "hint": "Plural (2+) · Far (멀리 있는 여러 개)"},
    {"cat": "Special Adjective", "sentence": "Please hold ___ cup for me.", "answer": "this", "choices": ["this", "that", "these", "those"], "hint": "Singular (1) · Near (가까운 1개)"},
    {"cat": "Special Adjective", "sentence": "___ crayons on my desk are new.", "answer": "These", "choices": ["This", "That", "These", "Those"], "hint": "Plural (2+) · Near (가까운 여러 개)"},
    {"cat": "Special Adjective", "sentence": "Look at ___ kite over there!", "answer": "that", "choices": ["this", "that", "these", "those"], "hint": "Singular (1) · Far (멀리 있는 1개)"},
    {"cat": "Special Adjective", "sentence": "___ birds on the roof are singing.", "answer": "Those", "choices": ["This", "That", "These", "Those"], "hint": "Plural (2+) · Far (멀리 있는 여러 개)"},
]


def _render_articles_adjectives_guide():
    """Articles & Special Adjectives Study Guide — English-first, clean & simple."""
    st.markdown(
        """
        <style>
        .aa-hero {
            background: linear-gradient(135deg, #E6F9FB 0%, #F3F0FF 55%, #FFF7ED 100%);
            border: 2px solid #B4ECF2;
            border-radius: 22px;
            padding: 18px 22px;
            margin-bottom: 14px;
        }
        .aa-hero-title {
            font-size: 1.35rem;
            font-weight: 900;
            color: #0F2937;
            margin-bottom: 6px;
        }
        .aa-hero-desc {
            font-size: 1.02rem;
            line-height: 1.62;
            color: #334155;
            font-weight: 600;
        }
        .aa-hl {
            background: #FEF08A;
            padding: 1px 6px;
            border-radius: 7px;
            font-weight: 900;
            color: #0F2937;
        }
        .aa-sec {
            font-size: 1.08rem;
            font-weight: 900;
            color: #0F2937;
            margin: 8px 0 10px 2px;
        }
        .aa-3grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
            margin-bottom: 16px;
        }
        .aa-card {
            background: #FFFFFF;
            border: 2px solid #B4ECF2;
            border-radius: 18px;
            padding: 15px 15px;
        }
        .aa-card.an { border-color: #C8BEFF; background: #FBF9FF; }
        .aa-card.the { border-color: #FDBA74; background: #FFFBF5; }
        .aa-word-badge {
            display: inline-block;
            font-size: 1.25rem;
            font-weight: 900;
            padding: 4px 14px;
            border-radius: 11px;
            margin-bottom: 8px;
            background: #E6F9FB;
            color: #0B8496;
        }
        .aa-card.an .aa-word-badge { background: #EDE9FE; color: #5B21B6; }
        .aa-card.the .aa-word-badge { background: #FFEDD5; color: #C2410C; }
        .aa-rule {
            font-size: 0.92rem;
            font-weight: 800;
            color: #0F2937;
            margin-bottom: 3px;
        }
        .aa-ko {
            font-size: 0.82rem;
            font-weight: 600;
            color: #64748B;
            margin-bottom: 9px;
        }
        .aa-chips {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
        }
        .aa-chip {
            background: #FFFFFF;
            border: 1.5px solid rgba(15, 41, 55, 0.14);
            border-radius: 9px;
            padding: 4px 9px;
            font-size: 0.88rem;
            font-weight: 800;
            color: #0F2937;
        }

        /* 2x2 Special Adjectives matrix */
        .aa-2grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 12px;
            margin-bottom: 14px;
        }
        .aa-adj {
            border-radius: 18px;
            padding: 15px 16px;
            border: 2px solid #E2E8F0;
        }
        .aa-adj.near1 { border-color: #86EFAC; background: #F0FDF4; }
        .aa-adj.far1 { border-color: #93C5FD; background: #EFF6FF; }
        .aa-adj.near2 { border-color: #C4B5FD; background: #F5F3FF; }
        .aa-adj.far2 { border-color: #FDBA74; background: #FFF7ED; }
        .aa-adj-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            margin-bottom: 6px;
        }
        .aa-adj-word {
            font-size: 1.25rem;
            font-weight: 900;
            color: #0F2937;
        }
        .aa-adj-tag {
            font-size: 0.78rem;
            font-weight: 900;
            padding: 3px 10px;
            border-radius: 999px;
            background: #FFFFFF;
            color: #334155;
            border: 1.5px solid rgba(15, 41, 55, 0.14);
        }
        .aa-tip {
            background: #FFFBEB;
            border: 2px solid #FDE68A;
            border-radius: 16px;
            padding: 13px 16px;
            font-size: 0.92rem;
            font-weight: 700;
            color: #78350F;
        }
        @media (max-width: 760px) {
            .aa-3grid, .aa-2grid { grid-template-columns: 1fr; }
        }
        </style>

        <div class="aa-hero">
          <div class="aa-hero-title">Articles &amp; Special Adjectives <span style="font-size:0.95rem;color:#516B7A;font-weight:700;">(관사 · 지시 형용사)</span></div>
          <div class="aa-hero-desc">
            <span class="aa-hl">Articles (a, an, the)</span> and <span class="aa-hl">Special Adjectives (this, that, these, those)</span> come before a noun to tell which one.<br>
            <span style="font-size:0.9rem;color:#64748B;font-weight:600;">명사 앞에 놓여 어떤 것인지, 가까이 있는지 멀리 있는지 알려주는 말이에요.</span>
          </div>
        </div>

        <div class="aa-sec">1. Articles <span style="font-size:0.88rem;color:#64748B;font-weight:700;">(관사: a, an, the)</span></div>
        <div class="aa-3grid">
          <div class="aa-card">
            <span class="aa-word-badge">a</span>
            <div class="aa-rule">Singular + Consonant sound</div>
            <div class="aa-ko">단수 · 자음 소리 앞</div>
            <div class="aa-chips">
              <span class="aa-chip">a dog</span>
              <span class="aa-chip">a book</span>
              <span class="aa-chip">a unicorn</span>
            </div>
          </div>
          <div class="aa-card an">
            <span class="aa-word-badge">an</span>
            <div class="aa-rule">Singular + Vowel sound (a, e, i, o, u)</div>
            <div class="aa-ko">단수 · 모음 소리 앞</div>
            <div class="aa-chips">
              <span class="aa-chip">an apple</span>
              <span class="aa-chip">an egg</span>
              <span class="aa-chip">an umbrella</span>
              <span class="aa-chip">an hour</span>
            </div>
          </div>
          <div class="aa-card the">
            <span class="aa-word-badge">the</span>
            <div class="aa-rule">Specific noun (Singular or Plural)</div>
            <div class="aa-ko">특정한 명사 · 단수/복수 모두</div>
            <div class="aa-chips">
              <span class="aa-chip">the sun</span>
              <span class="aa-chip">the moon</span>
              <span class="aa-chip">the books</span>
            </div>
          </div>
        </div>

        <div class="aa-sec">2. Special Adjectives <span style="font-size:0.88rem;color:#64748B;font-weight:700;">(지시 형용사: this, that, these, those)</span></div>
        <div class="aa-2grid">
          <div class="aa-adj near1">
            <div class="aa-adj-head">
              <span class="aa-adj-word">this</span>
              <span class="aa-adj-tag">1 (Singular) · Near</span>
            </div>
            <div class="aa-ko">가까이 있는 1개</div>
            <div class="aa-chips">
              <span class="aa-chip">this apple</span>
              <span class="aa-chip">this book</span>
            </div>
          </div>
          <div class="aa-adj far1">
            <div class="aa-adj-head">
              <span class="aa-adj-word">that</span>
              <span class="aa-adj-tag">1 (Singular) · Far</span>
            </div>
            <div class="aa-ko">멀리 있는 1개</div>
            <div class="aa-chips">
              <span class="aa-chip">that star</span>
              <span class="aa-chip">that bird</span>
            </div>
          </div>
          <div class="aa-adj near2">
            <div class="aa-adj-head">
              <span class="aa-adj-word">these</span>
              <span class="aa-adj-tag">2+ (Plural) · Near</span>
            </div>
            <div class="aa-ko">가까이 있는 여러 개</div>
            <div class="aa-chips">
              <span class="aa-chip">these apples</span>
              <span class="aa-chip">these books</span>
            </div>
          </div>
          <div class="aa-adj far2">
            <div class="aa-adj-head">
              <span class="aa-adj-word">those</span>
              <span class="aa-adj-tag">2+ (Plural) · Far</span>
            </div>
            <div class="aa-ko">멀리 있는 여러 개</div>
            <div class="aa-chips">
              <span class="aa-chip">those stars</span>
              <span class="aa-chip">those birds</span>
            </div>
          </div>
        </div>

        <div class="aa-tip">
          Sound Check (발음 주의): <b>a</b> / <b>an</b> depends on the <b>first sound</b>, not just the letter — <b>an hour</b> (silent h), <b>a unicorn</b> ("yoo" sound).
        </div>
        """,
        unsafe_allow_html=True,
    )


def _build_articles_adjectives_list_html():
    """Articles & Special Adjectives reference list — English-first, no emojis in examples/meanings."""
    items_json = json.dumps(ARTICLE_ADJ_ITEMS, ensure_ascii=False).replace("</script>", "<\\/script>")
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

.tbl-wrap{{
  background:#FFFFFF;border:2px solid #D4EEF2;border-radius:20px;overflow:hidden;
  box-shadow:0 6px 18px rgba(15,41,55,0.05);
}}
table{{width:100%;border-collapse:collapse;table-layout:fixed}}
thead th{{
  background:linear-gradient(135deg,#0F2937 0%,#163B54 100%);color:#FFFFFF;
  font-size:13.5px;font-weight:900;padding:12px 8px;text-align:center;
}}
thead th.col-v{{width:15%}}
thead th.col-g{{width:18%}}
thead th.col-u{{text-align:left;padding-left:12px;width:27%}}
thead th.col-e{{text-align:left;padding-left:12px;width:31%}}
thead th.col-s{{width:9%}}
tbody tr{{border-bottom:1.5px dashed #E2F1F4;transition:background .12s}}
tbody tr:last-child{{border-bottom:none}}
tbody tr:hover{{background:#F4FBFD}}
tbody td{{padding:12px 6px;text-align:center;vertical-align:middle}}
tbody td.col-u, tbody td.col-e{{text-align:left;padding-left:12px}}

.v-pill{{
  display:inline-block;min-width:64px;padding:6px 12px;border-radius:11px;
  font-size:16.5px;font-weight:900;background:#E6F9FB;color:#0B8496;
}}
.v-pill.adj{{background:#EDE9FE;color:#5B21B6}}
.g-tag{{display:inline-block;font-size:12px;font-weight:900;padding:4px 9px;border-radius:999px}}
.g-art{{background:#DCFCE7;color:#15803D}}
.g-adj{{background:#EDE9FE;color:#6D28D9}}
.u-txt{{font-weight:700;font-size:13.5px;color:#334155;line-height:1.35}}
.ex-en{{font-weight:800;font-size:14.5px;color:#0F2937;line-height:1.3}}
.ex-ko{{font-size:12px;color:#64748B;font-weight:600;margin-top:2px}}
.hl-w{{background:#EDE9FE;color:#5B21B6;padding:1px 5px;border-radius:5px;font-weight:900}}
.hl-n{{background:#E6F9FB;color:#0B8496;padding:1px 5px;border-radius:5px;font-weight:900}}
.spk-btn{{
  width:38px;height:38px;border-radius:12px;border:2px solid #B4ECF2;background:#F0FAFC;
  font-size:17px;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;
}}
.spk-btn:hover{{background:#0EA5B7;color:#FFFFFF;border-color:#0EA5B7}}

@media (max-width:680px){{
  thead th{{font-size:12px;padding:10px 4px}}
  .v-pill{{min-width:50px;padding:5px 7px;font-size:14px}}
}}
</style>
</head>
<body>
<div id="wrap">
  <div class="toolbar">
    <div class="filters" id="filters">
      <button class="fbtn active" data-g="ALL" type="button">All (7)</button>
      <button class="fbtn" data-g="Article" type="button">Articles (3)</button>
      <button class="fbtn" data-g="Special Adjective" type="button">Special Adjectives (4)</button>
    </div>
  </div>

  <div class="tbl-wrap">
    <table>
      <thead>
        <tr>
          <th class="col-v">Word<br><span style="font-weight:600;font-size:11px;opacity:.85">(단어)</span></th>
          <th class="col-g">Type<br><span style="font-weight:600;font-size:11px;opacity:.85">(종류)</span></th>
          <th class="col-u">Rule<br><span style="font-weight:600;font-size:11px;opacity:.85">(규칙)</span></th>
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
  const ITEMS = {items_json};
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

  function speakItem(it){{
    try{{
      if(!("speechSynthesis" in window)) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(it.word + ". " + it.example);
      u.lang = "en-US";
      u.rate = 0.85;
      window.speechSynthesis.speak(u);
    }}catch(e){{}}
  }}

  function highlightEx(it){{
    let s = it.example;
    const wRe = new RegExp("\\\\b(" + it.word + ")\\\\b", "i");
    s = s.replace(wRe, '<span class="hl-w">$1</span>');
    if(it.noun){{
      const nRe = new RegExp("\\\\b(" + it.noun + ")\\\\b", "i");
      s = s.replace(nRe, '<span class="hl-n">$1</span>');
    }}
    return s;
  }}

  function render(){{
    const rows = ITEMS.filter(x => curG === "ALL" || x.group === curG);
    document.getElementById("tbody").innerHTML = rows.map(it => `<tr>
      <td><span class="v-pill${{it.group === 'Article' ? '' : ' adj'}}">${{it.word}}</span></td>
      <td><span class="g-tag ${{it.group === 'Article' ? 'g-art' : 'g-adj'}}">${{it.group}}</span></td>
      <td class="col-u"><div class="u-txt">${{it.use}}</div></td>
      <td class="col-e">
        <div class="ex-en">${{highlightEx(it)}}</div>
        <div class="ex-ko">${{it.meaning}}</div>
      </td>
      <td><button type="button" class="spk-btn" data-spk="${{it.word}}" title="Listen">🔊</button></td>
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
  document.getElementById("tbody").addEventListener("click", e => {{
    const b = e.target.closest("[data-spk]");
    if(!b) return;
    const it = ITEMS.find(x => x.word === b.dataset.spk);
    if(it) speakItem(it);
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


def _build_articles_adjectives_game_html():
    """Articles & Special Adjectives Game — 10 questions fixed, Listen-only voice, 3 modes."""
    art_json = json.dumps(ARTICLE_QUESTIONS, ensure_ascii=False).replace("</script>", "<\\/script>")
    adj_json = json.dumps(SPECIAL_ADJ_QUESTIONS, ensure_ascii=False).replace("</script>", "<\\/script>")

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

.q-sentence{{font-size:1.62rem;font-weight:900;color:#0F2937;line-height:1.45;margin:10px 0 12px}}
.q-blank{{
  display:inline-block;min-width:80px;padding:2px 14px;border-radius:12px;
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

.choices{{display:grid;grid-template-columns:repeat(3,1fr);gap:11px;max-width:600px;margin:0 auto}}
.choices.four{{grid-template-columns:repeat(2,1fr)}}
.c-btn{{
  min-height:60px;padding:12px 14px;border-radius:16px;border:2.5px solid #B4ECF2;
  background:linear-gradient(180deg,#FFFFFF 0%,#F0FAFC 100%);
  font-family:inherit;font-size:1.3rem;font-weight:900;color:#0F2937;cursor:pointer;
  box-shadow:0 4px 0 #BCE7EE;transition:transform .1s,background .15s;
}}
.c-btn:hover:not(:disabled){{background:linear-gradient(135deg,#0EA5B7 0%,#2EC486 100%);color:#FFFFFF;border-color:#0EA5B7}}
.c-btn:active:not(:disabled){{transform:translateY(3px);box-shadow:0 1px 0 #0B8496}}
.c-btn.correct{{background:#2EC486 !important;color:#FFFFFF !important;border-color:#10B981 !important;box-shadow:0 4px 0 #059669 !important}}
.c-btn.wrong{{background:#FEE2E2 !important;color:#DC2626 !important;border-color:#FCA5A5 !important;opacity:.65}}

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
  .mode-grid,.choices,.choices.four,.res-btns{{grid-template-columns:1fr}}
  .q-sentence{{font-size:1.35rem}}
}}
</style>
</head>
<body>
<div id="shell"></div>

<script>
(function(){{
  const ART_BANK = {art_json};
  const ADJ_BANK = {adj_json};
  const shell = document.getElementById("shell");

  const TOTAL_Q = 10;
  let screen = "lobby"; // lobby | play | result
  let mode = "mixed";   // articles | adjectives | mixed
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
    const pool = mode === "articles" ? ART_BANK
      : (mode === "adjectives" ? ADJ_BANK : [...ART_BANK, ...ADJ_BANK]);
    const picked = [];
    while(picked.length < TOTAL_Q){{
      for(const item of shuffle(pool)){{
        if(picked.length >= TOTAL_Q) break;
        picked.push({{ ...item }});
      }}
    }}
    deck = picked;
    idx = 0; score = 0; combo = 0; maxCombo = 0; missed = [];
    screen = "play";
    attempts = 0; locked = false;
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
      attempts = 0; locked = false;
      render();
    }}
  }}

  function renderLobby(){{
    shell.innerHTML = `
      <div class="lobby-card">
        <div class="lobby-title">🎮 Articles &amp; Special Adjectives Game <span style="font-size:0.88rem;color:#516B7A;font-weight:700;">(관사 · 지시 형용사 게임)</span></div>

        <div class="sec-lbl">Select Mode (게임 방법)</div>
        <div class="mode-grid">
          <button type="button" class="mode-btn${{mode==='articles'?' sel':''}}" data-mode="articles">
            <span class="mi">🅰️</span>
            <span class="mt">Articles (a / an / the)</span>
            <span class="md">Pick a, an, or the (관사 퀴즈)</span>
          </button>
          <button type="button" class="mode-btn${{mode==='adjectives'?' sel':''}}" data-mode="adjectives">
            <span class="mi">👉</span>
            <span class="mt">Special Adjectives</span>
            <span class="md">Pick this, that, these, or those (지시 형용사)</span>
          </button>
          <button type="button" class="mode-btn${{mode==='mixed'?' sel':''}}" data-mode="mixed">
            <span class="mi">🔀</span>
            <span class="mt">Mixed Quiz</span>
            <span class="md">Articles + Special Adjectives (종합 퀴즈)</span>
          </button>
        </div>

        <button type="button" class="start-btn" id="startBtn">Start Game</button>
      </div>
    `;
    shell.querySelectorAll("[data-mode]").forEach(b => b.onclick = ()=>{{ mode = b.dataset.mode; render(); }});
    document.getElementById("startBtn").onclick = startGame;
  }}

  function renderPlay(){{
    const q = deck[idx];
    const pct = Math.round((idx / deck.length) * 100);
    const parts = q.sentence.split("___");
    const fullSent = q.sentence.replace("___", q.answer);
    const isFour = q.choices.length === 4;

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
          <span class="q-tag">${{q.cat}}</span>
          <button type="button" class="q-spk" id="qSpk">🔊 Listen</button>
        </div>
        <div class="q-sentence">${{parts[0]}}<span class="q-blank" id="blankBox">?</span>${{parts[1] || ""}}</div>
        <div class="q-hint">${{q.hint}}</div>
        <div class="fb-msg" id="fbMsg"></div>
        <div class="choices${{isFour ? ' four' : ''}}">${{q.choices.map(c => `<button type="button" class="c-btn" data-ch="${{c}}">${{c}}</button>`).join("")}}</div>
      </div>
    `;

    document.getElementById("togSfx").onclick = ()=>{{ soundOn = !soundOn; render(); }};
    document.getElementById("goLobby").onclick = ()=>{{ screen = "lobby"; render(); }};
    document.getElementById("qSpk").onclick = ()=>{{
      speakText(locked ? fullSent : q.sentence.replace("___", "blank"));
    }};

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
  }}

  function renderResult(){{
    const acc = Math.round((score / deck.length) * 100);
    const title = acc === 100 ? "🏆 Perfect! Articles & Adjectives Master!" : (acc >= 70 ? "🎉 Great Job!" : "💪 Good Effort! Keep Practicing!");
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


def render_articles_adjectives_topic():
    """Topic 3: Articles & Special Adjectives — Study Guide / Rule List / Practice Game."""
    sub_tab = st.radio(
        "Articles & Special Adjectives Study Step",
        ["📖 Study Guide (개념)", "📋 Rule List (7)", "🎮 Practice Game (게임)"],
        horizontal=True,
        label_visibility="collapsed",
        key="el_articles_adj_subtab",
    )

    if sub_tab == "📖 Study Guide (개념)":
        _render_articles_adjectives_guide()
    elif sub_tab == "📋 Rule List (7)":
        components.html(_build_articles_adjectives_list_html(), height=600, scrolling=False)
    else:
        components.html(_build_articles_adjectives_game_html(), height=600, scrolling=False)
