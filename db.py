import json
import os
import re
from datetime import datetime

import storage

DATA_DIR = "data"
RESULTS_DIR = "results"

def save_test_data(date_str, data):
    """
    Saves test data as a JSON document.
    data format: list of dicts [{"word": "...", "example": "..."}]
    """
    storage.save_json(f"data/{date_str}.json", data)

def load_test_data(date_str):
    """
    Loads test data for a specific date.
    """
    data = storage.load_json(f"data/{date_str}.json", default=[])
    return data if isinstance(data, list) else []

def get_available_dates():
    """
    Returns a list of dates (YYYY-MM-DD) that have test data.
    """
    keys = storage.list_json_keys("data/")
    dates = []
    for k in keys:
        stem = os.path.basename(k).replace(".json", "")
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", stem):
            dates.append(stem)
    return sorted(dates, reverse=True)

TEST_METADATA_FILE = "data/test_metadata.json"

def get_all_test_metadata():
    data = storage.load_json(TEST_METADATA_FILE, default={})
    return data if isinstance(data, dict) else {}

def get_test_metadata(date_str):
    all_metadata = get_all_test_metadata()
    return all_metadata.get(date_str, {})

def save_test_metadata(date_str, metadata_dict):
    all_metadata = get_all_test_metadata()
    if date_str not in all_metadata:
        all_metadata[date_str] = {}
    all_metadata[date_str].update(metadata_dict)
    storage.save_json(TEST_METADATA_FILE, all_metadata)

def delete_test_data(date_str):
    """
    Deletes the test data document for a specific date.
    """
    return storage.delete_json(f"data/{date_str}.json")

def save_test_result(test_date, score, total, detailed_results):
    """
    Saves a test attempt results.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    doc_key = f"results/{test_date}_{timestamp}.json"

    result_data = {
        "test_date": test_date,
        "attempt_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "score": score,
        "total": total,
        "percentage": round((score / total) * 100, 1) if total > 0 else 0,
        "details": detailed_results
    }
    storage.save_json(doc_key, result_data)

def get_test_history():
    """
    Returns all test results sorted by attempt time (newest first).
    """
    docs = storage.load_many_by_prefix("results/")
    results = []
    for k, data in docs.items():
        if isinstance(data, dict):
            rec = dict(data)
            rec["_filename"] = os.path.basename(k)
            results.append(rec)
    return sorted(results, key=lambda x: x.get("attempt_time", ""), reverse=True)

def delete_test_result_by_filename(filename):
    """Deletes a specific test result document."""
    return storage.delete_json(f"results/{filename}")

def delete_all_history():
    """
    Deletes all test result documents.
    """
    keys = storage.list_json_keys("results/")
    if not keys:
        return False
    for k in keys:
        storage.delete_json(k)
    return True

USER_STATS_FILE = "data/user_stats.json"

def get_user_stats():
    """Returns the user's coins, rewarded words, and rewarded game dates."""
    default_stats = {
        "total_coins": 0,
        "rewarded_questions": [],
        "rewarded_game_dates": [],
        "coin_history": [],
    }
    stats = storage.load_json(USER_STATS_FILE, default=None)
    if not isinstance(stats, dict):
        return default_stats
    if "coin_history" not in stats:
        stats["coin_history"] = []
    if "rewarded_questions" not in stats or not isinstance(stats["rewarded_questions"], list):
        stats["rewarded_questions"] = []
    if "rewarded_game_dates" not in stats or not isinstance(stats["rewarded_game_dates"], list):
        stats["rewarded_game_dates"] = []
    return stats

def save_user_stats(stats):
    """Saves user stats."""
    storage.save_json(USER_STATS_FILE, stats)

def reset_rewarded_questions():
    """Clears all rewarded questions and game dates so user can earn coins again."""
    stats = get_user_stats()
    stats["rewarded_questions"] = []
    stats["rewarded_game_dates"] = []
    save_user_stats(stats)

def delete_all_coin_history():
    """Deletes all coin history logs."""
    stats = get_user_stats()
    stats["coin_history"] = []
    save_user_stats(stats)

