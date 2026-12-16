import hashlib
import html
import os
import random
import re
import time
from datetime import datetime, timedelta

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import config_manager
import db
import utils


def _esc(val):
    return html.escape(str(val or ""))


def _render_ar_quiz_button(book_title, base_url=None, label="🎓 AR 시험 보기", author=""):
    """
    삼성 인터넷/모바일/PC 모든 브라우저에서 깨짐 없이 깔끔하게 표시되고,
    클릭 즉시 /sdp/search?classId=...&search=<책제목+저자> 검색 결과로 바로 이동하는 버튼.
    """
    target_url = utils.build_ar_quiz_launch_url(
        book_title,
        base_url or config_manager.get_ar_quiz_url(),
        author=author,
    )
    st.link_button(label, url=target_url, use_container_width=True)


def _speak_tts(text):
    """브라우저 Web Speech API로 영어 단어/예문을 발음합니다."""
    if not text:
        return
    safe_text = str(text).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
    components.html(
        f"""
        <script>
        (function() {{
            try {{
                var synth = (window.parent && window.parent.speechSynthesis) || window.speechSynthesis;
                if (synth) {{
                    synth.cancel();
                    var u = new SpeechSynthesisUtterance("{safe_text}");
                    u.lang = "en-US";
                    u.rate = 0.85;
                    synth.speak(u);
                }}
            }} catch (e) {{
                console.error("TTS error:", e);
            }}
        }})();
        </script>
        """,
        height=0,
    )


