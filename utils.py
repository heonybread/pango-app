import re
import pandas as pd
import io

try:
    import spacy
    _nlp = spacy.load("en_core_web_sm")
except ImportError:
    _nlp = None
except OSError:
    _nlp = None

def create_sample_excel():
    """
    Creates a sample Excel file with '단어' and '예문' columns.
    Returns a BytesIO object.
    """
    data = {"단어": ["apple", "banana"], "예문": ["I love apple pie.", "He ate a banana for breakfast."]}
    df = pd.DataFrame(data)
    
    # Store in a buffer
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Sheet1')
    
    return output.getvalue()

def get_all_inflections(word):
    """
    Generates potential inflections/tenses/plurals for a word to enable robust matching.
    Includes common irregular verbs, consonant doubling, t-to-ies, and e-drop rules.
    """
    word = word.lower().strip()
    if not word:
        return []
        
    inflections = {word}
    
    # Common irregular tenses dictionary
    irregular_map = {
        "go": ["went", "gone", "going", "goes"],
        "take": ["took", "taken", "taking", "takes"],
        "write": ["wrote", "written", "writing", "writes"],
        "run": ["ran", "running", "runs"],
        "swim": ["swam", "swum", "swimming", "swims"],
        "fly": ["flew", "flown", "flying", "flies"],
        "do": ["did", "done", "doing", "does"],
        "see": ["saw", "seen", "seeing", "sees"],
        "eat": ["ate", "eaten", "eating", "eats"],
        "drink": ["drank", "drunk", "drinking", "drinks"],
        "sing": ["sang", "sung", "singing", "sings"],
        "begin": ["began", "begun", "beginning", "begins"],
        "break": ["broke", "broken", "breaking", "breaks"],
        "choose": ["chose", "chosen", "choosing", "chooses"],
        "come": ["came", "coming", "comes"],
        "draw": ["drew", "drawn", "drawing", "draws"],
        "drive": ["drove", "driven", "driving", "drives"],
        "fall": ["fell", "fallen", "falling", "falls"],
        "give": ["gave", "given", "giving", "gives"],
        "grow": ["grew", "grown", "growing", "grows"],
        "know": ["knew", "known", "knowing", "knows"],
        "ride": ["rode", "ridden", "riding", "rides"],
        "speak": ["spoke", "spoken", "speaking", "speaks"],
        "steal": ["stole", "stolen", "stealing", "steals"],
        "throw": ["threw", "thrown", "throwing", "throws"],
        "wear": ["wore", "worn", "wearing", "wears"],
        "win": ["won", "winning", "wins"],
        "lose": ["lost", "losing", "loses"],
        "keep": ["kept", "keeping", "keeps"],
        "sleep": ["slept", "sleeping", "sleeps"],
        "feel": ["felt", "feeling", "feels"],
        "leave": ["left", "leaving", "leaves"],
        "meet": ["met", "meeting", "meets"],
        "bring": ["brought", "bringing", "brings"],
        "buy": ["bought", "buying", "buys"],
        "catch": ["caught", "catching", "catches"],
        "fight": ["fought", "fighting", "fights"],
        "teach": ["taught", "teaching", "teaches"],
        "think": ["thought", "thinking", "thinks"],
        "say": ["said", "saying", "says"],
        "make": ["made", "making", "makes"],
        "find": ["found", "finding", "finds"],
        "hear": ["heard", "hearing", "hears"],
        "tell": ["told", "telling", "tells"],
        "sell": ["sold", "selling", "sells"],
        "pay": ["paid", "paying", "pays"],
        "stand": ["stood", "standing", "stands"],
        "understand": ["understood", "understanding", "understands"],
        "spend": ["spent", "spending", "spends"],
        "send": ["sent", "sending", "sends"],
        "build": ["built", "building", "builds"],
        "lend": ["lent", "lending", "lends"],
        "read": ["reading", "reads"],
        "cut": ["cutting", "cuts"],
        "put": ["putting", "puts"],
        "hit": ["hitting", "hits"],
        "hurt": ["hurting", "hurts"],
        "let": ["letting", "lets"],
        "set": ["setting", "sets"],
        "cost": ["costing", "costs"],
        "beat": ["beaten", "beating", "beats"],
        "arise": ["arose", "arisen", "arising", "arises"],
        "awake": ["awoke", "awaken", "awaking", "awakes"],
        "bear": ["bore", "borne", "bearing", "bears"],
        "bend": ["bent", "bending", "bends"],
        "bet": ["betting", "bets"],
        "bite": ["bit", "bitten", "biting", "bites"],
        "bleed": ["bled", "bleeding", "bleeds"],
        "blow": ["blew", "blown", "blowing", "blows"],
        "breed": ["bred", "breeding", "breeds"],
        "dig": ["dug", "digging", "digs"],
        "feed": ["fed", "feeding", "feeds"],
        "freeze": ["froze", "frozen", "freezing", "freezes"],
        "hang": ["hung", "hanging", "hangs"],
        "hide": ["hid", "hidden", "hiding", "hides"],
        "hold": ["held", "holding", "holds"],
        "lay": ["laid", "laying", "lays"],
        "lead": ["led", "leading", "leads"],
        "lie": ["lay", "lain", "lying", "lies"],
        "light": ["lit", "lighted", "lighting", "lights"],
        "mean": ["meant", "meaning", "means"],
        "ring": ["rang", "rung", "ringing", "rings"],
        "rise": ["rose", "risen", "rising", "rises"],
        "shake": ["shook", "shaken", "shaking", "shakes"],
        "shine": ["shone", "shining", "shines"],
        "shoot": ["shot", "shooting", "shoots"],
        "shut": ["shutting", "shuts"],
        "slide": ["slid", "sliding", "slides"],
        "smell": ["smelt", "smelled", "smelling", "smells"],
        "spell": ["spelt", "spelled", "spelling", "spells"],
        "spill": ["spilt", "spilled", "spilling", "spills"],
        "spin": ["spun", "spinning", "spins"],
        "spit": ["spat", "spitting", "spits"],
        "split": ["splitting", "splits"],
        "spoil": ["spoilt", "spoiled", "spoiling", "spoils"],
        "spread": ["spreading", "spreads"],
        "spring": ["sprang", "sprung", "springing", "springs"],
        "stick": ["stuck", "sticking", "sticks"],
        "sting": ["stung", "stinging", "stings"],
        "strike": ["struck", "striking", "strikes"],
        "swear": ["swore", "sworn", "swearing", "swears"],
        "sweep": ["swept", "sweeping", "sweeps"],
        "swing": ["swung", "swinging", "swings"],
        "tear": ["tore", "torn", "tearing", "tears"],
        "wake": ["woke", "woken", "waking", "wakes"],
        "weep": ["wept", "weeping", "weeps"],
        "forget": ["forgot", "forgotten", "forgetting", "forgets"],
        "forgive": ["forgave", "forgiven", "forgiving", "forgives"],
    }
    
    if word in irregular_map:
        inflections.update(irregular_map[word])
        
    # Regular suffixes
    for suffix in ["s", "es", "ed", "ing", "er", "est"]:
        inflections.add(word + suffix)
        
    # ending in 'y'
    if word.endswith("y") and len(word) > 1:
        root = word[:-1]
        inflections.update([root + "ies", root + "ied", root + "ying"])
        
    # ending in 'e'
    if word.endswith("e") and len(word) > 1:
        root = word[:-1]
        inflections.update([root + "ing", root + "ed", root + "es", word + "s", word + "d"])
        
    # consonant doubling (e.g. clap -> clapped)
    vowels = "aeiou"
    if len(word) >= 2:
        last_char = word[-1]
        second_last = word[-2]
        is_consonant = last_char in "bcdfghjklmnpqrstvz"
        is_vowel = second_last in vowels
        
        is_double_vowel = False
        if len(word) >= 3:
            third_last = word[-3]
            if third_last in vowels:
                is_double_vowel = True
                
        if is_consonant and is_vowel and not is_double_vowel:
            doubled_root = word + last_char
            inflections.update([doubled_root + "ed", doubled_root + "ing", doubled_root + "er", doubled_root + "est"])
            
    return list(inflections)


def get_blanked_sentence(sentence, word, inflected_form=None):
    """
    Replaces the target word (and its common variations like plurals/past tense) 
    in the sentence with [ ______ ].
    Uses spacy for semantic matching if available, otherwise falls back to basic regex.
    """
    if not word or not sentence:
        return sentence

    # If we have an explicitly provided inflected form (from AI), use it first!
    if inflected_form:
        escaped_inflected = re.escape(inflected_form)
        pattern = re.compile(rf'\b{escaped_inflected}\b', re.IGNORECASE)
        if pattern.search(sentence):
            blanked = pattern.sub("[ ______ ]", sentence)
            return re.sub(r'\s+', ' ', blanked).strip()

    if _nlp is not None:
        try:
            # Process the target word to get its lemma
            word_doc = _nlp(word)
            target_lemma = word_doc[0].lemma_.lower() if word_doc else word.lower()
            
            # Process the sentence
            sent_doc = _nlp(sentence)
            
            blanked = ""
            for token in sent_doc:
                if token.lemma_.lower() == target_lemma or token.text.lower() == word.lower():
                    blanked += "[ ______ ]" + token.whitespace_
                else:
                    blanked += token.text_with_ws
            
            # Clean up potential extra spaces around blanks
            blanked = re.sub(r'\[ ______ \](?:\s*\[ ______ \])+', '[ ______ ]', blanked)
            return blanked.strip()
        except Exception:
            pass # Fallback to regex

    # Fallback: Smart regex inflection matcher
    inflections = get_all_inflections(word)
    inflections.sort(key=len, reverse=True)
    escaped_forms = [re.escape(f) for f in inflections]
    pattern = re.compile(rf'\b(?:{"|".join(escaped_forms)})\b', re.IGNORECASE)
    blanked = pattern.sub("[ ______ ]", sentence)
    return re.sub(r'\s+', ' ', blanked).strip()


def check_answer(user_input, correct_answer):
    """
    Compares user input with correct answer.
    """
    if not user_input:
        return False
    return user_input.strip().lower() == correct_answer.strip().lower()


def normalize_sentence_to_base_word(sentence, word):
    """
    Converts any inflected/inflectional forms of the word in the sentence (plurals, past tense)
    back to the dictionary base word so that the puzzle matches the sentence context exactly.
    """
    if not word or not sentence:
        return sentence
        
    if _nlp is not None:
        try:
            word_doc = _nlp(word)
            target_lemma = word_doc[0].lemma_.lower() if word_doc else word.lower()
            sent_doc = _nlp(sentence)
            
            normalized_tokens = []
            for token in sent_doc:
                if token.lemma_.lower() == target_lemma or token.text.lower() == word.lower():
                    # Keep original casing if word is capitalized
                    replacement = word
                    if token.text and token.text[0].isupper():
                        replacement = word[0].upper() + word[1:] if len(word) > 1 else word.upper()
                    normalized_tokens.append(replacement + token.whitespace_)
                else:
                    normalized_tokens.append(token.text_with_ws)
            return "".join(normalized_tokens).strip()
        except Exception:
            pass
            
    # Fallback: Smart regex inflection replacer
    inflections = get_all_inflections(word)
    inflections.sort(key=len, reverse=True)
    escaped_forms = [re.escape(f) for f in inflections]
    pattern = re.compile(rf'\b(?:{"|".join(escaped_forms)})\b', re.IGNORECASE)
    
    def replace_match(match):
        matched_text = match.group(0)
        if matched_text and matched_text[0].isupper():
            return word[0].upper() + word[1:] if len(word) > 1 else word.upper()
        return word
        
    sentence = pattern.sub(replace_match, sentence)
    return sentence.strip()


def _compress_image_to_jpeg_b64(img_or_bytes, max_side=1100, quality=78):
    """이미지를 경량 JPEG(최대 max_side px)로 압축해 base64 문자열로 반환합니다 (비전 토큰 절감)."""
    import base64
    from PIL import Image

    if isinstance(img_or_bytes, (bytes, bytearray)):
        img = Image.open(io.BytesIO(img_or_bytes))
    else:
        img = img_or_bytes
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    img_copy = img.copy()
    img_copy.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img_copy.save(buf, format="JPEG", quality=quality)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _generate_with_lightweight_gemini_multimodal(prompt, jpeg_b64_list, api_key, max_output_tokens=2600, timeout=28):
    """
    저비용·고한도 Flash-Lite 멀티모달 모델을 REST API로 호출합니다.
    - thinkingBudget=0 적용으로 불필요한 생각 토큰 0 억제
    - 429(쿼터 초과) / 503 발생 시 다음 경량 모델로 자동 순회 전환
    """
    import json
    import urllib.request
    import urllib.error

    parts = [{"text": prompt}]
    for b64_img in jpeg_b64_list:
        parts.append({"inlineData": {"mimeType": "image/jpeg", "data": b64_img}})

    last_error = None
    for model_name, supports_think_zero in AR_LIGHTWEIGHT_GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        gen_cfg = {
            "temperature": 0.1,
            "maxOutputTokens": max_output_tokens,
            "responseMimeType": "application/json",
        }
        if supports_think_zero:
            gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}

        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": gen_cfg,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            candidates = body.get("candidates", [])
            if candidates:
                out_parts = candidates[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in out_parts if isinstance(p, dict)).strip()
                if text:
                    return text, model_name
        except urllib.error.HTTPError as http_err:
            err_body = ""
            try:
                err_body = http_err.read().decode("utf-8", errors="ignore")[:180]
            except Exception:
                pass
            last_error = Exception(f"HTTP {http_err.code} ({model_name}): {err_body}")
        except Exception as e:
            last_error = e

    raise last_error if last_error else Exception("모든 경량 Gemini 모델 호출에 실패했습니다.")


def _normalize_extracted_vocab_pairs(raw_items):
    """추출된 단어 JSON 목록을 표준 구조로 정규화하고 빈 항목을 정리합니다."""
    cleaned = []
    if not isinstance(raw_items, list):
        return cleaned
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        w = str(item.get("word") or "").strip()
        ex = str(item.get("example") or "").strip()
        m = str(item.get("meaning") or "").strip()
        if not w:
            continue
        entry = {"word": w, "meaning": m, "example": ex}
        kh = item.get("kids_hint")
        if isinstance(kh, dict) and str(kh.get("korean_meaning") or "").strip():
            for k in ("korean_meaning", "riddle", "spelling_tip", "phonics_guide"):
                if k in kh and isinstance(kh[k], str):
                    kh[k] = re.compile(re.escape(w), re.IGNORECASE).sub("______", kh[k])
            entry["kids_hint"] = kh
        cleaned.append(entry)
    return cleaned