def update_coin_history(new_history, deleted_items=None):
    """Overwrites the coin history. Does not change coin balance.
    If deleted_items is provided, check if it was a reward and remove from rewarded_questions / rewarded_game_dates."""
    stats = get_user_stats()
    stats["coin_history"] = new_history
    
    if deleted_items:
        rewarded = stats.get("rewarded_questions", [])
        rewarded_game_dates = stats.get("rewarded_game_dates", [])
        for item in deleted_items:
            reason = item.get("reason", "")
            if reason.startswith("정답 보상 (") and reason.endswith(")"):
                key = reason[7:-1] # Extract 'date:word'
                if key in rewarded:
                    rewarded.remove(key)
            if any(tag in reason for tag in ("인형뽑기 올클리어 보상", "몬스터 배틀 보상", "게임 보상")):
                rewarded_game_dates = [d for d in rewarded_game_dates if d not in reason]
        stats["rewarded_questions"] = rewarded
        stats["rewarded_game_dates"] = rewarded_game_dates
        
    save_user_stats(stats)

def add_coin_history(amount, reason):
    """Logs a coin transaction to history."""
    stats = get_user_stats()
    current_total = stats.get("total_coins", 0)
    
    if "coin_history" not in stats:
        stats["coin_history"] = []
    
    history_entry = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "amount": int(amount),
        "reason": str(reason),
        "balance": int(current_total)
    }
    # Ensure it's a list before append
    history_list = stats["coin_history"]
    if isinstance(history_list, list):
        history_list.append(history_entry)
        stats["coin_history"] = history_list
    
    save_user_stats(stats)

def add_coins(amount, date_str, word):
    """Adds coins if the (date, word) hasn't been rewarded yet."""
    stats = get_user_stats()
    key = f"{date_str}:{word}"
    rewarded = stats.get("rewarded_questions", [])
    if not isinstance(rewarded, list):
        rewarded = []
        
    if key not in rewarded:
        current_coins = int(stats.get("total_coins", 0))
        stats["total_coins"] = current_coins + amount
        rewarded.append(key)
        stats["rewarded_questions"] = rewarded
        save_user_stats(stats)
        add_coin_history(amount, f"정답 보상 ({key})")
        return True, stats["total_coins"]
    return False, stats.get("total_coins", 0)

def get_rewarded_game_dates():
    """Returns the list of registered vocabulary dates that already received game coin rewards."""
    stats = get_user_stats()
    return list(stats.get("rewarded_game_dates", []))

def has_claimed_date_game_coins(date_str):
    """Checks whether game coin rewards were already claimed for this registered vocabulary date."""
    date_key = str(date_str or "").strip()
    if not date_key:
        return False
    stats = get_user_stats()
    rewarded_dates = stats.get("rewarded_game_dates", [])
    return isinstance(rewarded_dates, list) and date_key in rewarded_dates

def claim_date_game_coins(amount, date_str, reason):
    """Credits game coins at most ONCE per registered vocabulary date (date_str).
    Returns (claimed: bool, total_coins: int).
    """
    stats = get_user_stats()
    current_coins = int(stats.get("total_coins", 0))
    date_key = str(date_str or "").strip()
    amt = int(amount or 0)
    if not date_key or amt <= 0:
        return False, current_coins

    rewarded_dates = stats.get("rewarded_game_dates", [])
    if not isinstance(rewarded_dates, list):
        rewarded_dates = []

    if date_key in rewarded_dates:
        return False, current_coins

    stats["total_coins"] = current_coins + amt
    rewarded_dates.append(date_key)
    stats["rewarded_game_dates"] = rewarded_dates
    save_user_stats(stats)
    add_coin_history(amt, reason)
    return True, stats["total_coins"]

def deduct_coins(amount, reason):
    """Deducts coins and logs the reason."""
    stats = get_user_stats()
    current_balance = int(stats.get("total_coins", 0))
    if current_balance < amount:
        return False, current_balance
    
    stats["total_coins"] = current_balance - amount
    save_user_stats(stats)
    add_coin_history(-amount, reason)
    return True, stats["total_coins"]

def manual_add_coins(amount, reason):
    """Manually adds coins and logs the reason."""
    stats = get_user_stats()
    current_balance = int(stats.get("total_coins", 0))
    
    stats["total_coins"] = current_balance + amount
    save_user_stats(stats)
    add_coin_history(amount, reason)
    return True, stats["total_coins"]