def _inject_ar_styles():
    st.markdown(
        """
        <style>
        .ar-kpi-grid {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 12px;
            margin: 12px 0 20px 0;
        }
        @media (max-width: 768px) {
            .ar-kpi-grid {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }
        .ar-kpi-card {
            background: #ffffff;
            border: 1.5px solid #d6ecef;
            border-radius: 16px;
            padding: 16px 18px;
            box-shadow: 0 4px 12px rgba(15, 41, 55, 0.045);
        }
        .ar-kpi-label {
            font-size: 0.85rem;
            color: #516b7a;
            font-weight: 700;
            margin-bottom: 4px;
        }
        .ar-kpi-value {
            font-size: 1.65rem;
            font-weight: 900;
            color: #0f2937;
            line-height: 1.2;
        }
        .ar-kpi-sub {
            font-size: 0.78rem;
            color: #6b8796;
            margin-top: 3px;
        }
        .ar-dict-card {
            background: linear-gradient(135deg, #ffffff 0%, #e6f9fb 100%);
            border: 2px solid #b4ecf2;
            border-radius: 20px;
            padding: 22px 26px;
            margin: 14px 0 18px 0;
            box-shadow: 0 8px 22px rgba(14, 165, 183, 0.10);
        }
        .ar-word-header {
            display: flex;
            align-items: baseline;
            flex-wrap: wrap;
            gap: 10px;
            margin-bottom: 10px;
        }
        .ar-word-title {
            font-size: 2rem;
            font-weight: 900;
            color: #0b8496;
            letter-spacing: -0.5px;
        }
        .ar-pos-badge {
            display: inline-block;
            background: #e6f9fb;
            color: #0b8496;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 700;
        }
        .ar-book-badge {
            display: inline-block;
            background: #fff7ed;
            color: #c25e00;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 700;
        }
        .ar-pron {
            font-size: 0.95rem;
            color: #516b7a;
            font-weight: 500;
        }
        .ar-meaning-box {
            background: #ffffff;
            border-left: 5px solid #0ea5b7;
            border-radius: 12px;
            padding: 12px 16px;
            margin: 10px 0;
            font-size: 1.35rem;
            font-weight: 800;
            color: #0f2937;
        }
        .ar-explain {
            font-size: 0.98rem;
            color: #36505e;
            margin: 8px 0 12px 0;
            line-height: 1.55;
        }
        .ar-example-box {
            background: #f3fafb;
            border: 1.5px dashed #b4ecf2;
            border-radius: 12px;
            padding: 11px 15px;
            margin-top: 8px;
        }
        .ar-example-en {
            font-size: 1.02rem;
            color: #0f2937;
            font-weight: 600;
        }
        .ar-example-ko {
            font-size: 0.9rem;
            color: #516b7a;
            margin-top: 4px;
        }
        .ar-syn-wrap {
            margin-top: 10px;
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            align-items: center;
        }
        .ar-syn-pill {
            background: #f3f0ff;
            color: #5e4cd8;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 700;
        }
        .ar-word-card {
            background: #ffffff;
            border: 1.5px solid #d6ecef;
            border-radius: 16px;
            padding: 16px 20px;
            margin-bottom: 10px;
            box-shadow: 0 3px 10px rgba(15, 41, 55, 0.04);
        }
        .ar-word-card.memorized {
            background: #ecfdf5;
            border-color: #86efac;
        }
        .ar-flashcard {
            border-radius: 24px;
            padding: 36px 28px;
            text-align: center;
            min-height: 240px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            margin: 14px 0 18px 0;
            box-shadow: 0 12px 28px rgba(14, 165, 183, 0.12);
        }
        .ar-flashcard-front {
            background: linear-gradient(135deg, #e6f9fb 0%, #f3f0ff 100%);
            border: 3px solid #7c6bf0;
        }
        .ar-flashcard-back {
            background: linear-gradient(135deg, #ecfdf5 0%, #f3fafb 100%);
            border: 3px solid #2ec486;
        }
        .ar-sent-card {
            background: linear-gradient(135deg, #ffffff 0%, #f3f0ff 100%);
            border: 2px solid #d9d2ff;
            border-radius: 18px;
            padding: 20px 24px;
            margin: 12px 0 16px 0;
            box-shadow: 0 6px 16px rgba(124, 107, 240, 0.09);
        }
        .ar-sent-en {
            font-size: 1.28rem;
            font-weight: 800;
            color: #0f2937;
            line-height: 1.5;
            margin-bottom: 10px;
        }
        .ar-sent-ko {
            background: #ffffff;
            border-left: 5px solid #7c6bf0;
            border-radius: 10px;
            padding: 12px 16px;
            font-size: 1.12rem;
            font-weight: 700;
            color: #0f2937;
            margin-bottom: 12px;
        }
        .ar-chunk-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 8px;
        }
        .ar-chunk-chip {
            background: #ffffff;
            border: 1.5px solid #d9d2ff;
            border-radius: 12px;
            padding: 7px 12px;
            font-size: 0.88rem;
            line-height: 1.35;
        }
        .ar-chunk-en {
            font-weight: 700;
            color: #5e4cd8;
        }
        .ar-chunk-ko {
            color: #516b7a;
            font-size: 0.84rem;
        }
        .ar-idiom-card {
            background: linear-gradient(135deg, #fff7ed 0%, #ffedd5 100%);
            border: 1.5px solid #fed7aa;
            border-radius: 14px;
            padding: 13px 16px;
            margin-bottom: 8px;
        }
        .ar-word-mini {
            background: #ffffff;
            border: 1.5px solid #d6ecef;
            border-radius: 14px;
            padding: 12px 16px;
            margin-bottom: 8px;
        }
        .ar-book-shelf-card {
            background: linear-gradient(135deg, #ffffff 0%, #fff7ed 100%);
            border: 1.5px solid #fed7aa;
            border-radius: 16px;
            padding: 16px 20px;
            margin-bottom: 10px;
            box-shadow: 0 3px 10px rgba(255, 159, 46, 0.08);
        }
        .ar-reader-paper {
            background: #fffdf7;
            border: 1.5px solid #e7dcc8;
            border-radius: 18px;
            padding: 28px 32px;
            color: #1f2937;
            font-family: 'Georgia', 'Nanum Myeongjo', serif;
            line-height: 1.9;
            box-shadow: 0 4px 16px rgba(120, 90, 40, 0.06);
            margin-bottom: 14px;
        }
        .ar-reader-paper p {
            margin: 0 0 14px 0;
            text-indent: 0.8em;
        }
        .ar-active-book-bar {
            background: linear-gradient(135deg, #e6f9fb 0%, #f3f0ff 100%);
            border: 1.5px solid #b4ecf2;
            border-radius: 16px;
            padding: 13px 18px;
            margin: 4px 0 8px 0;
            box-shadow: 0 4px 14px rgba(14, 165, 183, 0.09);
        }
        .ar-active-book-label {
            font-size: 0.78rem;
            font-weight: 800;
            color: #0b8496;
            letter-spacing: 0.2px;
            margin-bottom: 2px;
        }
        .ar-active-book-title {
            font-size: 1.18rem;
            font-weight: 900;
            color: #0f172a;
            line-height: 1.3;
        }
        .ar-active-book-meta {
            font-size: 0.84rem;
            color: #475569;
            margin-top: 3px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _find_cached_author(book_title):
    """저장된 책 가이드 캐시에서 저자명을 찾습니다 (0토큰)."""
    key = str(book_title or "").strip().lower()
    if not key:
        return ""
    for g in db.load_ar_book_guides():
        if str(g.get("title", "")).strip().lower() == key and g.get("author"):
            return str(g.get("author", "")).strip()
    return ""


def _select_active_book(title, author="", date_str=None, go_to_study=True, toast_msg=None):
    """오늘 읽는 AR 책을 설정·등록하고, 필요하면 바로 2단계(단어·문장 찾기)로 이동합니다."""
    clean_title = str(title or "").strip()
    clean_author = str(author or "").strip()
    if clean_title and not clean_author:
        clean_author = _find_cached_author(clean_title)

    if date_str is None:
        d_obj = st.session_state.get("ar_lookup_date", datetime.now().date())
        date_str = d_obj.strftime("%Y-%m-%d")

    if clean_title:
        db.register_ar_reading_book(date_str, clean_title)

    st.session_state.ar_current_book = clean_title
    st.session_state.ar_current_author = clean_author
    if go_to_study:
        st.session_state.ar_active_tab = "study_now"
        st.session_state.ar_study_sub = "word"
    if toast_msg:
        st.session_state.ar_pending_book_toast = toast_msg
    elif clean_title:
        st.session_state.ar_pending_book_toast = (
            f"📘 '{clean_title}' 선택 완료! 이제 모르는 단어를 바로 찾아보세요."
            if go_to_study
            else f"📘 '{clean_title}'을(를) {date_str} 읽는 책으로 설정했어요!"
        )


def _render_dict_card_html(item, hide_meaning=False, show_date=False):
    word = _esc(item.get("word", ""))
    base_form = str(item.get("base_form", "") or "").strip()
    pos = _esc(item.get("part_of_speech", ""))
    pron = _esc(item.get("pronunciation", ""))
    meaning = _esc(item.get("meaning", ""))
    explain = _esc(item.get("easy_explanation", ""))
    example = _esc(item.get("example", ""))
    example_ko = _esc(item.get("example_ko", ""))
    book_title = _esc(item.get("book_title", ""))
    memo = _esc(item.get("memo", ""))
    memorized = bool(item.get("memorized", False))
    syns = item.get("synonyms", []) if isinstance(item.get("synonyms"), list) else []
    date_val = _esc(item.get("date", ""))

    badges = []
    if pos:
        badges.append(f'<span class="ar-pos-badge">{pos}</span>')
    if base_form and base_form.lower() != str(item.get("word", "")).strip().lower():
        badges.append(f'<span class="ar-pos-badge" style="background:#f1f5f9;color:#475569;">원형: {_esc(base_form)}</span>')
    if book_title:
        badges.append(f'<span class="ar-book-badge">📘 {book_title}</span>')
    if show_date and date_val:
        badges.append(f'<span class="ar-pos-badge" style="background:#f3e8ff;color:#6b21a8;">📅 {date_val}</span>')
    if memorized:
        badges.append('<span class="ar-pos-badge" style="background:#dcfce7;color:#15803d;">✅ 암기 완료</span>')

    pron_html = f'<span class="ar-pron">{pron}</span>' if pron else ""

    if hide_meaning:
        body_html = (
            '<div class="ar-meaning-box" style="color:#94a3b8;font-size:1rem;border-left-color:#cbd5e1;">'
            '🙈 뜻이 가려져 있어요. 머릿속으로 떠올린 뒤 아래에서 확인해 보세요!'
            "</div>"
        )
    else:
        meaning_text = meaning if meaning else "(뜻이 비어 있습니다 - 수정 버튼으로 입력해 주세요)"
        body_html = f'<div class="ar-meaning-box">{meaning_text}</div>'
        if explain:
            body_html += f'<div class="ar-explain">💡 {explain}</div>'
        if example:
            ex_ko_html = f'<div class="ar-example-ko">{example_ko}</div>' if example_ko else ""
            body_html += (
                f'<div class="ar-example-box">'
                f'<div class="ar-example-en">📖 {example}</div>'
                f"{ex_ko_html}"
                f"</div>"
            )
        if syns:
            syn_pills = "".join(f'<span class="ar-syn-pill">{_esc(s)}</span>' for s in syns)
            body_html += f'<div class="ar-syn-wrap"><span style="font-size:0.82rem;color:#64748b;font-weight:700;">비슷한 말:</span>{syn_pills}</div>'
        if memo:
            body_html += f'<div style="margin-top:8px;font-size:0.88rem;color:#475569;">📝 메모: {memo}</div>'

    return (
        f'<div class="ar-word-header">'
        f'<span class="ar-word-title">{word}</span>'
        f"{pron_html}"
        f'{"".join(badges)}'
        f"</div>"
        f"{body_html}"
    )


def _render_tab_lookup():
    today_date = datetime.now().date()
    if "ar_lookup_date" not in st.session_state:
        st.session_state.ar_lookup_date = today_date
    if "ar_current_book" not in st.session_state:
        st.session_state.ar_current_book = ""

    book_title = str(st.session_state.get("ar_current_book", "") or "").strip()

    # ── 깔끔한 상단 옵션 바 (저장 날짜 · 검색 엔진 · 자동 저장) ──
    col_d, col_mode, col_auto = st.columns([1.4, 2.2, 1.2])
    with col_d:
        selected_date = st.date_input("📅 저장할 날짜", value=st.session_state.ar_lookup_date, key="ar_date_picker")
        st.session_state.ar_lookup_date = selected_date
        date_str = selected_date.strftime("%Y-%m-%d")

    with col_mode:
        lookup_mode_label = st.selectbox(
            "⚡ 검색 엔진",
            ["🤖 빠른 AI 사전 (~1.4초)", "⚡ 초고속 무료 사전 (~0.3초·0토큰)"],
            key="ar_lookup_mode_select",
        )
        lookup_mode = "fast_dict" if "무료 사전" in lookup_mode_label else "ai"

    with col_auto:
        st.markdown("<div style='margin-top: 26px;'></div>", unsafe_allow_html=True)
        auto_save = st.toggle("⚡ 자동 저장", value=True, key="ar_auto_save_toggle")

    # ── 메인 단어 검색 폼 ──
    with st.form("ar_single_lookup_form", clear_on_submit=True):
        col_w, col_btn = st.columns([4, 1.4])
        with col_w:
            word_input = st.text_input(
                "모르는 영어 단어 입력 (Enter로 바로 검색)",
                placeholder="AR 책에서 나온 모르는 단어나 표현을 입력하세요 (예: enormous, whispered, curious)",
                key="ar_word_input_box",
            )
        with col_btn:
            st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
            btn_label = "🔍 뜻 찾기 & 저장" if auto_save else "🔍 뜻 알려주기"
            submitted = st.form_submit_button(btn_label, type="primary", use_container_width=True)

        with st.expander("📝 책 속 문장이나 페이지 메모 함께 입력하기 (선택)"):
            col_ctx, col_memo = st.columns([2, 1])
            with col_ctx:
                context_sentence = st.text_input(
                    "책에 나온 문장 (비워두면 AI가 쉬운 예문을 만들어 줘요)",
                    placeholder="예: An enormous dragon appeared in the sky.",
                    key="ar_context_input",
                )
            with col_memo:
                memo_input = st.text_input(
                    "페이지 / 메모",
                    placeholder="예: p.24, Ch.3",
                    key="ar_memo_input",
                )

    if submitted:
        cleaned_word = word_input.strip()
        if not cleaned_word:
            st.warning("영어 단어를 입력해 주세요.")
        elif utils.is_sentence_input(cleaned_word):
            # 문장을 입력한 경우 문장 자체를 단어로 저장하지 않고, 문장 속 단어·숙어를 분석하여 선택 저장하도록 안내
            api_key = config_manager.get_gemini_api_key()
            t0 = time.perf_counter()
            with st.spinner("📖 문장이 입력되어 핵심 단어와 숙어를 분석하는 중..."):
                sent_res = utils.analyze_ar_sentence(cleaned_word, api_key=api_key, book_title=book_title.strip())
            elapsed = round(time.perf_counter() - t0, 2)
            if sent_res:
                st.session_state.ar_last_lookup = None
                st.session_state.ar_inline_sentence = {"result": sent_res, "elapsed": elapsed, "date": date_str}
                st.session_state.ar_last_sentence = {"result": sent_res, "elapsed": elapsed, "date": date_str}
                st.toast("📖 문장에서 단어와 숙어를 추출했어요! 저장할 항목을 선택해 주세요.", icon="✨")
                st.rerun()
        else:
            st.session_state.ar_inline_sentence = None
            api_key = config_manager.get_gemini_api_key()
            t0 = time.perf_counter()
            with st.spinner(f"🔍 '{cleaned_word}'의 뜻을 찾고 있어요..."):
                lookup_res = utils.lookup_ar_word_meaning(
                    cleaned_word,
                    api_key=api_key,
                    book_title=book_title.strip(),
                    context_sentence=context_sentence.strip(),
                    mode=lookup_mode,
                )
            elapsed = round(time.perf_counter() - t0, 2)

            if lookup_res:
                lookup_res["book_title"] = book_title.strip()
                lookup_res["memo"] = memo_input.strip()
                prev_matches = db.find_word_in_ar_vocab(cleaned_word, exclude_date=date_str)

                saved_status = None
                saved_entry = None
                if auto_save and lookup_res.get("meaning"):
                    is_new, saved_entry, saved_status = db.add_ar_vocab_entry(date_str, lookup_res)

                st.session_state.ar_last_lookup = {
                    "date": date_str,
                    "result": saved_entry if saved_entry else lookup_res,
                    "saved_status": saved_status,
                    "prev_matches": prev_matches,
                    "elapsed": elapsed,
                }
                if saved_status == "added":
                    st.toast(f"✅ '{lookup_res['word']}' 뜻을 찾고 {date_str} 단어장에 저장했어요!", icon="📚")
                elif saved_status == "updated":
                    st.toast(f"🔄 '{lookup_res['word']}'는 {date_str}에 이미 있어 최신 뜻으로 업데이트했어요!", icon="✨")
                st.rerun()

    # ── 단일 입력창에 문장이 입력된 경우: 단어/숙어 선택 저장 뷰 바로 표시 ──
    inline_sent = st.session_state.get("ar_inline_sentence")
    if inline_sent and inline_sent.get("result"):
        st.info("💡 문장이 입력되어 **문장 자체는 저장하지 않고**, 문장 속 **단어와 숙어**만 골라 저장할 수 있게 분석했어요!")
        _render_sentence_result_panel(inline_sent, book_title, key_prefix="inline_sent", state_key="ar_inline_sentence")

    # ── 최근 검색된 단어 뜻 결과 카드 ──
    last_lookup = st.session_state.get("ar_last_lookup")
    if last_lookup and last_lookup.get("result"):
        res = last_lookup["result"]
        res_date = last_lookup.get("date", date_str)
        saved_status = last_lookup.get("saved_status")
        prev_matches = last_lookup.get("prev_matches", [])
        elapsed_sec = last_lookup.get("elapsed")

        st.markdown(f'<div class="ar-dict-card">{_render_dict_card_html(res)}</div>', unsafe_allow_html=True)
        if elapsed_sec is not None:
            src_name = res.get("source", "")
            src_label = (
                "캐시 재사용 (0토큰)" if src_name == "cache"
                else "무료 사전 (0토큰)" if src_name == "fast_dict"
                else src_name
            )
            st.caption(f"⚡ 조회 시간: {elapsed_sec:.2f}초 · 출처: {src_label}")

        if res.get("fallback_note"):
            st.info(f"ℹ️ {res['fallback_note']}")

        if prev_matches:
            prev_dates = ", ".join(m["date"] for m in prev_matches[:5])
            st.info(f"🔁 **다시 만난 단어예요!** 이전에도 찾아본 기록이 있어요: **{prev_dates}** (총 {len(prev_matches)}회)")

        col_act1, col_act2, col_act3, col_act4 = st.columns([1.4, 1.4, 1.8, 1.0])
        with col_act1:
            if st.button("🔊 단어 발음 듣기", key="ar_last_tts_word", use_container_width=True):
                _speak_tts(res.get("word", ""))
        with col_act2:
            if res.get("example"):
                if st.button("🔊 예문 듣기", key="ar_last_tts_ex", use_container_width=True):
                    _speak_tts(res.get("example", ""))
        with col_act3:
            if saved_status in ("added", "updated"):
                label_txt = f"✅ {res_date} 단어장에 저장됨" if saved_status == "added" else f"🔄 {res_date} 단어장 업데이트됨"
                st.success(label_txt)
            else:
                if st.button(f"💾 {res_date} 단어장에 저장하기", type="primary", key="ar_manual_save_last", use_container_width=True):
                    _, saved_entry, st_code = db.add_ar_vocab_entry(res_date, res)
                    st.session_state.ar_last_lookup["result"] = saved_entry
                    st.session_state.ar_last_lookup["saved_status"] = st_code
                    st.toast(f"💾 '{res['word']}' 저장 완료!", icon="✅")
                    st.rerun()
        with col_act4:
            if st.button("✖️ 닫기", key="ar_close_last_card", use_container_width=True):
                st.session_state.ar_last_lookup = None
                st.rerun()

        # 자동 검색 실패 또는 뜻 직접 보완이 필요할 때 바로 편집 가능
        if saved_status is None or res.get("source") == "manual":
            with st.expander("✏️ 뜻 / 예문 직접 수정해서 저장하기", expanded=(res.get("source") == "manual")):
                with st.form("ar_manual_override_form"):
                    ov_meaning = st.text_input("한국어 뜻", value=res.get("meaning", ""))
                    ov_explain = st.text_input("쉬운 설명", value=res.get("easy_explanation", ""))
                    ov_example = st.text_input("영어 예문", value=res.get("example", ""))
                    ov_example_ko = st.text_input("예문 해석", value=res.get("example_ko", ""))
                    ov_memo = st.text_input("메모", value=res.get("memo", ""))
                    if st.form_submit_button("💾 수정한 내용으로 저장", type="primary", use_container_width=True):
                        updated_obj = dict(res)
                        updated_obj.update({
                            "meaning": ov_meaning.strip(),
                            "easy_explanation": ov_explain.strip(),
                            "example": ov_example.strip(),
                            "example_ko": ov_example_ko.strip(),
                            "memo": ov_memo.strip(),
                            "book_title": book_title.strip(),
                        })
                        _, saved_entry, st_code = db.add_ar_vocab_entry(res_date, updated_obj)
                        st.session_state.ar_last_lookup["result"] = saved_entry
                        st.session_state.ar_last_lookup["saved_status"] = st_code
                        st.toast("✅ 수정 후 저장되었습니다!", icon="💾")
                        st.rerun()

    # ── 여러 단어 한꺼번에 입력하기 ──
    with st.expander("📋 여러 단어 한꺼번에 찾아서 저장하기 (챕터 읽고 한 번에 정리할 때)"):
        st.caption("단어를 줄바꿈이나 쉼표(,)로 구분해서 입력하면 AI가 모든 단어의 뜻을 한꺼번에 찾아 날짜별 단어장에 저장해 줍니다.")
        with st.form("ar_batch_lookup_form", clear_on_submit=True):
            batch_raw = st.text_area(
                "단어 목록",
                placeholder="enormous\nwhispered\ncurious\nadventure",
                height=110,
                key="ar_batch_textarea",
            )
            batch_submit = st.form_submit_button(
                f"🚀 입력한 단어 모두 뜻 찾아서 {date_str}에 저장하기",
                type="primary",
                use_container_width=True,
            )

        if batch_submit:
            raw_tokens = [tok.strip() for tok in re.split(r"[\n,;]+", batch_raw) if tok.strip()]
            if not raw_tokens:
                st.warning("단어를 1개 이상 입력해 주세요.")
            else:
                api_key = config_manager.get_gemini_api_key()
                with st.spinner(f"🤖 {len(raw_tokens)}개 단어의 뜻을 한꺼번에 찾는 중..."):
                    batch_results = utils.lookup_ar_words_batch(raw_tokens, api_key=api_key, book_title=book_title.strip(), mode=lookup_mode)
                added_cnt = 0
                updated_cnt = 0
                for item in batch_results:
                    if not item:
                        continue
                    item["book_title"] = book_title.strip()
                    _, _, status = db.add_ar_vocab_entry(date_str, item)
                    if status == "added":
                        added_cnt += 1
                    elif status == "updated":
                        updated_cnt += 1
                st.success(f"🎉 {date_str} 단어장에 새 단어 {added_cnt}개 추가 (업데이트 {updated_cnt}개) 완료!")
                st.rerun()

    # ── 선택한 날짜의 단어 목록 빠른 미리보기 ──
    st.markdown("---")
    today_entries = db.load_ar_vocab(date_str)
    only_cur_book = False
    if book_title:
        col_hd, col_flt = st.columns([3.5, 1.5])
        with col_hd:
            book_cnt = sum(1 for x in today_entries if str(x.get("book_title", "")).strip().lower() == book_title.lower())
            st.subheader(f"📝 {date_str} 기록된 단어 (총 {len(today_entries)}개 · 이 책 {book_cnt}개)")
        with col_flt:
            st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
            only_cur_book = st.toggle("📘 이 책 단어만 보기", value=False, key="ar_lookup_only_cur_book")
    else:
        st.subheader(f"📝 {date_str} 기록된 단어 ({len(today_entries)}개)")

    shown_entries = (
        [x for x in today_entries if str(x.get("book_title", "")).strip().lower() == book_title.lower()]
        if (book_title and only_cur_book)
        else today_entries
    )
    if not shown_entries:
        st.info(
            f"{date_str}에 '{book_title}'로 저장된 단어가 아직 없어요. 위 입력창에 모르는 단어를 입력해 보세요!"
            if (book_title and only_cur_book)
            else f"{date_str}에 아직 저장된 AR 단어가 없어요. 위 입력창에 모르는 단어를 입력해 보세요!"
        )
    else:
        for idx, item in enumerate(shown_entries):
            eid = item.get("id", f"idx_{idx}")
            is_mem = bool(item.get("memorized", False))
            card_cls = "ar-word-card memorized" if is_mem else "ar-word-card"
            col_c, col_btns = st.columns([5.2, 1.3])
            with col_c:
                st.markdown(f'<div class="{card_cls}">{_render_dict_card_html(item)}</div>', unsafe_allow_html=True)
            with col_btns:
                st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
                if st.button("🔊 발음", key=f"q_tts_{date_str}_{eid}", use_container_width=True):
                    _speak_tts(item.get("word", ""))
                mem_label = "✅ 외웠음" if is_mem else "⬜ 외우기"
                if st.button(mem_label, key=f"q_mem_{date_str}_{eid}", use_container_width=True):
                    db.toggle_ar_vocab_memorized(date_str, eid)
                    st.rerun()
                if st.button("🗑️ 삭제", key=f"q_del_{date_str}_{eid}", use_container_width=True):
                    db.delete_ar_vocab_entry(date_str, eid)
                    st.toast(f"'{item.get('word')}' 삭제됨", icon="🗑️")
                    st.rerun()


def _render_tab_by_date():
    dates = db.get_ar_vocab_dates()
    if not dates:
        st.info("아직 날짜별로 저장된 AR 단어가 없습니다. 먼저 **1️⃣ 책 선택** → **2️⃣ 단어 · 문장 찾기**에서 단어를 추가해 보세요!")
        return

    if "ar_manage_date" not in st.session_state or st.session_state.ar_manage_date not in dates:
        st.session_state.ar_manage_date = dates[0]

    # ── 달력으로 날짜 선택 (선택적 펼침) ──
    with st.expander("📆 달력으로 AR 독서 기록 한눈에 보기"):
        try:
            from streamlit_calendar import calendar

            events = []
            for d in dates:
                d_items = db.load_ar_vocab(d)
                d_books = db.get_ar_reading_books(d)
                mem_cnt = sum(1 for x in d_items if x.get("memorized"))
                all_done = len(d_items) > 0 and mem_cnt == len(d_items)
                ev_title = (
                    f"📚 {len(d_items)}단어" + (" ✅" if all_done else "")
                    if d_items
                    else f"📘 {d_books[0][:12]}" if d_books else "📘 독서 기록"
                )
                events.append({
                    "title": ev_title,
                    "start": d,
                    "end": d,
                    "backgroundColor": "#10b981" if all_done else ("#0284c7" if d_items else "#f59e0b"),
                    "borderColor": "#059669" if all_done else ("#0369a1" if d_items else "#d97706"),
                    "textColor": "#ffffff",
                })

            cal_res = calendar(
                events=events,
                options={
                    "timeZone": "Asia/Seoul",
                    "initialDate": st.session_state.ar_manage_date,
                    "selectable": True,
                    "headerToolbar": {"left": "prev,next today", "center": "title", "right": ""},
                    "height": 440,
                },
                key="ar_vocab_calendar",
            )
            clicked_d = None
            if isinstance(cal_res, dict):
                if cal_res.get("callback") == "eventClick":
                    clicked_d = cal_res["eventClick"].get("event", {}).get("start", "")[:10]
                elif cal_res.get("callback") == "dateClick":
                    clicked_d = cal_res["dateClick"].get("dateStr", cal_res["dateClick"].get("date", ""))[:10]
            if clicked_d and clicked_d in dates and clicked_d != st.session_state.ar_manage_date:
                st.session_state.ar_manage_date = clicked_d
                st.rerun()
        except Exception as e:
            st.warning(f"달력 표시 오류: {e}")

    # ── 날짜 네비게이션 바 ──
    cur_idx = dates.index(st.session_state.ar_manage_date)

    def _fmt_date(d):
        items = db.load_ar_vocab(d)
        reg_books = db.get_ar_reading_books(d)
        word_books = [x.get("book_title", "").strip() for x in items if x.get("book_title", "").strip()]
        books = list(dict.fromkeys(reg_books + word_books))
        book_str = f" · 📘 {books[0]}" + (f" 외 {len(books)-1}" if len(books) > 1 else "") if books else ""
        mem_cnt = sum(1 for x in items if x.get("memorized"))
        return f"📅 {d} ({len(items)}단어 · 암기 {mem_cnt}/{len(items)}{book_str})"

    col_prev, col_sel, col_next = st.columns([1.1, 4.0, 1.1])
    with col_prev:
        # dates is sorted newest first -> older date is cur_idx + 1
        if st.button("◀ 이전 날짜", disabled=(cur_idx >= len(dates) - 1), use_container_width=True, key="ar_prev_date"):
            st.session_state.ar_manage_date = dates[cur_idx + 1]
            st.rerun()
    with col_sel:
        picked = st.selectbox(
            "날짜 선택",
            dates,
            index=cur_idx,
            format_func=_fmt_date,
            label_visibility="collapsed",
            key="ar_manage_date_select",
        )
        if picked != st.session_state.ar_manage_date:
            st.session_state.ar_manage_date = picked
            st.rerun()
    with col_next:
        if st.button("다음 날짜 ▶", disabled=(cur_idx <= 0), use_container_width=True, key="ar_next_date"):
            st.session_state.ar_manage_date = dates[cur_idx - 1]
            st.rerun()

    sel_date = st.session_state.ar_manage_date
    entries = db.load_ar_vocab(sel_date)
    reg_books_on_date = db.get_ar_reading_books(sel_date)
    word_books_on_date = [x.get("book_title", "").strip() for x in entries if x.get("book_title", "").strip()]
    books_on_date = list(dict.fromkeys(reg_books_on_date + word_books_on_date))

    if books_on_date:
        st.info(f"📘 **{sel_date} 읽은 AR 책:** " + " · ".join(f"**{b}**" for b in books_on_date))

    # ── 필터 & 보기 옵션 ──
    col_f1, col_f2, col_f3, col_f4 = st.columns([1.4, 1.6, 1.4, 1.6])
    with col_f1:
        status_filter = st.selectbox("암기 상태", ["전체", "📌 외우는 중", "✅ 암기 완료"], key="ar_date_status_filter")
    with col_f2:
        book_filter = st.selectbox("AR 책 필터", ["전체 책"] + books_on_date, key="ar_date_book_filter")
    with col_f3:
        view_mode = st.selectbox("보기 방식", ["🃏 카드 보기", "📝 표로 일괄 편집"], key="ar_date_view_mode")
    with col_f4:
        st.markdown("<div style='margin-top: 26px;'></div>", unsafe_allow_html=True)
        hide_meaning = st.toggle("🙈 뜻 가리기 (셀프 테스트)", value=False, key="ar_hide_meaning_toggle")

    filtered = []
    for item in entries:
        if status_filter == "📌 외우는 중" and item.get("memorized"):
            continue
        if status_filter == "✅ 암기 완료" and not item.get("memorized"):
            continue
        if book_filter != "전체 책" and item.get("book_title", "").strip() != book_filter:
            continue
        filtered.append(item)

    if view_mode == "🃏 카드 보기":
        if not filtered:
            st.info("조건에 맞는 단어가 없습니다.")
        else:
            for idx, item in enumerate(filtered):
                eid = item.get("id", f"d_{idx}")
                is_mem = bool(item.get("memorized", False))
                card_cls = "ar-word-card memorized" if is_mem else "ar-word-card"

                col_card, col_side = st.columns([5.0, 1.5])
                with col_card:
                    st.markdown(
                        f'<div class="{card_cls}">{_render_dict_card_html(item, hide_meaning=hide_meaning)}</div>',
                        unsafe_allow_html=True,
                    )
                    if hide_meaning:
                        with st.expander(f"👀 '{item.get('word')}' 뜻 살짝 보기"):
                            st.markdown(f"**뜻:** {item.get('meaning', '')}")
                            if item.get("easy_explanation"):
                                st.caption(f"💡 {item.get('easy_explanation')}")
                            if item.get("example"):
                                st.write(f"📖 {item.get('example')}")
                                if item.get("example_ko"):
                                    st.caption(item.get("example_ko"))
                with col_side:
                    st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
                    if st.button("🔊 발음", key=f"d_tts_{sel_date}_{eid}", use_container_width=True):
                        _speak_tts(item.get("word", ""))
                    if st.button("✅ 암기 완료" if not is_mem else "🔄 다시 외우기", key=f"d_mem_{sel_date}_{eid}", use_container_width=True):
                        db.toggle_ar_vocab_memorized(sel_date, eid)
                        st.rerun()
                    if st.button("🗑️ 삭제", key=f"d_del_{sel_date}_{eid}", use_container_width=True):
                        db.delete_ar_vocab_entry(sel_date, eid)
                        st.toast(f"'{item.get('word')}' 삭제 완료", icon="🗑️")
                        st.rerun()

                with st.expander(f"✏️ '{item.get('word')}' 수정하기"):
                    with st.form(f"ar_edit_form_{sel_date}_{eid}"):
                        ec1, ec2, ec3 = st.columns([1.2, 1.8, 1.2])
                        with ec1:
                            e_word = st.text_input("영어 단어", value=item.get("word", ""))
                            e_pos = st.text_input("품사", value=item.get("part_of_speech", ""))
                        with ec2:
                            e_meaning = st.text_input("한국어 뜻", value=item.get("meaning", ""))
                            e_book = st.text_input("AR 책 제목", value=item.get("book_title", ""))
                        with ec3:
                            e_pron = st.text_input("발음", value=item.get("pronunciation", ""))
                            e_memo = st.text_input("메모", value=item.get("memo", ""))
                        e_explain = st.text_input("쉬운 설명", value=item.get("easy_explanation", ""))
                        e_example = st.text_input("예문", value=item.get("example", ""))
                        e_example_ko = st.text_input("예문 해석", value=item.get("example_ko", ""))
                        if st.form_submit_button("💾 수정 저장", type="primary", use_container_width=True):
                            db.update_ar_vocab_entry(
                                sel_date,
                                eid,
                                {
                                    "word": e_word.strip(),
                                    "part_of_speech": e_pos.strip(),
                                    "meaning": e_meaning.strip(),
                                    "book_title": e_book.strip(),
                                    "pronunciation": e_pron.strip(),
                                    "memo": e_memo.strip(),
                                    "easy_explanation": e_explain.strip(),
                                    "example": e_example.strip(),
                                    "example_ko": e_example_ko.strip(),
                                },
                            )
                            st.toast("✅ 수정되었습니다!", icon="💾")
                            st.rerun()

    else:
        # ── 표로 일괄 편집 ──
        st.caption("표에서 단어, 뜻, 예문, 책 제목, 메모, 암기 여부를 직접 수정하거나 행을 삭제한 뒤 '변경사항 저장'을 눌러주세요.")
        table_rows = []
        for item in entries:
            table_rows.append({
                "id": item.get("id", ""),
                "word": item.get("word", ""),
                "meaning": item.get("meaning", ""),
                "part_of_speech": item.get("part_of_speech", ""),
                "book_title": item.get("book_title", ""),
                "example": item.get("example", ""),
                "memo": item.get("memo", ""),
                "memorized": bool(item.get("memorized", False)),
            })
        df = pd.DataFrame(table_rows)
        edited_df = st.data_editor(
            df,
            use_container_width=True,
            num_rows="dynamic",
            column_config={
                "id": None,
                "word": st.column_config.TextColumn("영어 단어", required=True),
                "meaning": st.column_config.TextColumn("한국어 뜻"),
                "part_of_speech": st.column_config.TextColumn("품사", width="small"),
                "book_title": st.column_config.TextColumn("AR 책 제목"),
                "example": st.column_config.TextColumn("예문"),
                "memo": st.column_config.TextColumn("메모"),
                "memorized": st.column_config.CheckboxColumn("암기 완료", width="small"),
            },
            key=f"ar_table_editor_{sel_date}",
        )
        if st.button("💾 변경사항 저장", type="primary", key=f"ar_save_table_{sel_date}"):
            orig_map = {item.get("id"): item for item in entries}
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            new_entries = []
            for r_idx, row in edited_df.iterrows():
                w = str(row.get("word") or "").strip()
                if not w or w.lower() == "nan":
                    continue
                rid = str(row.get("id") or "").strip()
                base = dict(orig_map.get(rid, {}))
                if not base:
                    base = {
                        "id": f"ar_{int(datetime.now().timestamp() * 1000)}_{r_idx}",
                        "base_form": w,
                        "pronunciation": "",
                        "easy_explanation": "",
                        "example_ko": "",
                        "synonyms": [],
                        "source": "manual",
                        "created_at": now_str,
                    }
                base.update({
                    "word": w,
                    "meaning": "" if pd.isna(row.get("meaning")) else str(row.get("meaning")).strip(),
                    "part_of_speech": "" if pd.isna(row.get("part_of_speech")) else str(row.get("part_of_speech")).strip(),
                    "book_title": "" if pd.isna(row.get("book_title")) else str(row.get("book_title")).strip(),
                    "example": "" if pd.isna(row.get("example")) else str(row.get("example")).strip(),
                    "memo": "" if pd.isna(row.get("memo")) else str(row.get("memo")).strip(),
                    "memorized": bool(row.get("memorized")) if not pd.isna(row.get("memorized")) else False,
                    "updated_at": now_str,
                })
                new_entries.append(base)
            db.save_ar_vocab(sel_date, new_entries)
            st.toast("✅ 표 변경사항이 저장되었습니다!", icon="💾")
            st.rerun()

    # ── 날짜별 도구 (엑셀 내보내기 / 시험지로 보내기 / 날짜 삭제) ──
    st.markdown("---")
    col_t1, col_t2, col_t3 = st.columns([1.8, 2.2, 1.4])
    with col_t1:
        records_for_xl = [dict(x, date=sel_date) for x in entries]
        xl_bytes = utils.create_ar_vocab_excel(records_for_xl)
        st.download_button(
            label=f"📥 {sel_date} 엑셀 다운로드",
            data=xl_bytes,
            file_name=f"AR_단어장_{sel_date}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    with col_t2:
        if st.button("🎓 PANGO 단어 공부/시험지로 보내기", use_container_width=True, key=f"ar_send_test_{sel_date}"):
            existing_test = db.load_test_data(sel_date)
            existing_words = {str(x.get("word", "")).strip().lower() for x in existing_test}
            to_add = []
            for item in entries:
                w = str(item.get("word", "")).strip()
                if not w or w.lower() in existing_words:
                    continue
                ex = item.get("example", "").strip() or f"I learned the word '{w}' while reading my AR book."
                to_add.append({
                    "word": w,
                    "meaning": item.get("meaning", "").strip(),
                    "example": ex,
                })
            if not to_add:
                st.info(f"이미 {sel_date} PANGO 시험 데이터에 모든 단어가 등록되어 있습니다.")
            else:
                api_key = config_manager.get_gemini_api_key()
                with st.spinner("PANGO 학습 힌트와 함께 시험지로 내보내는 중..."):
                    enriched = utils.fetch_word_details_with_gemini(to_add, api_key)
                db.save_test_data(sel_date, existing_test + enriched)
                meta = db.get_test_metadata(sel_date)
                if not meta.get("scope"):
                    scope_label = f"AR 단어 ({books_on_date[0]})" if books_on_date else "AR 독서 단어"
                    db.save_test_metadata(sel_date, {"scope": scope_label})
                st.success(f"🎉 {sel_date} PANGO 공부방/시험지에 {len(enriched)}개 단어를 보냈어요!")
    with col_t3:
        confirm_key = f"ar_del_date_confirm_{sel_date}"
        if not st.session_state.get(confirm_key):
            if st.button("🗑️ 이 날짜 전체 삭제", use_container_width=True, key=f"ar_del_date_btn_{sel_date}"):
                st.session_state[confirm_key] = True
                st.rerun()
        else:
            if st.button("⚠️ 정말 삭제할까요?", type="primary", use_container_width=True, key=f"ar_del_date_yes_{sel_date}"):
                db.delete_ar_vocab_date(sel_date)
                st.session_state[confirm_key] = False
                st.session_state.pop("ar_manage_date", None)
                st.toast(f"🗑️ {sel_date} AR 단어장이 삭제되었습니다.", icon="✅")
                st.rerun()


def _render_tab_all_archive():
    all_records = db.get_all_ar_vocab()
    if not all_records:
        st.info("아직 누적된 AR 단어가 없습니다. **2️⃣ 단어 · 문장 찾기**에서 첫 단어를 기록해 보세요!")
        return

    all_books = db.get_ar_vocab_books()
    col_s, col_b, col_m, col_p = st.columns([2.2, 1.5, 1.2, 1.1])
    with col_s:
        query = st.text_input("🔎 단어 / 뜻 / 예문 / 메모 검색", placeholder="검색어 입력...", key="ar_all_search")
    with col_b:
        sel_book = st.selectbox("📘 AR 책별 필터", ["전체 책"] + all_books, key="ar_all_book_filter")
    with col_m:
        sel_mem = st.selectbox("암기 상태", ["전체", "📌 외우는 중", "✅ 암기 완료"], key="ar_all_mem_filter")
    with col_p:
        sel_period = st.selectbox("기간", ["전체 기간", "최근 7일", "최근 30일"], key="ar_all_period_filter")

    cutoff = None
    if sel_period == "최근 7일":
        cutoff = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    elif sel_period == "최근 30일":
        cutoff = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")

    q_low = query.strip().lower()
    filtered = []
    for rec in all_records:
        if cutoff and rec.get("date", "") < cutoff:
            continue
        if sel_book != "전체 책" and rec.get("book_title", "").strip() != sel_book:
            continue
        if sel_mem == "📌 외우는 중" and rec.get("memorized"):
            continue
        if sel_mem == "✅ 암기 완료" and not rec.get("memorized"):
            continue
        if q_low:
            haystack = " ".join([
                str(rec.get("word", "")),
                str(rec.get("base_form", "")),
                str(rec.get("meaning", "")),
                str(rec.get("easy_explanation", "")),
                str(rec.get("example", "")),
                str(rec.get("book_title", "")),
                str(rec.get("memo", "")),
            ]).lower()
            if q_low not in haystack:
                continue
        filtered.append(rec)

    col_cnt, col_dl = st.columns([3.5, 1.5])
    with col_cnt:
        st.markdown(f"총 **{len(filtered)}개**의 단어가 검색되었습니다.")
    with col_dl:
        if filtered:
            xl_all = utils.create_ar_vocab_excel(filtered)
            st.download_button(
                "📥 검색 결과 엑셀 다운로드",
                data=xl_all,
                file_name=f"AR_전체단어장_{datetime.now().strftime('%Y-%m-%d')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

    if not filtered:
        st.info("검색 조건에 해당하는 단어가 없습니다.")
        return

    # 날짜별로 깔끔하게 그룹핑하여 표시
    grouped = {}
    for rec in filtered:
        d = rec.get("date", "날짜 없음")
        grouped.setdefault(d, []).append(rec)

    for d, items in grouped.items():
        st.markdown(f"#### 📅 {d} ({len(items)}단어)")
        for idx, item in enumerate(items):
            eid = item.get("id", f"all_{idx}")
            is_mem = bool(item.get("memorized", False))
            card_cls = "ar-word-card memorized" if is_mem else "ar-word-card"
            col_c, col_b2 = st.columns([5.3, 1.2])
            with col_c:
                st.markdown(f'<div class="{card_cls}">{_render_dict_card_html(item)}</div>', unsafe_allow_html=True)
            with col_b2:
                st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
                if st.button("🔊 발음", key=f"all_tts_{d}_{eid}", use_container_width=True):
                    _speak_tts(item.get("word", ""))
                if st.button("✅ 외웠음" if is_mem else "⬜ 외우기", key=f"all_mem_{d}_{eid}", use_container_width=True):
                    db.toggle_ar_vocab_memorized(d, eid)
                    st.rerun()


def _render_tab_flashcard():
    all_records = db.get_all_ar_vocab()
    if not all_records:
        st.info("복습할 AR 단어가 아직 없어요. 먼저 모르는 단어를 단어장에 추가해 보세요!")
        return

    dates = db.get_ar_vocab_dates()
    books = db.get_ar_vocab_books()

    if not st.session_state.get("ar_fc_active", False):
        st.subheader("🃏 AR 단어 플래시카드 복습")
        st.caption("영어 단어를 보고 뜻을 떠올린 뒤 카드를 뒤집어 확인해 보세요! '외웠어요'를 누르면 단어장에 암기 완료가 자동 반영됩니다.")

        scope = st.radio(
            "복습 범위 선택",
            ["📌 아직 못 외운 단어 전체", "📅 특정 날짜 단어", "🗓️ 최근 7일 단어", "📘 특정 AR 책 단어"],
            horizontal=True,
            key="ar_fc_scope",
        )

        pool = []
        if scope == "📌 아직 못 외운 단어 전체":
            pool = [r for r in all_records if not r.get("memorized")]
        elif scope == "📅 특정 날짜 단어":
            sel_d = st.selectbox("날짜 선택", dates, key="ar_fc_date")
            pool = [dict(x, date=sel_d) for x in db.load_ar_vocab(sel_d)]
        elif scope == "🗓️ 최근 7일 단어":
            cutoff = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
            pool = [r for r in all_records if r.get("date", "") >= cutoff]
        elif scope == "📘 특정 AR 책 단어":
            if not books:
                st.warning("책 제목이 기록된 단어가 아직 없습니다.")
            else:
                sel_bk = st.selectbox("AR 책 선택", books, key="ar_fc_book")
                pool = [r for r in all_records if r.get("book_title", "").strip() == sel_bk]

        col_opt1, col_opt2 = st.columns([2, 2])
        with col_opt1:
            shuffle_on = st.checkbox("🔀 단어 순서 섞기", value=True, key="ar_fc_shuffle")
        with col_opt2:
            st.markdown(f"<div style='margin-top:8px;font-weight:700;color:#0369a1;'>복습 대상: {len(pool)}단어</div>", unsafe_allow_html=True)

        if st.button("🚀 플래시카드 시작하기", type="primary", disabled=(len(pool) == 0), use_container_width=True, key="ar_fc_start"):
            deck = list(pool)
            if shuffle_on:
                random.shuffle(deck)
            st.session_state.ar_fc_deck = deck
            st.session_state.ar_fc_idx = 0
            st.session_state.ar_fc_flipped = False
            st.session_state.ar_fc_known = []
            st.session_state.ar_fc_retry = []
            st.session_state.ar_fc_active = True
            st.rerun()
        return

    # ── 플래시카드 진행 중 ──
    deck = st.session_state.get("ar_fc_deck", [])
    idx = st.session_state.get("ar_fc_idx", 0)
    total = len(deck)

    col_back, col_prog = st.columns([1.3, 4.7])
    with col_back:
        if st.button("⬅️ 범위 다시 선택", use_container_width=True, key="ar_fc_exit"):
            st.session_state.ar_fc_active = False
            st.rerun()
    with col_prog:
        if total > 0:
            st.progress(min(idx, total) / total)

    if idx >= total:
        known_cnt = len(st.session_state.get("ar_fc_known", []))
        retry_list = st.session_state.get("ar_fc_retry", [])
        st.success(f"🎉 플래시카드 복습 완료! 총 {total}단어 중 **{known_cnt}개**를 외웠어요!")
        if retry_list:
            st.markdown("##### 🔁 한 번 더 보면 좋을 단어")
            for r in retry_list:
                st.markdown(f"- **{r.get('word')}** : {r.get('meaning')}")
        c1, c2 = st.columns(2)
        with c1:
            if retry_list:
                if st.button(f"🔁 헷갈린 {len(retry_list)}단어만 다시 복습", type="primary", use_container_width=True, key="ar_fc_retry_btn"):
                    st.session_state.ar_fc_deck = list(retry_list)
                    st.session_state.ar_fc_idx = 0
                    st.session_state.ar_fc_flipped = False
                    st.session_state.ar_fc_known = []
                    st.session_state.ar_fc_retry = []
                    st.rerun()
        with c2:
            if st.button("🏠 복습 메뉴로 돌아가기", use_container_width=True, key="ar_fc_done_btn"):
                st.session_state.ar_fc_active = False
                st.rerun()
        return

    card = deck[idx]
    word = card.get("word", "")
    pron = card.get("pronunciation", "")
    pos = card.get("part_of_speech", "")
    book_t = card.get("book_title", "")
    flipped = st.session_state.get("ar_fc_flipped", False)

    st.markdown(f"<p style='text-align:center;color:#64748b;font-weight:700;'>카드 {idx + 1} / {total} ({card.get('date', '')})</p>", unsafe_allow_html=True)

    if not flipped:
        sub_bits = []
        if pos:
            sub_bits.append(f'<span class="ar-pos-badge">{_esc(pos)}</span>')
        if book_t:
            sub_bits.append(f'<span class="ar-book-badge">📘 {_esc(book_t)}</span>')
        st.markdown(
            f"""
            <div class="ar-flashcard ar-flashcard-front">
                <div style="margin-bottom:10px;">{" ".join(sub_bits)}</div>
                <div style="font-size:3rem;font-weight:900;color:#1e3a8a;letter-spacing:0.5px;">{_esc(word)}</div>
                <div style="font-size:1.1rem;color:#475569;margin-top:8px;">{_esc(pron)}</div>
                <div style="font-size:0.95rem;color:#64748b;margin-top:18px;">이 단어의 뜻이 무엇일까요? 떠올린 뒤 카드를 뒤집어 보세요!</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c_tts, c_flip = st.columns([1.4, 2.6])
        with c_tts:
            if st.button("🔊 발음 듣기", use_container_width=True, key=f"ar_fc_tts_{idx}"):
                _speak_tts(word)
        with c_flip:
            if st.button("👀 카드 뒤집어 뜻 확인하기", type="primary", use_container_width=True, key=f"ar_fc_flip_{idx}"):
                st.session_state.ar_fc_flipped = True
                st.rerun()
    else:
        ex_html = ""
        if card.get("example"):
            ex_html = (
                f'<div style="margin-top:14px;background:rgba(255,255,255,0.75);padding:12px 18px;border-radius:14px;max-width:650px;">'
                f'<div style="font-size:1.05rem;font-weight:600;color:#1e293b;">📖 {_esc(card.get("example"))}</div>'
                f'<div style="font-size:0.9rem;color:#64748b;margin-top:4px;">{_esc(card.get("example_ko", ""))}</div>'
                f"</div>"
            )
        st.markdown(
            f"""
            <div class="ar-flashcard ar-flashcard-back">
                <div style="font-size:1.5rem;font-weight:800;color:#0f766e;">{_esc(word)} <span style="font-size:1rem;font-weight:500;color:#475569;">{_esc(pron)}</span></div>
                <div style="font-size:2.2rem;font-weight:900;color:#064e3b;margin:12px 0 6px 0;">{_esc(card.get("meaning", ""))}</div>
                <div style="font-size:1rem;color:#334155;max-width:620px;">{_esc(card.get("easy_explanation", ""))}</div>
                {ex_html}
            </div>
            """,
            unsafe_allow_html=True,
        )
        c_tts2, c_retry, c_know = st.columns([1.2, 1.9, 1.9])
        with c_tts2:
            if st.button("🔊 듣기", use_container_width=True, key=f"ar_fc_tts_back_{idx}"):
                _speak_tts(word)
        with c_retry:
            if st.button("🔁 아직 헷갈려요", use_container_width=True, key=f"ar_fc_not_yet_{idx}"):
                if card.get("date") and card.get("id"):
                    db.update_ar_vocab_entry(card["date"], card["id"], {"memorized": False})
                st.session_state.ar_fc_retry.append(card)
                st.session_state.ar_fc_idx += 1
                st.session_state.ar_fc_flipped = False
                st.rerun()
        with c_know:
            if st.button("✅ 완전히 외웠어요!", type="primary", use_container_width=True, key=f"ar_fc_known_{idx}"):
                if card.get("date") and card.get("id"):
                    db.update_ar_vocab_entry(card["date"], card["id"], {"memorized": True})
                st.session_state.ar_fc_known.append(card)
                st.session_state.ar_fc_idx += 1
                st.session_state.ar_fc_flipped = False
                st.rerun()


def _render_sentence_result_panel(sent_state, book_title, key_prefix="tab_sent", state_key="ar_last_sentence"):
    """문장 분석 결과를 표시하고, 문장이 아닌 '단어·숙어'만 날짜별 단어장에 선택/개별 저장합니다."""
    res = sent_state["result"]
    elapsed_sec = sent_state.get("elapsed")
    target_date = sent_state.get("date", datetime.now().strftime("%Y-%m-%d"))
    orig_sent = res.get("sentence", "")
    trans = res.get("translation", "")
    chunks = res.get("chunks", []) or []
    words = res.get("words", []) or []
    idioms = res.get("idioms", []) or []

    # 현재 날짜에 이미 저장된 단어/숙어 집합 (중복 표시용)
    saved_today_words = {
        str(x.get("word", "")).strip().lower()
        for x in db.load_ar_vocab(target_date)
    }

    chunks_html = ""
    if chunks:
        chip_items = "".join(
            f'<div class="ar-chunk-chip"><div class="ar-chunk-en">{_esc(c.get("en", ""))}</div>'
            f'<div class="ar-chunk-ko">{_esc(c.get("ko", ""))}</div></div>'
            for c in chunks
        )
        chunks_html = (
            '<div style="font-size:0.84rem;font-weight:700;color:#6d28d9;margin-top:6px;">✂️ 끊어 읽기 (직독직해)</div>'
            f'<div class="ar-chunk-wrap">{chip_items}</div>'
        )

    st.markdown(
        f"""
        <div class="ar-sent-card">
            <div class="ar-sent-en">📖 {_esc(orig_sent)}</div>
            <div class="ar-sent-ko">💬 {_esc(trans)}</div>
            {chunks_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

    if res.get("fallback_note"):
        st.info(f"ℹ️ {res['fallback_note']}")

    c_tts, c_meta, c_cls = st.columns([1.4, 3.2, 0.9])
    with c_tts:
        if st.button("🔊 전체 문장 듣기", key=f"{key_prefix}_tts_btn", use_container_width=True):
            _speak_tts(orig_sent)
    with c_meta:
        if elapsed_sec is not None:
            src = res.get("source", "")
            src_txt = "세션 캐시 (0토큰)" if src == "cache" else "무료 번역 (0토큰)" if src == "fast_dict" else src
            st.caption(f"⚡ 분석 시간: {elapsed_sec:.2f}초 · 출처: {src_txt} · 문장은 저장되지 않으며 선택한 단어/숙어만 저장됩니다")
    with c_cls:
        if st.button("✖️ 닫기", key=f"{key_prefix}_close_btn", use_container_width=True):
            st.session_state[state_key] = None
            st.rerun()

    selected_payloads = []
    sent_sig = str(abs(hash(orig_sent)) % 1000000)

    # ── 1) 숙어 · 관용 표현 영역 ──
    st.markdown("#### ✨ 이 문장의 숙어 · 구동사 · 표현")
    if not idioms:
        st.caption("이 문장에는 특별한 숙어나 구동사가 발견되지 않았습니다.")
    else:
        for i_idx, id_item in enumerate(idioms):
            expr = id_item.get("expression", "").strip()
            m_basic = id_item.get("meaning", "")
            m_ctx = id_item.get("in_sentence", "")
            already_saved = expr.lower() in saved_today_words

            col_chk, col_ic, col_ib = st.columns([0.4, 4.4, 1.4])
            with col_chk:
                st.markdown("<div style='margin-top: 18px;'></div>", unsafe_allow_html=True)
                checked = st.checkbox(
                    "선택",
                    value=(not already_saved),
                    key=f"{key_prefix}_chk_id_{sent_sig}_{i_idx}",
                    label_visibility="collapsed",
                )
            with col_ic:
                saved_badge = '<span class="ar-pos-badge" style="background:#dcfce7;color:#15803d;margin-left:6px;">✅ 저장됨</span>' if already_saved else ""
                ctx_line = (
                    f'<div style="font-size:0.92rem;color:#78350f;margin-top:4px;">👉 <b>문장 속 해석:</b> {_esc(m_ctx)}</div>'
                    if m_ctx and m_ctx != m_basic
                    else ""
                )
                st.markdown(
                    f"""
                    <div class="ar-idiom-card">
                        <div>
                            <span style="font-size:1.15rem;font-weight:900;color:#92400e;">{_esc(expr)}</span>
                            <span class="ar-pos-badge" style="background:#fde68a;color:#92400e;margin-left:6px;">숙어/표현</span>
                            {saved_badge}
                        </div>
                        <div style="font-size:1rem;font-weight:700;color:#1f2937;margin-top:4px;">뜻: {_esc(m_basic)}</div>
                        {ctx_line}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            payload_id = {
                "word": expr,
                "base_form": expr,
                "part_of_speech": "숙어",
                "meaning": m_basic or m_ctx,
                "easy_explanation": f"문장 속 해석: {m_ctx}" if m_ctx else "",
                "example": orig_sent,
                "example_ko": trans,
                "book_title": book_title.strip(),
                "source": res.get("source", "sentence"),
            }
            if checked and expr:
                selected_payloads.append(payload_id)
            with col_ib:
                st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
                if st.button("🔊 듣기", key=f"{key_prefix}_id_tts_{sent_sig}_{i_idx}", use_container_width=True):
                    _speak_tts(expr)
                if st.button("✅ 저장됨" if already_saved else "💾 숙어 저장", key=f"{key_prefix}_id_save_{sent_sig}_{i_idx}", type="secondary" if already_saved else "primary", use_container_width=True):
                    db.add_ar_vocab_entry(target_date, payload_id)
                    st.toast(f"✅ 숙어 '{expr}'을(를) {target_date} 단어장에 저장했어요!", icon="✨")
                    st.rerun()

    # ── 2) 핵심 단어 & 문맥 해석 영역 ──
    st.markdown(f"#### 🔤 핵심 단어 뜻 & 문장 속 해석 ({len(words)}개)")
    if not words:
        st.caption("추출된 핵심 단어가 없습니다.")
    else:
        for w_idx, w_item in enumerate(words):
            w_txt = w_item.get("word", "").strip()
            b_form = w_item.get("base_form", "").strip() or w_txt
            pos = w_item.get("part_of_speech", "")
            b_mean = w_item.get("basic_meaning", "")
            c_mean = w_item.get("context_meaning", "")
            # 단어장에는 원형(base_form) 또는 원단어로 저장 (이미 저장 여부 확인)
            save_word_key = b_form if (b_form and len(b_form.split()) == 1) else w_txt
            already_saved = save_word_key.lower() in saved_today_words or w_txt.lower() in saved_today_words

            badges = []
            if pos:
                badges.append(f'<span class="ar-pos-badge">{_esc(pos)}</span>')
            if b_form and b_form.lower() != w_txt.lower():
                badges.append(f'<span class="ar-pos-badge" style="background:#f1f5f9;color:#475569;">원형: {_esc(b_form)}</span>')
            if already_saved:
                badges.append('<span class="ar-pos-badge" style="background:#dcfce7;color:#15803d;">✅ 저장됨</span>')

            col_chk, col_wc, col_wb = st.columns([0.4, 4.4, 1.4])
            with col_chk:
                st.markdown("<div style='margin-top: 16px;'></div>", unsafe_allow_html=True)
                checked = st.checkbox(
                    "선택",
                    value=(not already_saved),
                    key=f"{key_prefix}_chk_w_{sent_sig}_{w_idx}",
                    label_visibility="collapsed",
                )
            with col_wc:
                ctx_html = (
                    f'<div style="font-size:0.95rem;color:#0369a1;font-weight:700;margin-top:4px;">👉 문장 속 해석: {_esc(c_mean)}</div>'
                    if c_mean
                    else ""
                )
                basic_html = (
                    f'<div style="font-size:0.9rem;color:#475569;margin-top:2px;">📘 기본 뜻: {_esc(b_mean)}</div>'
                    if b_mean
                    else ""
                )
                st.markdown(
                    f"""
                    <div class="ar-word-mini">
                        <div>
                            <span style="font-size:1.15rem;font-weight:900;color:#0f172a;margin-right:6px;">{_esc(w_txt)}</span>
                            {" ".join(badges)}
                        </div>
                        {ctx_html}
                        {basic_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            payload_w = {
                "word": save_word_key,
                "base_form": b_form,
                "part_of_speech": pos,
                "meaning": b_mean or c_mean,
                "easy_explanation": f"문장 속 해석({w_txt}): {c_mean}" if c_mean else "",
                "example": orig_sent,
                "example_ko": trans,
                "book_title": book_title.strip(),
                "source": res.get("source", "sentence"),
            }
            if checked and save_word_key:
                selected_payloads.append(payload_w)
            with col_wb:
                st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
                if st.button("🔊 발음", key=f"{key_prefix}_sw_tts_{sent_sig}_{w_idx}", use_container_width=True):
                    _speak_tts(save_word_key)
                if st.button("✅ 저장됨" if already_saved else "💾 단어 저장", key=f"{key_prefix}_sw_save_{sent_sig}_{w_idx}", use_container_width=True):
                    db.add_ar_vocab_entry(target_date, payload_w)
                    st.toast(f"✅ 단어 '{save_word_key}'을(를) {target_date} 단어장에 저장했어요!", icon="📚")
                    st.rerun()

    # ── 선택한 단어·숙어 한꺼번에 저장 버튼 ──
    if words or idioms:
        st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
        btn_text = f"📥 선택한 단어·숙어 {len(selected_payloads)}개를 {target_date} 단어장에 저장하기"
        if st.button(btn_text, type="primary", disabled=(len(selected_payloads) == 0), key=f"{key_prefix}_save_sel_{sent_sig}", use_container_width=True):
            for p in selected_payloads:
                db.add_ar_vocab_entry(target_date, p)
            st.toast(f"🎉 선택한 단어·숙어 {len(selected_payloads)}개를 {target_date} 단어장에 저장했어요!", icon="📚")
            st.rerun()


def _render_tab_sentence_analyzer():
    """AR 책 속 영어 문장을 경량 AI로 분석(해석·핵심 단어 문맥 뜻·숙어 추출)하고, 선택한 단어·숙어만 날짜별 단어장에 저장합니다."""
    today_date = datetime.now().date()
    if "ar_lookup_date" not in st.session_state:
        st.session_state.ar_lookup_date = today_date
    if "ar_current_book" not in st.session_state:
        books = db.get_ar_vocab_books()
        st.session_state.ar_current_book = books[0] if books else ""

    date_str = st.session_state.ar_lookup_date.strftime("%Y-%m-%d")
    book_title = st.session_state.ar_current_book

    st.caption(
        f"저장 대상: **📅 {date_str}**"
        + (f" · **📘 {book_title}**" if book_title else "")
        + " · 문장 자체는 저장되지 않으며, 분석된 **단어와 숙어만** 날짜별 AR 단어장에 저장됩니다."
    )

    with st.form("ar_sentence_analyze_form", clear_on_submit=False):
        sent_input = st.text_area(
            "책에서 이해가 잘 안 되는 영어 문장을 입력하세요",
            placeholder="예: She made up her mind to sneak out of the enormous castle before dawn.",
            height=90,
            key="ar_sentence_input_box",
        )
        analyze_btn = st.form_submit_button("🔍 문장 뜻 · 단어 · 숙어 조사하기", type="primary", use_container_width=True)

    if analyze_btn:
        cleaned = re.sub(r"\s+", " ", sent_input.strip())
        if not cleaned:
            st.warning("분석할 영어 문장을 입력해 주세요.")
        else:
            api_key = config_manager.get_gemini_api_key()
            t0 = time.perf_counter()
            with st.spinner("📖 문장 속 단어의 문맥 뜻과 숙어를 빠르게 분석하는 중..."):
                res = utils.analyze_ar_sentence(cleaned, api_key=api_key, book_title=book_title)
            elapsed = round(time.perf_counter() - t0, 2)
            if res:
                st.session_state.ar_last_sentence = {"result": res, "elapsed": elapsed, "date": date_str}
                st.rerun()

    last_sent = st.session_state.get("ar_last_sentence")
    if last_sent and last_sent.get("result"):
        _render_sentence_result_panel(last_sent, book_title, key_prefix="tab_sent", state_key="ar_last_sentence")


def _render_tab_by_book():
    """기록된 AR 책별로 단어장과 독서 기록을 정리해 보는 전용 화면입니다."""
    all_books = db.get_ar_vocab_books()
    all_records = db.get_all_ar_vocab()
    reading_log = db.get_ar_reading_books()
    guides_map = {
        str(g.get("title", "")).strip().lower(): g
        for g in db.load_ar_book_guides()
        if g.get("known")
    }

    if not all_books:
        st.info("아직 기록된 AR 책이 없습니다. 먼저 **1️⃣ 책 선택**에서 오늘 읽을 책을 선택해 보세요!")
        return

    # 책별 데이터 집계 (대소문자 무시 통합)
    book_stats = {}
    for b in all_books:
        b_key = b.lower()
        book_stats[b_key] = {
            "title": b,
            "words": [],
            "dates": set(),
            "guide": guides_map.get(b_key),
        }

    for d, b_list in reading_log.items():
        for b in (b_list or []):
            b_key = str(b).strip().lower()
            if b_key in book_stats:
                book_stats[b_key]["dates"].add(d)

    for rec in all_records:
        bt = str(rec.get("book_title", "")).strip()
        if not bt:
            continue
        b_key = bt.lower()
        if b_key not in book_stats:
            book_stats[b_key] = {"title": bt, "words": [], "dates": set(), "guide": guides_map.get(b_key)}
        book_stats[b_key]["words"].append(rec)
        if rec.get("date"):
            book_stats[b_key]["dates"].add(rec["date"])

    selected_book = st.session_state.get("ar_selected_book_view")

    # ── 1) 특정 책 상세 보기 ──
    if selected_book and selected_book.lower() in book_stats:
        info = book_stats[selected_book.lower()]
        bk_title = info["title"]
        words = info["words"]
        dates_sorted = sorted(info["dates"], reverse=True)
        guide = info.get("guide")
        mem_cnt = sum(1 for w in words if w.get("memorized"))
        pct = round((mem_cnt / len(words)) * 100) if words else 0

        ar_quiz_base_url = config_manager.get_ar_quiz_url()
        col_back, col_add, col_sum, col_fc, col_ar = st.columns([1.1, 1.4, 1.3, 1.3, 1.3])
        with col_back:
            if st.button("⬅️ 전체 책 목록", use_container_width=True, key="ar_bkview_back"):
                st.session_state.ar_selected_book_view = None
                st.rerun()
        with col_add:
            if st.button("🔍 단어 추가", type="primary", use_container_width=True, key="ar_bkview_add"):
                _select_active_book(
                    bk_title,
                    author=(guide.get("author", "") if guide else ""),
                    go_to_study=True,
                )
                st.rerun()
        with col_sum:
            if guide:
                if st.button("🔎 책 요약 보기", use_container_width=True, key="ar_bkview_summary"):
                    g_view = dict(guide)
                    g_view["source"] = "cache"
                    st.session_state.ar_active_book_guide = {"guide": g_view, "elapsed": 0.0}
                    st.session_state.ar_active_tab = "select_book"
                    st.session_state.ar_select_sub = "search"
                    st.rerun()
            else:
                if st.button("🔎 책 찾기", use_container_width=True, key="ar_bkview_search_sum"):
                    st.session_state.ar_pending_book_search = bk_title
                    st.session_state.ar_active_tab = "select_book"
                    st.session_state.ar_select_sub = "search"
                    st.rerun()
        with col_fc:
            if st.button("🃏 플래시카드", disabled=(len(words) == 0), use_container_width=True, key="ar_bkview_fc"):
                deck = list(words)
                random.shuffle(deck)
                st.session_state.ar_fc_deck = deck
                st.session_state.ar_fc_idx = 0
                st.session_state.ar_fc_flipped = False
                st.session_state.ar_fc_known = []
                st.session_state.ar_fc_retry = []
                st.session_state.ar_fc_active = True
                st.session_state.ar_active_tab = "review"
                st.rerun()
        with col_ar:
            _render_ar_quiz_button(bk_title, ar_quiz_base_url, author=(guide.get("author", "") if guide else ""))

        col_cov, col_hdr = st.columns([0.9, 5.1])
        with col_cov:
            if guide and guide.get("cover_url"):
                st.image(guide["cover_url"], width=86)
            else:
                st.markdown("<div style='font-size:3rem;text-align:center;'>📘</div>", unsafe_allow_html=True)
        with col_hdr:
            author_str = f"✍️ {guide.get('author')}" if (guide and guide.get("author")) else ""
            dates_str = ", ".join(dates_sorted[:5]) + (" ..." if len(dates_sorted) > 5 else "")
            st.markdown(
                f"""
                <div class="ar-book-shelf-card" style="margin-bottom:14px;">
                    <div style="font-size:1.45rem;font-weight:900;color:#78350f;">📘 {_esc(bk_title)}</div>
                    <div style="font-size:0.9rem;color:#92400e;margin-top:4px;">
                        {_esc(author_str)} {" · " if author_str else ""}📅 독서 날짜: {_esc(dates_str or '미지정')}
                    </div>
                    <div style="font-size:0.95rem;font-weight:700;color:#1e293b;margin-top:6px;">
                        📝 저장된 단어 <b>{len(words)}개</b> · ✅ 암기 완료 <b>{mem_cnt}개 ({pct}%)</b>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        if not words:
            st.info(f"아직 **'{bk_title}'**에 저장된 단어가 없어요. 위의 **🔍 이 책으로 단어 추가** 또는 **📘 이 책 요약 보기**에서 단어를 추가해 보세요!")
            return

        col_f1, col_f2, col_f3 = st.columns([1.8, 1.8, 1.8])
        with col_f1:
            st_filter = st.selectbox("암기 상태", ["전체", "📌 외우는 중", "✅ 암기 완료"], key="ar_bkview_status")
        with col_f2:
            st.markdown("<div style='margin-top: 26px;'></div>", unsafe_allow_html=True)
            hide_m = st.toggle("🙈 뜻 가리기 (셀프 테스트)", value=False, key="ar_bkview_hide")
        with col_f3:
            st.markdown("<div style='margin-top: 22px;'></div>", unsafe_allow_html=True)
            xl_bk = utils.create_ar_vocab_excel(words)
            safe_fn = re.sub(r"[^a-zA-Z0-9가-힣_-]+", "_", bk_title)[:30]
            st.download_button(
                "📥 이 책 엑셀 다운로드",
                data=xl_bk,
                file_name=f"AR_{safe_fn}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

        filtered_w = [
            w for w in words
            if not (st_filter == "📌 외우는 중" and w.get("memorized"))
            and not (st_filter == "✅ 암기 완료" and not w.get("memorized"))
        ]
        if not filtered_w:
            st.info("조건에 맞는 단어가 없습니다.")
            return

        grouped = {}
        for rec in filtered_w:
            grouped.setdefault(rec.get("date", "날짜 없음"), []).append(rec)

        for d, items in grouped.items():
            st.markdown(f"##### 📅 {d} ({len(items)}단어)")
            for idx, item in enumerate(items):
                eid = item.get("id", f"bk_{idx}")
                is_mem = bool(item.get("memorized", False))
                card_cls = "ar-word-card memorized" if is_mem else "ar-word-card"
                col_c, col_b = st.columns([5.0, 1.4])
                with col_c:
                    st.markdown(
                        f'<div class="{card_cls}">{_render_dict_card_html(item, hide_meaning=hide_m)}</div>',
                        unsafe_allow_html=True,
                    )
                    if hide_m:
                        with st.expander(f"👀 '{item.get('word')}' 뜻 살짝 보기"):
                            st.markdown(f"**뜻:** {item.get('meaning', '')}")
                            if item.get("example"):
                                st.write(f"📖 {item.get('example')}")
                with col_b:
                    st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
                    if st.button("🔊 발음", key=f"bkv_tts_{d}_{eid}", use_container_width=True):
                        _speak_tts(item.get("word", ""))
                    if st.button("✅ 외웠음" if is_mem else "⬜ 외우기", key=f"bkv_mem_{d}_{eid}", use_container_width=True):
                        db.toggle_ar_vocab_memorized(d, eid)
                        st.rerun()
                    if st.button("🗑️ 삭제", key=f"bkv_del_{d}_{eid}", use_container_width=True):
                        db.delete_ar_vocab_entry(d, eid)
                        st.toast(f"'{item.get('word')}' 삭제됨", icon="🗑️")
                        st.rerun()
        return

    # ── 2) 책별 서재 목록 보기 ──
    st.subheader(f"📚 책별 AR 단어장 ({len(all_books)}권)")
    st.caption("책을 선택하면 그 책에서 모은 단어와 독서 날짜를 한눈에 정리해서 볼 수 있습니다.")

    search_bk = st.text_input("🔎 책 제목 검색", placeholder="기록된 AR 책 제목 검색...", key="ar_bk_shelf_search")
    sq = search_bk.strip().lower()
    filtered_books = [b for b in all_books if (not sq or sq in b.lower())]

    if not filtered_books:
        st.info("검색어와 일치하는 AR 책이 없습니다.")
        return

    shelf_per_page = 10
    shelf_total_pages = max(1, (len(filtered_books) + shelf_per_page - 1) // shelf_per_page)
    cur_shelf_page = min(max(1, st.session_state.get("ar_shelf_page", 1)), shelf_total_pages)
    st.session_state.ar_shelf_page = cur_shelf_page

    start_i = (cur_shelf_page - 1) * shelf_per_page
    page_books = filtered_books[start_i:start_i + shelf_per_page]

    for local_idx, b_title in enumerate(page_books):
        b_idx = start_i + local_idx
        info = book_stats[b_title.lower()]
        words = info["words"]
        dates_sorted = sorted(info["dates"], reverse=True)
        guide = info.get("guide")
        mem_cnt = sum(1 for w in words if w.get("memorized"))
        pct = round((mem_cnt / len(words)) * 100) if words else 0

        col_img, col_card, col_acts = st.columns([0.85, 3.85, 1.5])
        with col_img:
            if guide and guide.get("cover_url"):
                st.image(guide["cover_url"], width=68)
            else:
                st.markdown("<div style='font-size:2.6rem;text-align:center;margin-top:8px;'>📘</div>", unsafe_allow_html=True)
        with col_card:
            author_txt = f" · ✍️ {_esc(guide.get('author'))}" if (guide and guide.get("author")) else ""
            ar_txt = f" · 🎯 {_esc(guide.get('ar_level_est'))}" if (guide and guide.get("ar_level_est")) else ""
            recent_d = dates_sorted[0] if dates_sorted else "-"
            preview_words = ", ".join(w.get("word", "") for w in words[:6])
            preview_html = (
                f'<div style="font-size:0.85rem;color:#64748b;margin-top:5px;">단어 미리보기: {_esc(preview_words)}'
                + (" ..." if len(words) > 6 else "")
                + "</div>"
                if preview_words
                else '<div style="font-size:0.85rem;color:#94a3b8;margin-top:5px;">아직 저장된 단어가 없습니다 (오늘 읽는 책으로 등록됨)</div>'
            )
            st.markdown(
                f"""
                <div class="ar-book-shelf-card">
                    <div style="font-size:1.18rem;font-weight:900;color:#78350f;">📘 {_esc(b_title)}</div>
                    <div style="font-size:0.86rem;color:#92400e;margin-top:3px;">
                        📅 최근 독서: {_esc(recent_d)} ({len(dates_sorted)}일){author_txt}{ar_txt}
                    </div>
                    <div style="font-size:0.92rem;font-weight:700;color:#1e293b;margin-top:5px;">
                        📝 단어 {len(words)}개 · ✅ 암기 {mem_cnt}개 ({pct}%)
                    </div>
                    {preview_html}
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_acts:
            st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
            if st.button("📖 단어장 열기", key=f"ar_shelf_open_{b_idx}", type="primary", use_container_width=True):
                st.session_state.ar_selected_book_view = b_title
                st.rerun()
            _render_ar_quiz_button(
                b_title,
                config_manager.get_ar_quiz_url(),
                author=(guide.get("author", "") if guide else ""),
            )
            if st.button("🔍 단어 추가", key=f"ar_shelf_add_{b_idx}", use_container_width=True):
                _select_active_book(
                    b_title,
                    author=(guide.get("author", "") if guide else ""),
                    go_to_study=True,
                )
                st.rerun()
            del_confirm_key = f"ar_shelf_del_confirm_{b_idx}"
            if not st.session_state.get(del_confirm_key):
                if st.button("🗑️ 책 삭제", key=f"ar_shelf_del_{b_idx}", use_container_width=True):
                    st.session_state[del_confirm_key] = True
                    st.rerun()
            else:
                if st.button("✖️ 취소", key=f"ar_shelf_del_cancel_{b_idx}", use_container_width=True):
                    st.session_state[del_confirm_key] = False
                    st.rerun()

        if st.session_state.get(f"ar_shelf_del_confirm_{b_idx}"):
            if len(words) == 0:
                c_msg, c_yes = st.columns([3.5, 1.5])
                with c_msg:
                    st.warning(f"📘 **'{b_title}'** 책을 기록된 책 목록에서 삭제할까요?")
                with c_yes:
                    if st.button("⚠️ 삭제 확인", type="primary", key=f"ar_shelf_del_only_{b_idx}", use_container_width=True):
                        db.delete_ar_book(b_title, delete_words=False)
                        st.session_state[f"ar_shelf_del_confirm_{b_idx}"] = False
                        if st.session_state.get("ar_current_book", "").strip().lower() == b_title.lower():
                            st.session_state.ar_pending_book_title = ""
                        st.session_state.ar_pending_book_toast = f"🗑️ '{b_title}' 책 기록이 삭제되었습니다."
                        st.rerun()
            else:
                st.warning(f"📘 **'{b_title}'**에 저장된 단어가 **{len(words)}개** 있습니다. 어떻게 삭제할까요?")
                cd1, cd2 = st.columns(2)
                with cd1:
                    if st.button("📘 책만 삭제 (단어는 날짜별 단어장에 유지)", key=f"ar_shelf_del_keep_{b_idx}", use_container_width=True):
                        db.delete_ar_book(b_title, delete_words=False)
                        st.session_state[f"ar_shelf_del_confirm_{b_idx}"] = False
                        if st.session_state.get("ar_current_book", "").strip().lower() == b_title.lower():
                            st.session_state.ar_pending_book_title = ""
                        st.session_state.ar_pending_book_toast = f"🗑️ '{b_title}' 책 기록만 삭제했어요 (단어 {len(words)}개는 유지됨)."
                        st.rerun()
                with cd2:
                    if st.button(f"⚠️ 책과 단어 {len(words)}개 모두 삭제", type="primary", key=f"ar_shelf_del_all_{b_idx}", use_container_width=True):
                        db.delete_ar_book(b_title, delete_words=True)
                        st.session_state[f"ar_shelf_del_confirm_{b_idx}"] = False
                        if st.session_state.get("ar_current_book", "").strip().lower() == b_title.lower():
                            st.session_state.ar_pending_book_title = ""
                        st.session_state.ar_pending_book_toast = f"🗑️ '{b_title}' 책과 단어 {len(words)}개를 모두 삭제했습니다."
                        st.rerun()

    if shelf_total_pages > 1:
        p1, p2, p3 = st.columns([1.2, 2.6, 1.2])
        with p1:
            if st.button("◀ 이전 페이지", disabled=(cur_shelf_page <= 1), key="ar_shelf_prev", use_container_width=True):
                st.session_state.ar_shelf_page = cur_shelf_page - 1
                st.rerun()
        with p2:
            st.markdown(
                f"<div style='text-align:center;margin-top:8px;font-weight:700;color:#475569;'>"
                f"페이지 {cur_shelf_page} / {shelf_total_pages} (총 {len(filtered_books)}권)</div>",
                unsafe_allow_html=True,
            )
        with p3:
            if st.button("다음 페이지 ▶", disabled=(cur_shelf_page >= shelf_total_pages), key="ar_shelf_next", use_container_width=True):
                st.session_state.ar_shelf_page = cur_shelf_page + 1
                st.rerun()


def _render_tab_book_guide():
    """AR 책 제목 입력 또는 책 표지 사진으로 책을 찾고, 요약·어려운 단어 정리 및 AR 시험 사이트 자동 이동을 지원합니다."""
    today_date = datetime.now().date()
    if "ar_lookup_date" not in st.session_state:
        st.session_state.ar_lookup_date = today_date
    if "ar_pending_book_search" in st.session_state:
        st.session_state.ar_book_search_input = st.session_state.pop("ar_pending_book_search")

    date_str = st.session_state.ar_lookup_date.strftime("%Y-%m-%d")
    ar_quiz_base_url = config_manager.get_ar_quiz_url()

    st.caption(
        f"단어 저장 날짜: **📅 {date_str}** · "
        "책 제목(저자 포함 가능) 입력 또는 **📸 표지 사진 촬영/업로드**로 책을 찾고, 줄거리 요약·어려운 단어 정리·**🎓 AR 시험 바로가기**를 이용할 수 있습니다."
    )

    # ── 1) 통합 책 제목(저자 포함) 검색 / 사진 찍기 / 바로 시작 폼 ──
    with st.form("ar_book_search_form", clear_on_submit=False):
        book_query = st.text_input(
            "AR 영어 원서 제목 (저자 함께 입력 가능)",
            placeholder="예: I Can Hear the Sun, The Wolf Who Cried Boy Bob Hartman",
            key="ar_book_search_input",
        )

        b_col1, b_col2, b_col3 = st.columns([1.3, 1.3, 1.4])
        with b_col1:
            search_clicked = st.form_submit_button("🔎 책 검색하기", type="primary", use_container_width=True)
        with b_col2:
            cam_btn_label = "✖️ 카메라 닫기" if st.session_state.get("ar_cover_panel_open") else "📸 사진 찍어 찾기"
            photo_clicked = st.form_submit_button(cam_btn_label, use_container_width=True)
        with b_col3:
            quick_start_clicked = st.form_submit_button("📘 바로 단어 찾기 →", use_container_width=True)

    if photo_clicked:
        st.session_state.ar_cover_panel_open = not st.session_state.get("ar_cover_panel_open", False)
        st.rerun()

    if quick_start_clicked:
        q_clean = book_query.strip()
        if not q_clean:
            st.warning("먼저 AR 책 제목을 입력해 주세요.")
        else:
            _select_active_book(q_clean, author="", date_str=date_str, go_to_study=True)
            st.rerun()

    # ── 2) 📸 사진 찍어 찾기 패널 (버튼 클릭 시 바로 카메라 열림) ──
    if st.session_state.get("ar_cover_panel_open", False):
        with st.container(border=True):
            c_ph1, c_ph2 = st.columns([4.2, 1.0])
            with c_ph1:
                st.markdown("#### 📸 책 표지 사진 찍어 바로 찾기")
                st.caption("카메라로 책 표지를 찍거나 앨범에서 사진을 고르면 AI가 **제목·저자**를 자동으로 읽어 바로 검색해 줍니다.")
            with c_ph2:
                if st.button("✖️ 닫기", key="ar_cover_panel_close", use_container_width=True):
                    st.session_state.ar_cover_panel_open = False
                    st.rerun()

            col_cam, col_up = st.columns([1.3, 1.0])
            with col_cam:
                cam_cover = st.camera_input("📸 책 표지 바로 촬영", key="ar_cover_camera_input")
            with col_up:
                uploaded_cover = st.file_uploader(
                    "🖼️ 또는 앨범에서 사진 선택",
                    type=["png", "jpg", "jpeg", "webp"],
                    key="ar_cover_file_uploader",
                )

            cover_file = cam_cover if cam_cover is not None else uploaded_cover
            if cover_file is not None:
                img_bytes = cover_file.getvalue()
                img_sig = hashlib.md5(img_bytes).hexdigest()
                col_pv, col_go_ocr = st.columns([1.2, 3.8])
                with col_pv:
                    st.image(img_bytes, width=110)
                with col_go_ocr:
                    auto_trigger = (st.session_state.get("ar_last_cover_sig") != img_sig)
                    manual_retry = st.button("🔍 표지 다시 인식해서 책 찾기", key="ar_cover_retry_btn", type="primary")
                    if auto_trigger or manual_retry:
                        st.session_state.ar_last_cover_sig = img_sig
                        api_key = config_manager.get_gemini_api_key()
                        t0 = time.perf_counter()
                        with st.spinner("📸 책 표지에서 제목과 저자를 읽는 중..."):
                            ocr_info = utils.extract_book_info_from_cover(img_bytes, api_key=api_key)
                        if ocr_info.get("error"):
                            st.error(f"❌ {ocr_info['error']}")
                        else:
                            rec_title = ocr_info.get("title", "").strip()
                            rec_author = ocr_info.get("author", "").strip()
                            search_str = f"{rec_title} {rec_author}".strip() if rec_title else ocr_info.get("series", "").strip()
                            with st.spinner(f"📚 '{search_str}' 도서 목록을 찾는 중..."):
                                cands = utils.search_ar_books(
                                    search_str,
                                    max_results=200,
                                    target_title=rec_title,
                                    target_author=rec_author,
                                )
                                if not cands and rec_title and rec_author:
                                    cands = utils.search_ar_books(
                                        rec_title,
                                        max_results=200,
                                        target_title=rec_title,
                                        target_author=rec_author,
                                    )
                            st.session_state.ar_cover_recognized = ocr_info
                            st.session_state.ar_cover_bytes = img_bytes
                            st.session_state.ar_cover_panel_open = False
                            st.session_state.ar_pending_book_search = search_str or rec_title
                            st.session_state.ar_book_target_title = rec_title or search_str
                            st.session_state.ar_book_target_author = rec_author
                            st.session_state.ar_book_candidates = cands
                            st.session_state.ar_book_last_query = search_str
                            st.session_state.ar_book_search_sec = round(time.perf_counter() - t0, 2)
                            st.session_state.ar_book_search_page = 1
                            st.session_state.ar_book_subfilter_pending = ""
                            st.session_state.ar_pending_book_toast = f"📸 표지 인식 완료! '{rec_title}' ({rec_author or '저자 미상'})"
                            st.rerun()

    # 방금 표지 인식으로 찾은 경우 인식 결과 배너 표시
    rec_info = st.session_state.get("ar_cover_recognized")
    if rec_info and rec_info.get("title"):
        st.success(
            f"📸 **표지 자동 인식:** 제목 **{rec_info.get('title')}**"
            + (f" · 저자 **{rec_info.get('author')}**" if rec_info.get("author") else "")
            + (f" · 시리즈 **{rec_info.get('series')}**" if rec_info.get("series") else "")
        )

    # ── 3) AR 시험 사이트 주소 설정 ──
    with st.expander("⚙️ AR 시험 사이트 주소 설정 (global-zone60.renaissance-go.com/sdp/search)"):
        st.caption(
            "책 옆의 **🎓 AR 시험 보기** 버튼을 누르면 아래 주소 뒤에 **`&search=책제목 저자`**를 붙여 "
            "삼성 인터넷·모바일·PC 어디서든 **확장 프로그램 없이 바로 AR 검색 결과 화면**을 열어줍니다."
        )
        with st.form("ar_quiz_url_form"):
            c_url, c_save = st.columns([4, 1.2])
            with c_url:
                new_ar_url = st.text_input(
                    "AR 시험 사이트 주소 (classId 포함 주소)",
                    value=ar_quiz_base_url,
                    placeholder="https://global-zone60.renaissance-go.com/sdp/search?classId=0b8bca07-29bb-4881-8d5e-457bc3520fb0",
                    key="ar_quiz_url_input",
                )
            with c_save:
                st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                if st.form_submit_button("💾 주소 저장", type="primary", use_container_width=True):
                    config_manager.save_ar_quiz_url(new_ar_url)
                    st.session_state.ar_pending_book_toast = "✅ AR 시험 사이트 주소가 저장되었습니다!"
                    st.rerun()

    if search_clicked:
        q_clean = book_query.strip()
        if not q_clean:
            st.warning("검색할 AR 책 제목(또는 제목 + 저자)을 입력해 주세요.")
        else:
            st.session_state.ar_cover_recognized = None
            st.session_state.ar_cover_bytes = None
            t0 = time.perf_counter()
            with st.spinner(f"📚 '{q_clean}' 전체 도서 목록을 검색 중... (0토큰)"):
                candidates = utils.search_ar_books(
                    q_clean,
                    max_results=200,
                    target_title=q_clean,
                    target_author="",
                )
            st.session_state.ar_book_target_title = q_clean
            st.session_state.ar_book_target_author = ""
            st.session_state.ar_book_candidates = candidates
            st.session_state.ar_book_last_query = q_clean
            st.session_state.ar_book_search_sec = round(time.perf_counter() - t0, 2)
            st.session_state.ar_book_search_page = 1
            st.session_state.ar_book_subfilter_pending = ""
            st.rerun()

    # ── 검색 후보 목록 표시 (제목·저자 일치 정렬 + 불일치 시 최상단 커스텀 카드 + 페이징) ──
    if "ar_book_last_query" in st.session_state and st.session_state.get("ar_book_last_query"):
        candidates = st.session_state.get("ar_book_candidates", [])
        last_q = st.session_state.get("ar_book_last_query", "")
        search_sec = st.session_state.get("ar_book_search_sec", 0.0)
        target_t = st.session_state.get("ar_book_target_title", last_q).strip()
        target_a = st.session_state.get("ar_book_target_author", "").strip()

        if "ar_book_subfilter_pending" in st.session_state:
            st.session_state.ar_book_subfilter = st.session_state.pop("ar_book_subfilter_pending")

        # 제목+저자가 확실히 일치하는 책이 DB 검색 결과에 없으면 맨 상단에 직접 카드 1개 생성!
        has_exact = utils.has_exact_ar_book_match(candidates, target_title=target_t, target_author=target_a)
        if not has_exact and target_t:
            st.markdown("#### ⭐ 입력/인식한 책 바로 사용하기")
            st.caption("도서 DB에서 제목·저자가 정확히 일치하는 판본이 없어, 입력/인식하신 제목과 저자로 바로 AR 시험 보기·단어 정리를 하실 수 있게 최상단에 만들었어요.")
            c_mimg, c_minfo, c_mgo = st.columns([0.9, 3.8, 1.5])
            with c_mimg:
                if st.session_state.get("ar_cover_bytes"):
                    st.image(st.session_state.ar_cover_bytes, width=68)
                else:
                    st.markdown("<div style='font-size:2.4rem;text-align:center;'>📘</div>", unsafe_allow_html=True)
            with c_minfo:
                st.markdown(
                    f"""
                    <div class="ar-book-shelf-card" style="margin-bottom:4px;">
                        <div style="font-size:1.15rem;font-weight:900;color:#78350f;">⭐ {_esc(target_t)}</div>
                        <div style="font-size:0.9rem;color:#92400e;margin-top:3px;">
                            ✍️ {_esc(target_a or '저자 미입력')} · <span style="color:#0369a1;font-weight:700;">직접/표지 인식 도서</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with c_mgo:
                st.markdown("<div style='margin-top: 4px;'></div>", unsafe_allow_html=True)
                if st.button("📘 이 책으로 단어 찾기 →", key="ar_bk_custom_top_start", type="primary", use_container_width=True):
                    _select_active_book(target_t, author=target_a, date_str=date_str, go_to_study=True)
                    st.rerun()
                _render_ar_quiz_button(target_t, ar_quiz_base_url, author=target_a)
                if st.button("✨ 요약 & 어려운 단어", key="ar_bk_custom_top_summarize", use_container_width=True):
                    api_key = config_manager.get_gemini_api_key()
                    t0 = time.perf_counter()
                    custom_bk = {
                        "title": target_t,
                        "author": target_a,
                        "year": "",
                        "cover_url": "",
                        "description": "",
                        "work_key": "",
                    }
                    with st.spinner(f"📖 '{target_t}' 줄거리와 어려운 단어를 정리하는 중..."):
                        guide = utils.summarize_ar_book_and_vocab(
                            custom_bk,
                            api_key=api_key,
                            spoiler_free=False,
                        )
                    elapsed = round(time.perf_counter() - t0, 2)
                    st.session_state.ar_active_book_guide = {"guide": guide, "elapsed": elapsed}
                    st.rerun()
            st.markdown("---")

        if not candidates:
            if has_exact:
                st.warning(
                    f"📭 **'{last_q}'**에 해당하는 영어 원서를 도서 데이터베이스에서 찾지 못했습니다."
                )
        else:
            col_hdr, col_sub, col_pp = st.columns([2.4, 2.2, 1.2])
            with col_hdr:
                st.markdown(f"#### 🔎 '{last_q}' 검색 결과 (총 {len(candidates)}권 · {search_sec:.2f}초 · 0토큰)")
            with col_sub:
                sub_q = st.text_input(
                    "결과 내 재검색",
                    placeholder="결과 내 제목/저자/권수 필터 (예: #12, Knight)",
                    label_visibility="collapsed",
                    key="ar_book_subfilter",
                )
            with col_pp:
                per_page = st.selectbox(
                    "페이지당 권수",
                    [10, 20, 30],
                    index=0,
                    format_func=lambda n: f"{n}권씩 보기",
                    label_visibility="collapsed",
                    key="ar_book_per_page",
                )

            sub_low = sub_q.strip().lower()
            filtered_cands = [
                bk for bk in candidates
                if (
                    not sub_low
                    or sub_low in bk.get("title", "").lower()
                    or sub_low in bk.get("author", "").lower()
                    or sub_low in bk.get("year", "").lower()
                )
            ]

            if not filtered_cands:
                st.info(f"결과 내 검색어 '{sub_q}'와 일치하는 책이 없습니다.")
            else:
                total_filtered = len(filtered_cands)
                total_pages = max(1, (total_filtered + per_page - 1) // per_page)
                cur_page = min(max(1, st.session_state.get("ar_book_search_page", 1)), total_pages)
                st.session_state.ar_book_search_page = cur_page

                start_idx = (cur_page - 1) * per_page
                end_idx = min(start_idx + per_page, total_filtered)
                page_items = filtered_cands[start_idx:end_idx]

                def _render_book_pager(pos_key):
                    if total_pages <= 1:
                        return
                    pg1, pg2, pg3, pg4, pg5 = st.columns([0.9, 1.0, 2.2, 1.0, 0.9])
                    with pg1:
                        if st.button("⏮ 처음", disabled=(cur_page <= 1), key=f"ar_bk_pg_first_{pos_key}", use_container_width=True):
                            st.session_state.ar_book_search_page = 1
                            st.rerun()
                    with pg2:
                        if st.button("◀ 이전", disabled=(cur_page <= 1), key=f"ar_bk_pg_prev_{pos_key}", use_container_width=True):
                            st.session_state.ar_book_search_page = cur_page - 1
                            st.rerun()
                    with pg3:
                        picked_pg = st.selectbox(
                            "페이지 이동",
                            list(range(1, total_pages + 1)),
                            index=cur_page - 1,
                            format_func=lambda p: f"📄 {p} / {total_pages} 페이지 ({start_idx+1}~{end_idx} / 총 {total_filtered}권)",
                            label_visibility="collapsed",
                            key=f"ar_bk_pg_sel_{pos_key}_{cur_page}_{total_pages}",
                        )
                        if picked_pg != cur_page:
                            st.session_state.ar_book_search_page = picked_pg
                            st.rerun()
                    with pg4:
                        if st.button("다음 ▶", disabled=(cur_page >= total_pages), key=f"ar_bk_pg_next_{pos_key}", use_container_width=True):
                            st.session_state.ar_book_search_page = cur_page + 1
                            st.rerun()
                    with pg5:
                        if st.button("끝 ⏭", disabled=(cur_page >= total_pages), key=f"ar_bk_pg_last_{pos_key}", use_container_width=True):
                            st.session_state.ar_book_search_page = total_pages
                            st.rerun()

                st.caption(f"읽고 있는 정확한 책을 선택하면 줄거리 요약과 어려운 핵심 단어를 정리해 줍니다. ({start_idx+1}~{end_idx}번째 표시 중)")
                _render_book_pager("top")

                for local_i, bk in enumerate(page_items):
                    global_i = start_idx + local_i
                    col_img, col_info, col_go = st.columns([0.9, 3.8, 1.5])
                    with col_img:
                        if bk.get("cover_url"):
                            st.image(bk["cover_url"], width=68)
                        else:
                            st.markdown("<div style='font-size:2.4rem;text-align:center;'>📘</div>", unsafe_allow_html=True)
                    with col_info:
                        yr_str = f" ({bk['year']})" if bk.get("year") else ""
                        desc_badge = "📄 공식 소개 있음" if len(bk.get("description", "")) >= 80 else "ℹ️ 기본 서지 정보"
                        free_badge = " · <span style='color:#15803d;font-weight:700;'>📖 무료 공개본 읽기 가능</span>" if bk.get("is_free_public") else ""
                        st.markdown(
                            f"**{global_i + 1}. {bk['title']}**{yr_str}  \n"
                            f"<span style='color:#475569;font-size:0.9rem;'>✍️ {bk.get('author') or '저자 미상'} · {bk.get('source_api', '')} · {desc_badge}{free_badge}</span>",
                            unsafe_allow_html=True,
                        )
                        if bk.get("description"):
                            short_d = bk["description"][:140] + ("..." if len(bk["description"]) > 140 else "")
                            st.caption(short_d)
                    with col_go:
                        st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
                        if st.button("📘 이 책으로 단어 찾기 →", key=f"ar_bk_start_{cur_page}_{global_i}", type="primary", use_container_width=True):
                            _select_active_book(bk["title"], author=bk.get("author", ""), date_str=date_str, go_to_study=True)
                            st.rerun()
                        _render_ar_quiz_button(bk["title"], ar_quiz_base_url, author=bk.get("author", ""))
                        if bk.get("is_free_public") and bk.get("ia_ids"):
                            if st.button("📖 무료 본문 읽기", key=f"ar_bk_read_{cur_page}_{global_i}", use_container_width=True):
                                st.session_state.ar_reader_open_request = {
                                    "book_id": bk["ia_ids"][0],
                                    "title": bk["title"],
                                    "author": bk.get("author", ""),
                                    "cover_url": bk.get("cover_url", ""),
                                    "ia_ids": bk["ia_ids"],
                                }
                                st.session_state.ar_active_tab = "select_book"
                                st.session_state.ar_select_sub = "free_reader"
                                st.rerun()
                        if st.button("✨ 요약 & 어려운 단어", key=f"ar_bk_pick_{cur_page}_{global_i}", use_container_width=True):
                            api_key = config_manager.get_gemini_api_key()
                            t0 = time.perf_counter()
                            with st.spinner(f"📖 '{bk['title']}' 줄거리와 어려운 단어를 정리하는 중..."):
                                guide = utils.summarize_ar_book_and_vocab(
                                    bk,
                                    api_key=api_key,
                                    spoiler_free=False,
                                )
                            elapsed = round(time.perf_counter() - t0, 2)
                            st.session_state.ar_active_book_guide = {"guide": guide, "elapsed": elapsed}
                            st.rerun()

                _render_book_pager("bottom")

    # ── 선택된 책의 요약 & 어려운 단어 결과 ──
    active_pack = st.session_state.get("ar_active_book_guide")
    if active_pack and active_pack.get("guide"):
        guide = active_pack["guide"]
        elapsed_sec = active_pack.get("elapsed")
        st.markdown("---")

        if not guide.get("known"):
            st.error(
                f"📭 **'{guide.get('title', '')}'** 책은 상세 내용을 확인할 수 없습니다.  \n"
                f"사유: {guide.get('reason_unknown') or '신간이거나 알려진 줄거리/어휘 정보가 부족해 내용을 임의로 지어내지 않았습니다.'}"
            )
            if guide.get("official_blurb"):
                with st.expander("📄 도서 DB에서 찾은 영문 소개 원문 보기"):
                    st.write(guide["official_blurb"])
        else:
            bk_title = guide.get("title", "")
            bk_author = guide.get("author", "")
            bk_year = f" ({guide['year']})" if guide.get("year") else ""
            ar_est = guide.get("ar_level_est", "")
            conf = guide.get("confidence", "high")
            conf_badge = (
                '<span class="ar-pos-badge" style="background:#dcfce7;color:#15803d;">✅ 도서 정보 기반 정리</span>'
                if conf == "high"
                else '<span class="ar-pos-badge" style="background:#fef3c7;color:#92400e;">ℹ️ 공식 책 소개 기반 요약·예상 어휘</span>'
            )

            col_cov, col_sum = st.columns([1.1, 4.9])
            with col_cov:
                if guide.get("cover_url"):
                    st.image(guide["cover_url"], width=120)
                else:
                    st.markdown("<div style='font-size:4rem;text-align:center;'>📘</div>", unsafe_allow_html=True)
                if st.button("📘 이 책으로 단어 찾기 →", key="ar_set_cur_book_btn", type="primary", use_container_width=True):
                    _select_active_book(bk_title, author=bk_author, date_str=date_str, go_to_study=True)
                    st.rerun()
                _render_ar_quiz_button(bk_title, ar_quiz_base_url, author=bk_author)
                if guide.get("hard_words"):
                    if st.button("📥 핵심 단어 모두 담기", key="ar_bk_quick_save_all", use_container_width=True):
                        db.register_ar_reading_book(date_str, bk_title)
                        for hw in guide.get("hard_words", []):
                            w_t = str(hw.get("word", "")).strip()
                            if w_t:
                                db.add_ar_vocab_entry(
                                    date_str,
                                    {
                                        "word": w_t,
                                        "base_form": hw.get("base_form") or w_t,
                                        "part_of_speech": hw.get("part_of_speech", ""),
                                        "pronunciation": hw.get("pronunciation", ""),
                                        "meaning": hw.get("meaning", ""),
                                        "easy_explanation": hw.get("reason", ""),
                                        "example": hw.get("example", ""),
                                        "example_ko": hw.get("example_ko", ""),
                                        "book_title": bk_title,
                                        "source": guide.get("source", "book_guide"),
                                    },
                                )
                        _select_active_book(
                            bk_title,
                            author=bk_author,
                            date_str=date_str,
                            go_to_study=False,
                            toast_msg=f"🎉 '{bk_title}'과 핵심 단어 {len(guide.get('hard_words', []))}개를 {date_str} 단어장에 모두 담았어요!",
                        )
                        st.rerun()
            with col_sum:
                ar_html = f'<span class="ar-book-badge">🎯 {_esc(ar_est)}</span>' if ar_est else ""
                chars_html = ""
                if guide.get("characters"):
                    char_items = "".join(f"<li>{_esc(c)}</li>" for c in guide["characters"])
                    chars_html = f'<div style="margin-top:10px;"><b style="color:#334155;">👥 주요 등장인물</b><ul style="margin:4px 0 0 18px;color:#475569;font-size:0.93rem;">{char_items}</ul></div>'
                tip_html = (
                    f'<div style="margin-top:10px;background:#fefce8;border:1px solid #fde047;border-radius:10px;padding:9px 12px;font-size:0.9rem;color:#854d0e;">💡 <b>읽기 전 팁:</b> {_esc(guide.get("reading_tip"))}</div>'
                    if guide.get("reading_tip")
                    else ""
                )
                st.markdown(
                    f"""
                    <div class="ar-dict-card" style="margin-top:0;">
                        <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:6px;">
                            {conf_badge} {ar_html}
                        </div>
                        <div style="font-size:1.55rem;font-weight:900;color:#0c4a6e;">{_esc(bk_title)}<span style="font-size:1rem;font-weight:500;color:#64748b;">{_esc(bk_year)}</span></div>
                        <div style="font-size:0.92rem;color:#475569;margin-bottom:10px;">✍️ {_esc(bk_author or '저자 미상')}</div>
                        <div class="ar-meaning-box" style="font-size:1.05rem;font-weight:600;line-height:1.65;">📖 {_esc(guide.get("summary_ko", ""))}</div>
                        {chars_html}
                        {tip_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            if elapsed_sec is not None:
                src = guide.get("source", "")
                src_txt = "로컬 캐시 (0토큰)" if src == "cache" else src
                st.caption(f"⚡ 조회 시간: {elapsed_sec:.2f}초 · 출처: {src_txt}")

            # ── 어려운 핵심 단어 리스트 + 체크해서 날짜별 단어장에 저장 ──
            hard_words = guide.get("hard_words", []) or []
            st.markdown(f"#### 🔤 이 책에서 알아두면 좋은 어려운 단어 ({len(hard_words)}개)")
            if not hard_words:
                st.info("추출된 어려운 단어가 없습니다.")
            else:
                saved_today_words = {
                    str(x.get("word", "")).strip().lower()
                    for x in db.load_ar_vocab(date_str)
                }
                bk_sig = str(abs(hash(bk_title)) % 1000000)
                selected_to_save = []

                for w_idx, item in enumerate(hard_words):
                    w_txt = item.get("word", "").strip()
                    already_saved = w_txt.lower() in saved_today_words
                    col_chk, col_wc, col_wb = st.columns([0.4, 4.4, 1.4])
                    with col_chk:
                        st.markdown("<div style='margin-top: 16px;'></div>", unsafe_allow_html=True)
                        is_checked = st.checkbox(
                            "선택",
                            value=(not already_saved),
                            key=f"ar_bk_chk_{bk_sig}_{w_idx}",
                            label_visibility="collapsed",
                        )
                    with col_wc:
                        badges = []
                        if item.get("part_of_speech"):
                            badges.append(f'<span class="ar-pos-badge">{_esc(item["part_of_speech"])}</span>')
                        if item.get("pronunciation"):
                            badges.append(f'<span class="ar-pron">{_esc(item["pronunciation"])}</span>')
                        if already_saved:
                            badges.append('<span class="ar-pos-badge" style="background:#dcfce7;color:#15803d;">✅ 저장됨</span>')

                        reason_html = (
                            f'<div style="font-size:0.86rem;color:#0369a1;margin-top:3px;">💡 {_esc(item["reason"])}</div>'
                            if item.get("reason")
                            else ""
                        )
                        ex_html = (
                            f'<div style="font-size:0.88rem;color:#334155;margin-top:4px;">📖 {_esc(item["example"])}'
                            + (f' <span style="color:#64748b;">({_esc(item["example_ko"])})</span>' if item.get("example_ko") else "")
                            + "</div>"
                            if item.get("example")
                            else ""
                        )
                        st.markdown(
                            f"""
                            <div class="ar-word-mini">
                                <div>
                                    <span style="font-size:1.15rem;font-weight:900;color:#0f172a;margin-right:6px;">{_esc(w_txt)}</span>
                                    {" ".join(badges)}
                                </div>
                                <div style="font-size:1rem;font-weight:700;color:#1e293b;margin-top:4px;">{_esc(item.get("meaning", ""))}</div>
                                {reason_html}
                                {ex_html}
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    payload = {
                        "word": w_txt,
                        "base_form": item.get("base_form") or w_txt,
                        "part_of_speech": item.get("part_of_speech", ""),
                        "pronunciation": item.get("pronunciation", ""),
                        "meaning": item.get("meaning", ""),
                        "easy_explanation": item.get("reason", ""),
                        "example": item.get("example", ""),
                        "example_ko": item.get("example_ko", ""),
                        "book_title": bk_title,
                        "source": guide.get("source", "book_guide"),
                    }
                    if is_checked and w_txt:
                        selected_to_save.append(payload)
                    with col_wb:
                        st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
                        if st.button("🔊 발음", key=f"ar_bk_tts_{bk_sig}_{w_idx}", use_container_width=True):
                            _speak_tts(w_txt)
                        if st.button("✅ 저장됨" if already_saved else "💾 단어 저장", key=f"ar_bk_save_{bk_sig}_{w_idx}", use_container_width=True):
                            db.add_ar_vocab_entry(date_str, payload)
                            st.toast(f"✅ '{w_txt}'을(를) {date_str} AR 단어장에 저장했어요!", icon="📚")
                            st.rerun()

                if st.button(
                    f"📥 선택한 {len(selected_to_save)}개 단어를 {date_str} AR 단어장에 저장하기",
                    type="primary",
                    disabled=(len(selected_to_save) == 0),
                    key=f"ar_bk_save_all_{bk_sig}",
                    use_container_width=True,
                ):
                    db.register_ar_reading_book(date_str, bk_title)
                    for p in selected_to_save:
                        db.add_ar_vocab_entry(date_str, p)
                    st.session_state.ar_pending_book_title = bk_title
                    st.session_state.ar_pending_book_toast = f"🎉 '{bk_title}' 핵심 단어 {len(selected_to_save)}개를 {date_str} 단어장에 저장했어요!"
                    st.rerun()

    # ── 최근 정리한 AR 책 캐시 목록 (다시 볼 때 0토큰) ──
    st.markdown("---")
    cached_guides = db.load_ar_book_guides()
    st.subheader(f"📚 최근 정리한 AR 책 가이드 ({len(cached_guides)}권 · 다시 보기 0토큰)")
    if not cached_guides:
        st.info("아직 정리한 AR 책이 없습니다. 위에서 읽을 AR 책 제목을 검색해 보세요!")
    else:
        for g_idx, g in enumerate(cached_guides[:12]):
            gid = g.get("id", f"g_{g_idx}")
            col_gi, col_gs, col_go, col_gd = st.columns([3.7, 1.3, 0.9, 0.6])
            with col_gi:
                ar_t = f" · 🎯 {g.get('ar_level_est')}" if g.get("ar_level_est") else ""
                w_cnt = len(g.get("hard_words", []) or [])
                st.markdown(
                    f"**📘 {g.get('title', '')}** ({g.get('author') or '저자 미상'}{ar_t}) · `단어 {w_cnt}개`  \n"
                    f"<span style='color:#64748b;font-size:0.88rem;'>{str(g.get('summary_ko', ''))[:110]}...</span>",
                    unsafe_allow_html=True,
                )
            with col_gs:
                if st.button("📘 단어 찾기", key=f"ar_bg_start_{gid}", type="primary", use_container_width=True):
                    _select_active_book(g.get("title", ""), author=g.get("author", ""), date_str=date_str, go_to_study=True)
                    st.rerun()
            with col_go:
                if st.button("👀 요약", key=f"ar_bg_open_{gid}", use_container_width=True):
                    g_view = dict(g)
                    g_view["source"] = "cache"
                    st.session_state.ar_active_book_guide = {"guide": g_view, "elapsed": 0.0}
                    st.rerun()
            with col_gd:
                if st.button("🗑️", key=f"ar_bg_del_{gid}", use_container_width=True):
                    db.delete_ar_book_guide(gid)
                    st.rerun()


def _open_free_book_into_reader(book_meta):
    """무료 공개본 본문을 로드해 리더기 세션에 세팅합니다."""
    ia_ids = book_meta.get("ia_ids") or ([book_meta["book_id"]] if book_meta.get("book_id") else [])
    with st.spinner(f"📖 '{book_meta.get('title', '')}' 무료 공개본 본문을 불러오는 중..."):
        pages, used_id, from_cache, err = utils.fetch_public_book_pages(ia_ids, chars_per_page=1500)
    if not pages:
        st.error(f"📭 '{book_meta.get('title', '')}'의 무료 본문을 열 수 없습니다. {err}")
        return False

    bid = used_id or book_meta.get("book_id") or ia_ids[0]
    bm = db.get_ar_reader_bookmark(bid)
    start_page = min(max(1, bm.get("page", 1) if bm else 1), len(pages))

    ar_val = book_meta.get("ar_level")
    ar_is_est = False
    if ar_val is None:
        ar_val = utils.estimate_ar_level_from_text(pages)
        ar_is_est = True

    st.session_state.ar_reader_book = {
        "book_id": bid,
        "title": book_meta.get("title", ""),
        "author": book_meta.get("author", ""),
        "cover_url": book_meta.get("cover_url", ""),
        "ia_ids": ia_ids,
        "pages": pages,
        "from_cache": from_cache,
        "ar_level": ar_val,
        "ar_is_est": ar_is_est,
    }
    st.session_state.ar_reader_page = start_page
    st.session_state.ar_reader_lookup = None
    db.save_ar_reader_bookmark(
        bid,
        book_meta.get("title", ""),
        book_meta.get("author", ""),
        book_meta.get("cover_url", ""),
        ia_ids,
        start_page,
        len(pages),
    )
    today_str = st.session_state.get("ar_lookup_date", datetime.now().date()).strftime("%Y-%m-%d")
    _select_active_book(
        book_meta.get("title", ""),
        author=book_meta.get("author", ""),
        date_str=today_str,
        go_to_study=False,
        toast_msg=f"📖 '{book_meta.get('title', '')}' 무료 원서를 열었어요!",
    )
    return True


def _render_tab_free_reader():
    """저작권 만료 무료 공개본(Public Domain) 영어 원서를 앱 안에서 읽고 모르는 단어를 바로 AR 단어장에 저장합니다."""
    today_date = datetime.now().date()
    if "ar_lookup_date" not in st.session_state:
        st.session_state.ar_lookup_date = today_date
    date_str = st.session_state.ar_lookup_date.strftime("%Y-%m-%d")

    # 다른 탭('📘 책 요약' 검색 결과)에서 '📖 바로 읽기'를 눌러 넘어온 경우 자동 오픈
    open_req = st.session_state.pop("ar_reader_open_request", None)
    if open_req:
        if _open_free_book_into_reader(open_req):
            st.rerun()

    active_book = st.session_state.get("ar_reader_book")

    # ── CASE A: 책 리더기 열려 있음 ──
    if active_book and active_book.get("pages"):
        pages = active_book["pages"]
        total_pages = len(pages)
        cur_page = min(max(1, st.session_state.get("ar_reader_page", 1)), total_pages)
        st.session_state.ar_reader_page = cur_page
        page_text = pages[cur_page - 1]
        bk_title = active_book.get("title", "")

        # 상단 컨트롤 바
        c_back, c_title, c_font, c_tts = st.columns([1.2, 2.8, 1.2, 1.3])
        with c_back:
            if st.button("⬅️ 무료 책 목록", key="ar_rdr_close", use_container_width=True):
                st.session_state.ar_reader_book = None
                st.session_state.ar_reader_lookup = None
                st.rerun()
        with c_title:
            ar_lvl = active_book.get("ar_level")
            ar_badge = ""
            if ar_lvl is not None:
                ar_prefix = "예상 AR" if active_book.get("ar_is_est") else "AR"
                ar_badge = f" · <span style='background:#fef3c7;color:#92400e;padding:2px 8px;border-radius:999px;font-weight:700;'>🎯 {ar_prefix} {ar_lvl}</span>"
            st.markdown(
                f"**📖 {bk_title}**  \n"
                f"<span style='color:#64748b;font-size:0.85rem;'>✍️ {active_book.get('author') or '저자 미상'} · 무료 공개본{ar_badge}</span>",
                unsafe_allow_html=True,
            )
        with c_font:
            font_choice = st.selectbox("글자 크기", ["보통 (1.08rem)", "크게 (1.25rem)", "작게 (0.96rem)"], label_visibility="collapsed", key="ar_rdr_font")
            font_sz = "1.25rem" if "크게" in font_choice else "0.96rem" if "작게" in font_choice else "1.08rem"
        with c_tts:
            if st.button("🔊 이 페이지 듣기", key=f"ar_rdr_tts_pg_{cur_page}", use_container_width=True):
                _speak_tts(page_text[:1200])

        # 좌: 책 본문 리더기 / 우: 읽으며 모르는 단어 바로 찾기 & 저장
        col_read, col_help = st.columns([3.5, 2.3], gap="medium")

        with col_read:
            # 상단 페이지 이동
            p1, p2, p3 = st.columns([1.1, 2.6, 1.1])
            with p1:
                if st.button("◀ 이전 쪽", disabled=(cur_page <= 1), key="ar_rdr_prev_top", use_container_width=True):
                    new_p = cur_page - 1
                    st.session_state.ar_reader_page = new_p
                    db.save_ar_reader_bookmark(active_book["book_id"], bk_title, active_book.get("author"), active_book.get("cover_url"), active_book.get("ia_ids"), new_p, total_pages)
                    st.rerun()
            with p2:
                picked_p = st.number_input(
                    f"페이지 (총 {total_pages}쪽)",
                    min_value=1,
                    max_value=total_pages,
                    value=cur_page,
                    step=1,
                    label_visibility="collapsed",
                    key=f"ar_rdr_num_{cur_page}",
                )
                if int(picked_p) != cur_page:
                    new_p = int(picked_p)
                    st.session_state.ar_reader_page = new_p
                    db.save_ar_reader_bookmark(active_book["book_id"], bk_title, active_book.get("author"), active_book.get("cover_url"), active_book.get("ia_ids"), new_p, total_pages)
                    st.rerun()
            with p3:
                if st.button("다음 쪽 ▶", disabled=(cur_page >= total_pages), type="primary", key="ar_rdr_next_top", use_container_width=True):
                    new_p = cur_page + 1
                    st.session_state.ar_reader_page = new_p
                    db.save_ar_reader_bookmark(active_book["book_id"], bk_title, active_book.get("author"), active_book.get("cover_url"), active_book.get("ia_ids"), new_p, total_pages)
                    st.rerun()

            st.progress(cur_page / total_pages)
            st.caption(f"📄 {cur_page} / {total_pages} 페이지 ({round(cur_page / total_pages * 100)}%) · 북마크 자동 저장")

            # 책 본문 렌더링
            paras_html = "".join(f"<p>{_esc(p)}</p>" for p in page_text.split("\n\n") if p.strip())
            st.markdown(
                f'<div class="ar-reader-paper" style="font-size:{font_sz};">{paras_html}</div>',
                unsafe_allow_html=True,
            )

            # 하단 페이지 이동
            bp1, bp2, bp3 = st.columns([1.2, 2.0, 1.2])
            with bp1:
                if st.button("◀ 이전 쪽", disabled=(cur_page <= 1), key="ar_rdr_prev_bot", use_container_width=True):
                    new_p = cur_page - 1
                    st.session_state.ar_reader_page = new_p
                    db.save_ar_reader_bookmark(active_book["book_id"], bk_title, active_book.get("author"), active_book.get("cover_url"), active_book.get("ia_ids"), new_p, total_pages)
                    st.rerun()
            with bp2:
                st.markdown(f"<div style='text-align:center;margin-top:8px;font-weight:700;color:#64748b;'>{cur_page} / {total_pages}</div>", unsafe_allow_html=True)
            with bp3:
                if st.button("다음 쪽 ▶", disabled=(cur_page >= total_pages), type="primary", key="ar_rdr_next_bot", use_container_width=True):
                    new_p = cur_page + 1
                    st.session_state.ar_reader_page = new_p
                    db.save_ar_reader_bookmark(active_book["book_id"], bk_title, active_book.get("author"), active_book.get("cover_url"), active_book.get("ia_ids"), new_p, total_pages)
                    st.rerun()

        with col_help:
            st.markdown("#### 🔍 읽다 모르는 단어 바로 찾기")
            st.caption(f"찾은 단어는 **📅 {date_str} · 📘 {bk_title}**에 바로 저장할 수 있어요.")

            rdr_mode_lbl = st.selectbox(
                "검색 엔진",
                ["⚡ 초고속 무료 사전 (~0.3초·0토큰)", "🤖 빠른 AI 사전 (~1.4초)"],
                label_visibility="collapsed",
                key="ar_rdr_lookup_mode",
            )
            rdr_mode = "fast_dict" if "무료 사전" in rdr_mode_lbl else "ai"
            rdr_auto_save = st.toggle("⚡ 찾자마자 단어장에 자동 저장", value=True, key="ar_rdr_auto_save")

            with st.form("ar_rdr_word_form", clear_on_submit=True):
                q_word = st.text_input("모르는 단어 입력", placeholder="단어 입력 후 Enter...", label_visibility="collapsed", key="ar_rdr_word_in")
                go_w = st.form_submit_button("🔍 뜻 찾기", type="primary", use_container_width=True)

            triggered_word = q_word.strip() if go_w else ""

            # 현재 페이지의 어려운 후보 단어 원클릭 버튼 (0토큰 추출)
            page_notables = utils.extract_notable_words_from_page(page_text, max_words=12)
            if page_notables:
                st.caption("👆 이 페이지의 주요 단어 눌러서 바로 뜻 보기:")
                pill_cols = st.columns(3)
                for idx_w, pw in enumerate(page_notables):
                    with pill_cols[idx_w % 3]:
                        if st.button(pw, key=f"ar_rdr_pw_{cur_page}_{idx_w}_{pw}", use_container_width=True):
                            triggered_word = pw

            if triggered_word:
                api_key = config_manager.get_gemini_api_key()
                t0 = time.perf_counter()
                with st.spinner(f"🔍 '{triggered_word}' 뜻 찾는 중..."):
                    w_res = utils.lookup_ar_word_meaning(
                        triggered_word,
                        api_key=api_key,
                        book_title=bk_title,
                        mode=rdr_mode,
                    )
                el = round(time.perf_counter() - t0, 2)
                if w_res:
                    w_res["book_title"] = bk_title
                    w_res["memo"] = f"p.{cur_page}"
                    st_code = None
                    if rdr_auto_save and w_res.get("meaning"):
                        _, saved_w, st_code = db.add_ar_vocab_entry(date_str, w_res)
                        w_res = saved_w
                    st.session_state.ar_reader_lookup = {"result": w_res, "status": st_code, "elapsed": el}
                    if st_code == "added":
                        st.toast(f"✅ '{w_res['word']}' 저장 완료! ({date_str})", icon="📚")
                    st.rerun()

            # 조회된 단어 카드 표시
            rl = st.session_state.get("ar_reader_lookup")
            if rl and rl.get("result"):
                r_item = rl["result"]
                st.markdown(f'<div class="ar-dict-card" style="padding:16px 18px;">{_render_dict_card_html(r_item)}</div>', unsafe_allow_html=True)
                rc1, rc2 = st.columns(2)
                with rc1:
                    if st.button("🔊 발음 듣기", key="ar_rdr_res_tts", use_container_width=True):
                        _speak_tts(r_item.get("word", ""))
                with rc2:
                    if rl.get("status") in ("added", "updated"):
                        st.success("✅ 단어장 저장됨")
                    else:
                        if st.button("💾 단어장 저장", key="ar_rdr_res_save", type="primary", use_container_width=True):
                            _, saved_w, st_code = db.add_ar_vocab_entry(date_str, r_item)
                            st.session_state.ar_reader_lookup["result"] = saved_w
                            st.session_state.ar_reader_lookup["status"] = st_code
                            st.toast(f"✅ '{r_item['word']}' 저장 완료!", icon="📚")
                            st.rerun()
        return

    # ── CASE B: 무료 공개본 서재 & 검색 화면 ──
    st.subheader("📖 무료 공개본 AR 책 읽기")
    st.caption("저작권이 만료되어 합법적으로 본문 전체를 읽을 수 있는 영어 원서만 검색·열람합니다. (0토큰 · 최신 저작권 책은 검색되지 않습니다)")

    # 1) 읽던 책 이어서 읽기 (북마크)
    bookmarks = db.get_ar_reader_bookmarks()
    if bookmarks:
        st.markdown("#### 🔖 읽던 책 이어서 읽기")
        for b_idx, bm in enumerate(bookmarks[:6]):
            col_bi, col_bo, col_bd = st.columns([4.2, 1.3, 0.7])
            with col_bi:
                pg = bm.get("page", 1)
                tot = max(1, bm.get("total_pages", 1))
                pct = round((pg / tot) * 100)
                st.markdown(
                    f"**📘 {bm.get('title', '')}** ({bm.get('author') or '저자 미상'})  \n"
                    f"<span style='color:#64748b;font-size:0.88rem;'>📄 {pg} / {tot} 페이지 ({pct}%) · 마지막 독서: {bm.get('updated_at', '')[:10]}</span>",
                    unsafe_allow_html=True,
                )
            with col_bo:
                if st.button("📖 이어 읽기", key=f"ar_bm_open_{b_idx}", type="primary", use_container_width=True):
                    if _open_free_book_into_reader(bm):
                        st.rerun()
            with col_bd:
                if st.button("🗑️", key=f"ar_bm_del_{b_idx}", use_container_width=True):
                    db.delete_ar_reader_bookmark(bm["book_id"])
                    st.rerun()
        st.markdown("---")

    # 2) AR 지수별 무료 원서 탭 + 직접 검색 탭
    tab_labels = [
        f"{lbl} ({len(utils.FREE_AR_LEVEL_CATALOG.get(code, []))}권)"
        for code, lbl, _ in utils.FREE_AR_LEVEL_TABS
    ] + ["🔎 무료 책 직접 검색"]

    ar_tabs = st.tabs(tab_labels)

    for t_idx, (band_code, band_label, band_desc) in enumerate(utils.FREE_AR_LEVEL_TABS):
        with ar_tabs[t_idx]:
            st.caption(f"**{band_label}** · {band_desc} — 클릭하면 깨짐 없는 정식 교정 본문을 바로 읽을 수 있습니다.")
            band_books = utils.FREE_AR_LEVEL_CATALOG.get(band_code, [])
            for b_i, item in enumerate(band_books):
                ia_id = item["ia_id"]
                cover_url = f"https://archive.org/services/img/{ia_id}"
                col_ci, col_cm, col_cr = st.columns([0.85, 3.85, 1.4])
                with col_ci:
                    st.image(cover_url, width=64)
                with col_cm:
                    st.markdown(
                        f"**{b_i + 1}. {item['title']}** "
                        f"<span style='background:#fef3c7;color:#92400e;padding:2px 9px;border-radius:999px;font-size:0.8rem;font-weight:800;'>🎯 AR {item['ar_level']:.1f}</span>  \n"
                        f"<span style='color:#475569;font-size:0.88rem;'>✍️ {item['author']} · <span style='color:#15803d;font-weight:700;'>📖 무료 정식 교정본</span></span>  \n"
                        f"<span style='color:#64748b;font-size:0.86rem;'>{item['desc']}</span>",
                        unsafe_allow_html=True,
                    )
                with col_cr:
                    st.markdown("<div style='margin-top: 10px;'></div>", unsafe_allow_html=True)
                    if st.button("📖 바로 읽기", key=f"ar_lvl_read_{band_code}_{b_i}", type="primary", use_container_width=True):
                        meta_obj = {
                            "book_id": ia_id,
                            "title": item["title"],
                            "author": item["author"],
                            "cover_url": cover_url,
                            "ia_ids": [ia_id],
                            "ar_level": item["ar_level"],
                        }
                        if _open_free_book_into_reader(meta_obj):
                            st.rerun()

    # 마지막 탭: 무료 공개본 직접 검색
    with ar_tabs[-1]:
        st.caption("목록에 없는 다른 저작권 만료 무료 영어 원서를 Project Gutenberg 정식 교정본에서 직접 검색합니다. (열면 예상 AR 지수를 자동 계산해 드려요!)")
        with st.form("ar_free_book_search_form", clear_on_submit=False):
            col_fq, col_fb = st.columns([4.2, 1.3])
            with col_fq:
                fq_input = st.text_input(
                    "무료 공개본 영어 원서 검색",
                    placeholder="예: Robinson Crusoe, Jungle Book, Grimm, Andersen",
                    key="ar_free_book_query_in",
                )
            with col_fb:
                st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
                fq_submit = st.form_submit_button("🔎 무료 책 검색", type="primary", use_container_width=True)

        if fq_submit:
            run_q = fq_input.strip()
            if not run_q:
                st.warning("검색할 책 제목을 입력해 주세요.")
            else:
                t0 = time.perf_counter()
                with st.spinner(f"📚 '{run_q}' 무료 공개본 검색 중... (0토큰)"):
                    free_list = utils.search_free_public_books(run_q, max_results=60)
                st.session_state.ar_free_search_results = free_list
                st.session_state.ar_free_search_query = run_q
                st.session_state.ar_free_search_sec = round(time.perf_counter() - t0, 2)
                st.session_state.ar_free_search_page = 1
                st.rerun()

        if st.session_state.get("ar_free_search_query"):
            flist = st.session_state.get("ar_free_search_results", [])
            fquery = st.session_state.get("ar_free_search_query", "")
            fsec = st.session_state.get("ar_free_search_sec", 0.0)
            if not flist:
                st.warning(
                    f"📭 **'{fquery}'**에 해당하는 **무료 공개본(저작권 만료)** 원서를 찾지 못했습니다.  \n"
                    "최신 저작권 AR 책은 본문이 공개되지 않으므로, 줄거리 요약과 어려운 단어 정리는 **🔎 책 검색 · 표지 찍기**를 이용해 주세요."
                )
            else:
                per_pg = 10
                tot_pg = max(1, (len(flist) + per_pg - 1) // per_pg)
                c_pg = min(max(1, st.session_state.get("ar_free_search_page", 1)), tot_pg)
                st.session_state.ar_free_search_page = c_pg
                s_i = (c_pg - 1) * per_pg
                page_flist = flist[s_i:s_i + per_pg]

                st.markdown(f"#### 📖 '{fquery}' 무료 공개본 검색 결과 (총 {len(flist)}권 · {fsec:.2f}초 · 0토큰)")
                for li, fb in enumerate(page_flist):
                    gi = s_i + li
                    col_i, col_m, col_r = st.columns([0.85, 3.85, 1.4])
                    with col_i:
                        if fb.get("cover_url"):
                            st.image(fb["cover_url"], width=64)
                        else:
                            st.markdown("<div style='font-size:2.3rem;text-align:center;'>📖</div>", unsafe_allow_html=True)
                    with col_m:
                        yr = f" ({fb['year']})" if fb.get("year") else ""
                        st.markdown(
                            f"**{gi + 1}. {fb['title']}**{yr}  \n"
                            f"<span style='color:#475569;font-size:0.9rem;'>✍️ {fb.get('author') or '저자 미상'} · <span style='color:#15803d;font-weight:700;'>📖 무료 공개본</span></span>",
                            unsafe_allow_html=True,
                        )
                    with col_r:
                        st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
                        if st.button("📖 읽기 시작", key=f"ar_free_open_{c_pg}_{gi}", type="primary", use_container_width=True):
                            if _open_free_book_into_reader(fb):
                                st.rerun()

                if tot_pg > 1:
                    fp1, fp2, fp3 = st.columns([1.2, 2.6, 1.2])
                    with fp1:
                        if st.button("◀ 이전", disabled=(c_pg <= 1), key="ar_free_pg_prev", use_container_width=True):
                            st.session_state.ar_free_search_page = c_pg - 1
                            st.rerun()
                    with fp2:
                        st.markdown(f"<div style='text-align:center;margin-top:8px;font-weight:700;color:#475569;'>페이지 {c_pg} / {tot_pg} (총 {len(flist)}권)</div>", unsafe_allow_html=True)
                    with fp3:
                        if st.button("다음 ▶", disabled=(c_pg >= tot_pg), key="ar_free_pg_next", use_container_width=True):
                            st.session_state.ar_free_search_page = c_pg + 1
                            st.rerun()


def _render_recent_books_picker():
    """이전에 읽은 AR 책을 1클릭으로 다시 선택해 이어서 단어를 찾을 수 있는 화면입니다."""
    all_books = db.get_ar_vocab_books()
    if not all_books:
        st.info("아직 기록된 AR 책이 없어요. 왼쪽 **🔎 책 검색 · 표지 찍기**에서 첫 AR 책을 검색하거나 제목을 입력해 시작해 보세요!")
        return

    all_records = db.get_all_ar_vocab()
    reading_log = db.get_ar_reading_books()
    guides_map = {
        str(g.get("title", "")).strip().lower(): g
        for g in db.load_ar_book_guides()
        if g.get("known")
    }
    stats_map = {}
    for b in all_books:
        bk = b.lower()
        stats_map[bk] = {"title": b, "words": [], "dates": set(), "guide": guides_map.get(bk)}
    for d, b_list in reading_log.items():
        for b in (b_list or []):
            bk = str(b).strip().lower()
            if bk in stats_map:
                stats_map[bk]["dates"].add(d)
    for rec in all_records:
        bt = str(rec.get("book_title", "")).strip()
        if bt and bt.lower() in stats_map:
            stats_map[bt.lower()]["words"].append(rec)
            if rec.get("date"):
                stats_map[bt.lower()]["dates"].add(rec["date"])

    st.caption("이전에 읽던 AR 책을 고르면 바로 **2️⃣ 단어 · 문장 찾기**로 이동해 이어서 기록할 수 있어요.")
    ar_quiz_base_url = config_manager.get_ar_quiz_url()
    date_str = st.session_state.get("ar_lookup_date", datetime.now().date()).strftime("%Y-%m-%d")

    for idx, b_title in enumerate(all_books[:20]):
        info = stats_map[b_title.lower()]
        words = info["words"]
        mem_cnt = sum(1 for w in words if w.get("memorized"))
        dates_sorted = sorted(info["dates"], reverse=True)
        recent_d = dates_sorted[0] if dates_sorted else "-"
        guide = info.get("guide")
        author = guide.get("author", "") if guide else ""

        c_img, c_info, c_act = st.columns([0.8, 3.7, 1.7])
        with c_img:
            if guide and guide.get("cover_url"):
                st.image(guide["cover_url"], width=62)
            else:
                st.markdown("<div style='font-size:2.3rem;text-align:center;margin-top:6px;'>📘</div>", unsafe_allow_html=True)
        with c_info:
            author_bit = f" · ✍️ {_esc(author)}" if author else ""
            st.markdown(
                f"""
                <div class="ar-book-shelf-card" style="padding:12px 16px;margin-bottom:6px;">
                    <div style="font-size:1.1rem;font-weight:900;color:#78350f;">📘 {_esc(b_title)}</div>
                    <div style="font-size:0.85rem;color:#92400e;margin-top:2px;">
                        📅 최근 독서: {_esc(recent_d)}{author_bit} · 📝 단어 <b>{len(words)}개</b> (암기 {mem_cnt}개)
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c_act:
            st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
            if st.button("📘 이어서 단어 찾기 →", key=f"ar_recent_pick_{idx}", type="primary", use_container_width=True):
                _select_active_book(b_title, author=author, date_str=date_str, go_to_study=True)
                st.rerun()
            _render_ar_quiz_button(b_title, ar_quiz_base_url, author=author)


def _render_step_select_book():
    """1단계: 오늘 읽을 AR 책 선택 (검색/표지 찍기 · 최근 읽은 책 · 무료 원서 읽기)."""
    if "ar_select_sub" not in st.session_state:
        st.session_state.ar_select_sub = "search"

    # 무료 원서 리더기가 열려 있거나 바로 열기 요청이 온 경우 무료 읽기 하위 뷰로 유지
    if st.session_state.get("ar_reader_open_request") or st.session_state.get("ar_reader_book"):
        st.session_state.ar_select_sub = "free_reader"

    sub_items = [
        ("search", "🔎 책 검색 · 표지 찍기"),
        ("recent", "📚 최근 읽은 책 이어 읽기"),
        ("free_reader", "📖 무료 원서 읽기"),
    ]
    sub_cols = st.columns(len(sub_items))
    for col, (sid, slabel) in zip(sub_cols, sub_items):
        with col:
            is_act = (st.session_state.ar_select_sub == sid)
            if st.button(slabel, key=f"ar_sel_sub_{sid}", type="primary" if is_act else "secondary", use_container_width=True):
                st.session_state.ar_select_sub = sid
                if sid != "free_reader":
                    st.session_state.ar_reader_book = None
                st.rerun()

    st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
    sub = st.session_state.ar_select_sub
    if sub == "search":
        _render_tab_book_guide()
    elif sub == "recent":
        _render_recent_books_picker()
    elif sub == "free_reader":
        _render_tab_free_reader()


def _render_step_study_now():
    """2단계: 선택한 책을 읽으며 모르는 단어 · 문장 바로 찾기."""
    if "ar_study_sub" not in st.session_state:
        st.session_state.ar_study_sub = "word"

    sub_items = [
        ("word", "🔍 모르는 단어 찾기"),
        ("sentence", "📖 어려운 문장 분석 (단어·숙어 추출)"),
    ]
    sub_cols = st.columns(len(sub_items))
    for col, (sid, slabel) in zip(sub_cols, sub_items):
        with col:
            is_act = (st.session_state.ar_study_sub == sid)
            if st.button(slabel, key=f"ar_study_sub_{sid}", type="primary" if is_act else "secondary", use_container_width=True):
                st.session_state.ar_study_sub = sid
                st.rerun()

    st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
    if st.session_state.ar_study_sub == "sentence":
        _render_tab_sentence_analyzer()
    else:
        _render_tab_lookup()


def _render_step_my_vocab():
    """3단계: 저장한 단어장 정리 (책별 · 날짜별 · 전체 검색)."""
    if "ar_vocab_sub" not in st.session_state:
        st.session_state.ar_vocab_sub = "by_book"

    sub_items = [
        ("by_book", "📚 책별 정리"),
        ("by_date", "📅 날짜별 정리"),
        ("all_archive", "🗂️ 전체 단어 검색"),
    ]
    sub_cols = st.columns(len(sub_items))
    for col, (sid, slabel) in zip(sub_cols, sub_items):
        with col:
            is_act = (st.session_state.ar_vocab_sub == sid)
            if st.button(slabel, key=f"ar_vocab_sub_{sid}", type="primary" if is_act else "secondary", use_container_width=True):
                if sid == "by_book":
                    st.session_state.ar_selected_book_view = None
                st.session_state.ar_vocab_sub = sid
                st.rerun()

    st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)
    sub = st.session_state.ar_vocab_sub
    if sub == "by_book":
        _render_tab_by_book()
    elif sub == "by_date":
        _render_tab_by_date()
    else:
        _render_tab_all_archive()


def _render_active_book_banner(active_tab):
    """상단 고정 '현재 읽는 AR 책' 상태 바 — 어디서든 단어 찾기 · AR 시험 보기로 1클릭 이동."""
    cur_book = str(st.session_state.get("ar_current_book", "") or "").strip()
    cur_author = str(st.session_state.get("ar_current_author", "") or "").strip()
    date_str = st.session_state.get("ar_lookup_date", datetime.now().date()).strftime("%Y-%m-%d")

    if cur_book:
        if not cur_author:
            cur_author = _find_cached_author(cur_book)
            if cur_author:
                st.session_state.ar_current_author = cur_author
        author_bit = f" · ✍️ {_esc(cur_author)}" if cur_author else ""
        today_book_cnt = sum(
            1
            for x in db.load_ar_vocab(date_str)
            if str(x.get("book_title", "")).strip().lower() == cur_book.lower()
        )
        c_info, c_act1, c_act2 = st.columns([3.4, 1.4, 1.4])
        with c_info:
            st.markdown(
                f"""
                <div class="ar-active-book-bar">
                    <div class="ar-active-book-label">📘 지금 읽는 AR 책</div>
                    <div class="ar-active-book-title">{_esc(cur_book)}</div>
                    <div class="ar-active-book-meta">📅 {_esc(date_str)}{author_bit} · 오늘 이 책 단어 <b>{today_book_cnt}개</b></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c_act1:
            st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)
            if active_tab != "study_now":
                if st.button("🔍 단어 찾기 →", key="ar_banner_go_study", type="primary", use_container_width=True):
                    st.session_state.ar_active_tab = "study_now"
                    st.session_state.ar_study_sub = "word"
                    st.rerun()
            else:
                if st.button("🔄 다른 책 선택", key="ar_banner_change_book", use_container_width=True):
                    st.session_state.ar_active_tab = "select_book"
                    st.session_state.ar_select_sub = "search"
                    st.rerun()
        with c_act2:
            st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)
            _render_ar_quiz_button(cur_book, config_manager.get_ar_quiz_url(), author=cur_author)
    elif active_tab == "study_now":
        c_msg, c_go = st.columns([4.2, 1.8])
        with c_msg:
            st.info("📘 **먼저 읽을 AR 책을 선택하면** 찾은 단어가 책별로 자동 정리되고, **🎓 AR 시험 보기** 버튼도 바로 떠요! (책 없이 바로 검색도 가능해요)")
        with c_go:
            if st.button("1️⃣ 책 선택하러 가기", key="ar_banner_pick_book", type="primary", use_container_width=True):
                st.session_state.ar_active_tab = "select_book"
                st.session_state.ar_select_sub = "search"
                st.rerun()


def render_ar_vocab_page():
    """AR 독서 단어장 메인 페이지 렌더링 (1단계 책 선택 → 2단계 단어·문장 찾기 → 3단계 내 단어장 → 4단계 복습)"""
    _inject_ar_styles()

    # 지연 적용 상태(pending keys)를 위젯 렌더링 전에 안전하게 반영
    if "ar_lookup_date" not in st.session_state:
        st.session_state.ar_lookup_date = datetime.now().date()
    if "ar_pending_book_title" in st.session_state:
        pending_bk = st.session_state.pop("ar_pending_book_title")
        st.session_state.ar_current_book = pending_bk
        if not pending_bk:
            st.session_state.ar_current_author = ""
        else:
            st.session_state.ar_current_author = _find_cached_author(pending_bk)
    if "ar_pending_book_toast" in st.session_state:
        st.toast(st.session_state.pop("ar_pending_book_toast"), icon="✅")

    # 기존 세션 호환: 예전 8개 탭 ID가 남아있으면 새 4단계 탭으로 자동 매핑
    legacy_tab_map = {
        "lookup": ("study_now", "ar_study_sub", "word"),
        "sentence": ("study_now", "ar_study_sub", "sentence"),
        "book_guide": ("select_book", "ar_select_sub", "search"),
        "free_reader": ("select_book", "ar_select_sub", "free_reader"),
        "by_date": ("my_vocab", "ar_vocab_sub", "by_date"),
        "by_book": ("my_vocab", "ar_vocab_sub", "by_book"),
        "all_archive": ("my_vocab", "ar_vocab_sub", "all_archive"),
        "flashcard": ("review", None, None),
    }
    if "ar_active_tab" not in st.session_state:
        st.session_state.ar_active_tab = "select_book"
    elif st.session_state.ar_active_tab in legacy_tab_map:
        new_tab, sub_key, sub_val = legacy_tab_map[st.session_state.ar_active_tab]
        st.session_state.ar_active_tab = new_tab
        if sub_key and sub_val:
            st.session_state[sub_key] = sub_val

    st.title("📚 AR 독서 단어장")
    st.caption("① 오늘 읽을 **책 선택** → ② 읽으며 **단어·문장 찾기** → ③ **내 단어장** 정리 → ④ **플래시카드 복습** 순서로 간편하게 공부해요!")

    # ── 상단 클릭 가능한 요약 통계 카드 (4개) ──
    stats = db.get_ar_vocab_stats()
    today_str = datetime.now().strftime("%Y-%m-%d")
    total_w = stats["total_words"]
    mem_w = stats["memorized_count"]
    mem_pct = round((mem_w / total_w) * 100) if total_w > 0 else 0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        if st.button(
            f"📅 오늘 단어 · **{stats['today_count']}개**\n\n{today_str} 보기 →",
            key="ar_kpi_today_btn",
            use_container_width=True,
        ):
            dates = db.get_ar_vocab_dates()
            if today_str in dates:
                st.session_state.ar_manage_date = today_str
            st.session_state.ar_active_tab = "my_vocab"
            st.session_state.ar_vocab_sub = "by_date"
            st.rerun()
    with k2:
        if st.button(
            f"📖 누적 단어 · **{total_w}개**\n\n{stats['total_dates']}일 전체 검색 →",
            key="ar_kpi_total_btn",
            use_container_width=True,
        ):
            st.session_state.ar_active_tab = "my_vocab"
            st.session_state.ar_vocab_sub = "all_archive"
            st.rerun()
    with k3:
        if st.button(
            f"✅ 암기 완료 · **{mem_w}개**\n\n암기율 {mem_pct}% · 복습 →",
            key="ar_kpi_mem_btn",
            use_container_width=True,
        ):
            st.session_state.ar_active_tab = "review"
            st.rerun()
    with k4:
        if st.button(
            f"📘 읽은 AR 책 · **{stats['book_count']}권**\n\n책별 정리 보기 →",
            key="ar_kpi_books_btn",
            use_container_width=True,
        ):
            st.session_state.ar_selected_book_view = None
            st.session_state.ar_active_tab = "my_vocab"
            st.session_state.ar_vocab_sub = "by_book"
            st.rerun()

    st.markdown("<div style='margin-top: 6px;'></div>", unsafe_allow_html=True)

    # ── 4단계 메인 프로세스 네비게이션 ──
    nav_items = [
        ("select_book", "1️⃣ 책 선택"),
        ("study_now", "2️⃣ 단어 · 문장 찾기"),
        ("my_vocab", "3️⃣ 내 단어장"),
        ("review", "4️⃣ 복습"),
    ]
    nav_cols = st.columns(len(nav_items))
    for col, (tab_id, tab_label) in zip(nav_cols, nav_items):
        with col:
            is_active = (st.session_state.ar_active_tab == tab_id)
            if st.button(
                tab_label,
                key=f"ar_nav_{tab_id}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if tab_id == "my_vocab":
                    st.session_state.ar_selected_book_view = None
                st.session_state.ar_active_tab = tab_id
                st.rerun()

    # ── 현재 읽는 AR 책 상태 바 (선택된 책이 있으면 항상 표시) ──
    active = st.session_state.ar_active_tab
    _render_active_book_banner(active)

    st.markdown("---")

    if active == "select_book":
        _render_step_select_book()
    elif active == "study_now":
        _render_step_study_now()
    elif active == "my_vocab":
        _render_step_my_vocab()
    elif active == "review":
        _render_tab_flashcard()