def extract_vocab_from_images(image_bytes_list, api_key, include_kids_hint=True):
    """
    사진(이미지 바이트 목록)에서 영어 단어·뜻·예문을
    경량 JPEG 압축 + Flash-Lite 모델 배치 호출로 누락 없이 저비용 추출합니다.
    """
    import json

    if not image_bytes_list or not api_key:
        return []

    jpeg_list = [_compress_image_to_jpeg_b64(b, max_side=1100, quality=78) for b in image_bytes_list]
    all_pairs = []
    seen_words = set()
    batch_size = 5

    for start in range(0, len(jpeg_list), batch_size):
        batch = jpeg_list[start:start + batch_size]
        prompt = (
            f"첨부된 영어 단어장 이미지 {len(batch)}장을 첫 장부터 마지막 장까지 한 장도 빠짐없이 모두 읽고, "
            "각 이미지에 나온 모든 영어 표제어(word), 예문(example), 간결한 한국어 뜻(meaning)을 전부 JSON 배열로만 추출해줘.\n"
            "규칙: 일부만 뽑고 생략하지 말고, 페이지에 나온 모든 단어를 순서대로 빠짐없이 포함할 것.\n"
            '형식: [{"word":"","meaning":"한글뜻","example":"예문"}]'
        )
        text, _ = _generate_with_lightweight_gemini_multimodal(
            prompt, batch, api_key=api_key, max_output_tokens=4096, timeout=35
        )
        clean_text = text.replace("```json", "").replace("```", "").strip()
        arr_match = re.search(r"\[.*\]", clean_text, re.DOTALL)
        parsed = json.loads(arr_match.group(0) if arr_match else clean_text)
        for item in _normalize_extracted_vocab_pairs(parsed):
            wk = item["word"].lower()
            if wk not in seen_words:
                seen_words.add(wk)
                all_pairs.append(item)

    if include_kids_hint and all_pairs:
        all_pairs = fetch_word_details_with_gemini(all_pairs, api_key)
    return all_pairs


def extract_vocab_from_pdf(pdf_bytes, api_key=None, include_kids_hint=True):
    """
    PDF에서 영어 단어와 예문을 누락 없이 저비용으로 추출합니다.
    1단계 (0토큰): PyMuPDF 디지털 텍스트 레이어 로컬 파싱 ('Sample sentence' 패턴)
    2단계 (초저토큰): 텍스트는 있지만 형식이 다른 디지털 PDF -> 페이지 청크별 텍스트만 Flash-Lite 호출 (잘림 없음)
    3단계 (저비용 비전): 스캔/이미지 PDF -> 경량 JPEG(1100px) 6장씩 배치 분할 + Flash-Lite 멀티모달 OCR (누락 방지 & 429 자동 우회)
    """
    import fitz  # PyMuPDF
    import json

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    spans = []
    raw_text_pages = []
    for page in doc:
        p_txt = (page.get_text("text") or "").strip()
        if p_txt:
            raw_text_pages.append(p_txt)
        blocks = page.get_text("dict")["blocks"]
        for b in blocks:
            if "lines" in b:
                for l in b["lines"]:
                    for s in l["spans"]:
                        text = s["text"].strip()
                        if text:
                            spans.append({
                                "text": text,
                                "size": s["size"],
                                "font": s["font"]
                            })

    def is_valid_word(text):
        t_low = text.lower()
        if any(k in t_low for k in ["lesson", "unit", "poly", "weekly", "monthly", "name", "date", "vocabulary", "page", "nfs"]):
            return False
        if len(text.split()) > 4:
            return False
        if not re.search(r'[a-zA-Z]', text):
            return False
        return True

    pairs = []

    if spans:
        segments = []
        current_segment = []

        for span in spans:
            current_segment.append(span)
            if re.search(r'(?i)sample\s*sentence', span["text"]):
                segments.append(current_segment)
                current_segment = []

        if current_segment:
            if segments:
                segments[-1].extend(current_segment)
            else:
                segments.append(current_segment)

        for seg in segments:
            marker_idx = -1
            for i, span in enumerate(seg):
                if re.search(r'(?i)sample\s*sentence', span["text"]):
                    marker_idx = i
                    break

            if marker_idx == -1:
                continue

            pre_marker_spans = seg[:marker_idx]
            word_candidates = [s for s in pre_marker_spans if is_valid_word(s["text"])]

            if not word_candidates:
                continue

            best_span = max(word_candidates, key=lambda x: x["size"])
            word = best_span["text"]
            word = re.sub(r'^\d+[\.\s]+', '', word).strip()

            marker_span_text = seg[marker_idx]["text"]
            match = re.search(r'(?i)sample\s*sentence\s*:?\s*(.*)', marker_span_text)
            example_parts = []
            if match and match.group(1).strip():
                example_parts.append(match.group(1).strip())

            for span in seg[marker_idx + 1:]:
                example_parts.append(span["text"])

            example = re.sub(r'\s+', ' ', " ".join(example_parts).strip())

            if word and example:
                pairs.append({
                    "word": word,
                    "example": example
                })

    # 2단계: 로컬 패턴은 안 맞았지만 디지털 텍스트가 있는 PDF -> 페이지 청크 분할 후 텍스트만 초저토큰 Flash-Lite로 전수 추출
    full_pdf_text = "\n\n".join(raw_text_pages).strip()
    if not pairs and api_key and len(re.findall(r"[A-Za-z]{2,}", full_pdf_text)) >= 6:
        try:
            text_chunks = []
            cur_chunk = []
            cur_len = 0
            for p_txt in raw_text_pages:
                if cur_chunk and cur_len + len(p_txt) > 5000:
                    text_chunks.append("\n\n".join(cur_chunk))
                    cur_chunk = [p_txt]
                    cur_len = len(p_txt)
                else:
                    cur_chunk.append(p_txt)
                    cur_len += len(p_txt)
            if cur_chunk:
                text_chunks.append("\n\n".join(cur_chunk))

            seen_w = set()
            collected = []
            for ch in text_chunks:
                txt_prompt = (
                    "아래 영어 단어장 PDF 텍스트에 나오는 모든 영어 표제어(word), 예문(example), 간결한 한국어 뜻(meaning)을 "
                    "처음부터 끝까지 하나도 빠짐없이 전부 JSON 배열로만 추출해줘.\n"
                    "규칙: 절대 일부만 뽑고 생략하지 말고, 모든 단어를 순서대로 포함할 것.\n"
                    '형식: [{"word":"","meaning":"한글뜻","example":"예문"}]\n'
                    f"텍스트:\n{ch}"
                )
                resp_text, _ = _generate_with_lightweight_gemini(
                    txt_prompt, api_key=api_key, max_output_tokens=4096, timeout=25
                )
                clean_text = resp_text.replace("```json", "").replace("```", "").strip()
                arr_match = re.search(r"\[.*\]", clean_text, re.DOTALL)
                for item in _normalize_extracted_vocab_pairs(json.loads(arr_match.group(0) if arr_match else clean_text)):
                    wk = item["word"].lower()
                    if wk not in seen_w:
                        seen_w.add(wk)
                        collected.append(item)
            pairs = collected
        except Exception:
            pairs = []

    # 3단계: 스캔/이미지 PDF -> 경량 JPEG 압축 + 6페이지씩 배치 분할 멀티모달 OCR (20개 이상 단어도 누락 방지!)
    if not pairs and api_key:
        page_jpegs = []
        mat = fitz.Matrix(1.25, 1.25)
        for page in doc:
            pix = page.get_pixmap(matrix=mat, alpha=False)
            img_bytes = pix.tobytes("jpeg")
            page_jpegs.append(_compress_image_to_jpeg_b64(img_bytes, max_side=1100, quality=78))

        seen_w = set()
        collected = []
        batch_size = 6
        for start in range(0, len(page_jpegs), batch_size):
            batch = page_jpegs[start:start + batch_size]
            prompt = (
                f"첨부된 영어 단어 공부용 PDF 페이지 이미지 {len(batch)}장을 첫 장부터 마지막 장까지 한 장도 빠짐없이 모두 읽고, "
                "모든 영어 표제어(word), 해당하는 예문(example, Sample sentence 등), 간결한 한국어 뜻(meaning)을 전부 JSON 배열로만 추출해줘.\n"
                "규칙: 페이지에 단어가 여러 개면 전부 추출하고, 절대 일부만 뽑고 중단하지 말 것.\n"
                '형식: [{"word":"","meaning":"한글뜻","example":"예문"}]'
            )
            text, _ = _generate_with_lightweight_gemini_multimodal(
                prompt, batch, api_key=api_key, max_output_tokens=4096, timeout=35
            )
            clean_text = text.replace("```json", "").replace("```", "").strip()
            arr_match = re.search(r"\[.*\]", clean_text, re.DOTALL)
            try:
                batch_items = _normalize_extracted_vocab_pairs(
                    json.loads(arr_match.group(0) if arr_match else clean_text)
                )
            except Exception:
                batch_items = []
            for item in batch_items:
                wk = item["word"].lower()
                if wk not in seen_w:
                    seen_w.add(wk)
                    collected.append(item)
        pairs = collected

    doc.close()
    return pairs