def get_coin_history():
    """Returns the coin history list."""
    stats = get_user_stats()
    return stats.get("coin_history", [])

# ─── 커스텀 코인 프리셋 버튼 ─────────────────────────────────────────

def get_coin_presets():
    """Returns the list of custom coin preset buttons."""
    stats = get_user_stats()
    return stats.get("coin_presets", [])

def save_coin_preset(name, action, amount):
    """Adds a new custom coin preset button.
    action: '+' or '-'
    """
    stats = get_user_stats()
    presets = stats.get("coin_presets", [])
    presets.append({"name": name, "action": action, "amount": int(amount)})
    stats["coin_presets"] = presets
    save_user_stats(stats)

def delete_coin_preset(index):
    """Removes a preset by index."""
    stats = get_user_stats()
    presets = stats.get("coin_presets", [])
    if 0 <= index < len(presets):
        presets.pop(index)
    stats["coin_presets"] = presets
    save_user_stats(stats)


def get_all_incorrect_words():
    """
    Scans all test results and returns a consolidated list of unique incorrect words.
    Returns: List of dicts [{"word": "...", "example": "...", "fail_count": N, "last_fail": "..."}]
    """
    history = get_test_history()
    incorrect_map = {}
    
    for record in history:
        details = record.get("details", [])
        test_date = record.get("test_date", "")
        for item in details:
            if not item.get("is_correct", False):
                word = item.get("word", "")
                if not word: continue
                
                if word not in incorrect_map:
                    incorrect_map[word] = {
                        "word": word,
                        "example": item.get("example", ""),
                        "fail_count": 0,
                        "last_fail": test_date
                    }
                
                incorrect_map[word]["fail_count"] += 1
                # Update last_fail if this record is newer (test_date is YYYY-MM-DD)
                if test_date > incorrect_map[word]["last_fail"]:
                    incorrect_map[word]["last_fail"] = test_date
                    incorrect_map[word]["example"] = item.get("example", "")
    
    # Return as list, sorted by fail_count desc and then last_fail desc
    result = list(incorrect_map.values())
    return sorted(result, key=lambda x: (x['fail_count'], x['last_fail']), reverse=True)

def get_incorrect_words_by_date():
    """
    Returns incorrect words grouped by the date they were failed.
    Returns: Dict { "YYYY-MM-DD": [word_objs] }
    """
    history = get_test_history()
    by_date = {}
    
    for record in history:
        date_str = record.get("test_date", "Unknown Date")
        details = record.get("details", [])
        
        incorrect_in_this_test = []
        for item in details:
            if not item.get("is_correct", False):
                incorrect_in_this_test.append({
                    "word": item.get("word", ""),
                    "example": item.get("example", ""),
                    "user_input": item.get("user_input", "")
                })
        
        if incorrect_in_this_test:
            if date_str not in by_date:
                by_date[date_str] = []
            by_date[date_str].extend(incorrect_in_this_test)
            
    return by_date

SHOP_ITEMS_FILE = "data/shop_items.json"

def get_shop_items():
    """상점 상품 목록을 가져옵니다. 데이터가 없으면 기본 상품 5종을 생성합니다."""
    default_items = [
        {"id": "nintendo_30m", "name": "🎮 닌텐도 30분 플레이권", "price": 100, "desc": "신나는 게임 타임 30분!"},
        {"id": "icecream", "name": "🍦 맛있는 아이스크림 교환권", "price": 50, "desc": "엄마 아빠가 사주시는 달콤한 아이스크림!"},
        {"id": "homework_pass", "name": "🎫 오늘 하루 숙제 면제권", "price": 200, "desc": "딱 오늘 하루만 공부 쉬기!"},
        {"id": "bicycle_1h", "name": "🚲 엄마/아빠랑 자전거 타기 1시간", "price": 80, "desc": "바깥 바람 쐬며 신나게 달리기!"},
        {"id": "snack_box", "name": "🍿 최애 간식 꾸러미", "price": 60, "desc": "좋아하는 과자가 가득 든 선물상자!"}
    ]
    items = storage.load_json(SHOP_ITEMS_FILE, default=None)
    if items is None:
        storage.save_json(SHOP_ITEMS_FILE, default_items)
        return default_items
    return items if isinstance(items, list) else default_items

