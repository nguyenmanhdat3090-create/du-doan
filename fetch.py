import json
import re
import time
import urllib.request
from datetime import datetime, timedelta, timezone

EXPECTED_LENGTHS = [
    5, 5, 5, 5, 5, 5, 5, 5, 5, 5,
    4, 4, 4, 4, 4, 4, 4, 4, 4, 4,
    3, 3, 3, 2, 2, 2, 2
]

def fetch_clean_text(target_url):
    reader_url = f"https://r.jina.ai/{target_url}"
    req = urllib.request.Request(
        reader_url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "X-Return-Format": "markdown"
        }
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def match_27_prizes(tokens):
    n = len(tokens)
    for i in range(n - 26):
        window = tokens[i:i + 27]
        if all(len(window[k]) == EXPECTED_LENGTHS[k] for k in range(27)):
            return [x[-2:] for x in window]
    return None

def parse_page(text, store):
    added = 0
    parts = re.split(r"(?=(?<!\d)\d{1,2}[-/]\d{1,2}[-/]20\d{2}(?!\d))", text)
    for part in parts:
        m_date = re.match(r"(?<!\d)(\d{1,2})[-/](\d{1,2})[-/](20\d{2})(?!\d)", part)
        if not m_date:
            continue
        day, month, year = int(m_date.group(1)), int(m_date.group(2)), int(m_date.group(3))
        if not (1 <= day <= 31 and 1 <= month <= 12):
            continue
        iso = f"{year}-{month:02d}-{day:02d}"
        body = part[m_date.end():][:2400]
        tokens = re.findall(r"(?<!\d)\d{2,5}(?!\d)", body)
        prizes_27 = match_27_prizes(tokens)
        if prizes_27:
            if iso not in store:
                added += 1
            store[iso] = {"numbers": prizes_27, "source": "live"}
    return added

def main():
    try:
        with open("data.json", "r", encoding="utf-8") as f:
            store = json.load(f)
    except Exception:
        store = {}

    tz_vn = timezone(timedelta(hours=7))
    today = datetime.now(tz_vn).date()

    # Bước 1: Quét trang 30 ngày gần nhất trước
    try:
        txt30 = fetch_clean_text("https://xoso.com.vn/xo-so-mien-bac/xsmb-30-ngay.html")
        parse_page(txt30, store)
    except Exception as e:
        print("30-day page error:", e)

    # Bước 2: Lùi dần về 125 ngày trước, ngày nào còn thiếu thì tải trực tiếp trang của ngày đó
    for offset in range(0, 126):
        if len(store) >= 122:
            break
        target_d = today - timedelta(days=offset)
        iso_key = target_d.strftime("%Y-%m-%d")
        if iso_key in store:
            continue

        d_url = f"https://xoso.com.vn/xsmb-{target_d.day:02d}-{target_d.month:02d}-{target_d.year}.html"
        try:
            print(f"[{len(store)}/122] Fetching missing day {iso_key}...")
            txt = fetch_clean_text(d_url)
            added = parse_page(txt, store)
            print(f"-> Added {added} day(s)")
            time.sleep(3.5)
        except Exception as e:
            print(f"-> Failed {iso_key}: {e}")
            time.sleep(4)

    sorted_store = dict(sorted(store.items(), key=lambda x: x[0], reverse=True))
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(sorted_store, f, ensure_ascii=False, indent=2)

    print(f"Done! Total saved days: {len(sorted_store)}")

if __name__ == "__main__":
    main()