# ─── 로컬 사전 정의 키즈 힌트 (AI 호출 최소화용) ───────────────────
LOCAL_KIDS_HINTS = {
    "bow": {
        "korean_meaning": "인사하다 (몸을 굽혀 공손히 인사하는 행동!)",
        "emojis": "🙇‍♀️ 🙇‍♂️ 🎀 🎭",
        "riddle": "I mean bending your body forward to show respect at the end of a show.",
        "spelling_tip": "🪄 'b'는 볼록한 배 모양! 공연이 끝나고 예의 바르게 허리를 굽혀 인사(bow)하는 모습을 떠올려 봐요.",
        "phonics_guide": "🔊 'b'[ㅂ] 소리와 'ow'[아우] 소리가 결합되어 [바우](bow) 소리가 나고, 'b-o-w'로 구성됩니다."
    },
    "clap": {
        "korean_meaning": "박수치다 (두 손을 짝짝 부딪치는 행동!)",
        "emojis": "👏 🙌 🎶 🎭",
        "riddle": "I mean hitting your hands together to make a sound, especially to show you like a performance.",
        "spelling_tip": "🪄 고양이 발처럼 동그란 'c'로 시작해서, 손을 짝! 짝! 치는 clap(박수)을 기억해 봐요!",
        "phonics_guide": "🔊 'c'[ㅋ]와 'l'[ㄹ]이 만나 [클], 'a'[애]와 'p'[프]가 만나 [랩]이 합쳐져 [클랩](clap) 소리가 납니다."
    },
    "hum": {
        "korean_meaning": "콧노래를 부르다 (입을 다물고 음~음~ 노래하기!)",
        "emojis": "🎤 🎶 👄 😴",
        "riddle": "I mean making a low continuous sound with your mouth closed, like singing without words.",
        "spelling_tip": "🪄 입을 꾹 다물고 코로 음~음~ 콧노래(hum)를 불러봐요. 한숨을 쉬듯 입김 소리 'h'로 시작해요!",
        "phonics_guide": "🔊 'h'[ㅎ] 소리에 모음 'u'[어]와 받침 'm'[ㅁ] 소리가 만나 [험](hum) 소리가 완성됩니다."
    },
    "note": {
        "korean_meaning": "음표 / 공책 (음악의 소리를 적어두는 표시!)",
        "emojis": "🎵 🎶 📝 📓",
        "riddle": "I am a single sound in music, or a symbol written to show that sound.",
        "spelling_tip": "🪄 단어 맨 끝에 소리 없이 숨어 있는 마법사 'e'가 있어요! 예쁜 멜로디를 적어둔 note(음표)를 상상해요.",
        "phonics_guide": "🔊 'n'[ㄴ]과 'o'[오]가 만나 [노], 't'[트]와 묵음 'e'가 만나 [노트](note) 소리가 나며 e는 소리가 나지 않아요."
    },
    "volume": {
        "korean_meaning": "소리 크기 (볼륨!)",
        "emojis": "🔊 🔈 📢 📻",
        "riddle": "I show how loud or soft a sound or music is.",
        "spelling_tip": "🪄 소리 크기를 뜻해요. 승리의 'v'로 시작해서 세 조각으로 끊어 외워요: vo - lu - me! 끝에는 묵음 'e'가 있답니다.",
        "phonics_guide": "🔊 'vo'[보] + 'lu'[류] + 'me'[음]의 소리가 부드럽게 이어져 [볼륨](volume) 소리가 납니다."
    },
    "beat": {
        "korean_meaning": "박자 / 비트 (쿵쾅쿵쾅 리듬의 심장!)",
        "emojis": "🥁 🎵 💓 ⚡",
        "riddle": "I am the regular, repetitive sound or rhythm in music.",
        "spelling_tip": "🪄 신나는 리듬의 'beat'(박자)예요! 모음 'e'와 'a'가 다정하게 손을 잡고 길게 [이-] 소리를 내요.",
        "phonics_guide": "🔊 'b'[ㅂ] 소리와 길게 발음되는 'ea'[이-], 그리고 't'[트]가 조립되어 [비트](beat) 소리가 완성됩니다."
    },
    "concentrate": {
        "korean_meaning": "집중하다 (눈과 귀를 쫑긋 모으는 행동!)",
        "emojis": "🧠 🎯 🧐 📚",
        "riddle": "I mean giving all your attention and thoughts to something you are doing.",
        "spelling_tip": "🪄 아주 긴 단어는 3조각 피자로 쪼개서 조립해요: con(콘) - cen(센) - trate(트레이트)! 맨 끝에 마법사 'e'가 있어요.",
        "phonics_guide": "🔊 'con'[콘] + 'cen'[센] + 'trate'[트레이트] 3개의 음절이 결합되어 [콘센트레이트] 소리가 완성됩니다."
    },
    "creative": {
        "korean_meaning": "창의적인 (새롭고 멋진 생각을 해내는!)",
        "emojis": "🎨 💡 🧩 🌈",
        "riddle": "I describe someone who has new, original ideas and is good at making things.",
        "spelling_tip": "🪄 머릿속 번쩍이는 아이디어를 뜻해요. 세 아기 조각으로 나눠 외워요: cre(크리) - a(에이) - tive(티브)!",
        "phonics_guide": "🔊 'cre'[크리] + 'a'[에이] + 'tive'[티브]의 소리가 자연스럽게 모여 [크리에이티브]로 발음됩니다."
    },
    "imagine": {
        "korean_meaning": "상상하다 (머릿속으로 마법 같은 그림 그리기!)",
        "emojis": "💭 🦄 🧚‍♀️ 🌌",
        "riddle": "I mean forming a picture or idea in your mind of things that are not real.",
        "spelling_tip": "🪄 구름 속에 유니콘을 그리는 멋진 '상상(imagine)'이에요! 글자 세 부분인 i - ma - gine 순서대로 놓아봐요.",
        "phonics_guide": "🔊 'i'[이] + 'ma'[매] + 'gine'[진] 소리가 합쳐져 [이매진] 소리가 나며 철자는 'i-m-a-g-i-n-e'입니다."
    },
    "instrument": {
        "korean_meaning": "악기 (피아노, 기타처럼 예쁜 소리를 내는 도구!)",
        "emojis": "🎸 🎹 🎻 🎺",
        "riddle": "I am an object like a piano or guitar used for playing music.",
        "spelling_tip": "🪄 기타나 바이올린 같은 악기를 뜻해요. 아기 단어 세 묶음으로 암기해요: in(인) - stru(스트루) - ment(먼트)!",
        "phonics_guide": "🔊 'in'[인] + 'stru'[스트루] + 'ment'[먼트] 세 음절이 합쳐져 [인스트루먼트] 소리가 납니다."
    },
    "proud": {
        "korean_meaning": "자랑스러운 (어깨가 으쓱하고 기분 좋은!)",
        "emojis": "🎖️ 👑 🤩 👍",
        "riddle": "I describe the feeling of being very happy and pleased with what you or someone else did.",
        "spelling_tip": "🪄 자랑스러운(proud) 마음이에요. 가운데 'ou'가 [아우] 소리를 내며 뒤에 d[드]가 붙는답니다!",
        "phonics_guide": "🔊 'p'[ㅍ]와 'r'[ㄹ]이 뭉친 [프ㄹ] 소리에 'ou'[아우]와 'd'[드]가 합쳐져 [프라우드](proud) 소리가 납니다."
    },
    "rhythm": {
        "korean_meaning": "리듬 (발을 쿵짝쿵짝 구르게 만드는 규칙적인 소리!)",
        "emojis": "🥁 👣 🎵 ⚡",
        "riddle": "I am the pattern of beats or movements in music or dance.",
        "spelling_tip": "🪄 엉덩이를 흔들게 하는 신나는 '리듬(rhythm)'! 일반 모음 대신 'y'가 들어가서 [이] 소리를 내는 특별한 규칙이에요: r-h-y-t-h-m!",
        "phonics_guide": "🔊 'r'[ㄹ] 소리와 'hy'[이] 소리, 'thm'[듬] 소리가 합쳐져 부드럽게 [리듬](rhythm) 소리가 납니다."
    },
    "symbol": {
        "korean_meaning": "상징 (빨간 하트가 사랑을 나타내는 것처럼!)",
        "emojis": "❤️ ✝️ 🕊️ 🔣",
        "riddle": "I am a picture, sign, or object that stands for an idea or word.",
        "spelling_tip": "🪄 어떤 의미를 가진 대표 마크(상징)예요. 두 부분으로 나누어 철자를 기억해 봐요: sym(심) - bol(볼)!",
        "phonics_guide": "🔊 'sym'[심] 소리와 'bol'[볼] 소리가 매끄럽게 합쳐져 [심볼](symbol) 소리가 완성됩니다."
    },
    "expression": {
        "korean_meaning": "표현 (내 생각이나 기분을 얼굴이나 말로 보여주기!)",
        "emojis": "🗣️ 🎭 😃 😢",
        "riddle": "I mean showing what you think or feel by using words, look on your face, or actions.",
        "spelling_tip": "🪄 내 생각이나 기분을 겉으로 '표현(expression)'하는 단어예요. ex(엑스) - pres(프레스) - sion(션) 3덩이로 나누어 차례로 조립해요!",
        "phonics_guide": "🔊 'ex'[익스] + 'pres'[프레스] + 'sion'[션] 소리가 부드럽게 이어져 [익스프레션] 소리가 납니다. 맨 뒤의 'sion'은 [션] 소리가 나요!"
    },
    "performance": {
        "korean_meaning": "공연 / 연주 (멋진 무대 위에서 춤추고 연주하기!)",
        "emojis": "🎻 🎭 💃 🎤",
        "riddle": "I am a show, play, or music played before an audience.",
        "spelling_tip": "🪄 멋진 무대 위의 '공연(performance)'을 뜻해요. per(퍼) - for(포) - mance(먼스) 3가지 파트로 쪼개서 철자를 조립해 보세요!",
        "phonics_guide": "🔊 'per'[퍼] + 'for'[포] + 'mance'[먼스] 음절이 합쳐져 [퍼포먼스] 발음이 완성됩니다. 맨 끝의 'ce'는 [스] 소리가 나요!"
    },
    "relieved": {
        "korean_meaning": "안도하는 / 마음이 놓이는 (걱정이 사라져 마음이 편안해진 상태!)",
        "emojis": "😌 😮‍💨 🧼 🕊️",
        "riddle": "I mean feeling happy because something unpleasant or worrying has ended.",
        "spelling_tip": "🪄 마음이 안심하고 편안해진 'relieved(안도하는)' 상태예요! 'believe(믿다)'와 똑같이 'lie'가 [이-] 소리를 내는 마법을 부려요. re(리) - lie(리-) - ved(브드) 순으로 조립해 봐요!",
        "phonics_guide": "🔊 're'[리] 소리와 'lie'[리-] 장모음 소리, 그리고 'ved'[브드]가 합쳐져서 [릴리브드](relieved) 소리가 납니다. 여기서 'ie'는 [이-] 소리가 나요!"
    },
    "audience": {
        "korean_meaning": "관객 / 관중 (무대를 보러 와 준 고마운 분들!)",
        "emojis": "👥 🎭 👏 🎪",
        "riddle": "We are the people who gather to watch and listen to a play, movie, or concert.",
        "spelling_tip": "🪄 멋진 공연을 보러 온 관중들이에요! 'au'(아우)로 시작하고 뒤에 'di-ence'(디언스)가 붙어 하나가 돼요. 차례로 조립해 봐요!",
        "phonics_guide": "🔊 'au'[아-]와 'di'[디], 그리고 'ence'[언스]의 세 음절이 합쳐져 [아디언스](audience) 소리가 납니다. 맨 끝의 'ce'는 [스] 소리가 나요!"
    },
    "recital": {
        "korean_meaning": "발표회 / 독주회 (열심히 연습해서 사람들 앞에서 뽐내는 무대!)",
        "emojis": "🎹 💃 🩰 🎙️",
        "riddle": "I am a musical performance given by a single person or a small group of children.",
        "spelling_tip": "🪄 피아노나 발레 발표회(recital)예요! re(리) + ci(사이) + tal(틀) 세 조각으로 나뉘어요. 가운데 'c'가 [s](스/ㅅ) 소리를 내며 '사이'라고 읽혀요!",
        "phonics_guide": "🔊 're'[리] + 'ci'[사이] + 'tal'[틀] 세 소리가 부드럽게 이어져 [리사이틀](recital) 소리가 완성됩니다."
    },
    "tune": {
        "korean_meaning": "멜로디 / 곡조 (귓가에 맴도는 예쁜 노래 소리!)",
        "emojis": "🎵 🎶 📻 🎸",
        "riddle": "I am a melody or song that is easy to remember and sing along to.",
        "spelling_tip": "🪄 흥얼거리는 노래 멜로디(tune)예요! 맨 뒤에 소리 없는 마법의 'e'가 숨어 있어서 앞의 'u' 소리를 길게 [유-]로 늘려줘요.",
        "phonics_guide": "🔊 't'[트]와 'u'[유], 'n'[ㄴ]에 묵음 'e'가 결합하여 [튠](tune) 소리가 납니다."
    },
    "vibration": {
        "korean_meaning": "진동 / 떨림 (스마트폰이나 북이 둥둥 울릴 때 생기는 느낌!)",
        "emojis": "📳 📳 🥁 ⚡",
        "riddle": "I am a continuous, fast shaking movement that you can feel or see.",
        "spelling_tip": "🪄 떨림을 뜻해요. vi(바이) - bra(브레이) - tion(션) 세 단추를 꿰듯 차례차례 알파벳을 놓아봐요. 맨 뒤의 'tion'은 [션] 소리를 냅니다.",
        "phonics_guide": "🔊 'vi'[바이] + 'bra'[브레이] + 'tion'[션] 음절이 뭉쳐져서 [바이브레이션] 소리가 됩니다. 'tion'은 늘 [션] 소리로 읽어주면 완벽해요!"
    }
}


def generate_fallback_kids_hint(word, example):
    """
    AI 응답 실패 시 또는 API 미제공 시 사용하는 로컬 힌트 생성기
    """
    if not word:
        return {
            "korean_meaning": "단어를 조립해 봐요!",
            "emojis": "💡 📝 🎒 ⭐",
            "riddle": "영어 문장을 보며 맞춰보세요.",
            "spelling_tip": "소리를 내어 단어를 조립해 보세요.",
            "phonics_guide": "단어 소리를 들으며 따라 외쳐 보아요!"
        }
    first_char = word[0].upper()
    return {
        "korean_meaning": "문장을 보고 어울리는 단어를 공부해 봐요!",
        "emojis": "💡 📝 🎒 ⭐",
        "riddle": f"힌트 문장: {get_blanked_sentence(example, word)}",
        "spelling_tip": f"🪄 이 단어는 첫 글자가 '{first_char}'로 시작해요! 소리를 내어 읽으며 조립해 보세요.",
        "phonics_guide": f"이 단어는 첫 글자 '{first_char}' 소리로 시작해요! 소리를 집중해 따라 읽어보세요."
    }


def _load_existing_vocab_details_cache():
    """기존 VocaBank 데이터(data/*.json)에 이미 저장된 뜻·키즈힌트를 0토큰으로 재사용하기 위해 로드합니다."""
    import os
    import json

    cache = {}
    data_dir = "data"
    if not os.path.exists(data_dir):
        return cache
    skip = {"user_stats.json", "test_metadata.json", "config.json", "shop_items.json"}
    for fname in sorted(os.listdir(data_dir), reverse=True):
        if not fname.endswith(".json") or fname in skip:
            continue
        try:
            with open(os.path.join(data_dir, fname), "r", encoding="utf-8") as f:
                items = json.load(f)
            if not isinstance(items, list):
                continue
            for it in items:
                if not isinstance(it, dict):
                    continue
                w = str(it.get("word") or "").strip().lower()
                if not w or w in cache:
                    continue
                m = str(it.get("meaning") or "").strip()
                kh = it.get("kids_hint") if isinstance(it.get("kids_hint"), dict) else {}
                km = str(kh.get("korean_meaning") or "").strip()
                if m and km and km != "문장을 보고 어울리는 단어를 공부해 봐요!":
                    cache[w] = {"meaning": m, "kids_hint": kh}
        except Exception:
            continue
    return cache


def fetch_word_details_with_gemini(words_data, api_key, free_only=False):
    """
    words_data: list of dicts [{"word": "apple", "example": "...", "meaning": "...", "kids_hint": {...}}]
    저비용 최적화 파이프라인:
    1) LOCAL_KIDS_HINTS 및 기존 VocaBank/AR 단어장 캐시 우선 재사용 (0토큰)
    2) 누락된 단어만 Flash-Lite 경량 모델(thinkingBudget=0)로 20개씩 압축 일괄 호출 (429 자동 우회)
    3) free_only=True이거나 모든 AI 모델 한도 초과 시 0토큰 무료 사전 + 로컬 힌트로 자동 보완
    """
    import json
    from concurrent.futures import ThreadPoolExecutor

    if not words_data:
        return words_data

    for item in words_data:
        if "meaning" not in item:
            item["meaning"] = ""
        if "kids_hint" not in item or not isinstance(item["kids_hint"], dict):
            item["kids_hint"] = {}

    existing_cache = _load_existing_vocab_details_cache()
    needed_items = []
    for item in words_data:
        word = str(item.get("word", "") or "").strip()
        w_lower = word.lower()
        if not w_lower:
            continue

        # 1. 로컬 사전 정의 힌트 재사용 (0토큰)
        if w_lower in LOCAL_KIDS_HINTS:
            local_h = LOCAL_KIDS_HINTS[w_lower]
            if not str(item.get("meaning", "")).strip():
                m_match = re.match(r'^([^\(]+)', local_h.get("korean_meaning", ""))
                item["meaning"] = m_match.group(1).strip() if m_match else "단어 공부"
            item["kids_hint"] = local_h
            continue

        # 2. 기존 VocaBank 저장 단어 캐시 재사용 (0토큰)
        if w_lower in existing_cache:
            cached_d = existing_cache[w_lower]
            if not str(item.get("meaning", "")).strip():
                item["meaning"] = cached_d["meaning"]
            if not str(item.get("kids_hint", {}).get("korean_meaning", "")).strip():
                item["kids_hint"] = cached_d["kids_hint"]
            continue

        meaning_ok = bool(str(item.get("meaning", "")).strip())
        hint_ok = bool(str(item.get("kids_hint", {}).get("korean_meaning", "")).strip())
        if not meaning_ok or not hint_ok:
            needed_items.append(item)

    if not needed_items:
        return words_data

    def _fill_zero_token_fallback(targets):
        missing_meanings = [it for it in targets if not str(it.get("meaning", "")).strip()]
        if missing_meanings:
            def _fetch_one(w_txt):
                cached_ar = _lookup_ar_vocab_cache(w_txt)
                if cached_ar and cached_ar.get("meaning"):
                    return cached_ar["meaning"]
                fd = _lookup_free_dict_fallback(w_txt)
                return fd.get("meaning", "") if fd else ""

            with ThreadPoolExecutor(max_workers=min(6, len(missing_meanings))) as ex:
                futs = {ex.submit(_fetch_one, it["word"]): it for it in missing_meanings}
                for fut, it in futs.items():
                    try:
                        found_m = fut.result()
                        if found_m:
                            it["meaning"] = found_m
                    except Exception:
                        pass
        for it in targets:
            if not str(it.get("meaning", "")).strip():
                it["meaning"] = "단어 공부"
            if not str(it.get("kids_hint", {}).get("korean_meaning", "")).strip():
                kh = generate_fallback_kids_hint(it["word"], it.get("example", ""))
                if it.get("meaning") and it["meaning"] != "단어 공부":
                    kh["korean_meaning"] = it["meaning"]
                it["kids_hint"] = kh

    if free_only or not api_key:
        _fill_zero_token_fallback(needed_items)
        return words_data

    # 3. Flash-Lite 초압축 프롬프트 + thinkingBudget=0 일괄 호출 (10개씩 안전 분할 -> 출력 잘림 방지)
    try:
        for start in range(0, len(needed_items), 10):
            chunk = needed_items[start:start + 10]
            request_items = [
                {"word": it["word"], "example": str(it.get("example", ""))[:120]}
                for it in chunk
            ]
            prompt = (
                "초등 영어 단어장 JSON배열 생성. 대상 영어 단어는 kids_hint 안에서 반드시 '______'로 가리고, "
                "korean_meaning·spelling_tip·phonics_guide는 친근한 한국어로 작성해줘.\n"
                '[{"word":"","meaning":"간결한한글뜻","kids_hint":{"korean_meaning":"친근한한글뜻","emojis":"이모지3개","riddle":"짧은영어수수께끼","spelling_tip":"짧은한국어철자팁","phonics_guide":"짧은한국어발음팁"}}]\n'
                f"단어:{json.dumps(request_items, ensure_ascii=False)}"
            )
            text, _ = _generate_with_lightweight_gemini(
                prompt,
                api_key=api_key,
                max_output_tokens=4096,
                timeout=22,
            )
            clean_text = text.replace("```json", "").replace("```", "").strip()
            json_match = re.search(r'\[.*\]', clean_text, re.DOTALL)
            meanings_result = json.loads(json_match.group(0) if json_match else clean_text)
            result_map = {
                str(r["word"]).lower().strip(): r
                for r in meanings_result
                if isinstance(r, dict) and r.get("word")
            }
            for it in chunk:
                w_key = str(it["word"]).lower().strip()
                if w_key in result_map:
                    res = result_map[w_key]
                    if res.get("meaning") and not str(it.get("meaning", "")).strip():
                        it["meaning"] = str(res["meaning"]).strip()
                    elif res.get("meaning"):
                        it["meaning"] = str(res["meaning"]).strip()
                    if isinstance(res.get("kids_hint"), dict):
                        kh = res["kids_hint"]
                        for k in ("korean_meaning", "riddle", "spelling_tip", "phonics_guide"):
                            if k in kh and isinstance(kh[k], str):
                                kh[k] = re.compile(re.escape(it["word"]), re.IGNORECASE).sub("______", kh[k])
                        it["kids_hint"] = kh
    except Exception:
        pass

    # AI가 일부/전체 실패(429 등)했더라도 빈 칸 없이 0토큰 무료 사전+로컬 힌트로 안전 마감
    still_missing = [
        it for it in needed_items
        if not str(it.get("meaning", "")).strip()
        or not str(it.get("kids_hint", {}).get("korean_meaning", "")).strip()
    ]
    if still_missing:
        _fill_zero_token_fallback(still_missing)

    return words_data