def save_shop_items(items):
    """상점 상품 목록을 저장합니다."""
    storage.save_json(SHOP_ITEMS_FILE, items)

def get_purchased_items():
    """구매한 아이템 목록을 가져옵니다."""
    stats = get_user_stats()
    return stats.get("purchased_items", [])

def purchase_item(item_id):
    """코인을 차감하고 상품을 구매합니다."""
    items = get_shop_items()
    target_item = next((item for item in items if item["id"] == item_id), None)
    if not target_item:
        return False, "존재하지 않는 상품입니다."
    
    price = target_item["price"]
    stats = get_user_stats()
    current_coins = stats.get("total_coins", 0)
    
    if current_coins < price:
        return False, "코인이 부족합니다."
    
    # 코인 차감 및 구매 목록 기록
    success, new_balance = deduct_coins(price, f"상품 구매 ({target_item['name']})")
    if not success:
        return False, "코인 차감 실패"
        
    stats = get_user_stats()  # deduct_coins로 갱신된 stats 다시 읽기
    purchased = stats.get("purchased_items", [])
    if not isinstance(purchased, list):
        purchased = []
        
    import time
    purchase_id = f"pur_{int(time.time())}_{item_id}"
    new_purchase = {
        "purchase_id": purchase_id,
        "item_id": item_id,
        "name": target_item["name"],
        "price": price,
        "purchase_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "unused",
        "used_date": None
    }
    purchased.append(new_purchase)
    stats["purchased_items"] = purchased
    save_user_stats(stats)
    return True, f"'{target_item['name']}'을(를) 성공적으로 구매했습니다!"

def use_purchased_item(purchase_id):
    """쿠폰 사용을 승인 처리합니다."""
    stats = get_user_stats()
    purchased = stats.get("purchased_items", [])
    target = next((p for p in purchased if p["purchase_id"] == purchase_id), None)
    if not target:
        return False
    
    target["status"] = "used"
    target["used_date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    stats["purchased_items"] = purchased
    save_user_stats(stats)
    return True


# ─── AR 독서 단어장 (날짜별 관리) ────────────────────────────────────
AR_VOCAB_DIR = "data/ar_vocab"
AR_READING_LOG_FILE = "data/ar_vocab/reading_log.json"


def _load_ar_reading_log():
    data = storage.load_json(AR_READING_LOG_FILE, default={})
    return data if isinstance(data, dict) else {}


def register_ar_reading_book(date_str, book_title):
    """특정 날짜에 읽는 AR 책 제목을 영구 기록합니다."""
    title = str(book_title or "").strip()
    if not date_str or not title:
        return False
    log = _load_ar_reading_log()
    books = log.get(date_str, [])
    if not isinstance(books, list):
        books = []
    # 대소문자 무시 중복 방지, 최신 설정 책을 맨 앞으로
    books = [b for b in books if str(b).strip().lower() != title.lower()]
    books.insert(0, title)
    log[date_str] = books
    storage.save_json(AR_READING_LOG_FILE, log)
    return True


def get_ar_reading_books(date_str=None):
    """특정 날짜(또는 전체 날짜 dict)의 등록된 AR 책 목록을 반환합니다."""
    log = _load_ar_reading_log()
    if date_str is not None:
        books = log.get(date_str, [])
        return books if isinstance(books, list) else []
    return log


def delete_ar_book(book_title, delete_words=False):
    """
    기록된 AR 책을 삭제합니다.
    - reading_log.json의 모든 날짜에서 해당 책 제거
    - delete_words=True: 해당 책 제목으로 저장된 단어도 모두 삭제
    - delete_words=False: 단어는 날짜별 단어장에 유지하되 book_title 태그만 제거
    """
    target = str(book_title or "").strip().lower()
    if not target:
        return 0

    # 1) reading_log.json에서 제거
    log = _load_ar_reading_log()
    log_changed = False
    for d in list(log.keys()):
        orig = log.get(d) or []
        filtered = [b for b in orig if str(b).strip().lower() != target]
        if len(filtered) != len(orig):
            log_changed = True
            if filtered:
                log[d] = filtered
            else:
                del log[d]
    if log_changed:
        if log:
            storage.save_json(AR_READING_LOG_FILE, log)
        else:
            storage.delete_json(AR_READING_LOG_FILE)

    # 2) 날짜별 단어 문서에서 책 태그 제거 또는 단어 삭제
    affected_words = 0
    for k in storage.list_json_keys("data/ar_vocab/"):
        fname = os.path.basename(k)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", fname):
            continue
        d_str = fname.replace(".json", "")
        entries = load_ar_vocab(d_str)
        changed = False
        new_entries = []
        for item in entries:
            if str(item.get("book_title", "")).strip().lower() == target:
                affected_words += 1
                changed = True
                if not delete_words:
                    updated = dict(item)
                    updated["book_title"] = ""
                    new_entries.append(updated)
            else:
                new_entries.append(item)
        if changed:
            save_ar_vocab(d_str, new_entries)

    return affected_words


def get_ar_vocab_dates():
    """AR 단어장에 단어 또는 읽은 책이 기록된 날짜 목록(YYYY-MM-DD, 최신순)을 반환합니다."""
    dates_set = set()
    for k in storage.list_json_keys("data/ar_vocab/"):
        fname = os.path.basename(k)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", fname):
            dates_set.add(fname.replace(".json", ""))
    for d, bks in _load_ar_reading_log().items():
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(d)) and bks:
            dates_set.add(d)
    return sorted(dates_set, reverse=True)


