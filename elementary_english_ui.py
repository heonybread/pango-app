import importlib
import json

import streamlit as st
import streamlit.components.v1 as components

import helping_verbs_ui
import articles_adjectives_ui

importlib.reload(helping_verbs_ui)
importlib.reload(articles_adjectives_ui)


# ═══════════════════════════════════════════════════════════════════════════
# 초등 저학년(초1~2) 필수 불규칙 동사 30개 데이터
# ═══════════════════════════════════════════════════════════════════════════
IRREGULAR_VERBS = [
    # ── A-A-A: 모양이 바뀌지 않아요 (5개) ──
    {
        "base": "cut", "past": "cut", "pp": "cut",
        "meaning": "자르다", "emoji": "✂️", "pattern": "AAA",
        "example": "I cut the paper yesterday.",
        "fake": ["cutted", "cat", "cuten"],
    },
    {
        "base": "put", "past": "put", "pp": "put",
        "meaning": "놓다, 두다", "emoji": "📦", "pattern": "AAA",
        "example": "I put my bag on the desk.",
        "fake": ["putted", "pat", "putten"],
    },
    {
        "base": "hit", "past": "hit", "pp": "hit",
        "meaning": "치다", "emoji": "⚾", "pattern": "AAA",
        "example": "He hit the baseball far!",
        "fake": ["hitted", "hat", "hitten"],
    },
    {
        "base": "let", "past": "let", "pp": "let",
        "meaning": "~하게 하다", "emoji": "🚪", "pattern": "AAA",
        "example": "Mom let me play outside.",
        "fake": ["letted", "lat", "letten"],
    },
    {
        "base": "read", "past": "read", "pp": "read",
        "meaning": "읽다", "emoji": "📖", "pattern": "AAA",
        "example": "I read a fun book yesterday.",
        "tip": "Pronounced like 'red' in Past & Past Participle (과거·과거분사는 '레드'로 읽어요)",
        "fake": ["readed", "rode", "readen"],
    },
    # ── A-B-B: 과거와 과거분사가 쌍둥이예요 (12개) ──
    {
        "base": "have", "past": "had", "pp": "had",
        "meaning": "가지다, 먹다", "emoji": "🎒", "pattern": "ABB",
        "example": "I had pizza for lunch.",
        "fake": ["haved", "has", "haven"],
    },
    {
        "base": "make", "past": "made", "pp": "made",
        "meaning": "만들다", "emoji": "🎨", "pattern": "ABB",
        "example": "We made a cute snowman.",
        "fake": ["maked", "maken", "mook"],
    },
    {
        "base": "buy", "past": "bought", "pp": "bought",
        "meaning": "사다", "emoji": "🛒", "pattern": "ABB",
        "example": "Dad bought sweet strawberries.",
        "fake": ["buyed", "baught", "buyen"],
    },
    {
        "base": "get", "past": "got", "pp": "got",
        "meaning": "얻다, 받다", "emoji": "🎁", "pattern": "ABB",
        "example": "I got a nice birthday gift.",
        "fake": ["getted", "gat", "getten"],
    },
    {
        "base": "find", "past": "found", "pp": "found",
        "meaning": "찾다", "emoji": "🔍", "pattern": "ABB",
        "example": "She found a shiny shell.",
        "fake": ["finded", "fand", "finden"],
    },
    {
        "base": "say", "past": "said", "pp": "said",
        "meaning": "말하다", "emoji": "💬", "pattern": "ABB",
        "example": "He said hello to me.",
        "fake": ["sayed", "sad", "sayen"],
    },
    {
        "base": "tell", "past": "told", "pp": "told",
        "meaning": "말해주다", "emoji": "🗣️", "pattern": "ABB",
        "example": "Grandma told a funny story.",
        "fake": ["telled", "tald", "tellen"],
    },
    {
        "base": "sit", "past": "sat", "pp": "sat",
        "meaning": "앉다", "emoji": "🪑", "pattern": "ABB",
        "example": "The cat sat on the sofa.",
        "fake": ["sitted", "sot", "sitten"],
    },
    {
        "base": "sleep", "past": "slept", "pp": "slept",
        "meaning": "자다", "emoji": "😴", "pattern": "ABB",
        "example": "I slept very well last night.",
        "fake": ["sleeped", "slapt", "sleepen"],
    },
    {
        "base": "keep", "past": "kept", "pp": "kept",
        "meaning": "지키다, 보관하다", "emoji": "🔐", "pattern": "ABB",
        "example": "I kept my secret safe.",
        "fake": ["keeped", "kapt", "keepen"],
    },
    {
        "base": "feel", "past": "felt", "pp": "felt",
        "meaning": "느끼다", "emoji": "💖", "pattern": "ABB",
        "example": "I felt happy today!",
        "fake": ["feeled", "falt", "feelen"],
    },
    {
        "base": "meet", "past": "met", "pp": "met",
        "meaning": "만나다", "emoji": "🤝", "pattern": "ABB",
        "example": "I met my friend at the park.",
        "fake": ["meeted", "mat", "meeten"],
    },
    {
        "base": "bring", "past": "brought", "pp": "brought",
        "meaning": "가져오다", "emoji": "🎒", "pattern": "ABB",
        "example": "She brought her lunch box.",
        "fake": ["bringed", "brang", "brung"],
    },
    {
        "base": "think", "past": "thought", "pp": "thought",
        "meaning": "생각하다", "emoji": "💭", "pattern": "ABB",
        "example": "I thought about my friend.",
        "fake": ["thinked", "thank", "thunk"],
    },
    # ── A-B-C (13개) ──
    {
        "base": "be", "past": "was / were", "pp": "been",
        "meaning": "~이다, 있다", "emoji": "⭐", "pattern": "ABC",
        "example": "He was happy yesterday.",
        "fake": ["beed", "is", "are"],
    },
    {
        "base": "go", "past": "went", "pp": "gone",
        "meaning": "가다", "emoji": "🚶", "pattern": "ABC",
        "example": "We went to the zoo on Sunday.",
        "fake": ["goed", "goned", "wenten"],
    },
    {
        "base": "eat", "past": "ate", "pp": "eaten",
        "meaning": "먹다", "emoji": "🍎", "pattern": "ABC",
        "example": "I ate a big red apple.",
        "fake": ["eated", "aten", "eat"],
    },
    {
        "base": "see", "past": "saw", "pp": "seen",
        "meaning": "보다", "emoji": "👀", "pattern": "ABC",
        "example": "I saw a rainbow in the sky.",
        "fake": ["seed", "sawed", "sawen"],
    },
    {
        "base": "do", "past": "did", "pp": "done",
        "meaning": "하다", "emoji": "✅", "pattern": "ABC",
        "example": "I did my homework early.",
        "fake": ["doed", "dided", "doen"],
    },
    {
        "base": "drink", "past": "drank", "pp": "drunk",
        "meaning": "마시다", "emoji": "🥛", "pattern": "ABC",
        "example": "He drank warm milk.",
        "fake": ["drinked", "drunked", "dronk"],
    },
    {
        "base": "give", "past": "gave", "pp": "given",
        "meaning": "주다", "emoji": "🎀", "pattern": "ABC",
        "example": "She gave me a yellow sticker.",
        "fake": ["gived", "gaven", "gove"],
    },
    {
        "base": "take", "past": "took", "pp": "taken",
        "meaning": "가져가다, 찍다", "emoji": "📷", "pattern": "ABC",
        "example": "We took a happy photo.",
        "fake": ["taked", "tooken", "toke"],
    },
    {
        "base": "write", "past": "wrote", "pp": "written",
        "meaning": "쓰다", "emoji": "✏️", "pattern": "ABC",
        "example": "I wrote a letter to Mom.",
        "fake": ["writed", "wroten", "writ"],
    },
    {
        "base": "sing", "past": "sang", "pp": "sung",
        "meaning": "노래하다", "emoji": "🎤", "pattern": "ABC",
        "example": "They sang a happy song.",
        "fake": ["singed", "sanged", "song"],
    },
    {
        "base": "swim", "past": "swam", "pp": "swum",
        "meaning": "수영하다", "emoji": "🏊", "pattern": "ABC",
        "example": "I swam in the blue pool.",
        "fake": ["swimmed", "swamed", "swom"],
    },
    {
        "base": "fly", "past": "flew", "pp": "flown",
        "meaning": "날다", "emoji": "✈️", "pattern": "ABC",
        "example": "A little bird flew over the tree.",
        "fake": ["flied", "flewn", "flyed"],
    },
    {
        "base": "grow", "past": "grew", "pp": "grown",
        "meaning": "자라다, 기르다", "emoji": "🌱", "pattern": "ABC",
        "example": "The little plant grew tall.",
        "fake": ["growed", "grewn", "growen"],
    },
    # ── A-B-A (3개) ──
    {
        "base": "come", "past": "came", "pp": "come",
        "meaning": "오다", "emoji": "🏃", "pattern": "ABA",
        "example": "My friend came to my house.",
        "fake": ["comed", "camed", "comen"],
    },
    {
        "base": "become", "past": "became", "pp": "become",
        "meaning": "~이 되다", "emoji": "🦋", "pattern": "ABA",
        "example": "The caterpillar became a butterfly.",
        "fake": ["becomed", "becamed", "becomen"],
    },
    {
        "base": "run", "past": "ran", "pp": "run",
        "meaning": "달리다", "emoji": "💨", "pattern": "ABA",
        "example": "The puppy ran very fast!",
        "fake": ["runned", "raned", "runen"],
    },
]