# ─── AR 독서 단어장: 단어 뜻 자동 검색 및 엑셀 내보내기 ─────────────────

def _lookup_local_vocab_fallback(word):
    """로컬 LOCAL_KIDS_HINTS 및 기존 VocaBank 데이터에서 단어 뜻을 찾아봅니다."""
    import os
    import json

    w_lower = word.lower().strip()
    if w_lower in LOCAL_KIDS_HINTS:
        h = LOCAL_KIDS_HINTS[w_lower]
        m_match = re.match(r'^([^\(]+)', h.get("korean_meaning", ""))
        clean_meaning = m_match.group(1).strip() if m_match else h.get("korean_meaning", "")
        return {
            "word": word.strip(),
            "base_form": w_lower,
            "part_of_speech": "",
            "pronunciation": "",
            "meaning": clean_meaning,
            "easy_explanation": h.get("korean_meaning", ""),
            "example": "",
            "example_ko": "",
            "synonyms": [],
            "source": "local",
        }

    data_dir = "data"
    if os.path.exists(data_dir):
        for fname in sorted(os.listdir(data_dir), reverse=True):
            if not fname.endswith(".json") or fname in ["user_stats.json", "test_metadata.json", "config.json", "shop_items.json"]:
                continue
            try:
                with open(os.path.join(data_dir, fname), "r", encoding="utf-8") as f:
                    items = json.load(f)
                if not isinstance(items, list):
                    continue
                for item in items:
                    if str(item.get("word", "")).strip().lower() == w_lower and item.get("meaning", "").strip():
                        kh = item.get("kids_hint", {}) if isinstance(item.get("kids_hint"), dict) else {}
                        return {
                            "word": word.strip(),
                            "base_form": w_lower,
                            "part_of_speech": "",
                            "pronunciation": "",
                            "meaning": item.get("meaning", "").strip(),
                            "easy_explanation": kh.get("korean_meaning", "").strip(),
                            "example": item.get("example", "").strip(),
                            "example_ko": "",
                            "synonyms": [],
                            "source": "local",
                        }
            except Exception:
                continue
    return None