def load_ar_vocab(date_str):
    """특정 날짜의 AR 단어장 목록을 불러옵니다."""
    data = storage.load_json(f"data/ar_vocab/{date_str}.json", default=[])
    return data if isinstance(data, list) else []


def save_ar_vocab(date_str, entries):
    """특정 날짜의 AR 단어장 목록을 저장합니다. 비어 있으면 해당 날짜 문서를 삭제합니다."""
    doc_key = f"data/ar_vocab/{date_str}.json"
    if not entries:
        storage.delete_json(doc_key)
        return
    storage.save_json(doc_key, entries)


def add_ar_vocab_entry(date_str, entry):
    """
    특정 날짜에 AR 단어를 추가합니다.
    같은 날짜에 동일 단어(대소문자 무시)가 이미 있으면 최신 정보로 업데이트합니다.
    Returns: (is_new: bool, saved_entry: dict, status: str)
    """
    import time as _time
    import re as _re

    entries = load_ar_vocab(date_str)
    word = str(entry.get("word", "")).strip()
    if not word:
        return False, {}, "empty"

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    w_lower = word.lower()

    for idx, existing in enumerate(entries):
        if str(existing.get("word", "")).strip().lower() == w_lower:
            updated = dict(existing)
            for k in [
                "word", "base_form", "meaning", "part_of_speech",
                "pronunciation", "easy_explanation", "example", "example_ko",
                "synonyms", "book_title", "memo", "source"
            ]:
                val = entry.get(k)
                if val is not None and (val != "" or k in ("memo",)):
                    if k == "memo" and not val and existing.get("memo"):
                        continue
                    updated[k] = val
            updated["updated_at"] = now_str
            entries[idx] = updated
            save_ar_vocab(date_str, entries)
            return False, updated, "updated"

    safe_slug = _re.sub(r'[^a-zA-Z0-9]+', '_', w_lower).strip('_')[:20] or "word"
    entry_id = f"ar_{int(_time.time() * 1000)}_{safe_slug}"

    new_entry = {
        "id": entry_id,
        "word": word,
        "base_form": str(entry.get("base_form", "") or word).strip(),
        "meaning": str(entry.get("meaning", "")).strip(),
        "part_of_speech": str(entry.get("part_of_speech", "")).strip(),
        "pronunciation": str(entry.get("pronunciation", "")).strip(),
        "easy_explanation": str(entry.get("easy_explanation", "")).strip(),
        "example": str(entry.get("example", "")).strip(),
        "example_ko": str(entry.get("example_ko", "")).strip(),
        "synonyms": entry.get("synonyms", []) if isinstance(entry.get("synonyms", []), list) else [],
        "book_title": str(entry.get("book_title", "")).strip(),
        "memo": str(entry.get("memo", "")).strip(),
        "memorized": bool(entry.get("memorized", False)),
        "source": str(entry.get("source", "gemini")).strip(),
        "created_at": now_str,
        "updated_at": now_str,
    }
    entries.insert(0, new_entry)
    save_ar_vocab(date_str, entries)
    return True, new_entry, "added"