def _render_irregular_verbs_guide():
    """초1~2 눈높이에 맞춘 불규칙 동사 쉽게 이해하기 화면."""
    st.markdown(
        """
        <style>
        .el-hero {
            background: linear-gradient(135deg, #E6F9FB 0%, #F3F0FF 55%, #FFF7ED 100%);
            border: 2px solid #B4ECF2;
            border-radius: 22px;
            padding: 20px 22px;
            margin-bottom: 16px;
        }
        .el-hero-title {
            font-size: 1.38rem;
            font-weight: 900;
            color: #0F2937;
            margin-bottom: 8px;
        }
        .el-hero-desc {
            font-size: 1.03rem;
            line-height: 1.65;
            color: #334155;
            font-weight: 600;
        }
        .el-highlight {
            background: #FEF08A;
            padding: 1px 6px;
            border-radius: 7px;
            font-weight: 900;
            color: #0F2937;
        }
        .el-compare-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 14px;
            margin-bottom: 16px;
        }
        .el-card {
            background: #FFFFFF;
            border-radius: 20px;
            padding: 18px 18px;
            border: 2px solid #DCECEF;
            box-shadow: 0 5px 14px rgba(15, 41, 55, 0.05);
        }
        .el-card.regular { border-color: #A7F3D0; background: linear-gradient(180deg, #FFFFFF 0%, #F0FDF4 100%); }
        .el-card.irregular { border-color: #C8BEFF; background: linear-gradient(180deg, #FFFFFF 0%, #F5F3FF 100%); }
        .el-badge {
            display: inline-block;
            font-size: 0.8rem;
            font-weight: 900;
            padding: 4px 11px;
            border-radius: 999px;
            margin-bottom: 8px;
        }
        .el-badge.mint { background: #2EC486; color: #FFFFFF; }
        .el-badge.violet { background: #7C6BF0; color: #FFFFFF; }
        .el-badge.cyan { background: #0EA5B7; color: #FFFFFF; }
        .el-badge.amber { background: #FF9F2E; color: #FFFFFF; }
        .el-card h4 {
            font-size: 1.12rem;
            font-weight: 900;
            color: #0F2937;
            margin: 0 0 8px 0;
        }
        .el-card p {
            font-size: 0.96rem;
            line-height: 1.58;
            color: #475569;
            font-weight: 600;
            margin: 0 0 10px 0;
        }
        .el-ex-row {
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
            background: #FFFFFF;
            border: 1.5px dashed #CBD5E1;
            border-radius: 13px;
            padding: 9px 12px;
            margin-top: 7px;
            font-size: 0.98rem;
            font-weight: 800;
            color: #0F2937;
        }
        .el-word {
            background: #E6F9FB;
            color: #0B8496;
            padding: 2px 9px;
            border-radius: 8px;
            font-weight: 900;
        }
        .el-word.magic {
            background: #EDE9FE;
            color: #5B21B6;
        }
        .el-word.no {
            background: #FEE2E2;
            color: #DC2626;
            text-decoration: line-through;
        }
        .el-3step-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
            margin-bottom: 16px;
        }
        .el-step-card {
            background: #FFFFFF;
            border: 2px solid #B4ECF2;
            border-radius: 18px;
            padding: 15px 15px;
            text-align: center;
        }
        .el-step-num {
            font-size: 1.7rem;
            margin-bottom: 4px;
        }
        .el-step-title {
            font-size: 1.05rem;
            font-weight: 900;
            color: #0F2937;
        }
        .el-step-en {
            font-size: 0.82rem;
            font-weight: 800;
            color: #0B8496;
            margin-bottom: 6px;
        }
        .el-step-desc {
            font-size: 0.9rem;
            color: #475569;
            font-weight: 600;
            line-height: 1.48;
            margin-bottom: 8px;
        }
        .el-step-ex {
            background: #F0FAFC;
            border-radius: 11px;
            padding: 7px 9px;
            font-size: 0.88rem;
            font-weight: 800;
            color: #0F2937;
        }
        .el-pat-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 12px;
        }
        .el-pat {
            background: #FFFFFF;
            border-radius: 18px;
            padding: 15px 16px;
            border: 2px solid #E2E8F0;
        }
        .el-pat.aaa { border-color: #86EFAC; background: #F0FDF4; }
        .el-pat.abb { border-color: #93C5FD; background: #EFF6FF; }
        .el-pat.abc { border-color: #C4B5FD; background: #F5F3FF; }
        .el-pat.aba { border-color: #FDBA74; background: #FFF7ED; }
        .el-pat-title {
            font-size: 1.04rem;
            font-weight: 900;
            color: #0F2937;
            margin-bottom: 4px;
        }
        .el-pat-sub {
            font-size: 0.9rem;
            color: #475569;
            font-weight: 600;
            margin-bottom: 9px;
        }
        .el-pat-chips {
            display: flex;
            flex-wrap: wrap;
            gap: 7px;
        }
        .el-pat-chip {
            background: #FFFFFF;
            border: 1.5px solid rgba(15, 41, 55, 0.14);
            border-radius: 10px;
            padding: 5px 10px;
            font-size: 0.9rem;
            font-weight: 800;
            color: #0F2937;
        }
        @media (max-width: 760px) {
            .el-compare-grid, .el-3step-grid, .el-pat-grid {
                grid-template-columns: 1fr;
            }
        }
        </style>

        <div class="el-hero">
          <div class="el-hero-title">Irregular Verbs <span style="font-size:0.95rem;color:#516B7A;font-weight:700;">(불규칙 동사)</span></div>
          <div class="el-hero-desc">
            Most verbs add <span class="el-highlight">-ed</span> for the Past tense.<br>
            Verbs that <b>change form instead of adding -ed</b> are <span class="el-highlight">Irregular Verbs</span>.<br>
            <span style="font-size:0.9rem;color:#64748B;font-weight:600;">보통 과거형은 -ed를 붙이지만, -ed 대신 단어 모양이 달라지는 동사를 불규칙 동사라고 해요.</span>
          </div>
        </div>

        <div class="el-compare-grid">
          <div class="el-card regular">
            <span class="el-badge mint">Regular Verbs (규칙 동사)</span>
            <h4>Add -ed <span style="font-size:0.86rem;color:#64748B;font-weight:700;">(-ed를 붙여요)</span></h4>
            <div class="el-ex-row">play ➔ <span class="el-word">played</span> <span style="font-size:0.84rem;color:#64748B;font-weight:600;">(놀다)</span></div>
            <div class="el-ex-row">walk ➔ <span class="el-word">walked</span> <span style="font-size:0.84rem;color:#64748B;font-weight:600;">(걷다)</span></div>
            <div class="el-ex-row">jump ➔ <span class="el-word">jumped</span> <span style="font-size:0.84rem;color:#64748B;font-weight:600;">(뛰다)</span></div>
          </div>
          <div class="el-card irregular">
            <span class="el-badge violet">Irregular Verbs (불규칙 동사)</span>
            <h4>Change form <span style="font-size:0.86rem;color:#64748B;font-weight:700;">(-ed 없이 모양이 바뀌어요)</span></h4>
            <div class="el-ex-row">go ➔ <span class="el-word no">goed</span> <span class="el-word magic">went</span> <span style="font-size:0.84rem;color:#64748B;font-weight:600;">(가다)</span></div>
            <div class="el-ex-row">eat ➔ <span class="el-word no">eated</span> <span class="el-word magic">ate</span> <span style="font-size:0.84rem;color:#64748B;font-weight:600;">(먹다)</span></div>
            <div class="el-ex-row">see ➔ <span class="el-word no">seed</span> <span class="el-word magic">saw</span> <span style="font-size:0.84rem;color:#64748B;font-weight:600;">(보다)</span></div>
          </div>
        </div>

        <div style="font-size:1.08rem;font-weight:900;color:#0F2937;margin:6px 0 10px 2px;">
          3 Verb Forms <span style="font-size:0.88rem;color:#64748B;font-weight:700;">(동사의 3가지 형태)</span>
        </div>
        <div class="el-3step-grid">
          <div class="el-step-card">
            <div class="el-step-title">1. Base Form</div>
            <div class="el-step-en">원형</div>
            <div class="el-step-desc">Now / Every day<br><span style="font-size:0.82rem;color:#64748B;">(지금 · 평소)</span></div>
            <div class="el-step-ex">I <b>eat</b> an apple.<br><span style="color:#64748B;font-weight:600;">나는 사과를 먹어요.</span></div>
          </div>
          <div class="el-step-card" style="border-color:#C8BEFF;">
            <div class="el-step-title">2. Past</div>
            <div class="el-step-en">과거형</div>
            <div class="el-step-desc">Already happened<br><span style="font-size:0.82rem;color:#64748B;">(이미 일어난 일)</span></div>
            <div class="el-step-ex" style="background:#F5F3FF;">I <b>ate</b> an apple.<br><span style="color:#64748B;font-weight:600;">나는 사과를 먹었어요.</span></div>
          </div>
          <div class="el-step-card" style="border-color:#FDBA74;">
            <div class="el-step-title">3. Past Participle</div>
            <div class="el-step-en">과거분사형</div>
            <div class="el-step-desc">Finished / Experience<br><span style="font-size:0.82rem;color:#64748B;">(끝낸 일 · 경험)</span></div>
            <div class="el-step-ex" style="background:#FFF7ED;">I have <b>eaten</b> an apple.<br><span style="color:#64748B;font-weight:600;">나는 사과를 다 먹었어요.</span></div>
          </div>
        </div>

        <div style="font-size:1.08rem;font-weight:900;color:#0F2937;margin:6px 0 10px 2px;">
          4 Patterns <span style="font-size:0.88rem;color:#64748B;font-weight:700;">(4가지 변화 유형)</span>
        </div>
        <div class="el-pat-grid">
          <div class="el-pat aaa">
            <div class="el-pat-title">A - A - A</div>
            <div class="el-pat-sub">All 3 forms are the same <span style="font-size:0.82rem;color:#64748B;">(모두 같아요)</span></div>
            <div class="el-pat-chips">
              <span class="el-pat-chip">cut - cut - cut</span>
              <span class="el-pat-chip">put - put - put</span>
              <span class="el-pat-chip">read - read - read</span>
            </div>
          </div>
          <div class="el-pat abb">
            <div class="el-pat-title">A - B - B</div>
            <div class="el-pat-sub">Past &amp; Past Participle are the same <span style="font-size:0.82rem;color:#64748B;">(과거·과거분사 같음)</span></div>
            <div class="el-pat-chips">
              <span class="el-pat-chip">have - had - had</span>
              <span class="el-pat-chip">make - made - made</span>
              <span class="el-pat-chip">buy - bought - bought</span>
            </div>
          </div>
          <div class="el-pat abc">
            <div class="el-pat-title">A - B - C</div>
            <div class="el-pat-sub">All 3 forms are different <span style="font-size:0.82rem;color:#64748B;">(모두 달라요)</span></div>
            <div class="el-pat-chips">
              <span class="el-pat-chip">go - went - gone</span>
              <span class="el-pat-chip">eat - ate - eaten</span>
              <span class="el-pat-chip">see - saw - seen</span>
            </div>
          </div>
          <div class="el-pat aba">
            <div class="el-pat-title">A - B - A</div>
            <div class="el-pat-sub">Base &amp; Past Participle are the same <span style="font-size:0.82rem;color:#64748B;">(원형·과거분사 같음)</span></div>
            <div class="el-pat-chips">
              <span class="el-pat-chip">come - came - come</span>
              <span class="el-pat-chip">run - ran - run</span>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _build_verb_list_html():
    """필수 불규칙 동사 인터랙티브 표 + 발음 듣기 + 암기 가림막 HTML."""
    verbs_json = json.dumps(IRREGULAR_VERBS, ensure_ascii=False).replace("</script>", "<\\/script>")
    n_all = len(IRREGULAR_VERBS)
    n_aaa = sum(1 for v in IRREGULAR_VERBS if v["pattern"] == "AAA")
    n_abb = sum(1 for v in IRREGULAR_VERBS if v["pattern"] == "ABB")
    n_abc = sum(1 for v in IRREGULAR_VERBS if v["pattern"] == "ABC")
    n_aba = sum(1 for v in IRREGULAR_VERBS if v["pattern"] == "ABA")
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
  font-weight:800;font-size:13.5px;padding:7px 12px;border-radius:12px;cursor:pointer;
  transition:all .15s;
}}
.fbtn.active{{background:linear-gradient(135deg,#0EA5B7 0%,#2EC486 100%);color:#FFFFFF;border-color:#0EA5B7}}
.tools-right{{display:flex;flex-wrap:wrap;gap:6px;align-items:center}}
.hide-btn{{
  border:2px solid #C8BEFF;background:#F5F3FF;color:#5B21B6;font-family:inherit;
  font-weight:800;font-size:13px;padding:7px 11px;border-radius:12px;cursor:pointer;transition:all .15s;
}}
.hide-btn.on{{background:#7C6BF0;color:#FFFFFF;border-color:#7C6BF0}}
.search-in{{
  height:36px;border:2px solid #CBD5E1;border-radius:11px;padding:0 11px;font-family:inherit;
  font-size:14px;font-weight:700;width:155px;outline:none;background:#FFFFFF;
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
thead th.col-w{{width:18%}}
thead th.col-m{{text-align:left;padding-left:12px;width:27%}}
thead th.col-p{{width:10%}}
thead th.col-s{{width:9%}}
tbody tr{{border-bottom:1.5px dashed #E2F1F4;transition:background .12s}}
tbody tr:last-child{{border-bottom:none}}
tbody tr:hover{{background:#F4FBFD}}
tbody td{{padding:11px 6px;text-align:center;vertical-align:middle}}
tbody td.col-m{{text-align:left;padding-left:12px}}
.meaning-cell{{display:flex;align-items:center;gap:7px}}
.emo{{font-size:20px;flex:none}}
.m-txt{{font-weight:800;font-size:14.5px;color:#0F2937;line-height:1.25}}
.ex-sub{{font-size:11.5px;color:#64748B;font-weight:600;margin-top:2px}}
.tip-sub{{font-size:11px;color:#D97706;font-weight:800;margin-top:2px}}
.v-pill{{
  display:inline-block;min-width:74px;padding:6px 10px;border-radius:11px;
  font-size:16px;font-weight:900;letter-spacing:.2px;
}}
.v-base{{background:#E6F9FB;color:#0B8496}}
.v-past{{background:#EDE9FE;color:#5B21B6;cursor:pointer;transition:all .15s}}
.v-pp{{background:#FFF7ED;color:#C2410C;cursor:pointer;transition:all .15s}}
.v-masked{{background:#E2E8F0 !important;color:#64748B !important;border:1.5px dashed #94A3B8}}
.pat-tag{{
  display:inline-block;font-size:11.5px;font-weight:900;padding:4px 8px;border-radius:999px;
}}
.pat-AAA{{background:#DCFCE7;color:#15803D}}
.pat-ABB{{background:#DBEAFE;color:#1D4ED8}}
.pat-ABC{{background:#EDE9FE;color:#6D28D9}}
.pat-ABA{{background:#FFEDD5;color:#C2410C}}
.spk-btn{{
  width:38px;height:38px;border-radius:12px;border:2px solid #B4ECF2;background:#F0FAFC;
  font-size:17px;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;
  transition:transform .12s,background .15s;
}}
.spk-btn:hover{{background:#0EA5B7;color:#FFFFFF;border-color:#0EA5B7}}
.spk-btn:active{{transform:scale(.92)}}
.empty-msg{{padding:28px;text-align:center;color:#64748B;font-weight:700;font-size:15px}}

@media (max-width:680px){{
  thead th{{font-size:12px;padding:10px 4px}}
  .v-pill{{min-width:56px;padding:5px 6px;font-size:14px}}
  .ex-sub{{display:none}}
  .search-in{{width:100%}}
}}
</style>
</head>
<body>
<div id="wrap">
  <div class="toolbar">
    <div class="filters" id="filters">
      <button class="fbtn active" data-pat="ALL" type="button">All ({n_all})</button>
      <button class="fbtn" data-pat="AAA" type="button">A-A-A ({n_aaa})</button>
      <button class="fbtn" data-pat="ABB" type="button">A-B-B ({n_abb})</button>
      <button class="fbtn" data-pat="ABC" type="button">A-B-C ({n_abc})</button>
      <button class="fbtn" data-pat="ABA" type="button">A-B-A ({n_aba})</button>
    </div>
    <div class="tools-right">
      <button class="hide-btn" id="maskPast" type="button">🙈 Hide Past</button>
      <button class="hide-btn" id="maskPP" type="button">🙈 Hide Past Participle</button>
      <input class="search-in" id="q" placeholder="🔍 Search verb / 뜻" />
    </div>
  </div>

  <div class="tbl-wrap">
    <table>
      <thead>
        <tr>
          <th class="col-w">Base<br><span style="font-weight:600;font-size:11px;opacity:.85">(원형)</span></th>
          <th class="col-w">Past<br><span style="font-weight:600;font-size:11px;opacity:.85">(과거형)</span></th>
          <th class="col-w">Past Participle<br><span style="font-weight:600;font-size:11px;opacity:.85">(과거분사형)</span></th>
          <th class="col-m">Example &amp; Meaning<br><span style="font-weight:600;font-size:11px;opacity:.85">(예문 · 뜻)</span></th>
          <th class="col-p">Pattern<br><span style="font-weight:600;font-size:11px;opacity:.85">(유형)</span></th>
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
  let curPat = "ALL";
  let hidePast = false;
  let hidePP = false;
  let revealed = new Set();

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

  function speakVerb(v){{
    try{{
      if(!("speechSynthesis" in window)) return;
      window.speechSynthesis.cancel();
      const text = v.base === "read"
        ? "read. red. red."
        : (v.base + ". " + v.past.replace("/", ",") + ". " + v.pp + ".");
      const u = new SpeechSynthesisUtterance(text);
      u.lang = "en-US";
      u.rate = 0.82;
      window.speechSynthesis.speak(u);
    }}catch(e){{}}
  }}

  function render(){{
    const q = (document.getElementById("q").value || "").trim().toLowerCase();
    const rows = VERBS.filter(v => {{
      if(curPat !== "ALL" && v.pattern !== curPat) return false;
      if(!q) return true;
      return v.base.includes(q) || v.past.includes(q) || v.pp.includes(q) || v.meaning.includes(q);
    }});

    const tb = document.getElementById("tbody");
    if(!rows.length){{
      tb.innerHTML = '<tr><td colspan="6" class="empty-msg">No matching verbs (검색 결과 없음)</td></tr>';
      syncH();
      return;
    }}

    tb.innerHTML = rows.map(v => {{
      const pKey = v.base + ":past";
      const ppKey = v.base + ":pp";
      const showPast = !hidePast || revealed.has(pKey);
      const showPP = !hidePP || revealed.has(ppKey);
      return `<tr>
        <td><span class="v-pill v-base">${{v.base}}</span></td>
        <td><button type="button" class="v-pill v-past${{showPast ? "" : " v-masked"}}" data-rev="${{pKey}}" style="border:0;font-family:inherit">${{showPast ? v.past : "Tap"}}</button></td>
        <td><button type="button" class="v-pill v-pp${{showPP ? "" : " v-masked"}}" data-rev="${{ppKey}}" style="border:0;font-family:inherit">${{showPP ? v.pp : "Tap"}}</button></td>
        <td class="col-m">
          <div class="meaning-cell">
            <div>
              <div class="m-txt">${{v.example}}</div>
              <div class="ex-sub">${{v.meaning}}</div>
              ${{v.tip ? `<div class="tip-sub">${{v.tip}}</div>` : ""}}
            </div>
          </div>
        </td>
        <td><span class="pat-tag pat-${{v.pattern}}">${{v.pattern}}</span></td>
        <td><button type="button" class="spk-btn" data-spk="${{v.base}}" title="Listen">🔊</button></td>
      </tr>`;
    }}).join("");
    requestAnimationFrame(syncH);
  }}

  document.getElementById("filters").addEventListener("click", e => {{
    const b = e.target.closest("[data-pat]");
    if(!b) return;
    curPat = b.dataset.pat;
    document.querySelectorAll(".fbtn").forEach(x => x.classList.toggle("active", x === b));
    render();
  }});

  document.getElementById("maskPast").onclick = function(){{
    hidePast = !hidePast;
    revealed.clear();
    this.classList.toggle("on", hidePast);
    this.textContent = hidePast ? "👀 Show Past" : "🙈 Hide Past";
    render();
  }};
  document.getElementById("maskPP").onclick = function(){{
    hidePP = !hidePP;
    revealed.clear();
    this.classList.toggle("on", hidePP);
    this.textContent = hidePP ? "👀 Show Past Participle" : "🙈 Hide Past Participle";
    render();
  }};
  document.getElementById("q").oninput = render;

  document.getElementById("tbody").addEventListener("click", e => {{
    const spk = e.target.closest("[data-spk]");
    if(spk){{
      const v = VERBS.find(x => x.base === spk.dataset.spk);
      if(v) speakVerb(v);
      return;
    }}
    const rev = e.target.closest("[data-rev]");
    if(rev){{
      const k = rev.dataset.rev;
      if(revealed.has(k)) revealed.delete(k); else revealed.add(k);
      render();
    }}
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


def _build_irregular_game_html():
    """불규칙 동사 맞추기 인터랙티브 HTML5 게임 (4지선다 / 3단 변신 짝맞추기 / 타자 도전)."""
    verbs_json = json.dumps(IRREGULAR_VERBS, ensure_ascii=False).replace("</script>", "<\\/script>")
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no" />
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
*{{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent;user-select:none}}
html,body{{background:transparent;overflow:hidden;font-family:'Pretendard','Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:#0F2937}}
input{{-webkit-user-select:text;user-select:text;font-family:inherit}}
#shell{{max-width:920px;margin:0 auto;padding:4px 2px 14px}}

/* ── 로비 화면 ── */
.lobby-card{{
  background:linear-gradient(135deg,#FFFFFF 0%,#F0FAFC 60%,#F5F3FF 100%);
  border:2px solid #B4ECF2;border-radius:24px;padding:22px 20px;
  box-shadow:0 8px 24px rgba(14,165,183,0.10);
}}
.lobby-title{{font-size:1.35rem;font-weight:900;color:#0F2937;margin-bottom:4px}}
.lobby-sub{{font-size:.95rem;color:#516B7A;font-weight:600;margin-bottom:16px}}
.sec-lbl{{font-size:.88rem;font-weight:900;color:#0B8496;margin:12px 0 8px}}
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
.mode-btn .mi{{font-size:26px;margin-bottom:6px;display:block}}
.mode-btn .mt{{font-size:1rem;font-weight:900;display:block;margin-bottom:4px}}
.mode-btn .md{{font-size:.82rem;font-weight:600;opacity:.88;line-height:1.35;display:block}}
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
.start-btn:active{{transform:scale(.98)}}

/* ── 본 게임 HUD ── */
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

/* ── 별 진행바 ── */
.prog-bar{{
  height:12px;background:#E2F1F4;border-radius:999px;overflow:hidden;margin-bottom:12px;border:1.5px solid #B4ECF2;
}}
.prog-fill{{
  height:100%;width:0%;background:linear-gradient(90deg,#0EA5B7 0%,#2EC486 55%,#FACC15 100%);
  transition:width .3s ease;
}}

/* ── 문제 카드 ── */
.q-card{{
  background:#FFFFFF;border:2.5px solid #B4ECF2;border-radius:24px;padding:22px 20px;
  box-shadow:0 10px 26px rgba(15,41,55,0.07);text-align:center;
}}
.q-top{{display:flex;align-items:center;justify-content:center;gap:10px;flex-wrap:wrap;margin-bottom:14px}}
.q-emo{{font-size:38px}}
.q-mean{{font-size:1.55rem;font-weight:900;color:#0F2937}}
.q-pat{{font-size:.78rem;font-weight:900;padding:4px 10px;border-radius:999px;background:#E6F9FB;color:#0B8496}}
.q-spk{{
  border:2px solid #B4ECF2;background:#F0FAFC;color:#0B8496;border-radius:12px;
  padding:6px 12px;font-family:inherit;font-size:.88rem;font-weight:800;cursor:pointer;
}}
.q-spk:hover{{background:#0EA5B7;color:#FFFFFF;border-color:#0EA5B7}}

.trio{{
  display:grid;grid-template-columns:1fr auto 1fr auto 1fr;align-items:center;gap:8px;
  margin:14px 0 12px;
}}
.arrow{{font-size:1.35rem;font-weight:900;color:#94A3B8}}
.slot{{
  border-radius:18px;padding:14px 10px;border:2.5px solid #DCECEF;background:#F8FDFF;
  min-height:86px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;
}}
.slot-lbl{{font-size:.78rem;font-weight:800;color:#64748B}}
.slot-val{{font-size:1.55rem;font-weight:900;color:#0F2937;letter-spacing:.2px}}
.slot.target{{
  border:3px dashed #7C6BF0;background:#F5F3FF;box-shadow:0 0 0 4px rgba(124,107,240,.10);
}}
.slot.target .slot-val{{color:#7C6BF0}}
.slot.filled{{
  border:3px solid #0EA5B7;background:#E6F9FB;cursor:pointer;
}}
.slot.ok{{border:3px solid #2EC486 !important;background:#ECFDF5 !important}}
.slot.ok .slot-val{{color:#047857 !important}}
.slot.bad{{border:3px solid #EF4444 !important;background:#FEF2F2 !important;animation:shake .34s}}
.slot.bad .slot-val{{color:#DC2626 !important}}
@keyframes shake{{0%,100%{{transform:translateX(0)}}25%{{transform:translateX(-7px)}}75%{{transform:translateX(7px)}}}}

.q-ex{{
  font-size:.94rem;color:#516B7A;font-weight:600;background:#F8FAFC;
  border-radius:12px;padding:8px 12px;margin-bottom:14px;display:inline-block;
}}
.fb-msg{{min-height:28px;font-size:1.02rem;font-weight:900;margin-bottom:12px}}
.fb-ok{{color:#059669}}
.fb-bad{{color:#E11D48}}
.fb-info{{color:#5B21B6}}

/* ── 4지선다 보기 ── */
.choices{{display:grid;grid-template-columns:repeat(2,1fr);gap:11px;max-width:640px;margin:0 auto}}
.c-btn{{
  height:62px;border-radius:16px;border:2.5px solid #B4ECF2;
  background:linear-gradient(180deg,#FFFFFF 0%,#F0FAFC 100%);
  font-family:inherit;font-size:1.3rem;font-weight:900;color:#0F2937;cursor:pointer;
  box-shadow:0 4px 0 #BCE7EE;transition:transform .1s,background .15s;
}}
.c-btn:hover:not(:disabled){{background:linear-gradient(135deg,#0EA5B7 0%,#2EC486 100%);color:#FFFFFF;border-color:#0EA5B7}}
.c-btn:active:not(:disabled){{transform:translateY(3px);box-shadow:0 1px 0 #0B8496}}
.c-btn.correct{{background:#2EC486 !important;color:#FFFFFF !important;border-color:#10B981 !important;box-shadow:0 4px 0 #059669 !important}}
.c-btn.wrong{{background:#FEE2E2 !important;color:#DC2626 !important;border-color:#FCA5A5 !important;opacity:.65}}

/* ── 3단 변신 짝 맞추기 트레이 ── */
.tray{{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;max-width:660px;margin:0 auto}}
.tray-chip{{
  min-width:115px;height:54px;padding:0 18px;border-radius:15px;border:2.5px solid #C8BEFF;
  background:linear-gradient(180deg,#FFFFFF 0%,#F5F3FF 100%);color:#4C1D95;
  font-family:inherit;font-size:1.22rem;font-weight:900;cursor:pointer;
  box-shadow:0 4px 0 #C8BEFF;transition:all .12s;
}}
.tray-chip:hover:not(:disabled){{background:#7C6BF0;color:#FFFFFF;border-color:#7C6BF0}}
.tray-chip.used{{opacity:.3;cursor:default}}
.pair-acts{{display:flex;justify-content:center;gap:10px;margin-top:14px}}
.act-btn{{
  height:46px;padding:0 22px;border-radius:14px;border:0;font-family:inherit;
  font-size:1rem;font-weight:900;cursor:pointer;
}}
.act-btn.primary{{background:linear-gradient(135deg,#0EA5B7 0%,#2EC486 100%);color:#FFFFFF}}
.act-btn.ghost{{background:#E2E8F0;color:#334155}}

/* ── 타자 도전 ── */
.type-wrap{{max-width:480px;margin:0 auto;display:flex;gap:8px;flex-wrap:wrap;justify-content:center}}
.type-in{{
  flex:1;min-width:210px;height:56px;border-radius:16px;border:2.5px solid #0EA5B7;
  padding:0 18px;font-size:1.35rem;font-weight:900;text-align:center;outline:none;background:#FFFFFF;
}}
.type-in:focus{{box-shadow:0 0 0 4px rgba(14,165,183,.18)}}

/* ── 결과 화면 ── */
.result-card{{
  background:linear-gradient(135deg,#0F2937 0%,#163B54 55%,#342370 100%);
  border:3px solid #FACC15;border-radius:24px;padding:26px 22px;color:#FFFFFF;text-align:center;
}}
.res-emo{{font-size:52px;margin-bottom:6px}}
.res-title{{font-size:1.6rem;font-weight:900;color:#FEF08A;margin-bottom:14px}}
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
.rev-forms{{color:#FEF08A;font-size:1.05rem;font-weight:900}}
.res-btns{{display:grid;grid-template-columns:1fr 1fr;gap:10px;max-width:480px;margin:0 auto}}
.res-btn{{
  height:52px;border-radius:15px;border:0;font-family:inherit;font-size:1.05rem;font-weight:900;cursor:pointer;
}}
.res-btn.retry{{background:linear-gradient(135deg,#0EA5B7 0%,#2EC486 100%);color:#FFFFFF}}
.res-btn.lobby{{background:rgba(255,255,255,0.16);color:#FFFFFF;border:2px solid rgba(255,255,255,0.4)}}

.confetti{{position:fixed;inset:0;pointer-events:none;z-index:50;overflow:hidden}}
.confetti i{{position:absolute;top:-20px;width:11px;height:17px;border-radius:3px;animation:cfall 1.8s ease-in forwards}}
@keyframes cfall{{to{{transform:translateY(110vh) rotate(540deg)}}}}

@media (max-width:680px){{
  .mode-grid{{grid-template-columns:1fr}}
  .trio{{grid-template-columns:1fr;gap:6px}}
  .arrow{{transform:rotate(90deg);font-size:1.1rem}}
  .choices{{grid-template-columns:1fr}}
  .res-btns{{grid-template-columns:1fr}}
}}
</style>
</head>
<body>
<div id="shell"></div>

<script>
(function(){{
  const VERBS = {verbs_json};
  const shell = document.getElementById("shell");

  let screen = "lobby"; // lobby | play | result
  let mode = "choice";  // choice | pair | type
  let pat = "ALL";      // ALL | AAA | ABB | ABC | ABA
  const TOTAL_Q = 10;
  let soundOn = true;

  let deck = [];
  let idx = 0;
  let score = 0;
  let combo = 0;
  let maxCombo = 0;
  let attempts = 0;
  let locked = false;
  let missed = [];
  let pairPast = "";
  let pairPP = "";
  let pairChoices = [];
  let hintUsed = false;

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
      u.rate = 0.84;
      window.speechSynthesis.speak(u);
    }}catch(e){{}}
  }}
  function speakFull(v){{
    const txt = v.base === "read" ? "read. red. red." : (v.base + ". " + v.past.replace("/", ",") + ". " + v.pp + ".");
    speakText(txt);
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

  function buildChoices(verb, askField){{
    const ans = verb[askField];
    const set = new Set([ans]);
    for(const f of shuffle(verb.fake || [])){{
      if(set.size >= 4) break;
      if(f && f !== ans) set.add(f);
    }}
    if(askField === "past" && verb.pp !== ans && set.size < 4) set.add(verb.pp);
    if(askField === "pp" && verb.past !== ans && set.size < 4) set.add(verb.past);
    const others = shuffle(VERBS.filter(x => x.base !== verb.base));
    for(const o of others){{
      if(set.size >= 4) break;
      const cand = o[askField];
      if(cand && cand !== ans) set.add(cand);
    }}
    return shuffle([...set]).slice(0, 4);
  }}

  function buildPairTray(verb){{
    const items = [verb.past, verb.pp];
    const extras = [];
    for(const f of shuffle(verb.fake || [])){{
      if(!items.includes(f) && !extras.includes(f)) extras.push(f);
      if(extras.length >= 3) break;
    }}
    return shuffle([...items, ...extras]).slice(0, 5);
  }}

  function startGame(){{
    const pool = pat === "ALL" ? VERBS : VERBS.filter(v => v.pattern === pat);
    const picked = [];
    while(picked.length < TOTAL_Q){{
      for(const v of shuffle(pool)){{
        if(picked.length >= TOTAL_Q) break;
        const askField = (mode === "pair") ? "both" : (Math.random() < 0.55 ? "past" : "pp");
        picked.push({{
          verb: v,
          askField: askField,
          choices: askField === "both" ? [] : buildChoices(v, askField),
        }});
      }}
    }}
    deck = picked;
    idx = 0;
    score = 0;
    combo = 0;
    maxCombo = 0;
    missed = [];
    screen = "play";
    loadQuestion();
  }}

  function loadQuestion(){{
    attempts = 0;
    locked = false;
    hintUsed = false;
    pairPast = "";
    pairPP = "";
    const q = deck[idx];
    if(mode === "pair"){{
      pairChoices = buildPairTray(q.verb);
    }}
    render();
  }}

  function recordMiss(verb){{
    if(!missed.some(x => x.base === verb.base)) missed.push(verb);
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
        <div class="lobby-title">🎮 Irregular Verbs Game <span style="font-size:0.9rem;color:#516B7A;font-weight:700;">(불규칙 동사 게임)</span></div>

        <div class="sec-lbl">1. Game Mode (게임 방법)</div>
        <div class="mode-grid">
          <button type="button" class="mode-btn${{mode==='choice'?' sel':''}}" data-mode="choice">
            <span class="mi">⚡</span>
            <span class="mt">Multiple Choice</span>
            <span class="md">Pick the right form (4지선다)</span>
          </button>
          <button type="button" class="mode-btn${{mode==='pair'?' sel':''}}" data-mode="pair">
            <span class="mi">🧩</span>
            <span class="mt">Past &amp; Past Participle</span>
            <span class="md">Complete both forms (3단 변화 완성)</span>
          </button>
          <button type="button" class="mode-btn${{mode==='type'?' sel':''}}" data-mode="type">
            <span class="mi">✍️</span>
            <span class="mt">Type the Verb</span>
            <span class="md">Type the spelling (직접 써보기)</span>
          </button>
        </div>

        <div class="sec-lbl">2. Pattern (동사 유형)</div>
        <div class="chip-row">
          <button type="button" class="opt-chip${{pat==='ALL'?' sel':''}}" data-pat="ALL">All {len(IRREGULAR_VERBS)}</button>
          <button type="button" class="opt-chip${{pat==='AAA'?' sel':''}}" data-pat="AAA">A-A-A</button>
          <button type="button" class="opt-chip${{pat==='ABB'?' sel':''}}" data-pat="ABB">A-B-B</button>
          <button type="button" class="opt-chip${{pat==='ABC'?' sel':''}}" data-pat="ABC">A-B-C</button>
          <button type="button" class="opt-chip${{pat==='ABA'?' sel':''}}" data-pat="ABA">A-B-A</button>
        </div>

        <button type="button" class="start-btn" id="startBtn">Start Game</button>
      </div>
    `;
    shell.querySelectorAll("[data-mode]").forEach(b => b.onclick = ()=>{{ mode = b.dataset.mode; render(); }});
    shell.querySelectorAll("[data-pat]").forEach(b => b.onclick = ()=>{{ pat = b.dataset.pat; render(); }});
    document.getElementById("startBtn").onclick = startGame;
  }}

  function renderPlay(){{
    const q = deck[idx];
    const v = q.verb;
    const pct = Math.round((idx / deck.length) * 100);
    const patMap = {{AAA:"🟢 A-A-A", ABB:"🔵 A-B-B", ABC:"🟣 A-B-C", ABA:"🟠 A-B-A"}};

    let pastSlotCls = "slot", pastVal = v.past;
    let ppSlotCls = "slot", ppVal = v.pp;

    if(mode === "pair"){{
      pastSlotCls = pairPast ? "slot filled" : "slot target";
      pastVal = pairPast || "?";
      ppSlotCls = pairPP ? "slot filled" : (pairPast ? "slot target" : "slot");
      ppVal = pairPP || "?";
    }}else{{
      if(q.askField === "past"){{ pastSlotCls = "slot target"; pastVal = "?"; }}
      else {{ ppSlotCls = "slot target"; ppVal = "?"; }}
    }}

    let interactiveHtml = "";
    if(mode === "choice"){{
      interactiveHtml = `<div class="choices">${{q.choices.map(c => `<button type="button" class="c-btn" data-ch="${{c}}">${{c}}</button>`).join("")}}</div>`;
    }}else if(mode === "pair"){{
      const usedSet = new Set();
      let pUsed = false, ppUsed = false;
      interactiveHtml = `
        <div class="tray">${{pairChoices.map((w, ci) => {{
          let isUsed = false;
          if(pairPast && !pUsed && w === pairPast){{ isUsed = true; pUsed = true; }}
          else if(pairPP && !ppUsed && w === pairPP){{ isUsed = true; ppUsed = true; }}
          return `<button type="button" class="tray-chip${{isUsed?' used':''}}" data-tray="${{w}}" ${{isUsed?'disabled':''}}>${{w}}</button>`;
        }}).join("")}}</div>
        <div class="pair-acts">
          <button type="button" class="act-btn ghost" id="clearPair">↩️ Reset</button>
          <button type="button" class="act-btn primary" id="checkPair" ${{(pairPast && pairPP)?'':'disabled style="opacity:.45"'}}>✅ Check</button>
        </div>
      `;
    }}else{{
      interactiveHtml = `
        <div class="type-wrap">
          <input id="typeIn" class="type-in" placeholder="Type in English" autocomplete="off" autocapitalize="none" spellcheck="false" />
          <button type="button" class="act-btn primary" id="typeOk" style="height:56px">Check</button>
          <button type="button" class="act-btn ghost" id="typeHint" style="height:56px">💡 Hint</button>
        </div>
      `;
    }}

    const promptText = mode === "pair"
      ? "Pick Past and Past Participle in order. (과거형 → 과거분사형)"
      : (q.askField === "past" ? "What is the Past form? (과거형)" : "What is the Past Participle form? (과거분사형)");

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
        <div class="q-top">
          <span class="q-emo">${{v.emoji}}</span>
          <span class="q-mean">${{v.base}} <span style="font-size:1rem;color:#516B7A;font-weight:700">(${{v.meaning}})</span></span>
          <span class="q-pat">${{v.pattern}}</span>
          <button type="button" class="q-spk" id="qSpk">🔊 Listen</button>
        </div>

        <div class="trio">
          <div class="slot">
            <span class="slot-lbl">Base (원형)</span>
            <span class="slot-val">${{v.base}}</span>
          </div>
          <div class="arrow">➔</div>
          <div class="${{pastSlotCls}}" id="slotPast">
            <span class="slot-lbl">Past (과거형)</span>
            <span class="slot-val" id="valPast">${{pastVal}}</span>
          </div>
          <div class="arrow">➔</div>
          <div class="${{ppSlotCls}}" id="slotPP">
            <span class="slot-lbl">Past Participle (과거분사형)</span>
            <span class="slot-val" id="valPP">${{ppVal}}</span>
          </div>
        </div>

        <div class="q-ex">${{promptText}}</div>
        <div class="fb-msg" id="fbMsg"></div>
        ${{interactiveHtml}}
      </div>
    `;

    document.getElementById("togSfx").onclick = ()=>{{ soundOn = !soundOn; render(); }};
    document.getElementById("goLobby").onclick = ()=>{{ screen = "lobby"; render(); }};
    document.getElementById("qSpk").onclick = ()=>{{ if(locked) speakFull(v); else speakText(v.base); }};

    if(mode === "choice"){{
      shell.querySelectorAll("[data-ch]").forEach(btn => {{
        btn.onclick = ()=>{{
          if(locked) return;
          const pick = btn.dataset.ch;
          const ans = v[q.askField];
          const targetSlot = document.getElementById(q.askField === "past" ? "slotPast" : "slotPP");
          const targetVal = document.getElementById(q.askField === "past" ? "valPast" : "valPP");
          const fb = document.getElementById("fbMsg");

          if(pick === ans){{
            locked = true;
            btn.classList.add("correct");
            targetVal.textContent = ans;
            targetSlot.classList.add("ok");
            if(attempts === 0){{
              score++; combo++; if(combo > maxCombo) maxCombo = combo;
            }}else{{
              combo = 0;
            }}
            sfxOk();
            fb.className = "fb-msg fb-ok";
            fb.textContent = `🎉 Correct! ${{v.base}} ➔ ${{v.past}} ➔ ${{v.pp}}`;
            setTimeout(advanceNext, 1350);
          }}else{{
            attempts++;
            btn.classList.add("wrong");
            btn.disabled = true;
            combo = 0;
            recordMiss(v);
            sfxBad();
            targetSlot.classList.remove("bad");
            void targetSlot.offsetWidth;
            targetSlot.classList.add("bad");
            if(attempts >= 2){{
              locked = true;
              targetVal.textContent = ans;
              targetSlot.classList.remove("bad");
              targetSlot.classList.add("ok");
              shell.querySelectorAll("[data-ch]").forEach(x => {{
                x.disabled = true;
                if(x.dataset.ch === ans) x.classList.add("correct");
              }});
              fb.className = "fb-msg fb-info";
              fb.textContent = `💡 Answer: "${{ans}}" (${{v.base}} ➔ ${{v.past}} ➔ ${{v.pp}})`;
              setTimeout(advanceNext, 1950);
            }}else{{
              fb.className = "fb-msg fb-bad";
              fb.textContent = "Try again! One more chance 💪 (한 번 더 골라 봐요)";
            }}
          }}
        }};
      }});
    }}else if(mode === "pair"){{
      document.getElementById("slotPast").onclick = ()=>{{ if(!locked && pairPast){{ pairPast = ""; render(); }} }};
      document.getElementById("slotPP").onclick = ()=>{{ if(!locked && pairPP){{ pairPP = ""; render(); }} }};
      shell.querySelectorAll("[data-tray]").forEach(btn => {{
        btn.onclick = ()=>{{
          if(locked) return;
          if(!pairPast) pairPast = btn.dataset.tray;
          else if(!pairPP) pairPP = btn.dataset.tray;
          render();
        }};
      }});
      document.getElementById("clearPair").onclick = ()=>{{ if(!locked){{ pairPast = ""; pairPP = ""; render(); }} }};
      document.getElementById("checkPair").onclick = ()=>{{
        if(locked || !pairPast || !pairPP) return;
        const fb = document.getElementById("fbMsg");
        const s1 = document.getElementById("slotPast"), s2 = document.getElementById("slotPP");
        if(pairPast === v.past && pairPP === v.pp){{
          locked = true;
          s1.classList.add("ok"); s2.classList.add("ok");
          if(attempts === 0){{ score++; combo++; if(combo > maxCombo) maxCombo = combo; }}
          sfxOk();
          fb.className = "fb-msg fb-ok";
          fb.textContent = `🎉 Correct! ${{v.base}} ➔ ${{v.past}} ➔ ${{v.pp}}`;
          setTimeout(advanceNext, 1450);
        }}else{{
          attempts++;
          combo = 0;
          recordMiss(v);
          sfxBad();
          if(pairPast !== v.past) s1.classList.add("bad"); else s1.classList.add("ok");
          if(pairPP !== v.pp) s2.classList.add("bad"); else s2.classList.add("ok");
          if(attempts >= 2){{
            locked = true;
            document.getElementById("valPast").textContent = v.past;
            document.getElementById("valPP").textContent = v.pp;
            s1.className = "slot ok"; s2.className = "slot ok";
            fb.className = "fb-msg fb-info";
            fb.textContent = `💡 Answer: ${{v.base}} ➔ ${{v.past}} ➔ ${{v.pp}}`;
            setTimeout(advanceNext, 2000);
          }}else{{
            fb.className = "fb-msg fb-bad";
            fb.textContent = "Try again! Tap a slot to remove it (카드를 눌러 뺄 수 있어요)";
          }}
        }}
      }};
    }}else{{
      const inp = document.getElementById("typeIn");
      setTimeout(()=>{{ if(inp) inp.focus(); }}, 40);
      const submitType = ()=>{{
        if(locked) return;
        const val = (inp.value || "").trim().toLowerCase();
        if(!val) return;
        const ans = v[q.askField];
        const targetSlot = document.getElementById(q.askField === "past" ? "slotPast" : "slotPP");
        const targetVal = document.getElementById(q.askField === "past" ? "valPast" : "valPP");
        const fb = document.getElementById("fbMsg");

        const accepted = ans.split("/").map(s => s.trim().toLowerCase());
        const isMatch = (val === ans.toLowerCase()) || (val.replace(/\\s+/g, "") === ans.toLowerCase().replace(/\\s+/g, "")) || accepted.includes(val);
        if(isMatch){{
          locked = true;
          targetVal.textContent = ans;
          targetSlot.classList.add("ok");
          if(attempts === 0){{ score++; combo++; if(combo > maxCombo) maxCombo = combo; }}
          sfxOk();
          fb.className = "fb-msg fb-ok";
          fb.textContent = `🎉 Correct! ${{v.base}} ➔ ${{v.past}} ➔ ${{v.pp}}`;
          setTimeout(advanceNext, 1350);
        }}else{{
          attempts++;
          combo = 0;
          recordMiss(v);
          sfxBad();
          targetSlot.classList.remove("bad");
          void targetSlot.offsetWidth;
          targetSlot.classList.add("bad");
          if(attempts >= 2){{
            locked = true;
            targetVal.textContent = ans;
            targetSlot.classList.remove("bad");
            targetSlot.classList.add("ok");
            fb.className = "fb-msg fb-info";
            fb.textContent = `💡 Answer: "${{ans}}" (${{v.base}} ➔ ${{v.past}} ➔ ${{v.pp}})`;
            setTimeout(advanceNext, 1950);
          }}else{{
            fb.className = "fb-msg fb-bad";
            fb.textContent = `Try again! Starts with "${{ans[0]}}" (첫 글자: ${{ans[0]}})`;
            inp.select();
          }}
        }}
      }};
      document.getElementById("typeOk").onclick = submitType;
      inp.onkeydown = e => {{ if(e.key === "Enter" && !e.isComposing) submitType(); }};
      document.getElementById("typeHint").onclick = ()=>{{
        const ans = v[q.askField];
        const fb = document.getElementById("fbMsg");
        fb.className = "fb-msg fb-info";
        const masked = ans[0] + " _".repeat(Math.max(1, ans.length - 1));
        fb.textContent = `💡 Hint: ${{masked}} (${{ans.length}} letters)`;
        inp.focus();
      }};
    }}
  }}

  function renderResult(){{
    const acc = Math.round((score / deck.length) * 100);
    const title = acc === 100 ? "🏆 Perfect! Irregular Verbs Master!" : (acc >= 70 ? "🎉 Great Job!" : "💪 Good Effort! Keep Practicing!");
    const revHtml = missed.length
      ? `<div class="review-box">
          <div class="review-hd">📝 Review (${{missed.length}}) · 다시 외워 봐요</div>
          ${{missed.map(v => `<div class="rev-item">
            <span class="rev-forms">${{v.base}} ➔ ${{v.past}} ➔ ${{v.pp}}</span>
            <span style="color:#CBD5E1;font-size:.9rem">${{v.emoji}} ${{v.meaning}}</span>
            <button type="button" class="hud-btn" data-revspk="${{v.base}}">🔊 Listen</button>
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
        const v = VERBS.find(x => x.base === b.dataset.revspk);
        if(v) speakFull(v);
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


def _render_irregular_verbs_topic():
    """Topic 2: Irregular Verbs (불규칙 동사) — Study Guide / Verb List / Verb Game."""
    verb_list_label = f"📋 Verb List ({len(IRREGULAR_VERBS)})"
    sub_tab = st.radio(
        "Irregular Verbs Study Step",
        ["📖 Study Guide (개념)", verb_list_label, "🎮 Verb Game (게임)"],
        horizontal=True,
        label_visibility="collapsed",
        key="el_irregular_subtab",
    )

    if sub_tab == "📖 Study Guide (개념)":
        _render_irregular_verbs_guide()
    elif sub_tab == verb_list_label:
        components.html(_build_verb_list_html(), height=900, scrolling=False)
    else:
        components.html(_build_irregular_game_html(), height=600, scrolling=False)


# ═══════════════════════════════════════════════════════════════════════════
# 주제별 확장 레지스트리 (앞으로 새 영어 주제를 여기에 계속 추가할 수 있습니다!)
# ═══════════════════════════════════════════════════════════════════════════
ELEMENTARY_TOPICS = [
    {
        "id": "helping_verbs",
        "label": "Topic 1. Helping Verbs",
        "renderer": helping_verbs_ui.render_helping_verbs_topic,
    },
    {
        "id": "irregular_verbs",
        "label": "Topic 2. Irregular Verbs",
        "renderer": _render_irregular_verbs_topic,
    },
    {
        "id": "articles_adjectives",
        "label": "Topic 3. Articles & Special Adjectives",
        "renderer": articles_adjectives_ui.render_articles_adjectives_topic,
    },
]


def render_elementary_english_page():
    """📘 PANGO 초등 영어 — 주제별 영어 문법·표현 학습 및 게임 허브."""
    st.markdown(
        """
        <style>
        /* ── 1단계: 상단 Topic 선택 바 (Pango Cyan-Mint 카드 바) ── */
        .st-key-elementary_english_topic_selector {
            background: #EAF7FA;
            border: 1.5px solid #C5E8EF;
            border-radius: 18px;
            padding: 8px 10px;
            margin-bottom: 12px;
        }
        .st-key-elementary_english_topic_selector [data-testid="stRadio"] > div {
            justify-content: flex-start !important;
            gap: 8px !important;
        }
        .st-key-elementary_english_topic_selector div[role="radiogroup"] label {
            background: #FFFFFF !important;
            border: 1.5px solid #BFE5EC !important;
            border-radius: 12px !important;
            padding: 9px 15px !important;
            min-width: auto !important;
            box-shadow: 0 2px 6px rgba(14, 165, 183, 0.06) !important;
        }
        .st-key-elementary_english_topic_selector div[role="radiogroup"] label p {
            font-size: 0.92rem !important;
            font-weight: 800 !important;
            color: #1E3A4C !important;
        }
        .st-key-elementary_english_topic_selector div[role="radiogroup"] label:has(input:checked),
        .st-key-elementary_english_topic_selector div[role="radiogroup"] label:has(input:checked):hover {
            background: linear-gradient(135deg, #0EA5B7 0%, #2EC486 100%) !important;
            border-color: transparent !important;
            box-shadow: 0 5px 14px rgba(14, 165, 183, 0.28) !important;
        }

        /* ── 2단계: 하위 개념/목록/게임 탭 (가로 중앙 정렬 · Violet 캡슐 세그먼트) ── */
        .st-key-el_helping_subtab,
        .st-key-el_irregular_subtab,
        .st-key-el_articles_adj_subtab {
            width: 100% !important;
            display: flex !important;
            justify-content: center !important;
            margin-bottom: 14px !important;
        }
        .st-key-el_helping_subtab [data-testid="stRadio"],
        .st-key-el_irregular_subtab [data-testid="stRadio"],
        .st-key-el_articles_adj_subtab [data-testid="stRadio"] {
            width: 100% !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
        }
        .st-key-el_helping_subtab [data-testid="stRadio"] > div,
        .st-key-el_helping_subtab div[role="radiogroup"],
        .st-key-el_irregular_subtab [data-testid="stRadio"] > div,
        .st-key-el_irregular_subtab div[role="radiogroup"],
        .st-key-el_articles_adj_subtab [data-testid="stRadio"] > div,
        .st-key-el_articles_adj_subtab div[role="radiogroup"] {
            width: fit-content !important;
            max-width: 100% !important;
            margin-left: auto !important;
            margin-right: auto !important;
            display: inline-flex !important;
            flex-direction: row !important;
            flex-wrap: wrap !important;
            justify-content: center !important;
            background: #F1F4F9 !important;
            border: 1.5px solid #DCE3EE !important;
            border-radius: 999px !important;
            padding: 4px 5px !important;
            gap: 5px !important;
        }
        .st-key-el_helping_subtab div[role="radiogroup"] label,
        .st-key-el_irregular_subtab div[role="radiogroup"] label,
        .st-key-el_articles_adj_subtab div[role="radiogroup"] label {
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            border-radius: 999px !important;
            padding: 7px 18px !important;
            min-width: auto !important;
        }
        .st-key-el_helping_subtab div[role="radiogroup"] label:hover,
        .st-key-el_irregular_subtab div[role="radiogroup"] label:hover,
        .st-key-el_articles_adj_subtab div[role="radiogroup"] label:hover {
            background: rgba(124, 107, 240, 0.10) !important;
        }
        .st-key-el_helping_subtab div[role="radiogroup"] label p,
        .st-key-el_irregular_subtab div[role="radiogroup"] label p,
        .st-key-el_articles_adj_subtab div[role="radiogroup"] label p {
            font-size: 0.9rem !important;
            font-weight: 800 !important;
            color: #475569 !important;
        }
        .st-key-el_helping_subtab div[role="radiogroup"] label:has(input:checked),
        .st-key-el_helping_subtab div[role="radiogroup"] label:has(input:checked):hover,
        .st-key-el_irregular_subtab div[role="radiogroup"] label:has(input:checked),
        .st-key-el_irregular_subtab div[role="radiogroup"] label:has(input:checked):hover,
        .st-key-el_articles_adj_subtab div[role="radiogroup"] label:has(input:checked),
        .st-key-el_articles_adj_subtab div[role="radiogroup"] label:has(input:checked):hover {
            background: linear-gradient(135deg, #7C6BF0 0%, #6366F1 100%) !important;
            box-shadow: 0 4px 12px rgba(124, 107, 240, 0.30) !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("📘 초등 영어")

    topic_labels = [t["label"] for t in ELEMENTARY_TOPICS]
    selected_label = st.radio(
        "Select Topic",
        topic_labels,
        horizontal=True,
        label_visibility="collapsed",
        key="elementary_english_topic_selector",
    )
    topic = next(t for t in ELEMENTARY_TOPICS if t["label"] == selected_label)

    topic["renderer"]()
