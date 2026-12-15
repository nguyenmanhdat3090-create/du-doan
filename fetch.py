import json
import re
import time
import urllib.request

EXPECTED_LENGTHS = [
    5,                      # ĐB (1)
    5,                      # G1 (1)
    5, 5,                   # G2 (2)
    5, 5, 5, 5, 5, 5,       # G3 (6)
    4, 4, 4, 4,             # G4 (4)
    4, 4, 4, 4, 4, 4,       # G5 (6)
    3, 3, 3,                # G6 (3)
    2, 2, 2, 2              # G7 (4)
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

    # Ưu tiên các trang tổng hợp nhiều kỳ (30, 60, 90, 100 ngày) + các trang lịch sử
    urls = [
        "https://xoso.com.vn/xo-so-mien-bac/xsmb-p1.html",
        "https://xoso.com.vn/xo-so-mien-bac/xsmb-30-ngay.html",
        "https://xoso.com.vn/xo-so-mien-bac/xsmb-60-ngay.html",
        "https://xoso.com.vn/xo-so-mien-bac/xsmb-90-ngay.html",
        "https://xoso.com.vn/xo-so-mien-bac/xsmb-100-ngay.html",
        "https://xosodaiphat.com/xsmb-30-ngay.html"
    ]

    # Nếu chưa đủ 120 ngày, quét thêm các trang phân trang p2..p18 với độ trễ an toàn
    for p in range(2, 19):
        urls.append(f"https://xoso.com.vn/xo-so-mien-bac/xsmb-p{p}.html")

    for url in urls:
        if len(store) >= 122:
            break
        try:
            print(f"[{len(store)}/120] Fetching:", url)
            txt = fetch_clean_text(url)
            new_days = parse_page(txt, store)
            print(f"-> Added {new_days} new days (Total: {len(store)})")
            # Nghỉ 4 giây để tránh bị giới hạn tốc độ từ r.jina.ai
            time.sleep(4)
        except Exception as e:
            print(f"-> Skipped {url}: {e}")
            time.sleep(5)

    sorted_store = dict(sorted(store.items(), key=lambda x: x[0], reverse=True))
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(sorted_store, f, ensure_ascii=False, indent=2)

    print(f"Finished! Total valid days saved in data.json: {len(sorted_store)}")

if __name__ == "__main__":
    main()