def _lookup_free_dict_fallback(word):
    """
    Google Translate 사전(dt=t&dt=bd) + Free Dictionary API를 병렬 호출하여
    약 0.3초 만에 0토큰으로 한국어 뜻·품사·발음·예문·유의어를 가져옵니다.
    """
    import json
    import urllib.request
    import urllib.parse
    from concurrent.futures import ThreadPoolExecutor

    clean_word = word.strip()
    pos_map = {
        "noun": "명사",
        "verb": "동사",
        "adjective": "형용사",
        "adverb": "부사",
        "pronoun": "대명사",
        "preposition": "전치사",
        "conjunction": "접속사",
        "interjection": "감탄사",
    }

    result = {
        "word": clean_word,
        "base_form": clean_word.lower(),
        "part_of_speech": "",
        "pronunciation": "",
        "meaning": "",
        "easy_explanation": "",
        "example": "",
        "example_ko": "",
        "synonyms": [],
        "source": "fast_dict",
    }

    def _fetch_google_dict():
        tr_url = (
            "https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl=en&tl=ko&dt=t&dt=bd&q={urllib.parse.quote(clean_word)}"
        )
        req = urllib.request.Request(tr_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _fetch_en_dict():
        dict_url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{urllib.parse.quote(clean_word.lower())}"
        req = urllib.request.Request(dict_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            return json.loads(resp.read().decode("utf-8"))

    gt_data = None
    dd_data = None
    with ThreadPoolExecutor(max_workers=2) as executor:
        f_gt = executor.submit(_fetch_google_dict)
        f_dd = executor.submit(_fetch_en_dict)
        try:
            gt_data = f_gt.result()
        except Exception:
            gt_data = None
        try:
            dd_data = f_dd.result()
        except Exception:
            dd_data = None

    # 1. Google Translate 사전 결과 파싱 (핵심 한국어 뜻 + 품사)
    if isinstance(gt_data, list) and gt_data:
        primary_tr = ""
        try:
            primary_tr = "".join(seg[0] for seg in (gt_data[0] or []) if seg and seg[0]).strip()
        except Exception:
            primary_tr = ""

        meanings_list = []
        if primary_tr and primary_tr.lower() != clean_word.lower():
            meanings_list.append(primary_tr)

        if len(gt_data) > 1 and isinstance(gt_data[1], list) and gt_data[1]:
            first_bd = gt_data[1][0]
            if isinstance(first_bd, list) and len(first_bd) >= 2:
                bd_pos = str(first_bd[0] or "").lower()
                if bd_pos:
                    result["part_of_speech"] = pos_map.get(bd_pos, bd_pos)
                if isinstance(first_bd[1], list):
                    for m_txt in first_bd[1][:3]:
                        m_clean = str(m_txt).strip()
                        if m_clean and m_clean not in meanings_list:
                            meanings_list.append(m_clean)

        if meanings_list:
            result["meaning"] = ", ".join(meanings_list[:3])

    # 2. Free Dictionary API 결과 파싱 (발음기호, 영영 풀이, 예문, 유의어)
    if isinstance(dd_data, list) and dd_data:
        entry = dd_data[0]
        phonetic = entry.get("phonetic", "")
        if not phonetic:
            for p in entry.get("phonetics", []):
                if p.get("text"):
                    phonetic = p["text"]
                    break
        result["pronunciation"] = phonetic

        meanings = entry.get("meanings", [])
        if meanings:
            first_m = meanings[0]
            pos = first_m.get("partOfSpeech", "")
            if not result["part_of_speech"] and pos:
                result["part_of_speech"] = pos_map.get(pos.lower(), pos)
            syns = first_m.get("synonyms", [])
            if syns:
                result["synonyms"] = syns[:3]
            defs = first_m.get("definitions", [])
            if defs:
                result["easy_explanation"] = defs[0].get("definition", "")
                result["example"] = defs[0].get("example", "")

    if result["meaning"] or result["easy_explanation"]:
        return result
    return None


def _normalize_ar_lookup_item(raw_item, fallback_word, source="gemini"):
    """AI 응답 딕셔너리를 표준 AR 단어장 형식으로 정규화합니다."""
    word = str(raw_item.get("word") or fallback_word).strip()
    syns = raw_item.get("synonyms", [])
    if isinstance(syns, str):
        syns = [s.strip() for s in syns.split(",") if s.strip()]
    elif not isinstance(syns, list):
        syns = []

    return {
        "word": word,
        "base_form": str(raw_item.get("base_form") or word).strip(),
        "part_of_speech": str(raw_item.get("part_of_speech") or "").strip(),
        "pronunciation": str(raw_item.get("pronunciation") or "").strip(),
        "meaning": str(raw_item.get("meaning") or "").strip(),
        "easy_explanation": str(raw_item.get("easy_explanation") or "").strip(),
        "example": str(raw_item.get("example") or "").strip(),
        "example_ko": str(raw_item.get("example_ko") or "").strip(),
        "synonyms": [str(s).strip() for s in syns[:4] if str(s).strip()],
        "source": source,
    }


# (모델명, thinkingBudget=0 지원 여부) — 무료 한도가 넉넉하고 초저비용·고속인 Flash-Lite 모델 최우선!
# gemini-2.5-flash는 무료 20회/일 한도가 작아 최후 백업으로만 사용합니다.
AR_LIGHTWEIGHT_GEMINI_MODELS = [
    ("gemini-3.1-flash-lite-preview", True),
    ("gemini-flash-lite-latest", False),
    ("gemini-3.1-flash-lite", True),
    ("gemini-3-flash-preview", True),
    ("gemini-2.5-flash", True),
]


def _lookup_ar_vocab_cache(word):
    """이미 AR 단어장에 저장된 적이 있는 단어라면 LLM 호출 없이(0 토큰) 재사용합니다."""
    import os
    import json

    ar_dir = os.path.join("data", "ar_vocab")
    if not os.path.exists(ar_dir):
        return None
    w_lower = word.lower().strip()
    for fname in sorted(os.listdir(ar_dir), reverse=True):
        if not fname.endswith(".json"):
            continue
        try:
            with open(os.path.join(ar_dir, fname), "r", encoding="utf-8") as f:
                items = json.load(f)
            if not isinstance(items, list):
                continue
            for item in items:
                if str(item.get("word", "")).strip().lower() == w_lower and str(item.get("meaning", "")).strip():
                    return _normalize_ar_lookup_item(item, word.strip(), source="cache")
        except Exception:
            continue
    return None


def _generate_with_lightweight_gemini(prompt, api_key, max_output_tokens=280, timeout=5):
    """
    저비용·고속 경량 Gemini 모델을 REST API로 직접 호출합니다.
    - thinkingBudget=0 적용으로 생각 토큰(지연+비용) 0으로 억제 (약 1.3~1.6초 응답)
    - 짧은 timeout(5초)으로 지연 시 즉시 다음 모델/무료 사전으로 전환
    """
    import json
    import urllib.request
    import urllib.error

    last_error = None
    for model_name, supports_think_zero in AR_LIGHTWEIGHT_GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        gen_cfg = {
            "temperature": 0.1,
            "maxOutputTokens": max_output_tokens,
            "responseMimeType": "application/json",
        }
        if supports_think_zero:
            gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": gen_cfg,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            candidates = body.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                if text:
                    return text, model_name
        except urllib.error.HTTPError as http_err:
            last_error = Exception(f"HTTP {http_err.code} ({model_name})")
        except Exception as e:
            last_error = e

    raise last_error if last_error else Exception("Gemini API 응답 없음")


def lookup_ar_word_meaning(word, api_key=None, book_title="", context_sentence="", mode="ai"):
    """
    AR 책에서 만난 영어 단어(또는 숙어/표현)의 뜻을 조회합니다.
    - mode="fast_dict": 무료 사전 API 병렬 호출 (~0.3초, 0토큰)
    - mode="ai": 초압축 프롬프트 + thinkingBudget=0 고속 AI 사전 (~1.4초, ~210토큰)
    이미 기록된 단어는 0토큰으로 캐시에서 즉시 반환합니다.
    """
    import json

    clean_word = str(word or "").strip()
    if not clean_word:
        return None

    # 0. 문맥 문장이 따로 주어지지 않았다면 기존 AR 단어장 캐시 우선 확인 (0 토큰, 즉시 반환)
    if not context_sentence:
        cached = _lookup_ar_vocab_cache(clean_word)
        if cached:
            return cached

    # 초고속 무료 사전 모드 (~0.3초, 0토큰)
    if mode == "fast_dict":
        dict_res = _lookup_free_dict_fallback(clean_word)
        if dict_res:
            return dict_res

    ai_error = ""
    if api_key and mode != "fast_dict":
        try:
            ctx_parts = []
            if book_title:
                ctx_parts.append(f"책:{book_title}")
            if context_sentence:
                ctx_parts.append(f"문장:{context_sentence}")
            ctx_line = f"({', '.join(ctx_parts)})" if ctx_parts else ""

            # 초압축 프롬프트 (~65 입력 토큰, ~145 출력 토큰, 생각 토큰 0)
            prompt = (
                f'AR영어사전. "{clean_word}"{ctx_line} JSON:'
                '{"word":"","base_form":"원형","part_of_speech":"품사",'
                '"pronunciation":"발음(한글)","meaning":"뜻1~2개",'
                '"easy_explanation":"쉬운한글1문장","example":"짧은예문",'
                '"example_ko":"해석","synonyms":["유의어1","유의어2"]}'
            )

            text, used_model = _generate_with_lightweight_gemini(
                prompt, api_key=api_key, max_output_tokens=280, timeout=5
            )
            text = text.replace("```json", "").replace("```", "").strip()
            obj_match = re.search(r'\{.*\}', text, re.DOTALL)
            parsed = json.loads(obj_match.group(0) if obj_match else text)
            if isinstance(parsed, dict) and parsed.get("meaning"):
                return _normalize_ar_lookup_item(parsed, clean_word, source=used_model)
        except Exception as e:
            ai_error = str(e)

    # Fallback 1: Local VocaBank archive
    local_res = _lookup_local_vocab_fallback(clean_word)
    if local_res:
        if ai_error:
            local_res["fallback_note"] = f"AI 호출 대신 기존 단어장 데이터에서 뜻을 찾았습니다. ({ai_error[:80]})"
        return local_res

    # Fallback 2: Fast Free Dictionary + Google Translate parallel API (~0.3s)
    dict_res = _lookup_free_dict_fallback(clean_word)
    if dict_res:
        if ai_error:
            dict_res["fallback_note"] = "AI 응답 지연/한도로 초고속 무료 사전에서 뜻을 가져왔습니다."
        return dict_res

    # Final graceful fallback (manual entry)
    return {
        "word": clean_word,
        "base_form": clean_word.lower(),
        "part_of_speech": "",
        "pronunciation": "",
        "meaning": "",
        "easy_explanation": "",
        "example": context_sentence or "",
        "example_ko": "",
        "synonyms": [],
        "source": "manual",
        "fallback_note": (
            "자동 뜻 검색에 실패했습니다. 아래에서 뜻을 직접 입력해 저장할 수 있습니다."
            + (f" (사유: {ai_error[:100]})" if ai_error else " (환경 설정에서 Gemini API 키를 확인해주세요.)")
        ),
    }


def lookup_ar_words_batch(words_list, api_key=None, book_title="", mode="ai"):
    """
    여러 개의 AR 영어 단어를 캐시 우선 + 고속 경량 AI(또는 병렬 무료 사전)로 조회합니다.
    """
    import json
    from concurrent.futures import ThreadPoolExecutor

    cleaned = []
    seen = set()
    for w in words_list:
        cw = str(w or "").strip()
        if cw and cw.lower() not in seen:
            seen.add(cw.lower())
            cleaned.append(cw)

    if not cleaned:
        return []

    # 1. 기존 AR 단어장에 이미 있는 단어는 0토큰 캐시 히트 처리
    results_map = {}
    to_query = []
    for w in cleaned:
        cached = _lookup_ar_vocab_cache(w)
        if cached:
            results_map[w.lower()] = cached
        else:
            to_query.append(w)

    if not to_query:
        return [results_map[w.lower()] for w in cleaned]

    # 초고속 무료 사전 모드: 스레드 병렬로 즉시 처리
    if mode == "fast_dict" or not api_key:
        with ThreadPoolExecutor(max_workers=min(6, len(to_query))) as ex:
            futs = {ex.submit(lookup_ar_word_meaning, w, api_key, book_title, "", mode): w for w in to_query}
            for fut, w in futs.items():
                results_map[w.lower()] = fut.result()
        return [results_map[w.lower()] for w in cleaned]

    if len(to_query) == 1:
        w = to_query[0]
        results_map[w.lower()] = lookup_ar_word_meaning(w, api_key=api_key, book_title=book_title, mode=mode)
        return [results_map[w.lower()] for w in cleaned]

    try:
        # 15개씩 고속 모델로 1회 일괄 조회 (thinkingBudget=0)
        for chunk_start in range(0, len(to_query), 15):
            chunk = to_query[chunk_start:chunk_start + 15]
            book_hint = f"(책:{book_title})" if book_title else ""
            prompt = (
                f"AR영어사전{book_hint}. 각 단어 JSON배열:\n"
                '[{"word":"","base_form":"원형","part_of_speech":"품사",'
                '"pronunciation":"발음(한글)","meaning":"뜻1~2개",'
                '"easy_explanation":"쉬운1문장","example":"짧은예문",'
                '"example_ko":"해석","synonyms":["유의어1"]}]\n'
                f"단어:{json.dumps(chunk, ensure_ascii=False)}"
            )

            text, used_model = _generate_with_lightweight_gemini(
                prompt, api_key=api_key, max_output_tokens=min(2800, 170 * len(chunk)), timeout=10
            )
            text = text.replace("```json", "").replace("```", "").strip()
            arr_match = re.search(r'\[.*\]', text, re.DOTALL)
            parsed_list = json.loads(arr_match.group(0) if arr_match else text)
            if isinstance(parsed_list, list):
                for item in parsed_list:
                    if isinstance(item, dict) and item.get("word"):
                        key = str(item["word"]).strip().lower()
                        results_map[key] = _normalize_ar_lookup_item(item, item["word"], source=used_model)
    except Exception:
        pass

    final_results = []
    for w in cleaned:
        if w.lower() in results_map:
            final_results.append(results_map[w.lower()])
        else:
            final_results.append(lookup_ar_word_meaning(w, api_key=api_key, book_title=book_title, mode=mode))
    return final_results


def create_ar_vocab_excel(records):
    """AR 단어장 목록을 엑셀(.xlsx) 바이너리로 변환합니다."""
    rows = []
    for r in records:
        syns = r.get("synonyms", [])
        syns_str = ", ".join(syns) if isinstance(syns, list) else str(syns or "")
        rows.append({
            "날짜": r.get("date", ""),
            "영어 단어": r.get("word", ""),
            "원형": r.get("base_form", ""),
            "품사": r.get("part_of_speech", ""),
            "뜻": r.get("meaning", ""),
            "발음": r.get("pronunciation", ""),
            "쉬운 설명": r.get("easy_explanation", ""),
            "예문": r.get("example", ""),
            "예문 해석": r.get("example_ko", ""),
            "유의어": syns_str,
            "AR 책 제목": r.get("book_title", ""),
            "암기 여부": "완료" if r.get("memorized") else "학습중",
            "메모": r.get("memo", ""),
        })

    df = pd.DataFrame(rows)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="AR 단어장")
    return output.getvalue()


def _fallback_analyze_ar_sentence(sentence):
    """AI 호출 실패/키 미설정 시 무료 번역 API로 전체 문장 해석 + 핵심 단어 추출 폴백."""
    import json
    import urllib.request
    import urllib.parse

    clean_sent = re.sub(r"\s+", " ", str(sentence or "").strip())
    translation = ""
    try:
        tr_url = (
            "https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl=en&tl=ko&dt=t&q={urllib.parse.quote(clean_sent)}"
        )
        req = urllib.request.Request(tr_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            gt = json.loads(resp.read().decode("utf-8"))
        if isinstance(gt, list) and gt and gt[0]:
            translation = "".join(seg[0] for seg in gt[0] if seg and seg[0]).strip()
    except Exception:
        pass

    stopwords = {
        "a", "an", "the", "is", "am", "are", "was", "were", "be", "been", "being",
        "to", "of", "in", "on", "at", "for", "with", "by", "from", "as", "into",
        "and", "or", "but", "so", "if", "that", "this", "these", "those", "it",
        "i", "you", "he", "she", "we", "they", "me", "him", "her", "us", "them",
        "my", "your", "his", "its", "our", "their", "not", "no", "do", "does", "did",
        "have", "has", "had", "will", "would", "can", "could", "should",
    }
    tokens = re.findall(r"[A-Za-z][A-Za-z'-]*", clean_sent)
    words = []
    seen = set()
    for tok in tokens:
        low = tok.lower()
        if len(low) <= 2 or low in stopwords or low in seen:
            continue
        seen.add(low)
        words.append({
            "word": tok,
            "base_form": low,
            "part_of_speech": "",
            "basic_meaning": "",
            "context_meaning": "",
        })
        if len(words) >= 8:
            break

    return {
        "sentence": clean_sent,
        "translation": translation or "자동 번역에 실패했습니다.",
        "chunks": [],
        "words": words,
        "idioms": [],
        "source": "fast_dict",
    }


_AR_SENTENCE_MEM_CACHE = {}


def is_sentence_input(text):
    """입력이 단일 단어/숙어가 아니라 책 문장인지 판별합니다."""
    cleaned = re.sub(r"\s+", " ", str(text or "").strip())
    if not cleaned:
        return False
    tokens = cleaned.split()
    if len(tokens) >= 6:
        return True
    if len(tokens) >= 4 and cleaned[-1] in ".?!":
        return True
    return False


def analyze_ar_sentence(sentence, api_key=None, book_title=""):
    """
    AR 책의 문장을 경량·고속 AI(thinkingBudget=0, 압축 JSON)로 분석하여
    1) 전체 자연스러운 해석 + 끊어 읽기(chunks)
    2) 핵심 단어별 기본 뜻 & 문장 속 실제 해석
    3) 문장에 포함된 숙어/구동사/관용 표현
    을 반환합니다. 문장 자체는 디스크에 저장하지 않고, 세션 메모리 캐시만 0토큰 재사용합니다.
    """
    import json

    clean_sent = re.sub(r"\s+", " ", str(sentence or "").strip())
    if not clean_sent:
        return None

    # 0. 세션 메모리 캐시 확인 (0 토큰, 디스크 저장 없음)
    cache_key = clean_sent.lower()
    if cache_key in _AR_SENTENCE_MEM_CACHE:
        cached = dict(_AR_SENTENCE_MEM_CACHE[cache_key])
        cached["source"] = "cache"
        return cached

    ai_error = ""
    if api_key:
        try:
            book_hint = f"(책:{book_title})" if book_title else ""
            # 경량·저토큰 압축 프롬프트 (a/the/is 같은 기초 기능어 제외, 핵심 단어 최대 8개, 숙어만 추출)
            prompt = (
                f"AR영어독해도우미{book_hint}. 문장 분석 후 JSON으로만 간결히 답해줘.\n"
                "규칙: 1)translation:자연스러운 한글 해석 2)chunks:끊어읽기(영어/한글 2~5덩어리) "
                "3)words:쉬운 기능어(a,the,is,in,to등) 제외한 핵심 단어 최대 8개(기본뜻+이 문장 속 해석) "
                "4)idioms:문장 속 숙어·구동사·관용표현(없으면 []).\n"
                '{"translation":"전체해석",'
                '"chunks":[{"en":"구절","ko":"해석"}],'
                '"words":[{"word":"문장속단어","base_form":"원형","part_of_speech":"품사",'
                '"basic_meaning":"기본뜻","context_meaning":"이문장속해석"}],'
                '"idioms":[{"expression":"숙어/구동사","meaning":"기본뜻","in_sentence":"이문장속해석"}]}\n'
                f'문장: "{clean_sent}"'
            )

            text, used_model = _generate_with_lightweight_gemini(
                prompt, api_key=api_key, max_output_tokens=680, timeout=7
            )
            text = text.replace("```json", "").replace("```", "").strip()
            obj_match = re.search(r"\{.*\}", text, re.DOTALL)
            parsed = json.loads(obj_match.group(0) if obj_match else text)

            if isinstance(parsed, dict) and parsed.get("translation"):
                chunks = [
                    {"en": str(c.get("en", "")).strip(), "ko": str(c.get("ko", "")).strip()}
                    for c in (parsed.get("chunks") or [])
                    if isinstance(c, dict) and c.get("en")
                ]
                words = [
                    {
                        "word": str(w.get("word", "")).strip(),
                        "base_form": str(w.get("base_form") or w.get("word", "")).strip(),
                        "part_of_speech": str(w.get("part_of_speech", "")).strip(),
                        "basic_meaning": str(w.get("basic_meaning", "")).strip(),
                        "context_meaning": str(w.get("context_meaning") or w.get("basic_meaning", "")).strip(),
                    }
                    for w in (parsed.get("words") or [])
                    if isinstance(w, dict) and w.get("word")
                ]
                idioms = [
                    {
                        "expression": str(id_item.get("expression", "")).strip(),
                        "meaning": str(id_item.get("meaning", "")).strip(),
                        "in_sentence": str(id_item.get("in_sentence") or id_item.get("meaning", "")).strip(),
                    }
                    for id_item in (parsed.get("idioms") or [])
                    if isinstance(id_item, dict) and id_item.get("expression")
                ]
                result_obj = {
                    "sentence": clean_sent,
                    "book_title": book_title.strip(),
                    "translation": str(parsed.get("translation", "")).strip(),
                    "chunks": chunks,
                    "words": words,
                    "idioms": idioms,
                    "source": used_model,
                }
                if len(_AR_SENTENCE_MEM_CACHE) > 50:
                    _AR_SENTENCE_MEM_CACHE.clear()
                _AR_SENTENCE_MEM_CACHE[cache_key] = dict(result_obj)
                return result_obj
        except Exception as e:
            ai_error = str(e)

    fb = _fallback_analyze_ar_sentence(clean_sent)
    fb["book_title"] = book_title.strip()
    if ai_error:
        fb["fallback_note"] = f"AI 분석 지연/오류로 기본 번역만 표시합니다. ({ai_error[:80]})"
    return fb


# ─── AR 도서 검색 (무료 API, 0토큰) & 경량 책 요약/어려운 단어 정리 ───────

def _strip_html_tags(raw_text):
    import html as _html
    txt = re.sub(r"<br\s*/?>", "\n", str(raw_text or ""), flags=re.IGNORECASE)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = _html.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def _fetch_openlibrary_description(work_key):
    """Open Library work key에서 공식 책 소개(description)를 가져옵니다."""
    import json
    import urllib.request

    if not work_key or not str(work_key).startswith("/works/"):
        return ""
    try:
        url = f"https://openlibrary.org{work_key}.json"
        req = urllib.request.Request(url, headers={"User-Agent": "VocaBank-AR/1.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        desc = data.get("description", "")
        if isinstance(desc, dict):
            desc = desc.get("value", "")
        return _strip_html_tags(desc)
    except Exception:
        return ""


def _norm_book_text(text):
    """비교·랭킹용 소문자 영숫자/한글 정규화 (부제/기호 공백 통일)."""
    t = re.sub(r"[^a-z0-9가-힣]+", " ", str(text or "").lower())
    return re.sub(r"\s+", " ", t).strip()


def _book_core_tokens(text):
    stop = {"the", "a", "an", "of", "and", "in", "on", "at", "to", "for", "by"}
    toks = [t for t in _norm_book_text(text).split() if len(t) >= 2]
    return [t for t in toks if t not in stop] or toks


def has_exact_ar_book_match(candidates, target_title="", target_author=""):
    """
    검색 결과(candidates) 중에 target_title과 target_author가 확실히 일치하는 책이 있는지 검사합니다.
    - target_author가 있으면 제목 일치 + 저자(성/핵심 토큰) 일치를 모두 만족해야 True
    - target_author가 없으면 제목 완전 일치(또는 입력한 모든 핵심 단어가 제목+저자에 포함) 시 True
    """
    nt = _norm_book_text(clean_book_title_for_ar_quiz(target_title))
    na = _norm_book_text(clean_author_for_ar_quiz(target_author))
    if not nt and not na:
        return True

    t_tokens = _book_core_tokens(nt)
    a_tokens = [tok for tok in na.split() if len(tok) >= 2]

    for bk in (candidates or []):
        cand_t_raw = _norm_book_text(bk.get("title", ""))
        cand_t_clean = _norm_book_text(clean_book_title_for_ar_quiz(bk.get("title", "")))
        cand_a = _norm_book_text(bk.get("author", ""))

        # 제목 일치 판정
        title_ok = False
        if not nt:
            title_ok = True
        elif cand_t_clean == nt or cand_t_raw == nt:
            title_ok = True
        elif nt in cand_t_raw and len(nt) >= 4:
            # 예: "I Can Hear the Sun: A Modern Myth" vs "I Can Hear the Sun"
            title_ok = True
        elif t_tokens and all(tok in cand_t_raw.split() for tok in t_tokens):
            if len(cand_t_clean.split()) <= len(nt.split()) + 3:
                title_ok = True

        if a_tokens:
            # 저자의 성(마지막 토큰) 또는 핵심 토큰이 후보 저자에 포함되어야 확실히 일치
            last_name = a_tokens[-1]
            cand_a_words = set(cand_a.split())
            author_ok = (last_name in cand_a_words) or (last_name in cand_a and len(last_name) >= 4)
            if title_ok and author_ok:
                return True
        else:
            # 저자 미입력 시: 제목이 확실히 일치하거나(예: I Can Hear the Sun),
            # 제목+저자 합쳐서 쿼리의 모든 핵심 토큰이 들어있는 경우
            if title_ok:
                return True
            combined_cand_words = set(f"{cand_t_raw} {cand_a}".split())
            if len(t_tokens) >= 2 and all(tok in combined_cand_words for tok in t_tokens):
                # 제목 토큰 중 최소 1개 이상이 제목에 있고, 저자 토큰도 1개 이상 일치(또는 제목 2개 이상)하면 인정
                in_title_cnt = sum(1 for tok in t_tokens if tok in cand_t_raw.split())
                in_author_cnt = sum(1 for tok in t_tokens if tok in cand_a.split())
                if in_title_cnt >= 2 or (in_title_cnt >= 1 and in_author_cnt >= 1):
                    return True

    return False


def _score_ar_book_candidate(bk, query, target_title="", target_author=""):
    """검색어/제목/저자 일치도를 기준으로 도서 후보의 정렬 점수를 계산합니다."""
    q_norm = _norm_book_text(target_title or query)
    a_norm = _norm_book_text(clean_author_for_ar_quiz(target_author))
    full_q_tokens = _book_core_tokens(f"{target_title or query} {target_author}")
    title_q_tokens = _book_core_tokens(target_title or query)

    cand_t_raw = _norm_book_text(bk.get("title", ""))
    cand_t_clean = _norm_book_text(clean_book_title_for_ar_quiz(bk.get("title", "")))
    cand_a = _norm_book_text(bk.get("author", ""))
    cand_t_words = set(cand_t_raw.split())
    cand_a_words = set(cand_a.split())
    cand_all_words = cand_t_words | cand_a_words

    score = 0.0

    # 1) 제목 정확 일치 (최우선) — 단일 입력창에 "제목 + 저자"를 함께 쓴 경우도 정확 일치로 우대
    if q_norm:
        if cand_t_clean == q_norm or cand_t_raw == q_norm:
            score += 1200.0
        elif (
            not a_norm
            and cand_t_clean
            and len(cand_t_clean) >= 3
            and (cand_t_clean in q_norm)
            and full_q_tokens
            and all(tok in cand_all_words for tok in full_q_tokens)
            and any(tok in cand_a_words for tok in full_q_tokens)
        ):
            score += 1250.0
        elif cand_t_raw.startswith(q_norm + " ") or cand_t_clean.startswith(q_norm + " "):
            score += 800.0
        elif q_norm in cand_t_raw:
            score += 600.0

    # 2) 제목 단어 일치 비율
    if title_q_tokens:
        hit_t = sum(1 for tok in title_q_tokens if tok in cand_t_words)
        ratio_t = hit_t / len(title_q_tokens)
        score += ratio_t * 320.0
        if hit_t == len(title_q_tokens):
            score += 150.0
        # 불필요하게 긴 제목 약간 감점 (원작 짧은 제목 우선)
        extra_words = max(0, len(cand_t_words) - len(title_q_tokens))
        score -= min(60.0, extra_words * 5.0)

    # 3) 저자 일치 보너스
    if a_norm:
        a_tokens = [t for t in a_norm.split() if len(t) >= 2]
        if a_tokens:
            last_name = a_tokens[-1]
            if last_name in cand_a_words:
                score += 550.0
            elif last_name in cand_a and len(last_name) >= 4:
                score += 450.0
            hit_a = sum(1 for tok in a_tokens if tok in cand_a_words)
            score += (hit_a / len(a_tokens)) * 150.0
    elif full_q_tokens:
        # 단일 검색창에 제목+저자를 같이 넣은 경우 저자 매칭도 가점
        hit_combined = sum(1 for tok in full_q_tokens if (tok in cand_t_words or tok in cand_a_words))
        score += (hit_combined / len(full_q_tokens)) * 180.0
        hit_a_only = sum(1 for tok in full_q_tokens if tok in cand_a_words)
        if hit_a_only > 0:
            score += 140.0 * min(2, hit_a_only)

    # 4) 메타데이터 충실도 타이브레이커
    if len(bk.get("description", "")) >= 80:
        score += 20.0
    if bk.get("cover_url"):
        score += 8.0
    if bk.get("is_free_public"):
        score += 5.0

    return score


def search_ar_books(query, max_results=200, target_title="", target_author=""):
    """
    Apple Books API(최대 200건) + Open Library API(최대 100건)를 병렬 호출(0토큰)하여
    제목·저자 일치도 순으로 정렬한 AR 영어 원서 목록을 반환합니다.
    """
    import json
    import urllib.request
    import urllib.parse
    from concurrent.futures import ThreadPoolExecutor

    q = re.sub(r"\s+", " ", str(query or "").strip())
    if not q:
        return []

    itunes_limit = min(200, max(20, int(max_results)))
    ol_limit = min(100, max(20, int(max_results)))

    def _search_itunes():
        url = (
            "https://itunes.apple.com/search"
            f"?term={urllib.parse.quote(q)}&entity=ebook&limit={itunes_limit}&country=us"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        out = []
        for it in payload.get("results", []):
            title = str(it.get("trackName") or "").strip()
            author = str(it.get("artistName") or "").strip()
            if not title:
                continue
            desc = _strip_html_tags(it.get("description", ""))
            cover = str(it.get("artworkUrl100") or "").replace("100x100bb", "200x200bb")
            rel = str(it.get("releaseDate") or "")[:4]
            out.append({
                "title": title,
                "author": author,
                "year": rel,
                "cover_url": cover,
                "description": desc[:1400],
                "work_key": "",
                "source_api": "Apple Books",
                "is_free_public": False,
                "ia_ids": [],
            })
        return out

    def _search_openlibrary():
        url = (
            "https://openlibrary.org/search.json"
            f"?q={urllib.parse.quote(q)}&limit={ol_limit}"
            "&fields=key,title,author_name,first_publish_year,cover_i,first_sentence,ebook_access,ia"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "VocaBank-AR/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        out = []
        for doc in payload.get("docs", []):
            title = str(doc.get("title") or "").strip()
            authors = doc.get("author_name") or []
            author = ", ".join(authors[:2]) if isinstance(authors, list) else str(authors)
            if not title:
                continue
            cover_i = doc.get("cover_i")
            cover = f"https://covers.openlibrary.org/b/id/{cover_i}-M.jpg" if cover_i else ""
            year = str(doc.get("first_publish_year") or "")
            first_s = doc.get("first_sentence") or ""
            if isinstance(first_s, list):
                first_s = first_s[0] if first_s else ""
            ia_list = [
                str(x).strip()
                for x in (doc.get("ia") or [])
                if str(x).strip() and not str(x).strip().startswith("bub_gb_")
            ][:5]
            gut_ids = [x for x in ia_list if x.lower().endswith("gut")]
            is_public = (doc.get("ebook_access") == "public" and len(gut_ids) > 0)
            out.append({
                "title": title,
                "author": author.strip(),
                "year": year,
                "cover_url": cover,
                "description": str(first_s).strip(),
                "work_key": str(doc.get("key") or ""),
                "source_api": "Open Library",
                "is_free_public": is_public,
                "ia_ids": gut_ids if is_public else [],
            })
        return out

    itunes_res = []
    ol_res = []
    with ThreadPoolExecutor(max_workers=2) as executor:
        f1 = executor.submit(_search_itunes)
        f2 = executor.submit(_search_openlibrary)
        try:
            itunes_res = f1.result()
        except Exception:
            itunes_res = []
        try:
            ol_res = f2.result()
        except Exception:
            ol_res = []

    # 중복 제거 병합
    merged = []
    sig_to_idx = {}
    for item in itunes_res + ol_res:
        norm_t = re.sub(r"[^a-z0-9가-힣]+", "", item["title"].lower())
        norm_a = re.sub(r"[^a-z0-9가-힣]+", "", item["author"].lower())[:16]
        sig = f"{norm_t}|{norm_a}"
        if sig in sig_to_idx:
            existing = merged[sig_to_idx[sig]]
            if not existing.get("is_free_public") and item.get("is_free_public"):
                existing["is_free_public"] = True
                existing["ia_ids"] = item.get("ia_ids", [])
            if not existing.get("cover_url") and item.get("cover_url"):
                existing["cover_url"] = item.get("cover_url", "")
            continue
        sig_to_idx[sig] = len(merged)
        merged.append(item)

    # 제목·저자 일치도 점수순으로 정렬하여 정확한 책이 1번에 오도록 배치
    merged.sort(
        key=lambda bk: _score_ar_book_candidate(bk, q, target_title=target_title, target_author=target_author),
        reverse=True,
    )
    return merged[:max_results]


def summarize_ar_book_and_vocab(book_info, api_key=None, spoiler_free=True):
    """
    검색된 실제 AR 도서 메타데이터(제목·저자·공식 소개)를 기반으로
    경량 AI(thinkingBudget=0)로 줄거리 요약 + 어려운 핵심 단어 10~12개를 정리합니다.
    책 정보를 확실히 알 수 없으면 억지로 지어내지 않고 known=False로 정직하게 반환합니다.
    """
    import json
    import db as _db

    title = str(book_info.get("title") or "").strip()
    author = str(book_info.get("author") or "").strip()
    cover_url = str(book_info.get("cover_url") or "").strip()
    year = str(book_info.get("year") or "").strip()
    description = str(book_info.get("description") or "").strip()
    work_key = str(book_info.get("work_key") or "").strip()

    if not title:
        return None

    # 0. 로컬 책 요약 캐시 확인 (0토큰, 즉시 반환)
    cached = _db.find_cached_ar_book_guide(title, author, spoiler_free=spoiler_free)
    if cached:
        cached["source"] = "cache"
        return cached

    # Open Library 도서이고 description이 짧으면 work 상세에서 공식 소개를 한 번 더 보강
    if len(description) < 80 and work_key:
        extra_desc = _fetch_openlibrary_description(work_key)
        if len(extra_desc) > len(description):
            description = extra_desc[:1400]

    if not api_key:
        return {
            "known": False,
            "confidence": "low",
            "title": title,
            "author": author,
            "year": year,
            "cover_url": cover_url,
            "spoiler_free": spoiler_free,
            "reason_unknown": "환경 설정에서 Gemini API 키가 등록되어 있지 않아 AI 책 요약을 생성할 수 없습니다.",
            "official_blurb": description[:500],
            "hard_words": [],
            "source": "none",
        }

    spoiler_rule = "결말 스포일러는 피하고 읽기 전 흥미·배경 위주 3~4문장 요약" if spoiler_free else "결말까지 포함한 전체 줄거리 4~5문장 요약"
    desc_snippet = description[:900] if description else "(공식 책 소개 없음)"

    prompt = (
        "초등·중등 AR 영어원서 독서 가이드 생성기. 반드시 유효한 JSON 객체로만 간결히 답해줘.\n"
        f"책 제목: {title}\n저자: {author or '미상'}\n공식 소개: {desc_snippet}\n"
        "규칙:\n"
        "1) 이 책의 실제 내용을 확실히 알거나 공식 소개에 충분한 줄거리가 있을 때만 known=true.\n"
        "2) 모르는 책이거나 정보가 부족하면 절대 지어내지 말고 known=false, reason_unknown에 사유 작성.\n"
        f"3) summary_ko: {spoiler_rule}\n"
        "4) hard_words: 이 책의 주제·내용·난이도에 맞는 어려운 영어 단어/숙어 8~10개 (간결하게).\n"
        "5) confidence: 책 줄거리를 잘 알면 'high', 공식 소개 기반 추정이면 'medium'.\n"
        'JSON:{"known":true,"confidence":"high","reason_unknown":"",'
        '"ar_level_est":"예상 AR 지수·대상","summary_ko":"3~4문장 요약",'
        '"characters":["인물: 한줄설명"],"reading_tip":"읽기 전 팁 1문장",'
        '"hard_words":[{"word":"영어단어","base_form":"원형","part_of_speech":"품사",'
        '"pronunciation":"한글발음","meaning":"핵심 뜻","reason":"책 연결 포인트(짧게)",'
        '"example":"짧은 예문","example_ko":"해석"}]}'
    )

    try:
        text, used_model = _generate_with_lightweight_gemini(
            prompt, api_key=api_key, max_output_tokens=2600, timeout=14
        )
        text = text.replace("```json", "").replace("```", "").strip()
        obj_match = re.search(r"\{.*\}", text, re.DOTALL)
        parsed = json.loads(obj_match.group(0) if obj_match else text)

        known = bool(parsed.get("known", False))
        hard_words = []
        for w in (parsed.get("hard_words") or []):
            if isinstance(w, dict) and w.get("word"):
                hard_words.append({
                    "word": str(w.get("word", "")).strip(),
                    "base_form": str(w.get("base_form") or w.get("word", "")).strip(),
                    "part_of_speech": str(w.get("part_of_speech", "")).strip(),
                    "pronunciation": str(w.get("pronunciation", "")).strip(),
                    "meaning": str(w.get("meaning", "")).strip(),
                    "reason": str(w.get("reason", "")).strip(),
                    "example": str(w.get("example", "")).strip(),
                    "example_ko": str(w.get("example_ko", "")).strip(),
                })

        result = {
            "known": known,
            "confidence": str(parsed.get("confidence") or ("medium" if known else "low")).strip(),
            "reason_unknown": str(parsed.get("reason_unknown") or "").strip(),
            "title": title,
            "author": author,
            "year": year,
            "cover_url": cover_url,
            "spoiler_free": spoiler_free,
            "ar_level_est": str(parsed.get("ar_level_est") or "").strip(),
            "summary_ko": str(parsed.get("summary_ko") or "").strip(),
            "characters": [str(c).strip() for c in (parsed.get("characters") or []) if str(c).strip()][:6],
            "reading_tip": str(parsed.get("reading_tip") or "").strip(),
            "hard_words": hard_words,
            "official_blurb": description[:500],
            "source": used_model,
        }
        if known and result["summary_ko"]:
            saved = _db.save_ar_book_guide(result)
            saved_view = dict(saved)
            saved_view["source"] = used_model
            return saved_view
        return result
    except Exception as e:
        return {
            "known": False,
            "confidence": "low",
            "title": title,
            "author": author,
            "year": year,
            "cover_url": cover_url,
            "spoiler_free": spoiler_free,
            "reason_unknown": f"책 요약 생성 중 오류가 발생했습니다. ({str(e)[:100]})",
            "official_blurb": description[:500],
            "hard_words": [],
            "source": "error",
        }


# ─── 무료 공개본(Project Gutenberg 정식 교정본 on Internet Archive) ────

def search_free_public_books(query, max_results=60):
    """
    Internet Archive의 Project Gutenberg 정식 교정 컬렉션(collection:gutenberg)에서
    OCR 깨짐 없는 깨끗한 무료 공개본 영어 원서만 검색해 반환합니다. (0토큰)
    """
    import json
    import urllib.request
    import urllib.parse

    q_raw = re.sub(r"\s+", " ", str(query or "").strip())
    if not q_raw:
        return []

    # 소유격('s) 제거 후 핵심 영문 단어 추출
    q_clean = re.sub(r"'s\b", "", q_raw, flags=re.IGNORECASE)
    tokens = [t for t in re.findall(r"[A-Za-z0-9]+", q_clean) if len(t) >= 2]
    stop = {"the", "of", "in", "on", "at", "to", "and", "or", "a", "an"}
    core_tokens = [t for t in tokens if t.lower() not in stop] or tokens
    if not core_tokens:
        return []

    def _run_ia_query(ia_q):
        url = (
            "https://archive.org/advancedsearch.php"
            f"?q={urllib.parse.quote(ia_q)}"
            "&fl[]=identifier&fl[]=title&fl[]=creator&fl[]=date&fl[]=language"
            f"&sort[]=downloads+desc&rows={min(100, max_results)}&output=json"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        return payload.get("response", {}).get("docs", [])

    docs = []
    try:
        # 1차: 제목에 핵심 단어가 모두 포함된 영어 구텐베르크 정식 본문 검색
        title_clause = " AND ".join(f"title:{t}" for t in core_tokens[:6])
        ia_q1 = f"collection:gutenberg AND mediatype:texts AND ({title_clause})"
        docs = _run_ia_query(ia_q1)

        # 2차: 결과가 적으면 제목+저자 전체 필드 검색으로 보완
        if len(docs) < 3:
            any_clause = " AND ".join(core_tokens[:6])
            ia_q2 = f"collection:gutenberg AND mediatype:texts AND ({any_clause})"
            extra = _run_ia_query(ia_q2)
            seen_ids = {d.get("identifier") for d in docs}
            for d in extra:
                if d.get("identifier") not in seen_ids:
                    docs.append(d)
                    seen_ids.add(d.get("identifier"))
    except Exception:
        return []

    results = []
    seen = set()
    for doc in docs:
        ia_id = str(doc.get("identifier") or "").strip()
        title = str(doc.get("title") or "").strip()
        if not ia_id or not title:
            continue
        # 영어 원서만 허용 (비영어 번역본 제외)
        lang = doc.get("language", "")
        if isinstance(lang, list):
            lang_str = " ".join(str(x).lower() for x in lang)
        else:
            lang_str = str(lang).lower()
        if lang_str and not any(k in lang_str for k in ("en", "eng", "english")):
            continue

        creator = doc.get("creator") or ""
        if isinstance(creator, list):
            author = ", ".join(str(c).strip() for c in creator[:2] if str(c).strip())
        else:
            author = str(creator).strip()

        sig = f"{re.sub(r'[^a-z0-9]+', '', title.lower())}|{re.sub(r'[^a-z0-9]+', '', author.lower())[:14]}"
        if sig in seen:
            continue
        seen.add(sig)

        year = str(doc.get("date") or "")[:4]
        results.append({
            "book_id": ia_id,
            "title": title,
            "author": author,
            "year": year if year.isdigit() else "",
            "cover_url": f"https://archive.org/services/img/{ia_id}",
            "ia_ids": [ia_id],
            "is_free_public": True,
        })
        if len(results) >= max_results:
            break
    return results


def _strip_gutenberg_boilerplate(raw_text):
    """Project Gutenberg 앞부분 라이선스 안내문과 뒷부분 저작권 고지를 제거해 본문부터 시작하게 합니다."""
    text = str(raw_text or "").replace("\r\n", "\n").replace("\r", "\n")

    # 시작 마커 찾기
    start_patterns = [
        r"\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*\*\*",
        r"\*END\*THE SMALL PRINT![^\n]*",
        r"SMALL PRINT!\s+FOR PUBLIC DOMAIN ETEXTS[^\n]*",
    ]
    for pat in start_patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            # *END*THE SMALL PRINT!의 경우 해당 줄 이후부터 시작
            after = text[m.end():]
            if len(after) > 1000:
                text = after
                break

    # 끝 마커 찾기
    end_patterns = [
        r"\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK",
        r"End of (?:the )?Project Gutenberg(?:'s)?\s+(?:Etext|EBook)",
    ]
    for pat in end_patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m and m.start() > 500:
            text = text[:m.start()]
            break

    return text.strip()


def _is_clean_english_book_text(text):
    """OCR 깨짐(특수문자 남발, Digitized by Google 등)이 심한 본문인지 검사합니다."""
    sample = str(text or "")[:6000]
    if len(sample) < 400:
        return False
    if sample.lower().count("digitized by google") >= 2:
        return False
    # 깨진 박스 문자/비정상 기호 비율 확인
    bad_chars = len(re.findall(r"[■□▪◆●▪\\^~`|]", sample))
    if bad_chars / max(1, len(sample)) > 0.008:
        return False
    # 정상 영어 알파벳+공백+기본 문장부호 비율 확인
    good_chars = len(re.findall(r"[A-Za-z0-9\s.,;:'\"!?\-()\[\]]", sample))
    if good_chars / max(1, len(sample)) < 0.90:
        return False
    return True


def _clean_public_book_text(raw_text):
    """정식 교정본 텍스트에서 줄바꿈을 자연스럽게 연결해 문단 리스트로 만듭니다."""
    text = _strip_gutenberg_boilerplate(raw_text)
    raw_paras = re.split(r"\n\s*\n+", text)
    cleaned_paras = []
    for p in raw_paras:
        lines = []
        for ln in p.split("\n"):
            s = ln.strip()
            if not s:
                continue
            if re.fullmatch(r"[\divxlcdmIVXLCDM\.\-\s]{1,8}", s):
                continue
            lines.append(s)
        if not lines:
            continue
        joined = ""
        for ln in lines:
            if joined.endswith("-") and len(joined) >= 2 and joined[-2].isalpha():
                joined = joined[:-1] + ln
            elif joined:
                joined += " " + ln
            else:
                joined = ln
        joined = re.sub(r"\s+", " ", joined).strip()
        if len(joined) >= 3:
            cleaned_paras.append(joined)
    return cleaned_paras


def paginate_book_paragraphs(paragraphs, chars_per_page=1500):
    """문단 리스트를 문장이 끊기지 않도록 읽기 편한 페이지 단위로 나눕니다."""
    pages = []
    cur_paras = []
    cur_len = 0
    for p in paragraphs:
        p_len = len(p)
        if cur_paras and cur_len + p_len > chars_per_page:
            pages.append("\n\n".join(cur_paras))
            cur_paras = [p]
            cur_len = p_len
        else:
            cur_paras.append(p)
            cur_len += p_len + 2
    if cur_paras:
        pages.append("\n\n".join(cur_paras))
    return pages


def _download_clean_txt_from_ia(ia_id):
    """Internet Archive 항목에서 OCR(_djvu.txt)이 아닌 정식 교정 .txt 파일을 우선 찾아 다운로드합니다."""
    import json
    import urllib.request
    import urllib.parse

    meta_url = f"https://archive.org/metadata/{ia_id}/files"
    req = urllib.request.Request(meta_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        files = json.loads(resp.read().decode("utf-8")).get("result", [])

    # 1순위: djvu/meta가 아닌 순수 .txt 파일 (UTF-8 '-0.txt' / '-8.txt' 우선)
    plain_txts = []
    for f in files:
        name = str(f.get("name") or "")
        low = name.lower()
        if not low.endswith(".txt"):
            continue
        if any(bad in low for bad in ("djvu", "_meta", "readme", "license")):
            continue
        size = int(f.get("size") or 0)
        priority = 0
        if low.endswith("-0.txt") or "utf" in low:
            priority = 3
        elif low.endswith("-8.txt"):
            priority = 2
        else:
            priority = 1
        plain_txts.append((priority, size, name))

    plain_txts.sort(reverse=True)
    for _, _, fname in plain_txts[:3]:
        dl_url = f"https://archive.org/download/{ia_id}/{urllib.parse.quote(fname)}"
        dl_req = urllib.request.Request(dl_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(dl_req, timeout=10) as r:
            raw_bytes = r.read()
        try:
            raw = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            raw = raw_bytes.decode("cp1252", errors="ignore")
        if _is_clean_english_book_text(raw):
            return raw

    return None


def fetch_public_book_pages(ia_ids, chars_per_page=1500):
    """
    Internet Archive Project Gutenberg 정식 교정 텍스트를 다운로드(또는 로컬 캐시 로드)하여
    OCR 깨짐 없는 깨끗한 페이지별 텍스트 리스트로 반환합니다.
    Returns: (pages: list[str], used_ia_id: str, from_cache: bool, error_msg: str)
    """
    import os

    if not ia_ids:
        return [], "", False, "무료 공개본 본문 ID가 없습니다."

    cache_dir = os.path.join("data", "ar_vocab", "books_cache")
    if not os.path.exists(cache_dir):
        os.makedirs(cache_dir)

    # 1. 로컬 캐시 확인 (깨진 구버전 OCR 캐시는 자동 무시·교체)
    for ia_id in ia_ids:
        safe_id = re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(ia_id))
        cpath = os.path.join(cache_dir, f"{safe_id}.txt")
        if os.path.exists(cpath):
            try:
                with open(cpath, "r", encoding="utf-8") as f:
                    raw = f.read()
                if not _is_clean_english_book_text(raw):
                    os.remove(cpath)
                    continue
                paras = _clean_public_book_text(raw)
                pages = paginate_book_paragraphs(paras, chars_per_page=chars_per_page)
                if pages:
                    return pages, ia_id, True, ""
            except Exception:
                pass

    # 2. Internet Archive에서 정식 교정 .txt 다운로드
    last_err = ""
    for ia_id in ia_ids[:4]:
        try:
            raw = _download_clean_txt_from_ia(ia_id)
            if not raw:
                last_err = "깨짐 없는 정식 텍스트 파일이 없습니다."
                continue
            paras = _clean_public_book_text(raw)
            pages = paginate_book_paragraphs(paras, chars_per_page=chars_per_page)
            if len(pages) >= 2:
                safe_id = re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(ia_id))
                with open(os.path.join(cache_dir, f"{safe_id}.txt"), "w", encoding="utf-8") as f:
                    f.write(raw)
                return pages, ia_id, False, ""
            last_err = "본문 분량이 충분하지 않습니다."
        except Exception as e:
            last_err = str(e)

    return [], "", False, f"깨짐 없는 무료 공개본 텍스트를 불러오지 못했습니다. ({last_err[:100]})"


def extract_notable_words_from_page(page_text, max_words=15):
    """현재 책 페이지에서 아이가 궁금해할 만한 6글자 이상 핵심 영단어를 추출합니다(0토큰)."""
    common_skip = {
        "before", "behind", "around", "always", "almost", "another", "because",
        "between", "cannot", "coming", "could", "during", "enough", "every",
        "family", "father", "friend", "getting", "going", "ground", "having",
        "inside", "little", "looked", "looking", "making", "mother", "myself",
        "nothing", "people", "please", "really", "should", "something", "started",
        "talking", "thanks", "though", "thought", "through", "together", "towards",
        "turned", "wanted", "without", "window", "moment", "across", "against",
        "already", "became", "become", "better", "called", "children", "chapter",
        "himself", "herself", "however", "morning", "himself", "perhaps", "picture",
        "quickly", "replied", "seemed", "several", "sitting", "smiling", "standing",
        "stopped", "walking", "watching", "whether", "whilst", "within", "wonder",
    }
    tokens = re.findall(r"\b[a-zA-Z]{6,}\b", str(page_text or ""))
    seen = set()
    picked = []
    for tok in tokens:
        low = tok.lower()
        if low in common_skip or low in seen:
            continue
        # 고유명사(문장 시작이 아닌 대문자) 가능성 낮추기 위해 소문자 등장 우선
        if tok[0].isupper() and low not in page_text:
            continue
        seen.add(low)
        picked.append(low)
        if len(picked) >= max_words:
            break
    return picked


# ─── AR 지수별 무료 공개본 정식 교정 카탈로그 & 예상 AR 지수 계산 ─────

FREE_AR_LEVEL_TABS = [
    ("2~3", "🌱 AR 2~3점대", "초등 저학년 · 입문"),
    ("4~5", "🌿 AR 4~5점대", "초등 중학년 · 기본"),
    ("6~7", "🌳 AR 6~7점대", "초등 고학년 · 심화"),
    ("7.5+", "🏔️ AR 7.5+점대", "중등 · 상급 원서"),
]

FREE_AR_LEVEL_CATALOG = {
    "2~3": [
        {"title": "The Real Mother Goose", "author": "Blanche Fisher Wright", "ar_level": 2.8, "ia_id": "therealmothergoo10607gut", "desc": "리듬감 있게 읽기 좋은 영어권 대표 전래 동요 모음집"},
        {"title": "The Tale of Peter Rabbit", "author": "Beatrix Potter", "ar_level": 3.4, "ia_id": "thetaleofpeterra14838gut", "desc": "호기심 많은 아기 토끼 피터가 맥그레거 할아버지 텃밭에서 벌이는 모험"},
        {"title": "The Tale of Two Bad Mice", "author": "Beatrix Potter", "ar_level": 3.4, "ia_id": "thetaleoftwobadm45264gut", "desc": "인형의 집에 몰래 들어간 장난꾸러기 생쥐 두 마리의 소동"},
        {"title": "The Tale of Tom Kitten", "author": "Beatrix Potter", "ar_level": 3.4, "ia_id": "thetaleoftomkitt14837gut", "desc": "손님맞이 예쁜 옷을 입고 나갔다 엉망이 된 아기 고양이 톰 이야기"},
        {"title": "The Tale of Benjamin Bunny", "author": "Beatrix Potter", "ar_level": 3.6, "ia_id": "thetaleofbenjami14407gut", "desc": "피터와 사촌 벤저민이 잃어버린 옷을 되찾으러 다시 텃밭에 가는 이야기"},
        {"title": "The Tale of Mrs. Tiggy-Winkle", "author": "Beatrix Potter", "ar_level": 3.7, "ia_id": "thetaleofmrstigg15137gut", "desc": "숲속 세탁부 고슴도치 아주머니를 만난 소녀 루시의 동화"},
        {"title": "The Tale of Jemima Puddle-Duck", "author": "Beatrix Potter", "ar_level": 3.8, "ia_id": "thetaleofjemimap14814gut", "desc": "알을 품을 안전한 장소를 찾아 나선 오리 제미마의 이야기"},
        {"title": "The Tale of Squirrel Nutkin", "author": "Beatrix Potter", "ar_level": 3.9, "ia_id": "thetaleofsquirre14872gut", "desc": "수수께끼로 부엉이를 놀리던 다람쥐 너트킨의 좌충우돌 모험"},
    ],
    "4~5": [
        {"title": "The Aesop for Children", "author": "Aesop", "ar_level": 4.5, "ia_id": "theaesopforchild19994gut", "desc": "짧고 교훈이 담긴 동물 이야기로 영어 독해력을 키우는 이솝 우화"},
        {"title": "Adventures of Pinocchio", "author": "Carlo Collodi", "ar_level": 4.8, "ia_id": "adventuresofpino00500gut", "desc": "진짜 소년이 되기 위해 모험을 떠나는 나무 인형 피노키오 원작"},
        {"title": "The Velveteen Rabbit", "author": "Margery Williams", "ar_level": 4.9, "ia_id": "thevelveteenrabb11757gut", "desc": "아이의 진심 어린 사랑으로 진짜 토끼가 되고 싶은 벨벳 인형 토끼"},
        {"title": "Pollyanna", "author": "Eleanor H. Porter", "ar_level": 5.2, "ia_id": "pollyanna01450gut", "desc": "어떤 상황에서도 기쁜 일을 찾는 긍정 소녀 폴리아나의 이야기"},
        {"title": "The Railway Children", "author": "E. Nesbit", "ar_level": 5.5, "ia_id": "therailwaychildr01874gut", "desc": "기찻길 옆 시골집으로 이사 온 삼 남매의 따뜻한 성장과 모험"},
        {"title": "Five Children and It", "author": "E. Nesbit", "ar_level": 5.7, "ia_id": "fivechildrenandi17314gut", "desc": "소원을 들어주는 모래 요정을 만난 다섯 남매의 유쾌한 소동"},
        {"title": "The Story of Doctor Dolittle", "author": "Hugh Lofting", "ar_level": 5.8, "ia_id": "thestoryofdoctor00501gut", "desc": "동물들과 대화할 수 있는 두리틀 선생님의 신나는 아프리카 여행"},
    ],
    "6~7": [
        {"title": "The Wonderful Wizard of Oz", "author": "L. Frank Baum", "ar_level": 6.0, "ia_id": "thewonderfulwiza43936gut", "desc": "회오리바람에 날려 오즈의 나라에 도착한 도로시와 친구들의 모험"},
        {"title": "A Little Princess", "author": "Frances Hodgson Burnett", "ar_level": 6.0, "ia_id": "alittleprincessb00146gut", "desc": "어려움 속에서도 품위와 상상력을 잃지 않는 소녀 세라의 이야기"},
        {"title": "Heidi", "author": "Johanna Spyri", "ar_level": 6.1, "ia_id": "heidi46409gut", "desc": "알프스 산골 할아버지와 함께 자연 속에서 자라는 밝은 소녀 하이디"},
        {"title": "The Secret Garden", "author": "Frances Hodgson Burnett", "ar_level": 6.3, "ia_id": "thesecretgarden17396gut", "desc": "외로운 소녀 메리가 비밀의 화원을 가꾸며 마음을 열어가는 명작"},
        {"title": "Alice's Adventures in Wonderland", "author": "Lewis Carroll", "ar_level": 6.5, "ia_id": "alicesadventures00011gut", "desc": "흰 토끼를 따라 이상한 나라로 떨어진 앨리스의 기상천외한 모험 원작"},
        {"title": "Peter Pan", "author": "J. M. Barrie", "ar_level": 6.8, "ia_id": "peterpan00016gut", "desc": "영원히 자라지 않는 소년 피터 팬과 웬디의 네버랜드 모험 원작"},
        {"title": "Black Beauty", "author": "Anna Sewell", "ar_level": 6.8, "ia_id": "blackbeautyyoung11860gut", "desc": "말의 시선으로 바라본 인간의 따뜻함과 용기를 그린 감동 명작"},
        {"title": "Anne of Green Gables", "author": "L. M. Montgomery", "ar_level": 7.0, "ia_id": "anneofgreengable00045gut", "desc": "상상력 넘치는 빨간 머리 소녀 앤이 초록 지붕 집에 오며 벌어지는 이야기"},
    ],
    "7.5+": [
        {"title": "Little Women", "author": "Louisa May Alcott", "ar_level": 7.9, "ia_id": "littlewomenormeg37106gut", "desc": "성격 다른 네 자매가 각자의 꿈을 향해 자라나는 따뜻한 가족 이야기"},
        {"title": "The Call of the Wild", "author": "Jack London", "ar_level": 8.0, "ia_id": "thecallofthewild00215gut", "desc": "알래스카 설원에서 야생의 본능을 깨워가는 썰매개 벅의 생존기"},
        {"title": "The Adventures of Tom Sawyer", "author": "Mark Twain", "ar_level": 8.1, "ia_id": "theadventuresoft00074gut", "desc": "미시시피 강변 장난꾸러기 톰 소여와 친구들의 짜릿한 모험"},
        {"title": "The Wind in the Willows", "author": "Kenneth Grahame", "ar_level": 8.2, "ia_id": "thewindinthewill00289gut", "desc": "강변 동물 친구들 두더지·물쥐·두꺼비의 유쾌하고 서정적인 모험"},
        {"title": "Treasure Island", "author": "Robert Louis Stevenson", "ar_level": 8.3, "ia_id": "treasureisland27780gut", "desc": "보물 지도를 손에 넣은 소년 짐 호킨스의 항해와 해적 대결"},
        {"title": "The Adventures of Sherlock Holmes", "author": "Arthur Conan Doyle", "ar_level": 8.5, "ia_id": "theadventuresofs01661gut", "desc": "명탐정 셜록 홈즈와 왓슨 박사의 치밀한 추리 단편 모음"},
        {"title": "Around the World in 80 Days", "author": "Jules Verne", "ar_level": 9.6, "ia_id": "aroundtheworldin00103gut", "desc": "80일 만에 세계 일주에 도전하는 포그 씨의 박진감 넘치는 여행"},
    ],
}


def estimate_ar_level_from_text(text_or_pages):
    """
    본문 텍스트의 평균 문장 길이와 음절 수(Flesch-Kincaid Grade Level)로
    예상 AR 지수를 0토큰으로 즉시 계산합니다.
    """
    if isinstance(text_or_pages, list):
        # 앞쪽 표지/목차를 피하기 위해 중간 샘플 최대 15,000자 분석
        mid = len(text_or_pages) // 5
        sample = "\n\n".join(text_or_pages[mid:mid + 10])[:15000]
    else:
        sample = str(text_or_pages or "")[:15000]

    words = re.findall(r"[A-Za-z]+", sample)
    if len(words) < 30:
        return None
    sentences = [s for s in re.split(r"[.!?]+", sample) if re.search(r"[A-Za-z]", s)]
    sent_cnt = max(1, len(sentences))

    def _count_syllables(w):
        wl = w.lower()
        if len(wl) <= 3:
            return 1
        wl = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", wl)
        wl = re.sub(r"^y", "", wl)
        groups = re.findall(r"[aeiouy]{1,2}", wl)
        return max(1, len(groups))

    total_syl = sum(_count_syllables(w) for w in words)
    fk = 0.39 * (len(words) / sent_cnt) + 11.8 * (total_syl / len(words)) - 15.59
    clamped = max(1.0, min(12.0, fk))
    return round(clamped, 1)


# ─── 책 표지 사진 인식 (경량 Vision OCR) & AR 시험 URL 빌더 ──────────

def extract_book_info_from_cover(image_bytes, api_key):
    """
    AR 영어 원서 표지 사진에서 책 제목과 저자명을 경량 Gemini Vision(thinkingBudget=0)으로
    빠르고 저토큰으로 추출합니다.
    Returns: dict {"title": str, "author": str, "series": str, "error": str}
    """
    import base64
    import json
    import urllib.request
    import urllib.error
    from PIL import Image

    if not image_bytes:
        return {"title": "", "author": "", "series": "", "error": "이미지 데이터가 비어 있습니다."}
    if not api_key:
        return {"title": "", "author": "", "series": "", "error": "환경 설정에서 Gemini API 키를 먼저 등록해 주세요."}

    # 이미지 경량 리사이즈 (최대 768px JPEG) -> 전송 속도 향상 & 비전 토큰 절감
    try:
        img = Image.open(io.BytesIO(image_bytes))
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        img.thumbnail((768, 768))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=82)
        b64_img = base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception as e:
        return {"title": "", "author": "", "series": "", "error": f"이미지 처리 오류: {e}"}

    prompt = (
        "이 책 표지 사진에서 영어 원서의 정확한 책 제목(title), 저자명(author), 시리즈명(series, 없으면 빈 문자열)을 읽어 JSON으로만 답해줘.\n"
        '형식:{"title":"책 제목","author":"저자명","series":"시리즈명"}'
    )

    last_err = ""
    for model_name, supports_think_zero in AR_LIGHTWEIGHT_GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
        gen_cfg = {
            "temperature": 0.1,
            "maxOutputTokens": 200,
            "responseMimeType": "application/json",
        }
        if supports_think_zero:
            gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {"inlineData": {"mimeType": "image/jpeg", "data": b64_img}},
                ]
            }],
            "generationConfig": gen_cfg,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            parts = body.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            txt = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
            txt = txt.replace("```json", "").replace("```", "").strip()
            m = re.search(r"\{.*\}", txt, re.DOTALL)
            parsed = json.loads(m.group(0) if m else txt)
            if isinstance(parsed, dict) and (parsed.get("title") or parsed.get("series")):
                return {
                    "title": str(parsed.get("title") or "").strip(),
                    "author": str(parsed.get("author") or "").strip(),
                    "series": str(parsed.get("series") or "").strip(),
                    "source": model_name,
                    "error": "",
                }
        except urllib.error.HTTPError as he:
            last_err = f"HTTP {he.code} ({model_name})"
        except Exception as e:
            last_err = str(e)

    return {"title": "", "author": "", "series": "", "error": f"표지 인식 실패: {last_err[:100]}"}


def clean_book_title_for_ar_quiz(book_title):
    """AR 퀴즈 검색 정확도를 높이기 위해 괄호 부가설명(Edition 등)을 정리한 검색용 제목을 반환합니다."""
    t = str(book_title or "").strip()
    # 예: "Dinosaurs Before Dark (Full-Color Edition)" -> "Dinosaurs Before Dark"
    t = re.sub(r"\s*\([^)]*(?:edition|series|book|volume|illustrated|unabridged|classic|young folks)[^)]*\)", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s*;\s*being the whole story.*$", "", t, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", t).strip() or str(book_title or "").strip()


def clean_author_for_ar_quiz(author):
    """AR 퀴즈 검색 정확도를 높이기 위해 대표 저자명 1명만 깔끔히 정리합니다."""
    a = str(author or "").strip()
    if not a:
        return ""
    # 괄호 생몰연도/역할 제거: "(James Matthew)" / "[Illustrator]"
    a = re.sub(r"\([^)]*\)|\[[^\]]*\]", "", a)
    a = re.sub(r"\b\d{4}\s*-\s*\d{0,4}\b", "", a)
    # 삽화가/공동저자 분리: "Mary Pope Osborne & Sal Murdocca" -> "Mary Pope Osborne"
    a = re.split(r"\s*(?:&|;|/|\band\b)\s*", a, maxsplit=1, flags=re.IGNORECASE)[0].strip()
    # "Last, First" 형식이 아니라 "Author1, Author2" 형식이면 첫 번째 저자만 사용
    if "," in a:
        parts = [p.strip() for p in a.split(",") if p.strip()]
        if len(parts) >= 2:
            if len(parts[0].split()) >= 2:
                a = parts[0]
            else:
                # "Barrie, J. M." -> "J. M. Barrie"
                a = f"{parts[1]} {parts[0]}"
    return re.sub(r"\s+", " ", a).strip()


def build_ar_quiz_query(book_title, author=""):
    """책 제목과 대표 저자명을 합쳐 AR 검색 쿼리 문자열을 만듭니다."""
    title_part = clean_book_title_for_ar_quiz(book_title)
    author_part = clean_author_for_ar_quiz(author)
    if title_part and author_part and author_part.lower() not in title_part.lower():
        return f"{title_part} {author_part}"
    return title_part or author_part


def build_ar_quiz_launch_url(
    book_title,
    base_url="https://global-zone60.renaissance-go.com/sdp/search?classId=0b8bca07-29bb-4881-8d5e-457bc3520fb0",
    author="",
):
    """
    Renaissance AR 검색 페이지(/sdp/search)의 공식 &search= 쿼리 파라미터로
    삼성 인터넷/모바일/PC 모든 브라우저에서 확장 프로그램 없이 바로 검색 결과가 열리도록 URL을 생성합니다.
    """
    import urllib.parse

    clean_base = str(
        base_url or "https://global-zone60.renaissance-go.com/sdp/search?classId=0b8bca07-29bb-4881-8d5e-457bc3520fb0"
    ).strip()
    if not clean_base.startswith(("http://", "https://")):
        clean_base = "https://" + clean_base

    search_query = build_ar_quiz_query(book_title, author=author)
    parsed = urllib.parse.urlsplit(clean_base)
    path = parsed.path
    if search_query and path.rstrip("/").endswith("/sdp/discover"):
        path = path.rstrip("/")[:-len("/discover")] + "/search"

    params = [(k, v) for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True) if k.lower() != "search"]
    if search_query:
        params.append(("search", search_query))

    new_query = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, path, new_query, ""))