def update_ar_vocab_entry(date_str, entry_id, updates):
    """특정 날짜의 AR 단어 항목을 ID로 수정합니다."""
    entries = load_ar_vocab(date_str)
    for idx, item in enumerate(entries):
        if item.get("id") == entry_id:
            entries[idx].update(updates)
            entries[idx]["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            save_ar_vocab(date_str, entries)
            return True
    return False


def delete_ar_vocab_entry(date_str, entry_id):
    """특정 날짜의 AR 단어 항목을 ID로 삭제합니다."""
    entries = load_ar_vocab(date_str)
    new_entries = [item for item in entries if item.get("id") != entry_id]
    if len(new_entries) != len(entries):
        save_ar_vocab(date_str, new_entries)
        return True
    return False


def delete_ar_vocab_date(date_str):
    """특정 날짜의 AR 단어장 문서 및 해당 날짜의 읽은 책 기록을 삭제합니다."""
    deleted = storage.delete_json(f"data/ar_vocab/{date_str}.json")
    log = _load_ar_reading_log()
    if date_str in log:
        del log[date_str]
        if log:
            storage.save_json(AR_READING_LOG_FILE, log)
        else:
            storage.delete_json(AR_READING_LOG_FILE)
        deleted = True
    return deleted


def toggle_ar_vocab_memorized(date_str, entry_id):
    """특정 단어의 암기 완료 여부를 토글합니다."""
    entries = load_ar_vocab(date_str)
    for idx, item in enumerate(entries):
        if item.get("id") == entry_id:
            new_state = not bool(item.get("memorized", False))
            entries[idx]["memorized"] = new_state
            entries[idx]["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            save_ar_vocab(date_str, entries)
            return new_state
    return False


def get_all_ar_vocab():
    """모든 날짜의 AR 단어를 날짜 정보(date)와 함께 최신순으로 반환합니다."""
    docs = storage.load_many_by_prefix("data/ar_vocab/")
    dated_docs = []
    for k, entries in docs.items():
        fname = os.path.basename(k)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", fname) and isinstance(entries, list):
            dated_docs.append((fname.replace(".json", ""), entries))
    dated_docs.sort(key=lambda pair: pair[0], reverse=True)
    all_records = []
    for d, entries in dated_docs:
        for item in entries:
            rec = dict(item)
            rec["date"] = d
            all_records.append(rec)
    return all_records


def find_word_in_ar_vocab(word, exclude_date=None):
    """다른 날짜(또는 전체)에서 이미 등록한 적이 있는 단어인지 검색합니다."""
    target = str(word or "").strip().lower()
    if not target:
        return []
    matches = []
    for rec in get_all_ar_vocab():
        if exclude_date and rec.get("date") == exclude_date:
            continue
        if str(rec.get("word", "")).strip().lower() == target:
            matches.append(rec)
    return matches


def get_ar_vocab_books():
    """AR 단어장 및 오늘 읽는 책으로 등록된 책 제목 목록을 최근순으로 반환합니다."""
    books = []
    seen = set()
    # 1) 오늘 읽는 책으로 등록된 책 우선 (최신 날짜순)
    log = _load_ar_reading_log()
    for d in sorted(log.keys(), reverse=True):
        for b in (log.get(d) or []):
            title = str(b).strip()
            if title and title.lower() not in seen:
                seen.add(title.lower())
                books.append(title)
    # 2) 단어에 기록된 책 제목 병합
    for rec in get_all_ar_vocab():
        title = str(rec.get("book_title", "")).strip()
        if title and title.lower() not in seen:
            seen.add(title.lower())
            books.append(title)
    return books


def get_ar_vocab_stats():
    """AR 단어장 전체 요약 통계를 반환합니다."""
    today_str = datetime.now().strftime("%Y-%m-%d")
    dates = get_ar_vocab_dates()
    all_records = get_all_ar_vocab()
    today_count = sum(1 for r in all_records if r.get("date") == today_str)
    memorized_count = sum(1 for r in all_records if r.get("memorized"))
    books = get_ar_vocab_books()
    return {
        "today_count": today_count,
        "total_words": len(all_records),
        "total_dates": len(dates),
        "memorized_count": memorized_count,
        "book_count": len(books),
    }


# ─── AR 책 요약 & 예습 단어 캐시 (같은 책 재조회 시 0토큰) ───────────
AR_BOOK_GUIDES_FILE = "data/ar_vocab/book_guides.json"


def _norm_book_key(title, author=""):
    t = re.sub(r"\s+", " ", str(title or "").strip()).lower()
    a = re.sub(r"\s+", " ", str(author or "").strip()).lower()
    return f"{t}||{a}"


def load_ar_book_guides():
    """캐시된 AR 책 요약 가이드를 최신순으로 반환합니다."""
    data = storage.load_json(AR_BOOK_GUIDES_FILE, default=[])
    return data if isinstance(data, list) else []


def find_cached_ar_book_guide(title, author="", spoiler_free=True):
    """동일한 책(+스포일러 옵션) 요약 캐시가 있으면 0토큰으로 반환합니다."""
    key = _norm_book_key(title, author)
    if not title:
        return None
    for item in load_ar_book_guides():
        if (
            _norm_book_key(item.get("title", ""), item.get("author", "")) == key
            and bool(item.get("spoiler_free", True)) == bool(spoiler_free)
            and item.get("known") is True
        ):
            return dict(item)
    return None


def save_ar_book_guide(guide):
    """AR 책 요약 결과를 저장합니다."""
    import time as _time
    items = load_ar_book_guides()
    key = _norm_book_key(guide.get("title", ""), guide.get("author", ""))
    sp = bool(guide.get("spoiler_free", True))
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    saved = dict(guide)
    saved["updated_at"] = now_str
    if not saved.get("id"):
        saved["id"] = f"book_{int(_time.time() * 1000)}"
    if not saved.get("created_at"):
        saved["created_at"] = now_str

    items = [
        x for x in items
        if not (
            _norm_book_key(x.get("title", ""), x.get("author", "")) == key
            and bool(x.get("spoiler_free", True)) == sp
        )
    ]
    items.insert(0, saved)
    items = items[:100]
    storage.save_json(AR_BOOK_GUIDES_FILE, items)
    return saved


def delete_ar_book_guide(guide_id):
    """캐시된 AR 책 요약 기록을 삭제합니다."""
    items = load_ar_book_guides()
    new_items = [x for x in items if x.get("id") != guide_id]
    if len(new_items) != len(items):
        storage.save_json(AR_BOOK_GUIDES_FILE, new_items)
        return True
    return False


# ─── 무료 공개본 AR 리더기 북마크 ────────────────────────────────────
AR_READER_BOOKMARKS_FILE = "data/ar_vocab/reader_bookmarks.json"


def get_ar_reader_bookmarks():
    """무료 공개본 리더기에서 읽던 책 북마크 목록을 최근순으로 반환합니다."""
    data = storage.load_json(AR_READER_BOOKMARKS_FILE, default=[])
    return data if isinstance(data, list) else []


def get_ar_reader_bookmark(book_id):
    for item in get_ar_reader_bookmarks():
        if item.get("book_id") == book_id:
            return item
    return None


def save_ar_reader_bookmark(book_id, title, author, cover_url, ia_ids, page, total_pages):
    """현재 읽고 있는 무료 공개본의 페이지 위치를 저장합니다."""
    if not book_id or not title:
        return
    items = [x for x in get_ar_reader_bookmarks() if x.get("book_id") != book_id]
    items.insert(0, {
        "book_id": book_id,
        "title": title,
        "author": author or "",
        "cover_url": cover_url or "",
        "ia_ids": ia_ids if isinstance(ia_ids, list) else [],
        "page": int(page),
        "total_pages": int(total_pages),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    items = items[:30]
    storage.save_json(AR_READER_BOOKMARKS_FILE, items)


def delete_ar_reader_bookmark(book_id):
    items = get_ar_reader_bookmarks()
    new_items = [x for x in items if x.get("book_id") != book_id]
    if len(new_items) != len(items):
        storage.save_json(AR_READER_BOOKMARKS_FILE, new_items)
        return True
    return False





